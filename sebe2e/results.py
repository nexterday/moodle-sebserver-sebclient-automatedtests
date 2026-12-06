"""Collects the outcome of every stage and writes ``results.json``."""
from __future__ import annotations

import json
import platform
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class StageResult:
    id: str
    status: str = "notrun"          # passed | failed | skipped | notrun
    duration: float = 0.0
    evidence: dict[str, Any] = field(default_factory=dict)
    steps: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    hint_title: str = ""
    hint_body: str = ""
    skip_reason: str = ""
    screenshots: list[str] = field(default_factory=list)   # file names inside the run folder
    logs: dict[str, str] = field(default_factory=dict)
    test_ids: list[str] = field(default_factory=list)


class Recorder:
    def __init__(self, run_dir: Path, meta: dict[str, Any] | None = None):
        self.run_dir = run_dir
        self.started = time.time()
        self.stages: dict[str, StageResult] = {}
        self.meta = {
            "host": platform.node(),
            "python": platform.python_version(),
            "os": platform.platform(),
            **(meta or {}),
        }

    def stage(self, stage_id: str) -> StageResult:
        return self.stages.setdefault(stage_id, StageResult(stage_id))

    def merge_outcome(self, stage_id: str, status: str, duration: float) -> None:
        """A stage can consist of several tests: failed beats passed beats skipped."""
        st = self.stage(stage_id)
        order = {"failed": 3, "passed": 2, "skipped": 1, "notrun": 0}
        if order[status] > order.get(st.status, 0):
            st.status = status
        st.duration += duration

    def to_dict(self) -> dict[str, Any]:
        return {
            "meta": self.meta,
            "started": self.started,
            "finished": time.time(),
            "stages": {k: asdict(v) for k, v in self.stages.items()},
        }

    def write(self) -> Path:
        path = self.run_dir / "results.json"
        path.write_text(json.dumps(self.to_dict(), indent=2, default=str), encoding="utf-8")
        return path
