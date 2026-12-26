"""Phase 5 Render Evaluator & Bounded Revision Loop.

Deterministically inspects rendered videos for technical defects (black frames, frozen frames,
micro-shots, loudness/true-peak violations, cut-edge audio peaks), generates before/after cut
contact sheets, and proposes bounded human-approved revision plans.
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from .media_ingest import probe_media
from .path_safety import MEDIA_VIDEO_EXTS, validate_media_path
from .shot_analysis import build_contact_sheet, extract_thumbnail

DEFAULT_QC_TIMEOUT_S = 180
MAX_REVISION_CYCLES = 2


class InspectionGuard:
    """Quantizes frame-inspection timestamps to the video's frame grid and prevents duplicate work."""

    def __init__(self, fps: float, duration_sec: float, max_samples: int = 24) -> None:
        self.fps = fps if fps > 0 else 25.0
        self.duration_sec = max(0.0, duration_sec)
        self.max_samples = max_samples
        self._seen_frames: set[int] = set()

    def filter_times(self, requested_times: list[float]) -> list[float]:
        last_frame = max(0, int(round(self.duration_sec * self.fps)) - 1)
        out: list[float] = []
        for t in requested_times:
            if len(out) >= self.max_samples:
                break
            clamped = max(0.0, min(self.duration_sec, float(t)))
            f_idx = min(last_frame, max(0, int(round(clamped * self.fps))))
            if f_idx in self._seen_frames:
                continue
            self._seen_frames.add(f_idx)
            out.append(round(f_idx / self.fps, 4))
        return out


