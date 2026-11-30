"""SQLite persistence for VidhyaVani AI (zero PII: anonymous device_id only)."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30))


def ist_today() -> str:
    return datetime.now(IST).date().isoformat()


def ist_yesterday() -> str:
    return (datetime.now(IST).date() - timedelta(days=1)).isoformat()


class Store:
    def __init__(self, db_path: Path):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._conn() as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS devices (
                    device_id TEXT PRIMARY KEY,
                    created TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS mastery (
                    device_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    sub_id TEXT NOT NULL,
                    level INTEGER NOT NULL CHECK (level BETWEEN 0 AND 5),
                    updated TEXT NOT NULL,
                    PRIMARY KEY (device_id, topic_id, sub_id)
                );
                CREATE TABLE IF NOT EXISTS sprints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    started TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0,
                    wrap_full INTEGER NOT NULL DEFAULT 0,
                    hints_used INTEGER NOT NULL DEFAULT 0,
                    thinking_points INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS reviews (
                    device_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    sub_id TEXT NOT NULL,
                    box INTEGER NOT NULL DEFAULT 0,
                    due TEXT NOT NULL,
                    PRIMARY KEY (device_id, topic_id, sub_id)
                );
                """
            )

    def ensure_device(self, device_id: str) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT OR IGNORE INTO devices (device_id, created) VALUES (?, ?)",
                (device_id, datetime.now(IST).isoformat()),
            )

    def get_levels(self, device_id: str, topic_id: str, sub_ids: list[str]) -> dict[str, int]:
        levels = {sid: 0 for sid in sub_ids}
        with self._conn() as c:
            rows = c.execute(
                "SELECT sub_id, level FROM mastery WHERE device_id=? AND topic_id=?",
                (device_id, topic_id),
            ).fetchall()
        for r in rows:
            if r["sub_id"] in levels:
                levels[r["sub_id"]] = int(r["level"])
        return levels

    def set_level(self, device_id: str, topic_id: str, sub_id: str, level: int) -> None:
        lvl = max(0, min(5, int(level)))
        with self._conn() as c:
            c.execute(
                """
                INSERT INTO mastery (device_id, topic_id, sub_id, level, updated)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(device_id, topic_id, sub_id)
                DO UPDATE SET level=excluded.level, updated=excluded.updated
                """,
                (device_id, topic_id, sub_id, lvl, datetime.now(IST).isoformat()),
            )

    def record_sprint_start(self, device_id: str, topic_id: str) -> int:
        self.ensure_device(device_id)
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO sprints (device_id, topic_id, started, completed, wrap_full, hints_used, thinking_points) "
                "VALUES (?, ?, ?, 0, 0, 0, 0)",
                (device_id, topic_id, datetime.now(IST).isoformat()),
            )
            return int(cur.lastrowid)

    def record_sprint_done(
        self,
        sprint_id: int,
        wrap_full: bool,
        hints_used: int,
        thinking_points: int,
    ) -> None:
        with self._conn() as c:
            c.execute(
                "UPDATE sprints SET completed=1, wrap_full=?, hints_used=?, thinking_points=? WHERE id=?",
                (1 if wrap_full else 0, hints_used, thinking_points, sprint_id),
            )

    def schedule_reviews(self, device_id: str, topic_id: str, levels: dict[str, int]) -> None:
        intervals = [1, 3, 7]
        today = datetime.now(IST).date()
        with self._conn() as c:
            for sid, lvl in levels.items():
                if lvl >= 3:
                    row = c.execute(
                        "SELECT box FROM reviews WHERE device_id=? AND topic_id=? AND sub_id=?",
                        (device_id, topic_id, sid),
                    ).fetchone()
                    box = int(row["box"]) if row else 0
                    due = (today + timedelta(days=intervals[min(box, 2)])).isoformat()
                    c.execute(
                        """
                        INSERT INTO reviews (device_id, topic_id, sub_id, box, due)
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(device_id, topic_id, sub_id)
                        DO UPDATE SET due=excluded.due
                        """,
                        (device_id, topic_id, sid, box, due),
                    )

    def completed_today(self, device_id: str) -> int:
        today = ist_today()
        with self._conn() as c:
            rows = c.execute(
                "SELECT started FROM sprints WHERE device_id=? AND completed=1",
                (device_id,),
            ).fetchall()
        return sum(1 for r in rows if r["started"][:10] == today)

    def _completed_days(self, device_id: str) -> set[str]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT started FROM sprints WHERE device_id=? AND completed=1",
                (device_id,),
            ).fetchall()
        return {r["started"][:10] for r in rows if r["started"]}

    def get_streak(self, device_id: str) -> int:
        days = self._completed_days(device_id)
        if not days:
            return 0
        today = datetime.now(IST).date()
        cur = today if today.isoformat() in days else (today - timedelta(days=1))
        if cur.isoformat() not in days:
            return 0
        streak = 0
        while cur.isoformat() in days:
            streak += 1
            cur -= timedelta(days=1)
        return streak

    def get_days_practised_last_7(self, device_id: str) -> int:
        days = self._completed_days(device_id)
        today = datetime.now(IST).date()
        window = {(today - timedelta(days=i)).isoformat() for i in range(7)}
        return len(days & window)

    def get_topic_levels(self, device_id: str, topics: dict[str, Any]) -> dict[str, int]:
        out: dict[str, int] = {}
        for tid, topic in topics.items():
            sub_ids = [s["id"] for s in topic.get("subskills", [])]
            if not sub_ids:
                out[tid] = 0
                continue
            lvls = self.get_levels(device_id, tid, sub_ids)
            out[tid] = int(sum(lvls.values()) // len(sub_ids))
        return out
