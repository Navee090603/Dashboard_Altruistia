from __future__ import annotations

import importlib
from pathlib import Path

from monitoring_engine.exceptions import PluginLoadError

from .base import LOBPlugin
from .registry import PLUGIN_FACTORIES


def load_plugin(name: str, root: Path) -> LOBPlugin:
    plugin_name = name.lower().strip()
    if plugin_name in PLUGIN_FACTORIES:
        return PLUGIN_FACTORIES[plugin_name](root)

    # Future-ready dynamic plugin path: monitoring_engine.plugins.<name>
    module_name = f"monitoring_engine.plugins.{plugin_name}"
    class_name = f"{plugin_name.capitalize()}Plugin"
    try:
        module = importlib.import_module(module_name)
        plugin_cls = getattr(module, class_name)
        return plugin_cls(root)
    except Exception as exc:  # noqa: BLE001
        raise PluginLoadError(f"Failed to load plugin '{name}': {exc}") from exc
