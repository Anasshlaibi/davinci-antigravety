"""Per-project structured JSONL logger (projects/<slug>/logs/pipeline.jsonl)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class ProjectLogger:
    """Appends and reads structured JSONL audit logs inside a project workspace."""

    def __init__(self, project_dir: Path) -> None:
        self.project_dir = project_dir
        self.log_dir = project_dir / "logs"
        self.log_file = self.log_dir / "pipeline.jsonl"

    def log(self, event: str, status: str = "ok", job_id: str | None = None, details: dict[str, Any] | None = None) -> dict[str, Any]:
        self.log_dir.mkdir(parents=True, exist_ok=True)
        entry: dict[str, Any] = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "event": event,
            "status": status,
            "job_id": job_id,
            "details": details or {},
        }
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def read_recent(self, limit: int = 50) -> list[dict[str, Any]]:
        if not self.log_file.exists():
            return []
        lines = self.log_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        out: list[dict[str, Any]] = []
        for line in lines[-limit:]:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return out
