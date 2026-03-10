from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from .events import Event


class StateStore:
    def __init__(self, db_path: Path) -> None:
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS file_presence (
                lob TEXT NOT NULL,
                step TEXT NOT NULL,
                file_name TEXT NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                PRIMARY KEY (lob, step, file_name)
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lob TEXT NOT NULL,
                event_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL,
                step TEXT,
                file_name TEXT,
                correlation_id TEXT,
                metadata TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        self.conn.commit()

    def upsert_file(self, lob: str, step: str, file_name: str, seen_at: datetime, size_bytes: int) -> None:
        iso = seen_at.isoformat()
        self.conn.execute(
            """
            INSERT INTO file_presence(lob, step, file_name, first_seen, last_seen, size_bytes)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(lob, step, file_name)
            DO UPDATE SET last_seen=excluded.last_seen, size_bytes=excluded.size_bytes
            """,
            (lob, step, file_name, iso, iso, size_bytes),
        )
        self.conn.commit()

    def remove_file(self, lob: str, step: str, file_name: str) -> None:
        self.conn.execute(
            "DELETE FROM file_presence WHERE lob=? AND step=? AND file_name=?",
            (lob, step, file_name),
        )
        self.conn.commit()

    def files_in_step(self, lob: str, step: str) -> list[tuple[str, datetime, datetime, int]]:
        rows = self.conn.execute(
            "SELECT file_name, first_seen, last_seen, size_bytes FROM file_presence WHERE lob=? AND step=?",
            (lob, step),
        ).fetchall()
        return [(r[0], datetime.fromisoformat(r[1]), datetime.fromisoformat(r[2]), r[3]) for r in rows]

    def all_files(self, lob: str) -> list[tuple[str, str, datetime, datetime, int]]:
        rows = self.conn.execute(
            "SELECT step, file_name, first_seen, last_seen, size_bytes FROM file_presence WHERE lob=?",
            (lob,),
        ).fetchall()
        return [(r[0], r[1], datetime.fromisoformat(r[2]), datetime.fromisoformat(r[3]), r[4]) for r in rows]

    def log_event(self, event: Event) -> None:
        self.conn.execute(
            """
            INSERT INTO events(lob, event_type, severity, message, step, file_name, correlation_id, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.lob,
                event.event_type.value,
                event.severity.value,
                event.message,
                event.step,
                event.file_name,
                event.correlation_id,
                str(event.metadata),
                event.created_at.isoformat(),
            ),
        )
        self.conn.commit()

    def recent_events(self, lob: str | None = None, limit: int = 100) -> list[dict[str, str | None]]:
        if lob:
            rows = self.conn.execute(
                """
                SELECT lob, event_type, severity, message, step, file_name, correlation_id, created_at
                FROM events
                WHERE lob=?
                ORDER BY id DESC
                LIMIT ?
                """,
                (lob, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT lob, event_type, severity, message, step, file_name, correlation_id, created_at
                FROM events
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "lob": r[0],
                "event_type": r[1],
                "severity": r[2],
                "message": r[3],
                "step": r[4],
                "file_name": r[5],
                "correlation_id": r[6],
                "created_at": r[7],
            }
            for r in rows
        ]

    def search(self, query: str, limit: int = 100) -> list[dict[str, str | None]]:
        q = f"%{query.lower()}%"
        rows = self.conn.execute(
            """
            SELECT lob, step, file_name, first_seen, last_seen
            FROM file_presence
            WHERE lower(lob) LIKE ? OR lower(file_name) LIKE ?
            ORDER BY last_seen DESC
            LIMIT ?
            """,
            (q, q, limit),
        ).fetchall()
        return [
            {
                "lob": r[0],
                "step": r[1],
                "file_name": r[2],
                "first_seen": r[3],
                "last_seen": r[4],
            }
            for r in rows
        ]


    def count_events(
        self,
        lob: str,
        event_type: str,
        start: datetime,
        end: datetime,
        *,
        step: str | None = None,
    ) -> int:
        if step:
            row = self.conn.execute(
                """
                SELECT COUNT(*)
                FROM events
                WHERE lob=? AND event_type=? AND created_at>=? AND created_at<? AND step=?
                """,
                (lob, event_type, start.isoformat(), end.isoformat(), step),
            ).fetchone()
        else:
            row = self.conn.execute(
                """
                SELECT COUNT(*)
                FROM events
                WHERE lob=? AND event_type=? AND created_at>=? AND created_at<?
                """,
                (lob, event_type, start.isoformat(), end.isoformat()),
            ).fetchone()
        return int(row[0] if row else 0)

    def count_by_severity(self, lob: str, severity: str, start: datetime, end: datetime) -> int:
        row = self.conn.execute(
            """
            SELECT COUNT(*)
            FROM events
            WHERE lob=? AND severity=? AND created_at>=? AND created_at<?
            """,
            (lob, severity, start.isoformat(), end.isoformat()),
        ).fetchone()
        return int(row[0] if row else 0)