def _measure_audio_window_peak_db(video_path: Path, start_sec: float, dur_sec: float = 0.06) -> float | None:
    """Measure max_volume (dB) over a short audio window via ffmpeg volumedetect."""
    try:
        proc = subprocess.run(
            [
                "ffmpeg", "-hide_banner",
                "-ss", f"{max(0.0, start_sec):.3f}",
                "-t", f"{max(0.02, dur_sec):.3f}",
                "-i", str(video_path),
                "-vn", "-af", "volumedetect",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        m = re.search(r"max_volume:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*dB", proc.stderr)
        return float(m.group(1)) if m else None
    except Exception:
        return None


def _parse_qc_stderr(stderr_text: str, duration_sec: float) -> dict[str, Any]:
    cuts: list[float] = []
    black_ranges: list[tuple[float, float]] = []
    freeze_ranges: list[tuple[float, float]] = []
    silence_ranges: list[tuple[float, float]] = []
    integrated_lufs: float | None = None
    true_peak_db: float | None = None

    cur_freeze: float | None = None
    cur_sil: float | None = None

    for line in stderr_text.splitlines():
        m_scd = re.search(r"lavfi\.scd\.time:\s*([0-9.]+)", line)
        if m_scd:
            ts = float(m_scd.group(1))
            if 0.0 < ts < duration_sec:
                cuts.append(ts)
            continue

        m_blk = re.search(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", line)
        if m_blk:
            black_ranges.append((float(m_blk.group(1)), float(m_blk.group(2))))
            continue

        m_fs = re.search(r"freeze_start:\s*([0-9.]+)", line)
        if m_fs:
            cur_freeze = float(m_fs.group(1))
            continue
        m_fe = re.search(r"freeze_end:\s*([0-9.]+)", line)
        if m_fe and cur_freeze is not None:
            freeze_ranges.append((cur_freeze, float(m_fe.group(1))))
            cur_freeze = None
            continue

        m_ss = re.search(r"silence_start:\s*([0-9.]+)", line)
        if m_ss:
            cur_sil = float(m_ss.group(1))
            continue
        m_se = re.search(r"silence_end:\s*([0-9.]+)", line)
        if m_se and cur_sil is not None:
            silence_ranges.append((cur_sil, float(m_se.group(1))))
            cur_sil = None
            continue

        m_lufs = re.search(r"^\s*I:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*LUFS", line)
        if m_lufs:
            integrated_lufs = float(m_lufs.group(1))
            continue

        m_tp = re.search(r"^\s*Peak:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*dBFS", line)
        if m_tp:
            true_peak_db = float(m_tp.group(1))

    if cur_freeze is not None and duration_sec > cur_freeze:
        freeze_ranges.append((cur_freeze, duration_sec))
    if cur_sil is not None and duration_sec > cur_sil:
        silence_ranges.append((cur_sil, duration_sec))

    return {
        "cuts": sorted(cuts),
        "black_ranges": black_ranges,
        "freeze_ranges": freeze_ranges,
        "silence_ranges": silence_ranges,
        "integrated_lufs": integrated_lufs,
        "true_peak_db": true_peak_db,
    }


class RenderEvaluator:
    """Evaluates rendered videos objectively and produces bounded revision plans."""

    @classmethod
    def evaluate_render(
        cls,
        render_path: Path,
        *,
        out_dir: Path | None = None,
        expected_duration_sec: float | None = None,
        expected_aspect_ratio: str | None = None,
        target_lufs: float = -14.0,
        lufs_tolerance_db: float = 2.0,
        max_true_peak_db: float = -1.0,
        expect_audio: bool = True,
        check_cut_audio: bool = True,
        generate_cut_sheet: bool = True,
        revision_cycle: int = 1,
        max_cycles: int = MAX_REVISION_CYCLES,
    ) -> dict[str, Any]:
        """Run deterministic render QC checks and return a timestamped issue + revision report."""
        resolved = validate_media_path(render_path, allowed_exts=MEDIA_VIDEO_EXTS, must_exist=True)
        probe = probe_media(resolved)
        duration = float(probe.get("duration_sec") or 0.0)
        fps = float(probe.get("avg_fps") or probe.get("r_fps") or 25.0)
        has_audio = bool(probe.get("has_audio"))

        vf = "scale=640:-2,scdet=t=14:s=0,blackdetect=d=0.20:pix_th=0.10,freezedetect=n=0.003:d=0.8"
        cmd = ["ffmpeg", "-hide_banner", "-i", str(resolved), "-vf", vf]
        if has_audio:
            cmd.extend(["-af", "silencedetect=noise=-38dB:d=0.5,ebur128=peak=true:framelog=quiet"])
        else:
            cmd.append("-an")
        cmd.extend(["-f", "null", "-"])

        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=DEFAULT_QC_TIMEOUT_S,
        )
        metrics = _parse_qc_stderr(proc.stderr, duration)

        issues: list[dict[str, Any]] = []

        # 1. File integrity & duration / aspect / audio stream checks
        if duration <= 0.1:
            issues.append({
                "category": "objective_technical",
                "severity": "error",
                "code": "empty_render",
                "timestamp_sec": 0.0,
                "message": "Rendered video has 0s duration.",
                "proposed_fix": "Verify timeline MarkIn/MarkOut and re-render.",
            })

        if expected_duration_sec is not None and abs(duration - expected_duration_sec) > 1.5:
            issues.append({
                "category": "objective_technical",
                "severity": "warning",
                "code": "duration_mismatch",
                "timestamp_sec": duration,
                "message": f"Render duration {duration:.2f}s differs from expected {expected_duration_sec:.2f}s.",
                "proposed_fix": "Adjust trailing shot durations or timeline MarkOut to match brief.",
            })

        if expected_aspect_ratio and probe.get("aspect_ratio") != expected_aspect_ratio:
            issues.append({
                "category": "objective_technical",
                "severity": "error",
                "code": "aspect_ratio_mismatch",
                "timestamp_sec": 0.0,
                "message": f"Render aspect ratio is {probe.get('aspect_ratio')}, expected {expected_aspect_ratio}.",
                "proposed_fix": "Update timeline and render preset resolution to match target aspect ratio.",
            })

        if expect_audio and not has_audio:
            issues.append({
                "category": "objective_technical",
                "severity": "error",
                "code": "missing_audio_stream",
                "timestamp_sec": 0.0,
                "message": "Expected audio stream is missing from rendered file.",
                "proposed_fix": "Enable ExportAudio=True and verify audio tracks are unmuted.",
            })

        # 2. Black frames
        for bs, be in metrics["black_ranges"]:
            issues.append({
                "category": "objective_technical",
                "severity": "error",
                "code": "black_frames",
                "timestamp_sec": round(bs, 3),
                "end_sec": round(be, 3),
                "message": f"Unintended black frames detected from {bs:.2f}s to {be:.2f}s ({be - bs:.2f}s).",
                "proposed_fix": "Close timeline gap or trim black head/tail frames on the affected clip.",
            })

        # 3. Frozen frames (ignore ranges already flagged as black)
        for fs, fe in metrics["freeze_ranges"]:
            overlaps_black = any(min(fe, be) - max(fs, bs) > 0.1 for bs, be in metrics["black_ranges"])
            if overlaps_black:
                continue
            issues.append({
                "category": "objective_technical",
                "severity": "error" if (fe - fs) >= 1.2 else "warning",
                "code": "frozen_frames",
                "timestamp_sec": round(fs, 3),
                "end_sec": round(fe, 3),
                "message": f"Frozen picture detected from {fs:.2f}s to {fe:.2f}s ({fe - fs:.2f}s).",
                "proposed_fix": "Replace frozen segment or trim out static hold frames.",
            })

        # 4. Micro-shots (<0.30s)
        prev_cut = 0.0
        for ct in metrics["cuts"]:
            if ct - prev_cut < 0.30:
                issues.append({
                    "category": "continuity",
                    "severity": "warning",
                    "code": "micro_shot",
                    "timestamp_sec": round(prev_cut, 3),
                    "end_sec": round(ct, 3),
                    "message": f"Flash/micro-shot ({ct - prev_cut:.2f}s) between {prev_cut:.2f}s and {ct:.2f}s.",
                    "proposed_fix": "Extend shot or remove accidental flash frame at cut boundary.",
                })
            prev_cut = ct

        # 5. Audio loudness & true peak
        if has_audio and metrics["integrated_lufs"] is not None:
            lufs = metrics["integrated_lufs"]
            if abs(lufs - target_lufs) > lufs_tolerance_db:
                issues.append({
                    "category": "objective_technical",
                    "severity": "warning",
                    "code": "loudness_out_of_spec",
                    "timestamp_sec": 0.0,
                    "message": f"Integrated loudness is {lufs:.1f} LUFS (target {target_lufs:.1f} ± {lufs_tolerance_db:.1f} LUFS).",
                    "proposed_fix": "Re-run two-pass AudioEngine.normalize_lufs targeting platform LUFS.",
                })

        if has_audio and metrics["true_peak_db"] is not None and metrics["true_peak_db"] > max_true_peak_db:
            issues.append({
                "category": "objective_technical",
                "severity": "error",
                "code": "audio_clipping_risk",
                "timestamp_sec": 0.0,
                "message": f"True peak {metrics['true_peak_db']:.1f} dBFS exceeds ceiling {max_true_peak_db:.1f} dBFS.",
                "proposed_fix": "Apply true-peak limiting (-1.5 dBTP) in two-pass loudnorm.",
            })

        # 6. Cut-edge 60ms audio peak check + before/after cut contact sheet
        cut_edge_flags: list[dict[str, Any]] = []
        cut_sheet_path: str | None = None
        if metrics["cuts"]:
            guard = InspectionGuard(fps=fps, duration_sec=duration, max_samples=24)
            sheet_entries: list[tuple[Path, str]] = []
            thumbs_dir = (out_dir / "qc_thumbs") if out_dir else None

            for idx, ct in enumerate(metrics["cuts"][:12]):
                if check_cut_audio and has_audio:
                    pre_db = _measure_audio_window_peak_db(resolved, max(0.0, ct - 0.06), 0.06)
                    post_db = _measure_audio_window_peak_db(resolved, ct, 0.06)
                    if pre_db is not None and post_db is not None and pre_db > -30.0 and post_db > -30.0:
                        cut_edge_flags.append({"cut_sec": round(ct, 3), "pre_db": pre_db, "post_db": post_db})

                if generate_cut_sheet and thumbs_dir is not None:
                    pair_times = guard.filter_times([max(0.0, ct - 0.12), min(duration, ct + 0.12)])
                    for side_i, st_t in enumerate(pair_times):
                        tag = "PRE" if side_i == 0 else "POST"
                        tp = thumbs_dir / f"cut_{idx:02d}_{tag}.jpg"
                        try:
                            extract_thumbnail(resolved, st_t, tp)
                            sheet_entries.append((tp, f"Cut#{idx + 1} {tag} {st_t:.2f}s"))
                        except Exception:
                            pass

            if generate_cut_sheet and out_dir is not None and sheet_entries:
                sheet = build_contact_sheet(sheet_entries, out_dir / "qc_cut_sheet.jpg", cols=4)
                if sheet:
                    cut_sheet_path = str(sheet)

        objective_errors = [i for i in issues if i["category"] == "objective_technical" and i["severity"] == "error"]
        can_revise = revision_cycle <= max_cycles and len(issues) > 0

        revision_plan = {
            "cycle_index": revision_cycle,
            "max_cycles": max_cycles,
            "auto_revision_allowed": can_revise,
            "approval_status": "draft",
            "proposed_actions": [
                {
                    "code": i["code"],
                    "timestamp_sec": i["timestamp_sec"],
                    "action": i["proposed_fix"],
                }
                for i in issues
            ],
        }

        report = {
            "render_path": str(resolved),
            "evaluated_at": datetime.now().isoformat(timespec="seconds"),
            "passed": len(objective_errors) == 0,
            "objective_error_count": len(objective_errors),
            "warning_count": sum(1 for i in issues if i["severity"] == "warning"),
            "probe": {
                "duration_sec": duration,
                "width": probe["width"],
                "height": probe["height"],
                "aspect_ratio": probe["aspect_ratio"],
                "fps": fps,
                "has_audio": has_audio,
            },
            "metrics": {
                "detected_cuts": len(metrics["cuts"]),
                "black_ranges": metrics["black_ranges"],
                "freeze_ranges": metrics["freeze_ranges"],
                "integrated_lufs": metrics["integrated_lufs"],
                "true_peak_db": metrics["true_peak_db"],
                "cut_edge_hot_audio": cut_edge_flags,
            },
            "cut_contact_sheet": cut_sheet_path,
            "issues": issues,
            "revision_plan": revision_plan,
        }

        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"qc_report_v{revision_cycle}.json").write_text(
                json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
            )

        return report
