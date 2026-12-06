"""Local faster-whisper ASR subtitles, RTL/Darija shaping, and Resolve SRT import."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from .resolve_bridge import ResolveBridge


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ASR_VENV_PY = ROOT_DIR / ".venv-iris-asr" / "Scripts" / "python.exe"

_ASR_MODEL_CACHE: dict[str, Any] = {}

LANG_CODE_MAP = {
    "arabic": "ar",
    "darija": "ar",
    "french": "fr",
    "english": "en",
}


def _has_arabic_chars(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]", text))


def shape_rtl_text(text: str, language: str | None = None, apply_bidi: bool = True) -> str:
    """Apply optional Arabic reshaper/bidi or safe Unicode RLE/PDF wrapping for RTL cues."""
    lang_l = (language or "").strip().lower()
    is_rtl = lang_l in ("arabic", "ar") or _has_arabic_chars(text)
    if not is_rtl or not text.strip():
        return text

    if apply_bidi:
        try:
            import arabic_reshaper  # type: ignore
            from bidi.algorithm import get_display  # type: ignore

            return get_display(arabic_reshaper.reshape(text))
        except ImportError:
            pass

    # Fallback: wrap with Unicode RLE (\u202b) ... PDF (\u202c) so punctuation & Latin tokens order cleanly
    stripped = text.strip()
    if not stripped.startswith("\u202b"):
        return f"\u202b{stripped}\u202c"
    return stripped


def format_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hh, rem = divmod(ms, 3_600_000)
    mm, rem = divmod(rem, 60_000)
    ss, milli = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{milli:03d}"


class SubtitleEngine:
    """Generates word/phrase .srt subtitles via local faster-whisper and imports into Resolve."""

    def __init__(self, asr_python: Path | None = None) -> None:
        env_py = os.environ.get("ASR_PYTHON")
        if env_py:
            self.asr_python = Path(env_py)
        elif asr_python is not None:
            self.asr_python = asr_python
        else:
            self.asr_python = DEFAULT_ASR_VENV_PY

    @staticmethod
    def _get_inprocess_model(model_size: str) -> Any:
        if model_size not in _ASR_MODEL_CACHE:
            from faster_whisper import WhisperModel  # type: ignore

            _ASR_MODEL_CACHE[model_size] = WhisperModel(model_size, device="cpu", compute_type="int8")
        return _ASR_MODEL_CACHE[model_size]

    def transcribe_words(
        self,
        audio_path: Path,
        model_size: str = "small",
        language: str | None = None,
    ) -> list[dict[str, Any]]:
        """Extract word-level timestamps using local faster-whisper (in-process or .venv-iris-asr)."""
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found for ASR: {audio_path}")

        lang_code = LANG_CODE_MAP.get((language or "").strip().lower())

        # Try in-process first
        try:
            model = self._get_inprocess_model(model_size)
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

        # Subprocess fallback into .venv-iris-asr (keeps main FastAPI/conda env clean)
        if not self.asr_python.exists():
            raise RuntimeError(
                f"faster-whisper is not installed in {sys.executable} and ASR venv not found at {self.asr_python}"
            )

        code = (
            "import json, sys; from faster_whisper import WhisperModel; "
            "m = WhisperModel(sys.argv[2], device='cpu', compute_type='int8'); "
            "lang = sys.argv[3] if sys.argv[3] != 'None' else None; "
            "segs, _ = m.transcribe(sys.argv[1], language=lang, word_timestamps=True); "
            "out = [{'word': w.word.strip(), 'start': float(w.start), 'end': float(w.end)} "
            "for s in segs for w in (s.words or []) if w.word.strip()]; "
            "print(json.dumps(out, ensure_ascii=False))"
        )
        proc = subprocess.run(
            [str(self.asr_python), "-c", code, str(audio_path), model_size, str(lang_code)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return json.loads(proc.stdout.strip() or "[]")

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
            t0 = idx * step
            t1 = max(t0 + 0.35, min(total_duration_s, (idx + 1) * step - 0.04))
            cues.append({"start": t0, "end": t1, "text": shape_rtl_text(chunk, language=language)})

        cls.write_srt(cues, out_path)
        return {"mode": "even_fallback", "cue_count": len(cues), "srt_path": str(out_path)}

    @staticmethod
    def import_srt_to_resolve(bridge: ResolveBridge, srt_path: Path) -> dict[str, Any]:
        """Import an .srt file into Resolve's Media Pool and attempt guarded subtitle-track append."""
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
                    "srt_path": str(srt_path),
                }

            srt_mpi = imported[0]
            appended = False
            try:
                if int(tl.GetTrackCount("subtitle") or 0) < 1:
                    tl.AddTrack("subtitle")
                res = mp.AppendToTimeline([
                    {"mediaPoolItem": srt_mpi, "trackIndex": 1, "recordFrame": int(tl.GetStartFrame() or 0)}
                ])
                appended = bool(res)
            except Exception:
                appended = False

            pm.SaveProject()
            return {
                "imported_to_media_pool": True,
                "appended_to_subtitle_track": appended,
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
    ) -> dict[str, Any]:
        """Run local faster-whisper ASR (or explicit even fallback) and import SRT into Resolve."""
        if audio_path and audio_path.exists():
            words = self.transcribe_words(audio_path, model_size=model_size, language=language)
            cues = self.build_cues(
                words,
                cue_mode=cue_mode,
                language=language,
                subtitle_style=subtitle_style,
            )
            self.write_srt(cues, out_path)
            report: dict[str, Any] = {
                "mode": "asr_faster_whisper",
                "model_size": model_size,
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
            report["resolve_import"] = {"imported_to_media_pool": False, "appended_to_subtitle_track": False}
        return report
