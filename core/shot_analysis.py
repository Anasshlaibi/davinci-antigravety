"""Tier-1 single-pass FFmpeg shot/technical analysis, cached thumbnails, and contact sheets.

Clean-room Python implementation using FFmpeg filtergraphs, NumPy, and optional OpenCV/PIL.
Source media files are never modified.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

DEFAULT_ANALYSIS_TIMEOUT_S = 180
DEFAULT_THUMB_TIMEOUT_S = 30
MIN_SEGMENT_SEC = 0.25


def sec_to_frame(seconds: float, fps: float) -> int:
    """Convert seconds to an integer source frame index cleanly."""
    if fps <= 0:
        return 0
    return max(0, int(round(max(0.0, seconds) * fps)))


def _overlap_duration(a_start: float, a_end: float, ranges: list[tuple[float, float]]) -> float:
    total = 0.0
    for r_start, r_end in ranges:
        ov = min(a_end, r_end) - max(a_start, r_start)
        if ov > 0:
            total += ov
    return total


def _measure_thumb_image_stats(thumb_path: Path) -> dict[str, float | None]:
    """Compute luma_mean, contrast (std), and sharpness from a representative JPEG thumbnail."""
    if not thumb_path.is_file():
        return {"luma_mean": None, "contrast": None, "sharpness": None}

    try:
        import cv2  # type: ignore

        img = cv2.imread(str(thumb_path), cv2.IMREAD_GRAYSCALE)
        if img is not None and img.size > 0:
            luma_mean = round(float(np.mean(img)), 2)
            contrast = round(float(np.std(img)), 2)
            lap_var = float(cv2.Laplacian(img, cv2.CV_64F).var())
            sharpness = round(lap_var / (lap_var + 1500.0), 4) if lap_var > 0 else 0.0
            return {"luma_mean": luma_mean, "contrast": contrast, "sharpness": sharpness}
    except Exception:
        pass

    try:
        from PIL import Image  # type: ignore

        with Image.open(thumb_path) as im:
            gray = np.asarray(im.convert("L"), dtype=np.float32)
            if gray.size > 0:
                luma_mean = round(float(np.mean(gray)), 2)
                contrast = round(float(np.std(gray)), 2)
                # Simple finite-difference gradient energy fallback when OpenCV is absent
                gx = np.diff(gray, axis=1)
                gy = np.diff(gray, axis=0)
                grad_var = float(np.var(gx) + np.var(gy))
                sharpness = round(min(1.0, grad_var / 1500.0), 4)
                return {"luma_mean": luma_mean, "contrast": contrast, "sharpness": sharpness}
    except Exception:
        pass

    return {"luma_mean": None, "contrast": None, "sharpness": None}


def extract_thumbnail(
    file_path: Path,
    time_sec: float,
    out_path: Path,
    *,
    width: int = 320,
    height: int = 180,
    timeout_s: int = DEFAULT_THUMB_TIMEOUT_S,
) -> Path:
    """Extract a uniform letterboxed JPEG thumbnail at `time_sec`, reusing cached files."""
    if out_path.is_file() and out_path.stat().st_size > 0:
        return out_path

    out_path.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"format=yuvj420p"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{max(0.0, time_sec):.3f}",
        "-i",
        str(file_path),
        "-map",
        "0:v:0",
        "-frames:v",
        "1",
        "-vf",
        vf,
        "-q:v",
        "4",
        str(out_path),
    ]
    subprocess.run(cmd, capture_output=True, check=True, timeout=timeout_s)
    return out_path


def build_contact_sheet(
    thumb_entries: list[tuple[Path, str]],
    out_path: Path,
    *,
    cols: int = 4,
    cell_width: int = 320,
    cell_height: int = 180,
) -> Path | None:
    """Tile `(thumb_path, label)` pairs into a single contact sheet JPEG."""
    valid = [(p, lbl) for p, lbl in thumb_entries if p.is_file()]
    if not valid:
        return None

    try:
        from PIL import Image, ImageDraw  # type: ignore
    except ImportError:
        return None

    cols = max(1, cols)
    rows = (len(valid) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_width, rows * cell_height), (16, 18, 22))
    draw = ImageDraw.Draw(sheet)

    for idx, (tpath, label) in enumerate(valid):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_width, r * cell_height
        try:
            with Image.open(tpath) as im:
                cell = im.convert("RGB").resize((cell_width, cell_height))
                sheet.paste(cell, (x0, y0))
        except Exception:
            continue
        if label:
            draw.rectangle([x0 + 4, y0 + cell_height - 20, x0 + cell_width - 4, y0 + cell_height - 4], fill=(0, 0, 0))
            draw.text((x0 + 8, y0 + cell_height - 18), label[:44], fill=(245, 245, 245))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=85)
    return out_path


def _parse_single_pass_stderr(stderr_text: str, duration_sec: float) -> dict[str, Any]:
    cuts: list[tuple[float, float]] = []
    black_ranges: list[tuple[float, float]] = []
    freeze_ranges: list[tuple[float, float]] = []
    silence_ranges: list[tuple[float, float]] = []
    audio_lufs: float | None = None

    cur_freeze_start: float | None = None
    cur_silence_start: float | None = None

    for line in stderr_text.splitlines():
        m_scd = re.search(r"lavfi\.scd\.score:\s*([0-9.]+),\s*lavfi\.scd\.time:\s*([0-9.]+)", line)
        if m_scd:
            score = float(m_scd.group(1))
            ts = float(m_scd.group(2))
            if 0.0 < ts < duration_sec:
                cuts.append((ts, score))
            continue

        m_blk = re.search(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", line)
        if m_blk:
            black_ranges.append((float(m_blk.group(1)), float(m_blk.group(2))))
            continue

        m_fs = re.search(r"freeze_start:\s*([0-9.]+)", line)
        if m_fs:
            cur_freeze_start = float(m_fs.group(1))
            continue
        m_fe = re.search(r"freeze_end:\s*([0-9.]+)", line)
        if m_fe and cur_freeze_start is not None:
            freeze_ranges.append((cur_freeze_start, float(m_fe.group(1))))
            cur_freeze_start = None
            continue

        m_ss = re.search(r"silence_start:\s*([0-9.]+)", line)
        if m_ss:
            cur_silence_start = float(m_ss.group(1))
            continue
        m_se = re.search(r"silence_end:\s*([0-9.]+)", line)
        if m_se and cur_silence_start is not None:
            silence_ranges.append((cur_silence_start, float(m_se.group(1))))
            cur_silence_start = None
            continue

        m_lufs = re.search(r"^\s*I:\s*(-?[0-9]+(?:\.[0-9]+)?)\s*LUFS", line)
        if m_lufs:
            audio_lufs = float(m_lufs.group(1))

    if cur_freeze_start is not None and duration_sec > cur_freeze_start:
        freeze_ranges.append((cur_freeze_start, duration_sec))
    if cur_silence_start is not None and duration_sec > cur_silence_start:
        silence_ranges.append((cur_silence_start, duration_sec))

    return {
        "cuts": cuts,
        "black_ranges": black_ranges,
        "freeze_ranges": freeze_ranges,
        "silence_ranges": silence_ranges,
        "audio_lufs": audio_lufs,
    }


def analyze_asset_segments(
    file_path: Path,
    asset_id: str,
    probe_info: dict[str, Any],
    *,
    thumbs_dir: Path | None = None,
    scene_threshold: float = 14.0,
    generate_thumbs: bool = True,
    timeout_s: int = DEFAULT_ANALYSIS_TIMEOUT_S,
) -> dict[str, Any]:
    """Run Tier-1 single-pass FFmpeg technical & shot analysis and return normalized segments."""
    media_kind = probe_info.get("media_kind", "video")
    duration_sec = float(probe_info.get("duration_sec") or 0.0)
    fps = float(probe_info.get("avg_fps") or probe_info.get("r_fps") or 0.0)
    has_audio = bool(probe_info.get("has_audio"))

    # Images and audio-only files get a single deterministic segment without video scene detection
    if media_kind == "image":
        seg_id = f"{asset_id}_s000"
        thumb_path: Path | None = None
        if generate_thumbs and thumbs_dir is not None:
            thumb_path = extract_thumbnail(file_path, 0.0, thumbs_dir / f"{seg_id}.jpg")
        img_stats = _measure_thumb_image_stats(thumb_path) if thumb_path else {
            "luma_mean": None, "contrast": None, "sharpness": None,
        }
        return {
            "audio_lufs": None,
            "segments": [{
                "segment_id": seg_id,
                "asset_id": asset_id,
                "segment_index": 0,
                "start_sec": 0.0,
                "end_sec": 0.0,
                "duration_sec": 0.0,
                "start_frame": 0,
                "end_frame": 0,
                "source_fps": 0.0,
                "rep_time_sec": 0.0,
                "detection_method": "still_image",
                "confidence": 1.0,
                "thumb_path": str(thumb_path) if thumb_path else "",
                "luma_mean": img_stats["luma_mean"],
                "contrast": img_stats["contrast"],
                "sharpness": img_stats["sharpness"],
                "motion_score": 0.0,
                "has_black_frames": False,
                "has_freeze_frames": False,
                "silence_ratio": 1.0,
                "usability_flags": ["still_image"],
            }],
        }

    if media_kind == "audio":
        audio_lufs: float | None = None
        silence_ranges: list[tuple[float, float]] = []
        if duration_sec > 0:
            proc = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-i", str(file_path),
                    "-vn", "-af", "silencedetect=noise=-35dB:d=0.35,ebur128=framelog=quiet",
                    "-f", "null", "-",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
            )
            parsed = _parse_single_pass_stderr(proc.stderr, duration_sec)
            audio_lufs = parsed["audio_lufs"]
            silence_ranges = parsed["silence_ranges"]
        sil_ratio = round(
            min(1.0, _overlap_duration(0.0, duration_sec, silence_ranges) / max(0.01, duration_sec)), 3
        ) if duration_sec > 0 else 0.0
        return {
            "audio_lufs": audio_lufs,
            "segments": [{
                "segment_id": f"{asset_id}_s000",
                "asset_id": asset_id,
                "segment_index": 0,
                "start_sec": 0.0,
                "end_sec": round(duration_sec, 4),
                "duration_sec": round(duration_sec, 4),
                "start_frame": 0,
                "end_frame": 0,
                "source_fps": 0.0,
                "rep_time_sec": round(duration_sec * 0.5, 4),
                "detection_method": "audio_only",
                "confidence": 1.0,
                "thumb_path": "",
                "luma_mean": None,
                "contrast": None,
                "sharpness": None,
                "motion_score": None,
                "has_black_frames": False,
                "has_freeze_frames": False,
                "silence_ratio": sil_ratio,
                "usability_flags": ["audio_only"] + (["silent"] if sil_ratio >= 0.95 else []),
            }],
        }

    # Video: single-pass 640px decode through scdet + blackdetect + freezedetect (+ audio if present)
    vf = f"scale=640:-2,scdet=t={scene_threshold}:s=0,blackdetect=d=0.25:pix_th=0.10,freezedetect=n=0.003:d=0.6"
    cmd = ["ffmpeg", "-hide_banner", "-i", str(file_path), "-vf", vf]
    if has_audio:
        cmd.extend(["-af", "silencedetect=noise=-35dB:d=0.35,ebur128=framelog=quiet"])
    else:
        cmd.append("-an")
    cmd.extend(["-f", "null", "-"])

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_s,
    )
    parsed = _parse_single_pass_stderr(proc.stderr, duration_sec)

    # Build monotonic segment boundaries, merging sub-threshold micro-fragments
    raw_cuts = sorted(parsed["cuts"], key=lambda x: x[0])
    boundaries: list[tuple[float, float]] = [(0.0, 1.0)]
    for cut_t, cut_score in raw_cuts:
        if cut_t - boundaries[-1][0] >= MIN_SEGMENT_SEC and (duration_sec - cut_t) >= MIN_SEGMENT_SEC:
            boundaries.append((cut_t, min(1.0, round(cut_score / 50.0, 3))))

    detection_method = "ffmpeg_scdet" if len(boundaries) > 1 else "whole_clip"
    segments: list[dict[str, Any]] = []

    for idx, (s_start, conf) in enumerate(boundaries):
        s_end = boundaries[idx + 1][0] if idx + 1 < len(boundaries) else duration_sec
        seg_dur = max(0.0, s_end - s_start)
        rep_t = round(s_start + seg_dur * 0.5, 4)
        seg_id = f"{asset_id}_s{idx:03d}"

        thumb_path = None
        if generate_thumbs and thumbs_dir is not None and duration_sec > 0:
            try:
                thumb_path = extract_thumbnail(file_path, rep_t, thumbs_dir / f"{seg_id}.jpg")
            except Exception:
                thumb_path = None

        img_stats = _measure_thumb_image_stats(thumb_path) if thumb_path else {
            "luma_mean": None, "contrast": None, "sharpness": None,
        }

        blk_ov = _overlap_duration(s_start, s_end, parsed["black_ranges"])
        frz_ov = _overlap_duration(s_start, s_end, parsed["freeze_ranges"])
        sil_ov = _overlap_duration(s_start, s_end, parsed["silence_ranges"]) if has_audio else seg_dur
        sil_ratio = round(min(1.0, sil_ov / max(0.01, seg_dur)), 3) if seg_dur > 0 else 1.0

        has_black = blk_ov >= 0.2
        has_freeze = frz_ov >= 0.5

        flags: list[str] = []
        if has_black:
            flags.append("black_frames")
        if has_freeze:
            flags.append("frozen")
        if not has_audio or sil_ratio >= 0.95:
            flags.append("silent")
        if seg_dur < 0.5:
            flags.append("micro_shot")
        if img_stats["luma_mean"] is not None:
            if img_stats["luma_mean"] < 28.0:
                flags.append("dark")
            elif img_stats["luma_mean"] > 230.0:
                flags.append("overexposed")
        if probe_info.get("is_vfr"):
            flags.append("vfr")

        segments.append({
            "segment_id": seg_id,
            "asset_id": asset_id,
            "segment_index": idx,
            "start_sec": round(s_start, 4),
            "end_sec": round(s_end, 4),
            "duration_sec": round(seg_dur, 4),
            "start_frame": sec_to_frame(s_start, fps),
            "end_frame": max(sec_to_frame(s_start, fps), sec_to_frame(s_end, fps) - 1),
            "source_fps": fps,
            "rep_time_sec": rep_t,
            "detection_method": detection_method,
            "confidence": conf,
            "thumb_path": str(thumb_path) if thumb_path else "",
            "luma_mean": img_stats["luma_mean"],
            "contrast": img_stats["contrast"],
            "sharpness": img_stats["sharpness"],
            "motion_score": None,
            "has_black_frames": has_black,
            "has_freeze_frames": has_freeze,
            "silence_ratio": sil_ratio,
            "usability_flags": flags,
        })

    return {
        "audio_lufs": parsed["audio_lufs"],
        "segments": segments,
    }
