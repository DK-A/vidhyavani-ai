"""Deterministic mastery transition table & invariant tests (rows 1-17)."""

from __future__ import annotations

from pathlib import Path

from backend.content import load_content
from backend.engine import TutorEngine, assert_valid_line
from backend.store import Store

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = load_content(ROOT / "content")


def _new_engine(tmp_path: Path) -> TutorEngine:
    store = Store(tmp_path / "test.db")
    return TutorEngine(BUNDLE, store)


def test_row_1_to_4_diagnostic_and_skip_teach(tmp_path: Path):
    eng = _new_engine(tmp_path)
    res = eng.start_session("dev1", "circuits_parallel", "en")
    assert res["map"] == {"series_break": 0, "parallel_independence": 0}
    sid = res["session_id"]

    # Row 2: Diagnostic unclear -> L = max(L, 1)
    r1 = eng.step(sid, "something happens", confidence=0.9)
    assert r1["map"]["series_break"] == 1
    assert_valid_line(r1["say"]["text"])

    # Row 4: Diagnostic correct -> L = max(L, 4), teach skipped for parallel_independence
    r2 = eng.step(sid, "each bulb has its own separate path", confidence=0.9)
    assert r2["map"]["parallel_independence"] == 4
    # Should enter TEACH on series_break (level 1 < 4)
    assert r2["phase"] == "TEACH"


def test_row_3_diagnostic_misconception(tmp_path: Path):
    eng = _new_engine(tmp_path)
    res = eng.start_session("dev2", "circuits_parallel", "en")
    sid = res["session_id"]
    eng.step(sid, "other bulb stays on", confidence=0.9)
    r2 = eng.step(sid, "first bulb uses all the current", confidence=0.9)
    assert r2["map"]["series_break"] == 1
    assert r2["map"]["parallel_independence"] == 1


def test_row_5_6_7_8_9_10_11_12_teach_and_wrap_invariant(tmp_path: Path):
    eng = _new_engine(tmp_path)
    res = eng.start_session("dev3", "circuits_parallel", "en")
    sid = res["session_id"]

    # Diagnostic both unclear -> both at level 1 -> TEACH series_break
    eng.step(sid, "hmm maybe", confidence=0.9)
    r = eng.step(sid, "not sure", confidence=0.9)
    assert r["phase"] == "TEACH"

    # Row 12: Low confidence noise (0 < c < 0.35) -> say_again, no hint, no mastery change
    rn = eng.step(sid, "random", confidence=0.2)
    assert rn["verdict"] == "noise"
    assert rn["hint_level"] == 0
    assert rn["map"]["series_break"] == 1

    # Row 12b: confidence 0 or None = unknown, NOT noise
    ru = eng.step(sid, "idk", confidence=0.0)
    assert ru["verdict"] == "unclear"
    assert ru["hint_level"] == 1  # nudge shown

    # Row 6: correct after 1 hint -> L = 3
    rc = eng.step(sid, "bulb B goes off", confidence=None)
    assert rc["verdict"] == "correct"
    assert rc["map"]["series_break"] == 3

    # Now in TEACH parallel_independence (level 1)
    # Row 9: misconception -> L = min(L, 2) -> stays 1, counter armed
    rm = eng.step(sid, "first bulb uses all the current", confidence=0.9)
    assert rm["verdict"] == "misconception:used_up"
    assert rm["map"]["parallel_independence"] == 1

    # Row 10: counter answered correctly -> no level change, nudge shown (hint 1)
    rcnt = eng.step(sid, "no it cannot block B", confidence=0.9)
    assert rcnt["verdict"] == "correct"
    assert rcnt["hint_level"] == 1
    assert rcnt["map"]["parallel_independence"] == 1

    # Hints 2, 3, 4 (reveal)
    eng.step(sid, "i am not sure", confidence=0.9)  # hint 2 analogy
    eng.step(sid, "i do not know", confidence=0.9)  # hint 3 contrast
    rev = eng.step(sid, "still unclear to me", confidence=0.9)  # hint 4 reveal
    assert rev["hint_level"] == 4

    # Row 8: reveal shown, no correct restate -> advance without level change
    adv = eng.step(sid, "still confused", confidence=0.9)
    assert adv["phase"] == "TRANSFER"
    assert adv["map"]["parallel_independence"] == 1

    # Row 13: Transfer correct, 0 hints -> L = 5 (only path to 5)
    tr1 = eng.step(sid, "they are in a series loop", confidence=0.9)
    assert tr1["map"]["series_break"] == 5

    # Row 14: Transfer unclear -> no level change, advance to WRAP
    tr2 = eng.step(sid, "i do not know", confidence=0.9)
    assert tr2["phase"] == "WRAP"
    assert tr2["map"]["parallel_independence"] == 1

    # Row 15: WRAP invariant — mastery snapshot MUST equal mastery after WRAP
    before_wrap = dict(tr2["map"])
    wrap_res = eng.step(sid, "series has one path and parallel has separate paths so bulbs glow if one breaks", confidence=0.9)
    assert wrap_res["phase"] == "DONE"
    assert wrap_res["completed"] is True
    assert wrap_res["map"] == before_wrap


def test_row_16_and_17_not_sure_and_replace_last(tmp_path: Path):
    eng = _new_engine(tmp_path)
    res = eng.start_session("dev4", "circuits_parallel", "en")
    sid = res["session_id"]

    # Row 16: not_sure in diagnostic -> unclear (level 1)
    r1 = eng.step(sid, "", source="not_sure")
    assert r1["map"]["series_break"] == 1

    # Row 17: replace_last restores state before grading corrected text
    r2 = eng.step(sid, "the other bulb stops and goes off", confidence=0.9, replace_last=True)
    assert r2["map"]["series_break"] == 4


def test_level_5_unreachable_without_transfer(tmp_path: Path):
    eng = _new_engine(tmp_path)
    res = eng.start_session("dev5", "circuits_parallel", "en")
    sid = res["session_id"]
    eng.step(sid, "other bulb goes off", confidence=0.9)
    r = eng.step(sid, "each bulb has separate path", confidence=0.9)
    assert r["phase"] == "TRANSFER"
    assert r["map"]["series_break"] == 4
    assert r["map"]["parallel_independence"] == 4
    assert 5 not in r["map"].values()
