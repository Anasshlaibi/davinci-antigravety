"""Phase 2 tests: subtitles, audio engine, beat detection, and timeline beat snapping."""

from __future__ import annotations

import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

from core.audio_engine import AudioEngine
from core.beat_detect import BeatDetector
from core.subtitles import SubtitleEngine, shape_rtl_text
from core.timeline_builder import TimelineBuilder
from tests.test_phase1 import FakeClip, make_fake_bridge


def _enable_import_and_tracks(proj) -> None:
    """Extend FakeMediaPool & FakeTimeline with ImportMedia / GetTrackCount / AddTrack."""
    mp = proj.GetMediaPool()
    if not hasattr(mp, "ImportMedia"):
        def _import(paths):
            imported = [
                FakeClip(Path(p).name, f"imp-{i}", ctype="Audio", fps="24.0")
                for i, p in enumerate(paths)
            ]
            mp._root._clips.extend(imported)
            return imported
        mp.ImportMedia = _import

    tl = proj.GetCurrentTimeline()
    if not hasattr(tl, "_track_counts"):
        tl._track_counts = {"video": 1, "audio": 1, "subtitle": 0}
        tl.GetTrackCount = lambda kind: tl._track_counts.get(kind, 1)
        tl.AddTrack = lambda kind, *args: tl._track_counts.__setitem__(
            kind, tl._track_counts.get(kind, 0) + 1
        ) or True

    orig_append = mp.AppendToTimeline

    def _flex_append(specs):
        normed = [
            {"startFrame": 0, "endFrame": 24, **sp} if "endFrame" not in sp else sp
            for sp in specs
        ]
        return orig_append(normed)

    mp.AppendToTimeline = _flex_append


