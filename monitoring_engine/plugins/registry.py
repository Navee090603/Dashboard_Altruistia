from __future__ import annotations

from pathlib import Path
from typing import Callable

from .altruistia import AltruistiaPlugin
from .base import LOBPlugin


PLUGIN_FACTORIES: dict[str, Callable[[Path], LOBPlugin]] = {
    "altruistia": AltruistiaPlugin,
}


def create_plugin(name: str, root: Path) -> LOBPlugin:
    try:
        return PLUGIN_FACTORIES[name.lower()](root)
    except KeyError as exc:
        raise ValueError(f"Unknown plugin '{name}'. Available: {', '.join(PLUGIN_FACTORIES)}") from exc
