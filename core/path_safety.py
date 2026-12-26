"""Path-containment and media-path validation helpers."""

from __future__ import annotations

from pathlib import Path

MEDIA_AUDIO_EXTS: frozenset[str] = frozenset({
    ".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aif", ".aiff", ".mp4", ".mov", ".mkv", ".mxf",
})

MEDIA_VIDEO_EXTS: frozenset[str] = frozenset({
    ".mp4", ".mov", ".mkv", ".avi", ".mxf", ".webm", ".m4v", ".mts", ".m2ts", ".r3d", ".braw", ".nev",
})

MEDIA_IMAGE_EXTS: frozenset[str] = frozenset({
    ".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp",
})


def ensure_within_dir(
    base_dir: Path,
    target: str | Path,
    *,
    allow_subdirs: bool = False,
) -> Path:
    """Resolve `target` inside `base_dir` and reject path traversal or escaping paths."""
    raw = str(target or "").strip()
    if not raw or "\x00" in raw:
        raise ValueError("Invalid path: empty or contains null bytes.")

    candidate_input = Path(raw)
    if candidate_input.is_absolute():
        raise ValueError(f"Path traversal rejected: absolute path '{raw}' not allowed.")

    if not allow_subdirs and (len(candidate_input.parts) != 1 or candidate_input.name != raw):
        raise ValueError(f"Path traversal rejected: expected filename only, got '{raw}'.")

    base_resolved = base_dir.resolve()
    resolved = (base_resolved / candidate_input).resolve()
    if not resolved.is_relative_to(base_resolved):
        raise ValueError(f"Path traversal rejected: '{raw}' escapes '{base_resolved}'.")
    return resolved


def validate_media_path(
    path_value: str | Path,
    *,
    allowed_exts: frozenset[str] | set[str] | None = None,
    must_exist: bool = True,
) -> Path:
    """Validate a local media file path cleanly without mutating the source file."""
    raw = str(path_value or "").strip()
    if not raw or "\x00" in raw:
        raise ValueError("Invalid media path: empty or contains null bytes.")

    p = Path(raw).expanduser().resolve()
    if must_exist:
        if not p.exists():
            raise FileNotFoundError(f"Media file not found: {p}")
        if not p.is_file():
            raise ValueError(f"Media path is not a regular file: {p}")

    if allowed_exts is not None:
        ext = p.suffix.lower()
        if ext not in allowed_exts:
            raise ValueError(f"Unsupported media extension '{ext}' for '{p.name}'.")
    return p
