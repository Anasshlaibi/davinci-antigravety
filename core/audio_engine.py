"""Local audio LUFS normalization, music ducking under dialogue, and cut-point SFX placement."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from .resolve_bridge import ResolveBridge


class AudioEngine:
    """Handles loudness normalization, dialogue-driven music ducking, and Resolve SFX placement."""

    @staticmethod
    def measure_lufs(audio_path: Path) -> dict[str, float]:
        """Measure integrated LUFS and true peak using ffmpeg loudnorm (read-only)."""
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        proc = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-i", str(audio_path),
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        m = re.search(r"\{\s*\"input_i\".*?\}", proc.stderr, re.S)
        if not m:
            raise RuntimeError(f"Could not parse ffmpeg loudnorm output for {audio_path}")
        stats = json.loads(m.group(0))
        return {
            "input_i": float(stats["input_i"]),
            "input_tp": float(stats["input_tp"]),
            "input_lra": float(stats["input_lra"]),
        }

    @staticmethod
    def normalize_lufs(
        input_path: Path,
        output_path: Path,
        target_lufs: float = -14.0,
        true_peak: float = -1.5,
    ) -> dict[str, Any]:
        """Write a loudness-normalized working .wav without touching the source file."""
        if not input_path.exists():
            raise FileNotFoundError(f"Input audio not found: {input_path}")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(input_path),
                "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11",
                "-ar", "48000", "-ac", "2",
                str(output_path),
            ],
            check=True,
        )
        return {
            "success": True,
            "route": "ffmpeg_working_file",
            "target_lufs": target_lufs,
            "output_path": str(output_path),
        }

    @staticmethod
    def duck_music_under_dialogue(
        dialogue_path: Path,
        music_path: Path,
        output_path: Path,
        target_lufs: float = -14.0,
        music_bed_db: float = -16.0,
    ) -> dict[str, Any]:
        """Duck music under dialogue via ffmpeg sidechaincompress into a working mix .wav."""
        if not dialogue_path.exists():
            raise FileNotFoundError(f"Dialogue audio not found: {dialogue_path}")
        if not music_path.exists():
            raise FileNotFoundError(f"Music audio not found: {music_path}")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        filter_complex = (
            f"[1:a]volume={music_bed_db}dB[bgm];"
            f"[0:a]asplit=2[dlg_sc][dlg_mix];"
            f"[bgm][dlg_sc]sidechaincompress=threshold=0.02:ratio=6:attack=25:release=320[ducked];"
            f"[dlg_mix][ducked]amix=inputs=2:duration=first:dropout_transition=2,"
            f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11[out]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(dialogue_path),
                "-i", str(music_path),
                "-filter_complex", filter_complex,
                "-map", "[out]", "-ar", "48000", "-ac", "2",
                str(output_path),
            ],
            check=True,
        )
        return {
            "success": True,
            "route": "ffmpeg_working_file",
            "target_lufs": target_lufs,
            "music_bed_db": music_bed_db,
            "output_path": str(output_path),
        }

    @staticmethod
    def place_sfx_at_cuts(
        bridge: ResolveBridge,
        sfx_path: Path,
        cut_frames: list[int],
        track_index: int = 2,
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
                    "recordFrame": int(cf),
                }
                for cf in cut_frames
            ]
            placed = mp.AppendToTimeline(specs) or []
            pm.SaveProject()
            return {
                "success": True,
                "route": "resolve_api",
                "sfx": sfx_mpi.GetName(),
                "track": track_index,
                "placed": len(placed),
            }

        return bridge.run_locked(_do)
