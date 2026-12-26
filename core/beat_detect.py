"""Local beat and silence detection (librosa if installed, or pure numpy + ffmpeg PCM)."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

DEFAULT_FFMPEG_TIMEOUT_S = 120


class BeatDetector:
    """Detects musical beats and speech silences locally for snap-to-beat timeline assembly."""

    @staticmethod
    def _decode_mono_pcm(audio_path: Path, sr: int = 22050) -> np.ndarray:
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        proc = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error",
                "-i", str(audio_path),
                "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1",
            ],
            capture_output=True,
            check=True,
            timeout=DEFAULT_FFMPEG_TIMEOUT_S,
        )
        return np.frombuffer(proc.stdout, dtype=np.float32)

    @classmethod
    def detect_beats(cls, audio_path: Path, min_interval_s: float = 0.32) -> dict[str, Any]:
        """Return beat timestamps (seconds) and estimated BPM."""
        sr = 22050
        samples = cls._decode_mono_pcm(audio_path, sr=sr)
        if samples.size == 0:
            return {"bpm": 0.0, "beats_sec": [], "backend": "empty"}

        try:
            import librosa  # type: ignore

            tempo, beat_frames = librosa.beat.beat_track(y=samples, sr=sr)
            beats = librosa.frames_to_time(beat_frames, sr=sr).tolist()
            bpm = float(np.asarray(tempo).item())
            return {
                "bpm": round(bpm, 1),
                "beats_sec": [round(float(b), 3) for b in beats],
                "backend": "librosa",
            }
        except ImportError:
            pass

        # Pure numpy onset-energy peak picker (zero extra dependencies)
        hop = 512
        n_frames = len(samples) // hop
        if n_frames < 4:
            return {"bpm": 0.0, "beats_sec": [], "backend": "numpy_onset"}
        frames = samples[: n_frames * hop].reshape(n_frames, hop)
        rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
        flux = np.maximum(0.0, np.diff(rms, prepend=rms[0]))
        thresh = float(np.mean(flux) + 1.15 * np.std(flux))
        min_gap_frames = max(1, int(round(min_interval_s * sr / hop)))

        beats: list[float] = []
        last_idx = -min_gap_frames
        for idx in range(1, len(flux) - 1):
            if flux[idx] > thresh and flux[idx] >= flux[idx - 1] and flux[idx] >= flux[idx + 1]:
                if idx - last_idx >= min_gap_frames:
                    beats.append(round(idx * hop / sr, 3))
                    last_idx = idx

        bpm = 0.0
        if len(beats) >= 2:
            diffs = np.diff(beats)
            med = float(np.median(diffs))
            if med > 0:
                bpm = round(60.0 / med, 1)

        return {"bpm": bpm, "beats_sec": beats, "backend": "numpy_onset"}

    @staticmethod
    def detect_silences(
        audio_path: Path,
        noise_db: float = -35.0,
        min_duration_s: float = 0.35,
    ) -> list[dict[str, float]]:
        """Detect silence intervals using ffmpeg silencedetect."""
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        proc = subprocess.run(
            [
                "ffmpeg", "-hide_banner",
                "-i", str(audio_path),
                "-af", f"silencedetect=noise={noise_db}dB:d={min_duration_s}",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=DEFAULT_FFMPEG_TIMEOUT_S,
        )
        silences: list[dict[str, float]] = []
        cur_start: float | None = None
        for line in proc.stderr.splitlines():
            ms = re.search(r"silence_start:\s*([0-9.]+)", line)
            if ms:
                cur_start = float(ms.group(1))
            me = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
            if me and cur_start is not None:
                silences.append({
                    "start": cur_start,
                    "end": float(me.group(1)),
                    "duration": float(me.group(2)),
                })
                cur_start = None
        return silences

    @staticmethod
    def snap_shots_to_beats(
        shots: list[dict[str, Any]],
        beats_sec: list[float],
        tl_fps: float,
        tl_start_frame: int = 0,
        max_snap_sec: float = 0.25,
    ) -> list[dict[str, Any]]:
        """Snap each shot's cut boundary to the nearest beat within ±max_snap_sec."""
        if not shots or not beats_sec:
            return shots

        beat_arr = np.asarray(sorted(beats_sec), dtype=np.float64)
        snapped: list[dict[str, Any]] = []
        cursor = tl_start_frame

        for idx, shot in enumerate(shots):
            s_copy = dict(shot)
            s_copy["record_start"] = cursor
            dur_frames = max(1, int(shot.get("source_end", 0)) - int(shot.get("source_start", 0)) + 1)

            if idx < len(shots) - 1:
                raw_end_sec = (cursor + dur_frames - tl_start_frame) / tl_fps
                nearest_idx = int(np.argmin(np.abs(beat_arr - raw_end_sec)))
                nearest_sec = float(beat_arr[nearest_idx])
                if abs(nearest_sec - raw_end_sec) <= max_snap_sec:
                    new_end_frame = tl_start_frame + int(round(nearest_sec * tl_fps))
                    new_dur = max(12, new_end_frame - cursor)
                    s_copy["source_end"] = int(s_copy.get("source_start", 0)) + new_dur - 1
                    dur_frames = new_dur

            snapped.append(s_copy)
            cursor += dur_frames

        return snapped