def _make_wav_with_clicks_and_silences(out_path: Path) -> Path:
    """Create a 3.0s 16kHz mono WAV with 440Hz bursts at 0.5s, 1.0s, 1.5s, 2.0s, 2.5s."""
    sr = 16000
    duration = 3.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    signal = np.zeros_like(t)
    for center in (0.5, 1.0, 1.5, 2.0, 2.5):
        mask = (t >= center) & (t < center + 0.06)
        signal[mask] = 0.8 * np.sin(2 * np.pi * 440.0 * t[mask])
    pcm = (signal * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_path


def _make_tone_wav(out_path: Path, freq: int = 220, duration: float = 2.0, amp: float = 0.25) -> Path:
    """Create a steady 44.1kHz mono sine wave WAV file."""
    sr = 44100
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    pcm = (amp * np.sin(2 * np.pi * freq * t) * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_path


def test_shape_rtl_text_and_cue_modes():
    """RTL Arabic/Darija text is wrapped with RLE/PDF while English is untouched."""
    arabic = "مرحبا بكم في المغرب"
    shaped = shape_rtl_text(arabic, language="Darija", apply_bidi=True)
    assert shaped.startswith("\u202b")
    assert shaped.endswith("\u202c")
    assert arabic in shaped

    english = "Hello world"
    assert shape_rtl_text(english, language="English", apply_bidi=True) == english

    words = [
        {"word": "First", "start": 0.0, "end": 0.3},
        {"word": "second", "start": 0.32, "end": 0.6},
        {"word": "third", "start": 1.6, "end": 1.9},  # > 0.65s gap triggers new phrase cue
        {"word": "fourth", "start": 1.95, "end": 2.3},
    ]
    word_cues = SubtitleEngine.build_cues(words, cue_mode="word")
    assert len(word_cues) == 4
    assert word_cues[0]["text"] == "First"

    phrase_cues = SubtitleEngine.build_cues(words, cue_mode="phrase", words_per_cue=4, max_gap_s=0.65)
    assert len(phrase_cues) == 2
    assert phrase_cues[0]["text"] == "First second"
    assert phrase_cues[1]["text"] == "third fourth"


def test_subtitles_even_fallback_and_generate_and_import(tmp_path: Path):
    """even_fallback writes SRT explicitly; generate_and_import uses mocked transcribe + fake Resolve."""
    fallback_srt = tmp_path / "fallback.srt"
    fb = SubtitleEngine.generate_srt_even_fallback(
        "One two three four five six",
        total_duration_s=6.0,
        out_path=fallback_srt,
        words_per_cue=3,
        language="English",
    )
    assert fb["mode"] == "even_fallback"
    assert fb["cue_count"] == 2
    assert fallback_srt.exists()
    assert "One two three" in fallback_srt.read_text(encoding="utf-8")

    # Mock faster-whisper word transcription and import into fake Resolve
    fake_audio = tmp_path / "voice.wav"
    fake_audio.write_bytes(b"RIFF")  # dummy path for mocked transcribe_words
    mocked_words = [
        {"word": "السلام", "start": 0.1, "end": 0.4},
        {"word": "عليكم", "start": 0.45, "end": 0.8},
    ]
    bridge, proj = make_fake_bridge([])
    _enable_import_and_tracks(proj)
    out_srt = tmp_path / "subs.srt"

    with patch.object(SubtitleEngine, "transcribe_words", return_value=mocked_words):
        res = SubtitleEngine().generate_and_import(
            bridge=bridge,
            audio_path=fake_audio,
            out_path=out_srt,
            language="Arabic",
            cue_mode="phrase",
            subtitle_style="Bold Pop",
            import_to_resolve=True,
        )

    assert res["mode"] == "asr_faster_whisper"
    assert res["cue_count"] == 1
    assert out_srt.exists()
    assert res["resolve_import"]["imported_to_media_pool"] is True
    assert res["resolve_import"]["appended_to_subtitle_track"] is True


def test_audio_engine_lufs_ducking_and_sfx(tmp_path: Path):
    """AudioEngine measures/normalizes LUFS, ducks music via ffmpeg, and places SFX on Resolve timeline."""
    dialogue = _make_tone_wav(tmp_path / "dialogue.wav", freq=440, duration=1.5, amp=0.1)
    music = _make_tone_wav(tmp_path / "music.wav", freq=110, duration=1.5, amp=0.4)

    measured = AudioEngine.measure_lufs(dialogue)
    assert "input_i" in measured
    assert measured["input_i"] < 0.0

    norm_out = tmp_path / "dialogue_norm.wav"
    norm_res = AudioEngine.normalize_lufs(dialogue, norm_out, target_lufs=-14.0)
    assert norm_res["success"] is True
    assert norm_out.exists()
    norm_measured = AudioEngine.measure_lufs(norm_out)
    assert abs(norm_measured["input_i"] - (-14.0)) < 2.5

    mix_out = tmp_path / "mix_ducked.wav"
    duck_res = AudioEngine.duck_music_under_dialogue(
        dialogue_path=dialogue,
        music_path=music,
        output_path=mix_out,
        target_lufs=-14.0,
        music_bed_db=-16.0,
    )
    assert duck_res["success"] is True
    assert mix_out.exists()
    mix_measured = AudioEngine.measure_lufs(mix_out)
    assert mix_measured["input_i"] < 0.0

    # Test SFX placement on fake Resolve bridge
    sfx_file = tmp_path / "whoosh.wav"
    sfx_file.write_bytes(b"RIFF")
    bridge, proj = make_fake_bridge([])
    _enable_import_and_tracks(proj)
    sfx_res = AudioEngine.place_sfx_at_cuts(
        bridge=bridge,
        sfx_path=sfx_file,
        cut_frames=[24, 72],
        track_index=2,
    )
    assert sfx_res["placed"] == 2
    assert len(proj.GetMediaPool().append_calls) == 1
    assert len(proj.GetMediaPool().append_calls[0]) == 2


def test_beat_detect_silences_and_timeline_snap(tmp_path: Path):
    """BeatDetector finds beats & silences on synthetic WAV and snaps TimelineBuilder shots."""
    wav_path = _make_wav_with_clicks_and_silences(tmp_path / "clicks.wav")

    beat_res = BeatDetector.detect_beats(wav_path, min_interval_s=0.30)
    assert len(beat_res["beats_sec"]) >= 3
    assert any(abs(b - 0.5) < 0.15 or abs(b - 1.0) < 0.15 for b in beat_res["beats_sec"])

    silences = BeatDetector.detect_silences(wav_path, noise_db=-35.0, min_duration_s=0.30)
    assert len(silences) >= 1

    # Test snap_shots_to_beats directly (11 frames ~ 0.458s -> snaps to 0.5s = 12 frames at 24fps)
    shots = [
        {"clip_name": "A.mp4", "source_start": 0, "source_end": 10},
        {"clip_name": "B.mp4", "source_start": 0, "source_end": 11},
    ]
    snapped = BeatDetector.snap_shots_to_beats(
        shots,
        beats_sec=[0.5, 1.0],
        tl_fps=24.0,
        tl_start_frame=0,
        max_snap_sec=0.25,
    )
    assert snapped[0]["source_end"] == 11

    # Test TimelineBuilder.build_from_plan with snap_to_beat=True
    clips = [
        FakeClip("A.mp4", "uid-a", ctype="Video", fps="24.0"),
        FakeClip("B.mp4", "uid-b", ctype="Video", fps="24.0"),
    ]
    bridge, proj = make_fake_bridge(clips)
    builder = TimelineBuilder(bridge)
    res = builder.build_from_plan(
        {
            "timeline_name": "Main",
            "snap_to_beat": True,
            "music_path": str(wav_path),
            "shots": [
                {"clip_name": "A.mp4", "source_start_sec": 0.0, "source_end_sec": 0.45},
                {"clip_name": "B.mp4", "source_start_sec": 0.0, "source_end_sec": 0.50},
            ],
        },
        backup_first=False,
    )
    assert res["success"] is True
    assert res["beat_snap"] is not None
    assert len(res["beat_snap"]["beats_sec"]) >= 3
    assert res["placed_shots"] == 2
    assert len(proj.GetMediaPool().append_calls) == 1
    assert len(proj.GetMediaPool().append_calls[0]) == 2
