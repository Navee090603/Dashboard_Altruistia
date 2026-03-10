from __future__ import annotations

from pathlib import Path

from monitoring_engine.config import EngineConfig
from monitoring_engine.plugins.loader import load_plugin


def test_config_from_env_defaults() -> None:
    cfg = EngineConfig.from_env()
    assert cfg.poll_interval_seconds > 0
    assert cfg.state_db_path.name.endswith('.db')


def test_plugin_loader_builtin(tmp_path: Path) -> None:
    plugin = load_plugin('altruistia', tmp_path / 'Altruistia')
    assert plugin.name == 'altruistia'
    assert 'STEP_1' in plugin.steps()
