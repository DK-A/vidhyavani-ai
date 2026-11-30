"""SQLite store tests: zero PII schema, IST streak calculation, summary."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from backend.content import load_content
from backend.store import IST, Store

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = load_content(ROOT / "content")


def test_schema_has_no_pii_columns(tmp_path: Path):
    store = Store(tmp_path / "vv.db")
    forbidden = {"name", "phone", "mobile", "email", "audio", "transcript", "utterance"}
    with store._conn() as c:
        tables = [
            r[0]
            for r in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        ]
        for tbl in tables:
            cols = {r[1].lower() for r in c.execute(f"PRAGMA table_info({tbl})").fetchall()}
            assert not (cols & forbidden), f"PII column(s) found in {tbl}: {cols & forbidden}"


def test_streak_consecutive_days_and_gap(tmp_path: Path):
    store = Store(tmp_path / "vv.db")
    store.ensure_device("d1")
    now = datetime.now(IST)
    with store._conn() as c:
        for offset in (0, 1, 2):
            ts = (now - timedelta(days=offset)).isoformat()
            c.execute(
                "INSERT INTO sprints (device_id, topic_id, started, completed) VALUES (?, ?, ?, 1)",
                ("d1", "circuits_parallel", ts),
            )
    assert store.get_streak("d1") == 3
    assert store.get_days_practised_last_7("d1") == 3

    # Gap breaks streak
    store.ensure_device("d2")
    with store._conn() as c:
        for offset in (0, 2):
            ts = (now - timedelta(days=offset)).isoformat()
            c.execute(
                "INSERT INTO sprints (device_id, topic_id, started, completed) VALUES (?, ?, ?, 1)",
                ("d2", "circuits_parallel", ts),
            )
    assert store.get_streak("d2") == 1
    assert store.get_days_practised_last_7("d2") == 2


def test_topic_levels_floor_mean(tmp_path: Path):
    store = Store(tmp_path / "vv.db")
    store.set_level("d3", "circuits_parallel", "series_break", 4)
    store.set_level("d3", "circuits_parallel", "parallel_independence", 5)
    lvls = store.get_topic_levels("d3", BUNDLE["topics"])
    assert lvls["circuits_parallel"] == 4
