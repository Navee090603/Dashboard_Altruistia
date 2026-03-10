from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from monitoring_dashboard.app import create_app
from monitoring_dashboard.services import DashboardSettings
from monitoring_engine.state_store import StateStore


def test_dashboard_lobs_and_search(tmp_path: Path) -> None:
    db = tmp_path / "state.db"
    store = StateStore(db)
    store.upsert_file("altruistia", "STEP_1", "C_file.txt", datetime(2024, 1, 1, 0, 0, 0), 100)

    app = create_app(DashboardSettings(db_path=db, data_root=tmp_path))
    client = TestClient(app)

    lobs = client.get("/api/lobs")
    assert lobs.status_code == 200
    assert "altruistia" in lobs.json()

    search = client.get("/api/search", params={"q": "C_file"})
    assert search.status_code == 200
    assert any(row["file_name"] == "C_file.txt" for row in search.json())


def test_lob_snapshot_endpoint(tmp_path: Path) -> None:
    db = tmp_path / "state.db"
    store = StateStore(db)
    now = datetime(2024, 1, 1, 0, 0, 0)
    store.upsert_file("altruistia", "STEP_4", "done.edi", now, 42)

    app = create_app(DashboardSettings(db_path=db, data_root=tmp_path))
    client = TestClient(app)

    resp = client.get("/api/lob/altruistia/snapshot")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["mail_sent"] is True
    assert payload["lob"] == "altruistia"
