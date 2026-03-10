from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import uvicorn

from monitoring_dashboard.app import create_app
from monitoring_dashboard.services import DashboardSettings
from monitoring_engine.config import EngineConfig
from monitoring_engine.engine import MonitoringEngine
from monitoring_engine.logging_utils import configure_logging
from monitoring_engine.plugins.loader import load_plugin


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Enterprise automation monitoring platform")
    parser.add_argument("--mode", choices=["engine", "dashboard", "all"], default="engine")
    parser.add_argument("--lob", default="altruistia", help="LOB plugin name")
    parser.add_argument("--root", type=Path, default=Path("./data/Altruistia"), help="LOB root folder")
    parser.add_argument("--poll-seconds", type=int, default=2)
    parser.add_argument("--state-db", type=Path, default=Path("monitoring_state.db"))
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    return parser.parse_args()


def _build_engine(args: argparse.Namespace) -> MonitoringEngine:
    plugin = load_plugin(args.lob, root=args.root)
    cfg = EngineConfig.from_env()
    cfg = EngineConfig(
        poll_interval_seconds=args.poll_seconds,
        sla_check_interval_seconds=cfg.sla_check_interval_seconds,
        ai_check_interval_seconds=cfg.ai_check_interval_seconds,
        timezone=cfg.timezone,
        state_db_path=args.state_db,
        log_level=cfg.log_level,
        enable_console_alerts=cfg.enable_console_alerts,
        email=cfg.email,
    )
    configure_logging(cfg.log_level)
    return MonitoringEngine(plugin=plugin, config=cfg)


def main() -> None:
    args = parse_args()

    if args.mode == "engine":
        engine = _build_engine(args)
        asyncio.run(engine.run())
        return

    if args.mode == "dashboard":
        app = create_app(DashboardSettings(db_path=args.state_db, data_root=args.root.parent))
        uvicorn.run(app, host=args.host, port=args.port)
        return

    async def run_all() -> None:
        engine = _build_engine(args)
        app = create_app(DashboardSettings(db_path=args.state_db, data_root=args.root.parent))
        config = uvicorn.Config(app=app, host=args.host, port=args.port, log_level="info")
        server = uvicorn.Server(config)
        await asyncio.gather(engine.run(), server.serve())

    asyncio.run(run_all())


if __name__ == "__main__":
    main()
