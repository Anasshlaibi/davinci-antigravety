"""Persistent SQLite footage registry, analysis cache, and hybrid searchable index.

Supports:
- Content-fingerprint caching (`f1-`) + `analysis_version` invalidation
- Incremental resumable ingestion with bounded concurrency and cooperative cancellation
- Structured SQL metadata filters + SQLite FTS5 full-text search + optional NumPy cosine RRF
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterator

import numpy as np

from .media_ingest import MediaProbeError, compute_media_fingerprint, discover_media_files, probe_media
from .shot_analysis import analyze_asset_segments, build_contact_sheet

ANALYSIS_VERSION = "1.0.0"
RRF_K = 60


class CancellationToken:
    """Thread-safe cooperative cancellation token for long-running ingestion jobs."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()


def stable_asset_id(file_path: Path) -> str:
    """Return a deterministic asset ID for a resolved file path."""
    norm = str(file_path.expanduser().resolve()).lower()
    return f"a_{hashlib.sha256(norm.encode('utf-8')).hexdigest()[:14]}"


def _fts_query(raw: str) -> str:
    """Sanitize a free-text user query into safe FTS5 prefix tokens."""
    tokens = re.findall(r"[A-Za-z0-9_\u0600-\u06FF]+", raw.strip())
    if not tokens:
        return ""
    return " OR ".join(f'"{t}"*' for t in tokens[:16])


