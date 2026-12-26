"""Local faster-whisper ASR subtitles, script alignment, transcript.json, and Resolve SRT import."""

from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from .resolve_bridge import ResolveBridge

ROOT_DIR = Path(__file__).resolve().parent.parent
_VENV_BIN = Path("Scripts/python.exe") if os.name == "nt" else Path("bin/python")
DEFAULT_ASR_VENV_PY = ROOT_DIR / ".venv-iris-asr" / _VENV_BIN

_ASR_MODEL_CACHE: dict[tuple[str, str, str], Any] = {}

LANG_CODE_MAP = {
    "arabic": "ar",
    "darija": "ar",
    "french": "fr",
    "english": "en",
}


def shape_rtl_text(text: str, language: str | None = None, apply_bidi: bool = False) -> str:
    """Return clean logical-order UTF-8 text (Resolve handles RTL natively)."""
    return re.sub(r"\s+", " ", text).strip()


def format_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hh, rem = divmod(ms, 3_600_000)
    mm, rem = divmod(rem, 60_000)
    ss, milli = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{milli:03d}"


class SubtitleEngine:
    """Generates word/phrase .srt subtitles via local faster-whisper and imports into Resolve."""

    def __init__(self, asr_python: Path | None = None) -> None:
        env_py = os.environ.get("RESOLVE_ASR_PYTHON") or os.environ.get("ASR_PYTHON")
        if env_py:
            self.asr_python = Path(env_py)
        elif asr_python is not None:
            self.asr_python = asr_python
        else:
            self.asr_python = DEFAULT_ASR_VENV_PY

    @staticmethod
    def _get_inprocess_model(model_size: str, device: str = "cpu", compute_type: str = "int8") -> Any:
        key = (model_size, device, compute_type)
        if key not in _ASR_MODEL_CACHE:
            from faster_whisper import WhisperModel  # type: ignore

            _ASR_MODEL_CACHE[key] = WhisperModel(model_size, device=device, compute_type=compute_type)
        return _ASR_MODEL_CACHE[key]

    def transcribe_words(
        self,
        audio_path: Path,
        model_size: str = "small",
        language: str | None = None,
        device: str = "cpu",
        compute_type: str = "int8",
    ) -> list[dict[str, Any]]:
        """Extract word-level timestamps using local faster-whisper (in-process or .venv-iris-asr)."""
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found for ASR: {audio_path}")

        lang_code = LANG_CODE_MAP.get((language or "").strip().lower())

        try:
            model = self._get_inprocess_model(model_size, device=device, compute_type=compute_type)
            segments, _ = model.transcribe(str(audio_path), language=lang_code, word_timestamps=True)
            words: list[dict[str, Any]] = []
            for seg in segments:
                for w in getattr(seg, "words", None) or []:
                    txt = str(w.word).strip()
                    if txt:
                        words.append({"word": txt, "start": float(w.start), "end": float(w.end)})
            return words
        except ImportError:
            pass

        if not self.asr_python.exists():
            raise RuntimeError(
                f"faster-whisper is not installed in {sys.executable} and ASR venv not found at {self.asr_python}"
            )

        code = (
            "import json, subprocess, sys, numpy as np; from faster_whisper import WhisperModel; "
            "raw = subprocess.check_output(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',sys.argv[1],'-vn','-ac','1','-ar','16000','-f','f32le','-']); "
            "audio = np.frombuffer(raw, dtype=np.float32); "
            "m = WhisperModel(sys.argv[2], device=sys.argv[4], compute_type=sys.argv[5]); "
            "lang = sys.argv[3] if sys.argv[3] != 'None' else None; "
            "segs, _ = m.transcribe(audio, language=lang, word_timestamps=True); "
            "out = [{'word': w.word.strip(), 'start': float(w.start), 'end': float(w.end)} "
            "for s in segs for w in (s.words or []) if w.word.strip()]; "
            "print(json.dumps(out, ensure_ascii=True))"
        )
        proc = subprocess.run(
            [str(self.asr_python), "-c", code, str(audio_path), model_size, str(lang_code), device, compute_type],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return json.loads(proc.stdout.strip() or "[]")

    @staticmethod
    def align_script_to_words(script_text: str, asr_words: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Force-align known script_text tokens onto ASR word timestamps via SequenceMatcher."""
        script_tokens = [t for t in re.split(r"\s+", script_text.strip()) if t]
        if not script_tokens:
            return asr_words
        if not asr_words:
            return []

        asr_tokens = [str(w["word"]).strip().lower() for w in asr_words]
        scr_lower = [t.lower() for t in script_tokens]
        sm = difflib.SequenceMatcher(None, asr_tokens, scr_lower)

        aligned: list[dict[str, Any]] = []
        total_start = float(asr_words[0]["start"])
        total_end = float(asr_words[-1]["end"])

        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "delete":
                continue
            seg_tokens = script_tokens[j1:j2]
            if not seg_tokens:
                continue
            if i2 > i1:
                t_start = float(asr_words[i1]["start"])
                t_end = float(asr_words[i2 - 1]["end"])
            else:
                prev_end = aligned[-1]["end"] if aligned else total_start
                next_start = float(asr_words[i1]["start"]) if i1 < len(asr_words) else total_end
                t_start = prev_end
                t_end = max(prev_end + 0.12 * len(seg_tokens), next_start)

            step = max(0.08, (t_end - t_start) / len(seg_tokens))
            for k, tok in enumerate(seg_tokens):
                ws = round(t_start + k * step, 3)
                we = round(t_start + (k + 1) * step, 3)
                aligned.append({"word": tok, "start": ws, "end": we})

        return aligned

    @staticmethod
    def build_cues(
        words: list[dict[str, Any]],
        cue_mode: str = "phrase",
        words_per_cue: int = 4,
        max_gap_s: float = 0.65,
        language: str | None = None,
        subtitle_style: str = "Bold Pop",
    ) -> list[dict[str, Any]]:
        """Group word-level timestamps into word-by-word or short-phrase subtitle cues."""
        if not words:
            return []

        if subtitle_style.lower().startswith("bold") and cue_mode == "phrase":
            words_per_cue = min(words_per_cue, 3)

        cues: list[dict[str, Any]] = []
        if cue_mode == "word":
            for w in words:
                txt = shape_rtl_text(str(w["word"]).strip(), language=language)
                if txt:
                    cues.append({
                        "start": float(w["start"]),
                        "end": max(float(w["start"]) + 0.08, float(w["end"])),
                        "text": txt,
                    })
            return cues

        buf: list[dict[str, Any]] = []
        for w in words:
            if buf:
                gap = float(w["start"]) - float(buf[-1]["end"])
                prev_end_punct = str(buf[-1]["word"]).rstrip().endswith((".", "!", "?", "؟", ","))
                if len(buf) >= words_per_cue or gap > max_gap_s or prev_end_punct:
                    joined = " ".join(str(x["word"]).strip() for x in buf)
                    cues.append({
                        "start": float(buf[0]["start"]),
                        "end": max(float(buf[0]["start"]) + 0.15, float(buf[-1]["end"])),
                        "text": shape_rtl_text(joined, language=language),
                    })
                    buf = []
            buf.append(w)

        if buf:
            joined = " ".join(str(x["word"]).strip() for x in buf)
            cues.append({
                "start": float(buf[0]["start"]),
                "end": max(float(buf[0]["start"]) + 0.15, float(buf[-1]["end"])),
                "text": shape_rtl_text(joined, language=language),
            })
        return cues

    @staticmethod
    def write_srt(cues: list[dict[str, Any]], out_path: Path) -> Path:
        lines: list[str] = []
        for idx, cue in enumerate(cues, start=1):
            lines.append(
                f"{idx}\n{format_srt_time(cue['start'])} --> {format_srt_time(cue['end'])}\n{cue['text']}\n"
            )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path

    @classmethod
    def generate_srt_even_fallback(
        cls,
        script_text: str,
        total_duration_s: float,
        out_path: Path,
        words_per_cue: int = 4,
        language: str | None = None,
    ) -> dict[str, Any]:
        """Explicit offline fallback when no dialogue audio / ASR is available."""
        tokens = [w for w in re.split(r"\s+", script_text.strip()) if w]
        if not tokens:
            cls.write_srt([], out_path)
            return {"mode": "even_fallback", "cue_count": 0, "srt_path": str(out_path)}

        chunks = [" ".join(tokens[i : i + words_per_cue]) for i in range(0, len(tokens), words_per_cue)]
        step = max(0.4, total_duration_s / max(1, len(chunks)))
        cues = []
        for idx, chunk in enumerate(chunks):
            cues.append({
                "start": idx * step,
                "end": (idx + 1) * step,
                "text": shape_rtl_text(chunk, language=language),
            })
        cls.write_srt(cues, out_path)
        return {"mode": "even_fallback", "cue_count": len(cues), "srt_path": str(out_path)}

    @staticmethod
    def import_srt_to_resolve(bridge: ResolveBridge, srt_path: Path, track_index: int = 1) -> dict[str, Any]:
        """Import an .srt file into Resolve's Media Pool and append to a subtitle track."""
        if not srt_path.exists():
            raise FileNotFoundError(f"SRT file not found: {srt_path}")

        def _do() -> dict[str, Any]:
            pm, proj, tl = bridge.get_project_and_timeline()
            if not tl:
                raise RuntimeError("No active timeline for subtitle import.")
            mp = proj.GetMediaPool()
            imported = mp.ImportMedia([str(srt_path.resolve())]) or []
            if not imported:
                return {
                    "imported_to_media_pool": False,
                    "appended_to_subtitle_track": False,
                    "subtitle_track": None,
                    "record_frame": None,
                    "landed": "failed",
                    "srt_path": str(srt_path),
                }

            srt_mpi = imported[0]
            while int(tl.GetTrackCount("subtitle") or 0) < track_index:
                tl.AddTrack("subtitle")
            rec_frame = int(tl.GetStartFrame() or 0)
            res = mp.AppendToTimeline([
                {"mediaPoolItem": srt_mpi, "trackIndex": track_index, "recordFrame": rec_frame}
            ])
            appended = bool(res)
            pm.SaveProject()
            return {
                "imported_to_media_pool": True,
                "appended_to_subtitle_track": appended,
                "subtitle_track": track_index if appended else None,
                "record_frame": rec_frame if appended else None,
                "landed": f"S{track_index} @ frame {rec_frame}" if appended else "media_pool_only",
                "srt_path": str(srt_path),
                "clip_name": srt_mpi.GetName(),
            }

        return bridge.run_locked(_do)

    def generate_and_import(
        self,
        bridge: ResolveBridge | None,
        audio_path: Path | None,
        out_path: Path,
        model_size: str = "small",
        language: str | None = "Darija",
        cue_mode: str = "phrase",
        subtitle_style: str = "Bold Pop",
        fallback_script: str = "",
        fallback_duration_s: float = 30.0,
        import_to_resolve: bool = True,
        device: str = "cpu",
        compute_type: str = "int8",
        transcript_path: Path | None = None,
        use_existing_transcript: bool = False,
    ) -> dict[str, Any]:
        """Run local faster-whisper ASR (with optional script alignment + editable transcript.json)."""
        t_path = transcript_path or out_path.with_name("transcript.json")
        if use_existing_transcript and t_path.exists():
            loaded = json.loads(t_path.read_text(encoding="utf-8"))
            words = list(loaded.get("words") or [])
            cues = self.build_cues(words, cue_mode=cue_mode, language=language, subtitle_style=subtitle_style)
            self.write_srt(cues, out_path)
            report: dict[str, Any] = {
                "mode": "edited_transcript",
                "transcript_path": str(t_path),
                "cue_mode": cue_mode,
                "word_count": len(words),
                "cue_count": len(cues),
                "srt_path": str(out_path),
            }
        elif audio_path and audio_path.exists():
            words = self.transcribe_words(
                audio_path,
                model_size=model_size,
                language=language,
                device=device,
                compute_type=compute_type,
            )
            aligned = False
            if fallback_script.strip():
                words = self.align_script_to_words(fallback_script, words)
                aligned = True
            t_path.parent.mkdir(parents=True, exist_ok=True)
            t_path.write_text(
                json.dumps({"language": language, "aligned_to_script": aligned, "words": words}, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            cues = self.build_cues(words, cue_mode=cue_mode, language=language, subtitle_style=subtitle_style)
            self.write_srt(cues, out_path)
            report = {
                "mode": "asr_script_aligned" if aligned else "asr_faster_whisper",
                "model_size": model_size,
                "device": device,
                "compute_type": compute_type,
                "transcript_path": str(t_path),
                "cue_mode": cue_mode,
                "word_count": len(words),
                "cue_count": len(cues),
                "srt_path": str(out_path),
            }
        else:
            report = self.generate_srt_even_fallback(
                fallback_script, fallback_duration_s, out_path, language=language
            )

        if import_to_resolve and bridge is not None and bridge.resolve is not None:
            report["resolve_import"] = self.import_srt_to_resolve(bridge, out_path)
        else:
            report["resolve_import"] = {
                "imported_to_media_pool": False,
                "appended_to_subtitle_track": False,
                "landed": "skipped",
            }
        return report
