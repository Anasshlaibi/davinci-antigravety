"""Tier-0 media discovery, 3-chunk fingerprinting, and FFprobe metadata extraction.

Source media files are strictly read-only and never modified.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from .path_safety import MEDIA_AUDIO_EXTS, MEDIA_IMAGE_EXTS, MEDIA_VIDEO_EXTS

FINGERPRINT_CHUNK_BYTES = 64 * 1024
FINGERPRINT_PREFIX = "f1"
DEFAULT_FFPROBE_TIMEOUT_S = 30

SUPPORTED_MEDIA_EXTS: frozenset[str] = MEDIA_VIDEO_EXTS | MEDIA_AUDIO_EXTS | MEDIA_IMAGE_EXTS
IGNORED_DIR_NAMES: frozenset[str] = frozenset({
    ".git",
    "__pycache__",
    "node_modules",
    "media_index",
    ".pytest_cache",
    ".ruff_cache",
})


class MediaProbeError(RuntimeError):
    """Raised when ffprobe fails or returns unusable metadata for a media file."""


def classify_media_kind(file_path: Path) -> str:
    """Classify a file path by extension into 'video', 'audio', or 'image'."""
    ext = file_path.suffix.lower()
    if ext in MEDIA_VIDEO_EXTS:
        return "video"
    if ext in MEDIA_AUDIO_EXTS:
        return "audio"
    if ext in MEDIA_IMAGE_EXTS:
        return "image"
    return "unknown"


def compute_media_fingerprint(file_path: Path, chunk_bytes: int = FINGERPRINT_CHUNK_BYTES) -> str:
    """Compute a fast, deterministic content fingerprint from file size + 3 slices (start, middle, end).

    Format: ``f1-<size_bytes>-<sha256_hex_16>``.
    Avoids reading entire multi-GB cinema clips while uniquely identifying content across renames/moves.
    """
    st = file_path.stat()
    size = int(st.st_size)
    hasher = hashlib.sha256()
    hasher.update(f"{FINGERPRINT_PREFIX}:{size}:".encode("ascii"))

    if size > 0:
        with file_path.open("rb") as fh:
            if size <= chunk_bytes * 3:
                hasher.update(fh.read())
            else:
                hasher.update(fh.read(chunk_bytes))
                mid_offset = max(0, (size // 2) - (chunk_bytes // 2))
                fh.seek(mid_offset)
                hasher.update(fh.read(chunk_bytes))
                fh.seek(max(0, size - chunk_bytes))
                hasher.update(fh.read(chunk_bytes))

    return f"{FINGERPRINT_PREFIX}-{size}-{hasher.hexdigest()[:16]}"


def discover_media_files(root_dir: Path, *, recursive: bool = True) -> list[Path]:
    """Discover supported media files under `root_dir` in deterministic sorted order."""
    root = root_dir.expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Media folder not found: {root}")
    if not root.is_dir():
        raise ValueError(f"Expected a folder path, got file: {root}")

    found: list[Path] = []
    if recursive:
        stack = [root]
        while stack:
            cur = stack.pop()
            try:
                entries = sorted(cur.iterdir(), key=lambda p: p.name.lower())
            except OSError:
                continue
            subdirs: list[Path] = []
            for entry in entries:
                if entry.name.startswith(".") or entry.name in IGNORED_DIR_NAMES:
                    continue
                if entry.is_dir():
                    subdirs.append(entry)
                elif entry.is_file() and entry.suffix.lower() in SUPPORTED_MEDIA_EXTS:
                    found.append(entry)
            stack.extend(reversed(subdirs))
    else:
        for entry in sorted(root.iterdir(), key=lambda p: p.name.lower()):
            if entry.is_file() and entry.suffix.lower() in SUPPORTED_MEDIA_EXTS:
                found.append(entry)

    return sorted(found, key=lambda p: str(p).lower())


def _parse_fraction(raw: str | None) -> float:
    if not raw or raw in ("0/0", "N/A"):
        return 0.0
    if "/" in raw:
        num_s, den_s = raw.split("/", 1)
        try:
            num = float(num_s)
            den = float(den_s)
            return num / den if den != 0 else 0.0
        except ValueError:
            return 0.0
    try:
        return float(raw)
    except ValueError:
        return 0.0


def _extract_rotation(vstream: dict[str, Any]) -> int:
    tags = vstream.get("tags") or {}
    if "rotate" in tags:
        try:
            return int(round(float(tags["rotate"]))) % 360
        except (TypeError, ValueError):
            pass
    for sd in vstream.get("side_data_list") or []:
        if isinstance(sd, dict) and "rotation" in sd:
            try:
                return int(round(float(sd["rotation"]))) % 360
            except (TypeError, ValueError):
                pass
    return 0


def _aspect_label(width: int, height: int) -> str:
    if width <= 0 or height <= 0:
        return "unknown"
    ratio = width / height
    if abs(ratio - (16 / 9)) < 0.08:
        return "16:9"
    if abs(ratio - (9 / 16)) < 0.08:
        return "9:16"
    if abs(ratio - 1.0) < 0.06:
        return "1:1"
    if abs(ratio - (4 / 5)) < 0.06:
        return "4:5"
    if abs(ratio - (4 / 3)) < 0.08:
        return "4:3"
    if abs(ratio - 2.39) < 0.15:
        return "2.39:1"
    return f"{width}:{height}"


def probe_media(file_path: Path, *, timeout_s: int = DEFAULT_FFPROBE_TIMEOUT_S) -> dict[str, Any]:
    """Run FFprobe on a single media file and return normalized Tier-0 metadata."""
    p = file_path.expanduser().resolve()
    if not p.is_file():
        raise MediaProbeError(f"File does not exist: {p}")

    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(p),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired as exc:
        raise MediaProbeError(f"ffprobe timed out after {timeout_s}s for {p.name}") from exc
    except FileNotFoundError as exc:
        raise MediaProbeError("ffprobe binary not found on PATH.") from exc

    if proc.returncode != 0 or not proc.stdout.strip():
        err_msg = (proc.stderr or "").strip() or f"exit code {proc.returncode}"
        raise MediaProbeError(f"ffprobe failed for {p.name}: {err_msg}")

    try:
        raw = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise MediaProbeError(f"Invalid ffprobe JSON for {p.name}") from exc

    fmt = raw.get("format") or {}
    streams = raw.get("streams") or []
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    ext_kind = classify_media_kind(p)
    if ext_kind == "image":
        media_kind = "image"
    elif vstream is not None:
        media_kind = "video"
    elif astream is not None:
        media_kind = "audio"
    else:
        raise MediaProbeError(f"No readable video or audio streams in {p.name}")

    duration_sec = 0.0
    for cand in (fmt.get("duration"), (vstream or {}).get("duration"), (astream or {}).get("duration")):
        try:
            if cand is not None and str(cand) != "N/A":
                duration_sec = max(0.0, float(cand))
                if duration_sec > 0:
                    break
        except (TypeError, ValueError):
            continue

    width = int((vstream or {}).get("width") or 0)
    height = int((vstream or {}).get("height") or 0)
    rotation = _extract_rotation(vstream) if vstream else 0
    disp_w, disp_h = (height, width) if rotation in (90, 270) else (width, height)

    avg_fps = round(_parse_fraction((vstream or {}).get("avg_frame_rate")), 4) if vstream else 0.0
    r_fps = round(_parse_fraction((vstream or {}).get("r_frame_rate")), 4) if vstream else 0.0
    is_vfr = bool(
        media_kind == "video"
        and avg_fps > 0
        and r_fps > 0
        and abs(avg_fps - r_fps) > max(0.5, 0.02 * r_fps)
    )

    st = p.stat()
    return {
        "file_path": str(p),
        "file_name": p.name,
        "file_size": int(st.st_size),
        "file_mtime": float(st.st_mtime),
        "media_kind": media_kind,
        "container_format": str(fmt.get("format_name") or ""),
        "duration_sec": round(duration_sec, 4),
        "width": disp_w,
        "height": disp_h,
        "aspect_ratio": _aspect_label(disp_w, disp_h),
        "rotation": rotation,
        "video_codec": str((vstream or {}).get("codec_name") or ""),
        "avg_fps": avg_fps,
        "r_fps": r_fps,
        "is_vfr": is_vfr,
        "time_base": str((vstream or {}).get("time_base") or ""),
        "has_audio": astream is not None,
        "audio_codec": str((astream or {}).get("codec_name") or ""),
        "audio_channels": int((astream or {}).get("channels") or 0),
        "audio_sample_rate": int((astream or {}).get("sample_rate") or 0),
    }
