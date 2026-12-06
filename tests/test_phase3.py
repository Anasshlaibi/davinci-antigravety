"""Phase 3 tests: StyleLearner EDIT-NOTES ingestion, history/median/confidence, and local DL flag."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

from core.style_learner import StyleLearner
from tests.test_phase1 import make_fake_bridge


def _make_sample_metrics(avg_cut: float, cpm: float, timeline: str = "Reel_1") -> dict:
    return {
        "analyzed_at": "2026-12-06T15:00:00",
        "project": "TestProj",
        "timeline": timeline,
        "resolution": "1080x1920",
        "aspect_ratio": "9:16",
        "fps": 24.0,
        "duration_seconds": 30.0,
        "pacing": {
            "preset": "fast_reel",
            "v1_shots": 15,
            "avg_cut_sec": avg_cut,
            "min_cut_sec": 0.8,
            "max_cut_sec": 3.5,
            "cuts_per_minute": cpm,
        },
        "track_layout": {
            "video_tracks": 3,
            "audio_tracks": 2,
            "subtitle_tracks": 1,
            "graphics_clips": 4,
            "subtitle_cues": 12,
            "sfx_cues": 5,
            "music_clips": 1,
            "sfx_intensity": "medium",
        },
        "grade_and_fusion": {
            "avg_color_nodes": 10.0,
            "luts_used": [],
            "fusion_comp_clips": 2,
            "fusion_tools": {"TextPlus": 2},
        },
        "audio_norms": {
            "dialogue_avg_db": 0.0,
            "music_avg_db": -16.0,
            "dialogue_vs_music_offset_db": 16.0,
        },
    }


def _make_wav(path: Path) -> Path:
    sr = 16000
    t = np.linspace(0, 1.5, int(sr * 1.5), endpoint=False)
    sig = np.zeros_like(t)
    sig[(t >= 0.1) & (t < 0.5)] = 0.4 * np.sin(2 * np.pi * 440.0 * t[(t >= 0.1) & (t < 0.5)])
    pcm = (sig * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


def test_parse_edit_notes_extracts_rules_and_overrides(tmp_path: Path):
    notes = tmp_path / "EDIT-NOTES.md"
    notes.write_text(
        "# Client Editing Notes\n"
        "- Primary Font: Kufam\n"
        "- Always apply nraw_norbagama_10node_tree.drx on A-cam clips\n"
        "- Target LUFS: -14.0 and music bed: -16 dB\n"
        "- Subtitle Language: Darija\n"
        "- Never cover the speaker's eyes with upper-third callouts.\n"
        "- Never cover the speaker's eyes with upper-third callouts.\n",
        encoding="utf-8",
    )
    parsed = StyleLearner.parse_edit_notes(notes)
    ov = parsed["overrides"]
    assert ov["primary_font"] == "Kufam"
    assert ov["default_drx"] == "nraw_norbagama_10node_tree.drx"
    assert ov["target_lufs"] == -14.0
    assert ov["music_bed_db"] == -16.0
    assert ov["subtitle_language"] == "Darija"
    # Deduplicated
    assert len(parsed["rules"]) == 5


def test_history_median_outlier_resistance_and_confidence(tmp_path: Path):
    bridge, _ = make_fake_bridge([])
    learner = StyleLearner(bridge, clients_dir=tmp_path / "clients")
    learner.create_profile("Town Team")

    notes = tmp_path / "EDIT-NOTES.md"
    notes.write_text("- Primary Font: Montserrat\n- Always open with a 1.2s hook card.\n", encoding="utf-8")

    # Sample 1 -> low confidence
    p1 = learner.merge_into_profile("town-team", _make_sample_metrics(1.8, 33.0, "R1"), edit_notes_path=notes)
    assert p1["learned_stats"]["samples_analyzed"] == 1
    assert p1["learned_stats"]["confidence"]["level"] == "low"
    assert p1["primary_font"] == "Montserrat"

    # Add 4 consistent samples + 1 extreme outlier (12.0s avg cut)
    for idx, val in enumerate([1.9, 1.85, 1.95, 1.88, 12.0], start=2):
        p = learner.merge_into_profile("town-team", _make_sample_metrics(val, 31.0, f"R{idx}"))

    assert p["learned_stats"]["samples_analyzed"] == 6
    # Median resists the 12.0s outlier (~1.89s, NOT dragged to ~3.6s)
    assert 1.8 <= p["learned_stats"]["median_cut_sec"] <= 2.0
    assert p["pacing_rules"]["avg_cut_sec"] == p["learned_stats"]["median_cut_sec"]
    assert p["learned_stats"]["confidence"]["level"] in ("medium", "high")

    hist_file = tmp_path / "clients" / "town-team" / "history.json"
    assert hist_file.exists()
    assert len(json.loads(hist_file.read_text(encoding="utf-8"))) == 6


def test_optional_local_heuristics_flag(tmp_path: Path):
    wav = _make_wav(tmp_path / "sample.wav")

    off = StyleLearner.score_media_heuristics(wav, enable_heuristics=False)
    assert off["enabled"] is False
    assert off["route"] == "disabled"

    on = StyleLearner.score_media_heuristics(wav, enable_heuristics=True)
    assert on["enabled"] is True
    assert on["route"] == "local_media_heuristics"
    assert on["silence_segments"] >= 1