class FootageIndex:
    """SQLite-backed footage catalog, cache, and hybrid search engine."""

    def __init__(self, index_dir: Path, analysis_version: str = ANALYSIS_VERSION) -> None:
        self.index_dir = index_dir
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.thumbs_dir = self.index_dir / "thumbs"
        self.sheets_dir = self.index_dir / "sheets"
        self.db_path = self.index_dir / "catalog.sqlite"
        self.analysis_version = analysis_version
        self._db_lock = threading.Lock()
        self._init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._db_lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS assets (
                    asset_id TEXT PRIMARY KEY,
                    file_path TEXT NOT NULL UNIQUE,
                    file_name TEXT NOT NULL,
                    file_size INTEGER DEFAULT 0,
                    file_mtime REAL DEFAULT 0,
                    fingerprint TEXT DEFAULT '',
                    duplicate_of TEXT DEFAULT NULL,
                    media_kind TEXT DEFAULT 'unknown',
                    container_format TEXT DEFAULT '',
                    duration_sec REAL DEFAULT 0,
                    width INTEGER DEFAULT 0,
                    height INTEGER DEFAULT 0,
                    aspect_ratio TEXT DEFAULT 'unknown',
                    rotation INTEGER DEFAULT 0,
                    video_codec TEXT DEFAULT '',
                    avg_fps REAL DEFAULT 0,
                    r_fps REAL DEFAULT 0,
                    is_vfr INTEGER DEFAULT 0,
                    time_base TEXT DEFAULT '',
                    has_audio INTEGER DEFAULT 0,
                    audio_codec TEXT DEFAULT '',
                    audio_channels INTEGER DEFAULT 0,
                    audio_sample_rate INTEGER DEFAULT 0,
                    audio_lufs REAL DEFAULT NULL,
                    tier0_status TEXT DEFAULT 'pending',
                    tier1_status TEXT DEFAULT 'pending',
                    tier2_status TEXT DEFAULT 'pending',
                    analysis_version TEXT DEFAULT '',
                    error_message TEXT DEFAULT '',
                    updated_at TEXT DEFAULT ''
                );

                CREATE INDEX IF NOT EXISTS idx_assets_fp ON assets(fingerprint);
                CREATE INDEX IF NOT EXISTS idx_assets_kind ON assets(media_kind);

                CREATE TABLE IF NOT EXISTS segments (
                    segment_id TEXT PRIMARY KEY,
                    asset_id TEXT NOT NULL,
                    segment_index INTEGER NOT NULL,
                    start_sec REAL NOT NULL,
                    end_sec REAL NOT NULL,
                    duration_sec REAL NOT NULL,
                    start_frame INTEGER DEFAULT 0,
                    end_frame INTEGER DEFAULT 0,
                    source_fps REAL DEFAULT 0,
                    rep_time_sec REAL DEFAULT 0,
                    detection_method TEXT DEFAULT '',
                    confidence REAL DEFAULT 1.0,
                    thumb_path TEXT DEFAULT '',
                    luma_mean REAL DEFAULT NULL,
                    contrast REAL DEFAULT NULL,
                    sharpness REAL DEFAULT NULL,
                    motion_score REAL DEFAULT NULL,
                    has_black_frames INTEGER DEFAULT 0,
                    has_freeze_frames INTEGER DEFAULT 0,
                    silence_ratio REAL DEFAULT 0,
                    usability_flags_json TEXT DEFAULT '[]',
                    semantic_json TEXT DEFAULT '{}',
                    semantic_text TEXT DEFAULT '',
                    model_provenance TEXT DEFAULT '',
                    analysis_version TEXT DEFAULT '',
                    updated_at TEXT DEFAULT '',
                    FOREIGN KEY(asset_id) REFERENCES assets(asset_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_segments_asset ON segments(asset_id);

                CREATE VIRTUAL TABLE IF NOT EXISTS segments_fts USING fts5(
                    segment_id UNINDEXED,
                    asset_id UNINDEXED,
                    file_name,
                    media_kind,
                    aspect_ratio,
                    usability_flags,
                    semantic_text
                );

                CREATE TABLE IF NOT EXISTS embeddings (
                    segment_id TEXT PRIMARY KEY,
                    model_name TEXT NOT NULL,
                    dim INTEGER NOT NULL,
                    vector_blob BLOB NOT NULL,
                    updated_at TEXT DEFAULT '',
                    FOREIGN KEY(segment_id) REFERENCES segments(segment_id) ON DELETE CASCADE
                );
                """
            )

    def _is_asset_cached(self, asset_id: str, fingerprint: str) -> bool:
        with self._db_lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT fingerprint, analysis_version, tier0_status, tier1_status
                FROM assets WHERE asset_id = ?
                """,
                (asset_id,),
            ).fetchone()
            if not row:
                return False
            return (
                row["fingerprint"] == fingerprint
                and row["analysis_version"] == self.analysis_version
                and row["tier0_status"] == "done"
                and row["tier1_status"] == "done"
            )

    def _find_duplicate_owner(self, fingerprint: str, exclude_asset_id: str) -> str | None:
        if not fingerprint:
            return None
        with self._db_lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT asset_id FROM assets
                WHERE fingerprint = ? AND asset_id != ? AND duplicate_of IS NULL AND tier0_status = 'done'
                ORDER BY updated_at ASC LIMIT 1
                """,
                (fingerprint, exclude_asset_id),
            ).fetchone()
            return str(row["asset_id"]) if row else None

    def _upsert_error_asset(self, asset_id: str, file_path: Path, fingerprint: str, err: str) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        st_size = file_path.stat().st_size if file_path.exists() else 0
        st_mtime = file_path.stat().st_mtime if file_path.exists() else 0.0
        with self._db_lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO assets (
                    asset_id, file_path, file_name, file_size, file_mtime, fingerprint,
                    tier0_status, tier1_status, analysis_version, error_message, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'error', 'error', ?, ?, ?)
                ON CONFLICT(asset_id) DO UPDATE SET
                    file_size=excluded.file_size,
                    file_mtime=excluded.file_mtime,
                    fingerprint=excluded.fingerprint,
                    tier0_status='error',
                    tier1_status='error',
                    analysis_version=excluded.analysis_version,
                    error_message=excluded.error_message,
                    updated_at=excluded.updated_at
                """,
                (
                    asset_id,
                    str(file_path),
                    file_path.name,
                    int(st_size),
                    float(st_mtime),
                    fingerprint,
                    self.analysis_version,
                    err[:500],
                    now,
                ),
            )

    def _save_asset_and_segments(
        self,
        asset_id: str,
        fingerprint: str,
        probe_info: dict[str, Any],
        analysis: dict[str, Any],
    ) -> str | None:
        now = datetime.now().isoformat(timespec="seconds")
        with self._db_lock, self._connect() as conn:
            dup_row = (
                conn.execute(
                    """
                    SELECT asset_id FROM assets
                    WHERE fingerprint = ? AND asset_id != ? AND duplicate_of IS NULL AND tier0_status = 'done'
                    ORDER BY file_path ASC LIMIT 1
                    """,
                    (fingerprint, asset_id),
                ).fetchone()
                if fingerprint
                else None
            )
            duplicate_of = str(dup_row["asset_id"]) if dup_row else None

            conn.execute(
                """
                INSERT INTO assets (
                    asset_id, file_path, file_name, file_size, file_mtime, fingerprint, duplicate_of,
                    media_kind, container_format, duration_sec, width, height, aspect_ratio, rotation,
                    video_codec, avg_fps, r_fps, is_vfr, time_base,
                    has_audio, audio_codec, audio_channels, audio_sample_rate, audio_lufs,
                    tier0_status, tier1_status, analysis_version, error_message, updated_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    'done', 'done', ?, '', ?
                )
                ON CONFLICT(asset_id) DO UPDATE SET
                    file_path=excluded.file_path,
                    file_name=excluded.file_name,
                    file_size=excluded.file_size,
                    file_mtime=excluded.file_mtime,
                    fingerprint=excluded.fingerprint,
                    duplicate_of=excluded.duplicate_of,
                    media_kind=excluded.media_kind,
                    container_format=excluded.container_format,
                    duration_sec=excluded.duration_sec,
                    width=excluded.width,
                    height=excluded.height,
                    aspect_ratio=excluded.aspect_ratio,
                    rotation=excluded.rotation,
                    video_codec=excluded.video_codec,
                    avg_fps=excluded.avg_fps,
                    r_fps=excluded.r_fps,
                    is_vfr=excluded.is_vfr,
                    time_base=excluded.time_base,
                    has_audio=excluded.has_audio,
                    audio_codec=excluded.audio_codec,
                    audio_channels=excluded.audio_channels,
                    audio_sample_rate=excluded.audio_sample_rate,
                    audio_lufs=excluded.audio_lufs,
                    tier0_status='done',
                    tier1_status='done',
                    analysis_version=excluded.analysis_version,
                    error_message='',
                    updated_at=excluded.updated_at
                """,
                (
                    asset_id,
                    probe_info["file_path"],
                    probe_info["file_name"],
                    probe_info["file_size"],
                    probe_info["file_mtime"],
                    fingerprint,
                    duplicate_of,
                    probe_info["media_kind"],
                    probe_info["container_format"],
                    probe_info["duration_sec"],
                    probe_info["width"],
                    probe_info["height"],
                    probe_info["aspect_ratio"],
                    probe_info["rotation"],
                    probe_info["video_codec"],
                    probe_info["avg_fps"],
                    probe_info["r_fps"],
                    int(bool(probe_info["is_vfr"])),
                    probe_info["time_base"],
                    int(bool(probe_info["has_audio"])),
                    probe_info["audio_codec"],
                    probe_info["audio_channels"],
                    probe_info["audio_sample_rate"],
                    analysis.get("audio_lufs"),
                    self.analysis_version,
                    now,
                ),
            )

            # Clear stale segments & FTS rows for this asset before inserting fresh segments
            conn.execute("DELETE FROM segments_fts WHERE asset_id = ?", (asset_id,))
            conn.execute("DELETE FROM segments WHERE asset_id = ?", (asset_id,))

            for seg in analysis.get("segments") or []:
                flags = seg.get("usability_flags") or []
                flags_str = " ".join(str(f) for f in flags)
                conn.execute(
                    """
                    INSERT INTO segments (
                        segment_id, asset_id, segment_index, start_sec, end_sec, duration_sec,
                        start_frame, end_frame, source_fps, rep_time_sec, detection_method, confidence,
                        thumb_path, luma_mean, contrast, sharpness, motion_score,
                        has_black_frames, has_freeze_frames, silence_ratio,
                        usability_flags_json, semantic_json, semantic_text, model_provenance,
                        analysis_version, updated_at
                    ) VALUES (
                        ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?,
                        ?, ?, ?,
                        ?, '{}', '', '',
                        ?, ?
                    )
                    """,
                    (
                        seg["segment_id"],
                        asset_id,
                        int(seg["segment_index"]),
                        float(seg["start_sec"]),
                        float(seg["end_sec"]),
                        float(seg["duration_sec"]),
                        int(seg["start_frame"]),
                        int(seg["end_frame"]),
                        float(seg["source_fps"]),
                        float(seg["rep_time_sec"]),
                        str(seg["detection_method"]),
                        float(seg["confidence"]),
                        str(seg.get("thumb_path") or ""),
                        seg.get("luma_mean"),
                        seg.get("contrast"),
                        seg.get("sharpness"),
                        seg.get("motion_score"),
                        int(bool(seg.get("has_black_frames"))),
                        int(bool(seg.get("has_freeze_frames"))),
                        float(seg.get("silence_ratio") or 0.0),
                        json.dumps(flags, ensure_ascii=False),
                        self.analysis_version,
                        now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO segments_fts (
                        segment_id, asset_id, file_name, media_kind, aspect_ratio, usability_flags, semantic_text
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        seg["segment_id"],
                        asset_id,
                        probe_info["file_name"],
                        probe_info["media_kind"],
                        probe_info["aspect_ratio"],
                        flags_str,
                        "",
                    ),
                )
        return duplicate_of

    def ingest_folder(
        self,
        folder_path: Path,
        *,
        recursive: bool = True,
        max_workers: int = 4,
        generate_thumbs: bool = True,
        generate_contact_sheets: bool = True,
        scene_threshold: float = 14.0,
        cancel_token: CancellationToken | None = None,
        progress_cb: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Ingest and analyze all supported media in `folder_path` with caching, progress, and cancellation."""
        t0 = time.monotonic()
        files = discover_media_files(folder_path, recursive=recursive)
        total = len(files)

        processed = 0
        cached = 0
        failed = 0
        duplicates = 0
        cancelled = False

        def _emit(current_file: str = "") -> None:
            if progress_cb is not None:
                done = processed + cached + failed
                progress_cb({
                    "total": total,
                    "done": done,
                    "processed": processed,
                    "cached": cached,
                    "failed": failed,
                    "duplicates": duplicates,
                    "percent": round((done / total) * 100.0, 1) if total else 100.0,
                    "current_file": current_file,
                })

        def _process_one(fpath: Path) -> tuple[str, str, bool]:
            if cancel_token is not None and cancel_token.is_cancelled():
                return ("cancelled", fpath.name, False)

            aid = stable_asset_id(fpath)
            try:
                fp = compute_media_fingerprint(fpath)
            except OSError as exc:
                self._upsert_error_asset(aid, fpath, "", f"I/O error: {exc}")
                return ("failed", fpath.name, False)

            if self._is_asset_cached(aid, fp):
                return ("cached", fpath.name, False)

            try:
                probe_info = probe_media(fpath)
            except MediaProbeError as exc:
                self._upsert_error_asset(aid, fpath, fp, str(exc))
                return ("failed", fpath.name, False)

            if cancel_token is not None and cancel_token.is_cancelled():
                return ("cancelled", fpath.name, False)

            try:
                analysis = analyze_asset_segments(
                    fpath,
                    aid,
                    probe_info,
                    thumbs_dir=self.thumbs_dir / aid,
                    scene_threshold=scene_threshold,
                    generate_thumbs=generate_thumbs,
                )
            except Exception as exc:
                self._upsert_error_asset(aid, fpath, fp, f"Tier-1 analysis failed: {exc}")
                return ("failed", fpath.name, False)

            dup_of = self._save_asset_and_segments(aid, fp, probe_info, analysis)
            return ("processed", fpath.name, dup_of is not None)

        workers = max(1, min(int(max_workers), 8))
        _emit()

        if workers == 1:
            for fpath in files:
                if cancel_token is not None and cancel_token.is_cancelled():
                    cancelled = True
                    break
                outcome, fname, is_dup = _process_one(fpath)
                if outcome == "cancelled":
                    cancelled = True
                    break
                if outcome == "cached":
                    cached += 1
                elif outcome == "processed":
                    processed += 1
                    if is_dup:
                        duplicates += 1
                else:
                    failed += 1
                _emit(fname)
        else:
            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="ingest") as pool:
                futures = [pool.submit(_process_one, f) for f in files]
                for fut in as_completed(futures):
                    outcome, fname, is_dup = fut.result()
                    if outcome == "cancelled":
                        cancelled = True
                        continue
                    if outcome == "cached":
                        cached += 1
                    elif outcome == "processed":
                        processed += 1
                        if is_dup:
                            duplicates += 1
                    else:
                        failed += 1
                    _emit(fname)

        contact_sheets: list[str] = []
        if generate_contact_sheets and not cancelled:
            sheet_entries = self._collect_sheet_entries(limit=32)
            if sheet_entries:
                sheet_out = build_contact_sheet(sheet_entries, self.sheets_dir / "contact_sheet_001.jpg")
                if sheet_out:
                    contact_sheets.append(str(sheet_out))

        report = self.get_report()
        attempted = processed + cached + failed
        return {
            "folder": str(folder_path.expanduser().resolve()),
            "total_files": total,
            "processed": processed,
            "cached": cached,
            "failed": failed,
            "duplicates": duplicates,
            "cancelled": cancelled,
            "cache_hit_rate": round(cached / attempted, 4) if attempted else 0.0,
            "total_segments": report["total_segments"],
            "elapsed_sec": round(time.monotonic() - t0, 3),
            "contact_sheets": contact_sheets,
            "catalog_path": str(self.db_path),
        }

    def _collect_sheet_entries(self, limit: int = 32) -> list[tuple[Path, str]]:
        with self._db_lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT s.thumb_path, a.file_name, s.start_sec, s.end_sec
                FROM segments s
                JOIN assets a ON a.asset_id = s.asset_id
                WHERE s.thumb_path != ''
                ORDER BY a.file_name ASC, s.segment_index ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        out: list[tuple[Path, str]] = []
        for r in rows:
            p = Path(r["thumb_path"])
            if p.is_file():
                lbl = f"{r['file_name']} [{r['start_sec']:.1f}-{r['end_sec']:.1f}s]"
                out.append((p, lbl))
        return out

    def update_segment_semantics(
        self,
        segment_id: str,
        semantic_attrs: dict[str, Any],
        *,
        model_provenance: str,
        embedding: list[float] | np.ndarray | None = None,
        embedding_model: str = "custom",
    ) -> bool:
        """Attach Tier-2 semantic attributes and optional embedding to a segment without re-decoding media."""
        now = datetime.now().isoformat(timespec="seconds")
        sem_json = json.dumps(semantic_attrs, ensure_ascii=False)

        # Build searchable text string from structured attributes
        text_parts: list[str] = []
        for k, v in semantic_attrs.items():
            if v is None or v == "" or v == "unknown":
                continue
            if isinstance(v, list):
                text_parts.extend(str(x) for x in v if x)
            else:
                text_parts.append(str(v))
        sem_text = " ".join(text_parts)

        with self._db_lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT s.asset_id, s.usability_flags_json, a.file_name, a.media_kind, a.aspect_ratio
                FROM segments s JOIN assets a ON a.asset_id = s.asset_id
                WHERE s.segment_id = ?
                """,
                (segment_id,),
            ).fetchone()
            if not row:
                return False

            conn.execute(
                """
                UPDATE segments
                SET semantic_json = ?, semantic_text = ?, model_provenance = ?, updated_at = ?
                WHERE segment_id = ?
                """,
                (sem_json, sem_text, model_provenance, now, segment_id),
            )
            conn.execute(
                "UPDATE assets SET tier2_status = 'done', updated_at = ? WHERE asset_id = ?",
                (now, row["asset_id"]),
            )
            conn.execute("DELETE FROM segments_fts WHERE segment_id = ?", (segment_id,))
            flags = json.loads(row["usability_flags_json"] or "[]")
            conn.execute(
                """
                INSERT INTO segments_fts (
                    segment_id, asset_id, file_name, media_kind, aspect_ratio, usability_flags, semantic_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    segment_id,
                    row["asset_id"],
                    row["file_name"],
                    row["media_kind"],
                    row["aspect_ratio"],
                    " ".join(str(f) for f in flags),
                    sem_text,
                ),
            )

            if embedding is not None:
                vec = np.asarray(embedding, dtype=np.float32).reshape(-1)
                norm = float(np.linalg.norm(vec))
                if norm > 0:
                    vec = vec / norm
                conn.execute(
                    """
                    INSERT INTO embeddings (segment_id, model_name, dim, vector_blob, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(segment_id) DO UPDATE SET
                        model_name=excluded.model_name,
                        dim=excluded.dim,
                        vector_blob=excluded.vector_blob,
                        updated_at=excluded.updated_at
                    """,
                    (segment_id, embedding_model, int(vec.size), vec.tobytes(), now),
                )
        return True

    def search(
        self,
        query: str | None = None,
        *,
        media_kind: str | None = None,
        min_duration: float | None = None,
        max_duration: float | None = None,
        min_sharpness: float | None = None,
        min_luma: float | None = None,
        max_luma: float | None = None,
        has_audio: bool | None = None,
        aspect_ratio: str | None = None,
        exclude_flags: list[str] | None = None,
        exclude_duplicates: bool = True,
        query_embedding: list[float] | np.ndarray | None = None,
        limit: int = 25,
    ) -> list[dict[str, Any]]:
        """Hybrid search combining SQL metadata filters, FTS5 BM25, and optional cosine RRF."""
        clauses: list[str] = ["a.tier0_status = 'done'"]
        params: list[Any] = []

        if exclude_duplicates:
            clauses.append("a.duplicate_of IS NULL")
        if media_kind:
            clauses.append("a.media_kind = ?")
            params.append(media_kind)
        if aspect_ratio:
            clauses.append("a.aspect_ratio = ?")
            params.append(aspect_ratio)
        if has_audio is not None:
            clauses.append("a.has_audio = ?")
            params.append(int(bool(has_audio)))
        if min_duration is not None:
            clauses.append("s.duration_sec >= ?")
            params.append(float(min_duration))
        if max_duration is not None:
            clauses.append("s.duration_sec <= ?")
            params.append(float(max_duration))
        if min_sharpness is not None:
            clauses.append("(s.sharpness IS NOT NULL AND s.sharpness >= ?)")
            params.append(float(min_sharpness))
        if min_luma is not None:
            clauses.append("(s.luma_mean IS NOT NULL AND s.luma_mean >= ?)")
            params.append(float(min_luma))
        if max_luma is not None:
            clauses.append("(s.luma_mean IS NOT NULL AND s.luma_mean <= ?)")
            params.append(float(max_luma))

        where_sql = " AND ".join(clauses)

        with self._db_lock, self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    s.*,
                    a.file_path, a.file_name, a.media_kind, a.width, a.height,
                    a.aspect_ratio, a.is_vfr, a.has_audio, a.audio_lufs, a.duplicate_of
                FROM segments s
                JOIN assets a ON a.asset_id = s.asset_id
                WHERE {where_sql}
                """,
                params,
            ).fetchall()

            # Apply exclude_flags filter in Python cleanly
            excl = set(exclude_flags or [])
            candidates: dict[str, sqlite3.Row] = {}
            for r in rows:
                flags = set(json.loads(r["usability_flags_json"] or "[]"))
                if excl and (flags & excl):
                    continue
                candidates[str(r["segment_id"])] = r

            if not candidates:
                return []

            # 1. FTS5 keyword rank
            fts_ranks: dict[str, int] = {}
            fts_expr = _fts_query(query or "")
            if fts_expr:
                fts_rows = conn.execute(
                    """
                    SELECT segment_id, bm25(segments_fts) AS rank_score
                    FROM segments_fts
                    WHERE segments_fts MATCH ?
                    ORDER BY rank_score ASC
                    LIMIT 200
                    """,
                    (fts_expr,),
                ).fetchall()
                rank_i = 1
                for fr in fts_rows:
                    sid = str(fr["segment_id"])
                    if sid in candidates:
                        fts_ranks[sid] = rank_i
                        rank_i += 1

            # 2. Optional vector cosine rank
            vec_ranks: dict[str, int] = {}
            if query_embedding is not None:
                qvec = np.asarray(query_embedding, dtype=np.float32).reshape(-1)
                qnorm = float(np.linalg.norm(qvec))
                if qnorm > 0:
                    qvec = qvec / qnorm
                    emb_rows = conn.execute(
                        "SELECT segment_id, dim, vector_blob FROM embeddings WHERE dim = ?",
                        (int(qvec.size),),
                    ).fetchall()
                    scored_vecs: list[tuple[float, str]] = []
                    for er in emb_rows:
                        sid = str(er["segment_id"])
                        if sid not in candidates:
                            continue
                        evec = np.frombuffer(er["vector_blob"], dtype=np.float32)
                        sim = float(np.dot(qvec, evec))
                        scored_vecs.append((sim, sid))
                    scored_vecs.sort(key=lambda x: x[0], reverse=True)
                    for rank_i, (_, sid) in enumerate(scored_vecs, start=1):
                        vec_ranks[sid] = rank_i

        # Combine with Reciprocal Rank Fusion (RRF)
        results: list[tuple[float, dict[str, Any]]] = []
        has_query_signal = bool(fts_expr or query_embedding is not None)

        for sid, r in candidates.items():
            if fts_expr and not vec_ranks and sid not in fts_ranks:
                continue
            score = 0.0
            if sid in fts_ranks:
                score += 1.0 / (RRF_K + fts_ranks[sid])
            if sid in vec_ranks:
                score += 1.0 / (RRF_K + vec_ranks[sid])
            if not has_query_signal:
                # Default technical usability sort: sharper, non-flagged, longer shots first
                sharp = float(r["sharpness"] or 0.0)
                flags = json.loads(r["usability_flags_json"] or "[]")
                score = round(1.0 + sharp - 0.15 * len(flags), 4)

            results.append((
                score,
                {
                    "segment_id": sid,
                    "asset_id": str(r["asset_id"]),
                    "file_path": str(r["file_path"]),
                    "file_name": str(r["file_name"]),
                    "media_kind": str(r["media_kind"]),
                    "start_sec": float(r["start_sec"]),
                    "end_sec": float(r["end_sec"]),
                    "duration_sec": float(r["duration_sec"]),
                    "start_frame": int(r["start_frame"]),
                    "end_frame": int(r["end_frame"]),
                    "source_fps": float(r["source_fps"]),
                    "rep_time_sec": float(r["rep_time_sec"]),
                    "thumb_path": str(r["thumb_path"]),
                    "score": round(score, 6),
                    "technical": {
                        "width": int(r["width"]),
                        "height": int(r["height"]),
                        "aspect_ratio": str(r["aspect_ratio"]),
                        "is_vfr": bool(r["is_vfr"]),
                        "has_audio": bool(r["has_audio"]),
                        "audio_lufs": r["audio_lufs"],
                        "luma_mean": r["luma_mean"],
                        "contrast": r["contrast"],
                        "sharpness": r["sharpness"],
                        "has_black_frames": bool(r["has_black_frames"]),
                        "has_freeze_frames": bool(r["has_freeze_frames"]),
                        "silence_ratio": float(r["silence_ratio"]),
                        "usability_flags": json.loads(r["usability_flags_json"] or "[]"),
                    },
                    "semantic": json.loads(r["semantic_json"] or "{}"),
                    "model_provenance": str(r["model_provenance"] or ""),
                },
            ))

        results.sort(key=lambda x: (-x[0], x[1]["file_name"], x[1]["start_sec"]))
        return [item for _, item in results[: max(1, int(limit))]]

    def get_report(self) -> dict[str, Any]:
        """Return a concise summary report of the indexed footage catalog."""
        with self._db_lock, self._connect() as conn:
            a_rows = conn.execute("SELECT * FROM assets").fetchall()
            seg_count = int(conn.execute("SELECT COUNT(*) FROM segments").fetchone()[0])

        by_kind: dict[str, int] = {}
        by_aspect: dict[str, int] = {}
        total_dur = 0.0
        vfr_count = 0
        dup_count = 0
        err_files: list[dict[str, str]] = []
        done_count = 0

        for r in a_rows:
            if r["tier0_status"] == "error":
                err_files.append({"file_name": str(r["file_name"]), "error": str(r["error_message"])})
                continue
            if r["tier0_status"] == "done":
                done_count += 1
            kind = str(r["media_kind"])
            by_kind[kind] = by_kind.get(kind, 0) + 1
            ar = str(r["aspect_ratio"])
            by_aspect[ar] = by_aspect.get(ar, 0) + 1
            total_dur += float(r["duration_sec"] or 0.0)
            if r["is_vfr"]:
                vfr_count += 1
            if r["duplicate_of"]:
                dup_count += 1

        sheets = (
            [str(p) for p in sorted(self.sheets_dir.glob("*.jpg"))]
            if self.sheets_dir.exists()
            else []
        )
        return {
            "analysis_version": self.analysis_version,
            "catalog_path": str(self.db_path),
            "total_assets": len(a_rows),
            "indexed_assets": done_count,
            "error_assets": len(err_files),
            "duplicate_assets": dup_count,
            "vfr_assets": vfr_count,
            "total_segments": seg_count,
            "total_duration_sec": round(total_dur, 2),
            "by_media_kind": by_kind,
            "by_aspect_ratio": by_aspect,
            "contact_sheets": sheets,
            "errors": err_files[:20],
        }
