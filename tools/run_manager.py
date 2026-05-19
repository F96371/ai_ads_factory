"""Run lifecycle manager — creates run_id folders, writes output files, archives runs."""

import json
import shutil
from datetime import datetime
from pathlib import Path

from config import RUNS_DIR


class RunManager:
    def __init__(self, runs_path: Path | None = None):
        self.runs_path = runs_path or RUNS_DIR

    def create_run(self, task_id: str | None = None) -> tuple[str, Path]:
        if task_id:
            run_id = task_id
            counter = 2
            while (self.runs_path / run_id).exists():
                run_id = f"{task_id}_{counter}"
                counter += 1
        else:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:19]  # include milliseconds
            run_id = f"run_{ts}"

        # Guard against sub-second collisions
        run_path = self.runs_path / run_id
        counter = 2
        while run_path.exists():
            run_id = f"run_{ts}_{counter}"
            run_path = self.runs_path / run_id
            counter += 1

        dirs = ["copy", "images", "landing_page", "upload", "logs"]
        for d in dirs:
            (run_path / d).mkdir(parents=True, exist_ok=True)

        return run_id, run_path

    def write_json(self, run_path: Path, subdir: str, filename: str, data: dict):
        filepath = run_path / subdir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def write_text(self, run_path: Path, subdir: str, filename: str, content: str):
        filepath = run_path / subdir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    def log(self, run_path: Path, agent_name: str, duration_ms: int, status: str, detail: str = ""):
        log_path = run_path / "logs" / "execution_log.jsonl"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "duration_ms": duration_ms,
            "status": status,
            "detail": detail,
        }
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def archive_run(self, run_path: Path, classification: str):
        base = self.runs_path.parent
        target_dir = base / classification  # winners, failed, archive
        target_dir.mkdir(parents=True, exist_ok=True)
        dest = target_dir / run_path.name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(run_path), str(dest))
