from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from monitoring_engine.plugins.base import LOBPlugin
from monitoring_engine.plugins.registry import PLUGIN_FACTORIES
from monitoring_engine.state_store import StateStore


@dataclass(frozen=True)
class DashboardSettings:
    db_path: Path = Path("monitoring_state.db")
    data_root: Path = Path("./data")


def load_plugins(data_root: Path) -> dict[str, LOBPlugin]:
    return {name: factory(data_root / name.capitalize()) for name, factory in PLUGIN_FACTORIES.items()}


def _step_status(step: str, files: list[tuple[str, datetime, datetime, int]], failures: set[str]) -> str:
    if step in failures:
        return "failure"
    if files:
        return "processing"
    return "waiting"


def build_lob_snapshot(store: StateStore, plugin: LOBPlugin) -> dict:
    steps = plugin.steps()
    events = store.recent_events(plugin.name, limit=200)
    critical_steps = {e.get("step") for e in events if e.get("severity") == "CRITICAL" and e.get("step")}

    completion_files = store.files_in_step(plugin.name, plugin.completion_step())
    now = datetime.now(timezone.utc)

    step_payload = []
    for step_name, rule in steps.items():
        files = store.files_in_step(plugin.name, step_name)
        status = _step_status(step_name, files, critical_steps)
        if completion_files and step_name != plugin.completion_step():
            status = "completed"
        if completion_files and step_name == plugin.completion_step():
            status = "completed"

        progress = 100 if status == "completed" else 65 if status == "processing" else 0
        if status == "failure":
            progress = 30

        oldest_age = 0
        if files:
            oldest = min(files, key=lambda x: x[1])
            oldest_age = int((now.replace(tzinfo=None) - oldest[1]).total_seconds() // 60)

        step_payload.append(
            {
                "name": step_name,
                "status": status,
                "progress": progress,
                "file_count": len(files),
                "oldest_age_min": max(oldest_age, 0),
            }
        )

    return {
        "lob": plugin.name,
        "steps": step_payload,
        "mail_sent": bool(completion_files),
        "timeline": events[:25],
        "file_history": [
            {
                "step": s,
                "file_name": f,
                "first_seen": fs.isoformat(),
                "last_seen": ls.isoformat(),
                "size_bytes": sz,
            }
            for s, f, fs, ls, sz in store.all_files(plugin.name)
        ],
    }


def build_main_snapshot(store: StateStore, plugins: dict[str, LOBPlugin]) -> dict:
    lob_cards = []
    for name, plugin in plugins.items():
        snap = build_lob_snapshot(store, plugin)
        statuses = [s["status"] for s in snap["steps"]]
        overall = "waiting"
        if "failure" in statuses:
            overall = "failure"
        elif all(st == "completed" for st in statuses):
            overall = "completed"
        elif "processing" in statuses:
            overall = "processing"

        lob_cards.append(
            {
                "lob": name,
                "overall": overall,
                "mail_sent": snap["mail_sent"],
                "active_files": sum(s["file_count"] for s in snap["steps"]),
            }
        )

    return {"lobs": lob_cards, "events": store.recent_events(limit=30)}
