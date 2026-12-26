"""Local two-pass audio LUFS normalization, music ducking under dialogue, and Resolve audio/SFX placement."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .resolve_bridge import ResolveBridge

DEFAULT_FFMPEG_TIMEOUT_S = 180


class AudioEngine:
    """Handles two-pass loudness normalization, music ducking, and Resolve audio/SFX placement."""

    @staticmethod
    def measure_lufs(
        audio_path: Path,
        target_lufs: float = -14.0,
        true_peak: float = -1.5,
    ) -> dict[str, float]:
        """Measure integrated LUFS, true peak, LRA, thresh, and offset via ffmpeg loudnorm (read-only)."""
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        proc = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-i", str(audio_path),
                "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:print_format=json",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=DEFAULT_FFMPEG_TIMEOUT_S,
        )
        m = re.search(r"\{\s*\"input_i\".*?\}", proc.stderr, re.S)
        if not m:
            raise RuntimeError(f"Could not parse ffmpeg loudnorm output for {audio_path}")
        stats = json.loads(m.group(0))
        return {
            "input_i": float(stats["input_i"]),
            "input_tp": float(stats["input_tp"]),
            "input_lra": float(stats["input_lra"]),
            "input_thresh": float(stats["input_thresh"]),
            "target_offset": float(stats["target_offset"]),
        }

    @classmethod
    def normalize_lufs(
        cls,
        input_path: Path,
        output_path: Path,
        target_lufs: float = -14.0,
        true_peak: float = -1.5,
    ) -> dict[str, Any]:
        """Two-pass loudnorm into a working .wav without touching the source file."""
        if not input_path.exists():
            raise FileNotFoundError(f"Input audio not found: {input_path}")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        pass1 = cls.measure_lufs(input_path, target_lufs=target_lufs, true_peak=true_peak)
        loudnorm_filter = (
            f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:"
            f"measured_I={pass1['input_i']}:measured_TP={pass1['input_tp']}:"
            f"measured_LRA={pass1['input_lra']}:measured_thresh={pass1['input_thresh']}:"
            f"offset={pass1['target_offset']}:linear=true"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(input_path),
                "-af", loudnorm_filter,
                "-ar", "48000", "-ac", "2",
                str(output_path),
            ],
            check=True,
            timeout=DEFAULT_FFMPEG_TIMEOUT_S,
        )
        return {
            "success": True,
            "two_pass": True,
            "route": "ffmpeg_working_file",
            "input_lufs": pass1["input_i"],
            "target_lufs": target_lufs,
            "output_path": str(output_path),
        }

    @classmethod
    def duck_music_under_dialogue(
        cls,
        dialogue_path: Path,
        music_path: Path,
        output_path: Path,
        target_lufs: float = -14.0,
        music_bed_db: float = -16.0,
    ) -> dict[str, Any]:
        """Duck music under dialogue via sidechaincompress, then two-pass loudnorm into output_path."""
        if not dialogue_path.exists():
            raise FileNotFoundError(f"Dialogue audio not found: {dialogue_path}")
        if not music_path.exists():
            raise FileNotFoundError(f"Music audio not found: {music_path}")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        filter_complex = (
            f"[1:a]volume={music_bed_db}dB[bgm];"
            f"[0:a]asplit=2[dlg_sc][dlg_mix];"
            f"[bgm][dlg_sc]sidechaincompress=threshold=0.02:ratio=6:attack=25:release=320[ducked];"
            f"[dlg_mix][ducked]amix=inputs=2:duration=first:dropout_transition=2[out]"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            raw_mix = Path(tmpdir) / "raw_ducked_mix.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(dialogue_path),
                    "-i", str(music_path),
                    "-filter_complex", filter_complex,
                    "-map", "[out]", "-ar", "48000", "-ac", "2",
                    str(raw_mix),
                ],
                check=True,
                timeout=DEFAULT_FFMPEG_TIMEOUT_S,
            )
            norm_res = cls.normalize_lufs(raw_mix, output_path, target_lufs=target_lufs)

        return {
            "success": True,
            "two_pass": True,
            "route": "ffmpeg_working_file",
            "target_lufs": target_lufs,
            "music_bed_db": music_bed_db,
            "input_lufs": norm_res["input_lufs"],
            "output_path": str(output_path),
        }

    @staticmethod
    def import_audio_to_resolve(
        bridge: ResolveBridge,
        audio_path: Path,
        track_index: int = 2,
    ) -> dict[str, Any]:
        """Import a working audio mix (e.g. ducked_mix.wav) into Resolve on its own audio track."""
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        def _do() -> dict[str, Any]:
            pm, proj, tl = bridge.get_project_and_timeline()
            if not tl:
                raise RuntimeError("No active timeline.")
            mp = proj.GetMediaPool()
            imported = mp.ImportMedia([str(audio_path.resolve())]) or []
            if not imported:
                raise RuntimeError(f"Failed to import audio mix: {audio_path}")
            mix_mpi = imported[0]
            while int(tl.GetTrackCount("audio") or 0) < track_index:
                tl.AddTrack("audio", "stereo")
            rec_frame = int(tl.GetStartFrame() or 0)
            placed = mp.AppendToTimeline([
                {
                    "mediaPoolItem": mix_mpi,
                    "mediaType": 2,
                    "trackIndex": track_index,
                    "recordFrame": rec_frame,
                }
            ]) or []
            pm.SaveProject()
            return {
                "success": bool(placed),
                "route": "resolve_api",
                "track": f"A{track_index}",
                "record_frame": rec_frame,
                "clip_name": mix_mpi.GetName(),
            }

        return bridge.run_locked(_do)

    @staticmethod
    def place_sfx_at_cuts(
        bridge: ResolveBridge,
        sfx_path: Path,
        cut_frames: list[int],
        track_index: int = 3,
    ) -> dict[str, Any]:
        """Import an SFX file into Resolve and place it on A<track_index> at each cut frame."""
        if not sfx_path.exists():
            raise FileNotFoundError(f"SFX file not found: {sfx_path}")
        if not cut_frames:
            return {"success": True, "route": "resolve_api", "placed": 0}

        def _do() -> dict[str, Any]:
            pm, proj, tl = bridge.get_project_and_timeline()
            if not tl:
                raise RuntimeError("No active timeline.")
            mp = proj.GetMediaPool()
            imported = mp.ImportMedia([str(sfx_path.resolve())]) or []
            if not imported:
                raise RuntimeError(f"Failed to import SFX: {sfx_path}")
            sfx_mpi = imported[0]

            while int(tl.GetTrackCount("audio") or 0) < track_index:
                tl.AddTrack("audio", "stereo")

            specs = [
                {
                    "mediaPoolItem": sfx_mpi,
                    "mediaType": 2,
                    "trackIndex": track_index,
                    "recordFrame": int(rf),
                }
                for rf in cut_frames
            ]
            placed = mp.AppendToTimeline(specs) or []
            pm.SaveProject()
            return {
                "success": True,
                "route": "resolve_api",
                "sfx": sfx_path.name,
                "track": f"A{track_index}",
                "placed": len(placed),
            }

        return bridge.run_locked(_do)
