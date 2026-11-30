"""Matcher unit, negation-sweep, YAML-trap, and near-miss safety tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.content import load_content, load_yaml
from backend.matcher import classify, can_llm_upgrade, norm, tokens

ROOT = Path(__file__).resolve().parent.parent
CONTENT = load_content(ROOT / "content")
CIRCUITS = CONTENT["topics"]["circuits_parallel"]
DIAG_PARALLEL = CIRCUITS["diagnostic"][1]
DIAG_SERIES = CIRCUITS["diagnostic"][0]
TEACH_PARALLEL = CIRCUITS["subskills"][1]["teach"]


def test_self_correction_whole_word_marker():
    assert tokens("series wait parallel") == ["parallel"]
    assert tokens("parallel actually") == ["parallel"]
    # 'waiter' must not trigger 'wait'
    assert tokens("the waiter brought tea") == ["the", "waiter", "brought", "tea"]
    v, _ = classify("series... no wait, parallel", DIAG_PARALLEL)
    assert v == "correct"


def test_fillers_and_stutter_collapse():
    assert tokens("um uh parallel parallel") == ["parallel"]
    v, _ = classify("வந்து அதாவது தனி தனி வழி", DIAG_PARALLEL)
    assert v == "correct"


def test_worked_negated_misconception_example():
    # Must catch used_up misconception and NEVER award correct
    v, mid = classify("Current doesn't flow, the first bulb uses it all.", DIAG_PARALLEL)
    assert v == "misconception"
    assert mid == "used_up"


def test_negated_correct_is_partial_never_correct():
    v, _ = classify("there is no separate path", DIAG_PARALLEL)
    assert v == "partial"
    v2, _ = classify("not parallel", DIAG_PARALLEL)
    assert v2 == "partial"


def test_contradiction_returns_partial():
    v, _ = classify("it has separate path and first bulb uses all current", DIAG_PARALLEL)
    assert v == "partial"


def test_one_word_and_fuzzy_whitelist():
    assert classify("parallel", DIAG_PARALLEL)[0] == "correct"
    assert classify("parallal", DIAG_PARALLEL)[0] == "correct"
    assert classify("தனி", TEACH_PARALLEL)[0] == "correct"
    # Short word must not fuzzy-match
    assert classify("off", DIAG_SERIES)[0] == "correct"
    assert classify("of", DIAG_SERIES)[0] != "correct"


def test_tamil_vowel_folding_and_prefix():
    # பேரலல் / பாரலல் / பெரலல் folded
    assert classify("பேரலல்", DIAG_PARALLEL)[0] == "correct"
    assert classify("தனித்தனி வழி இருக்கு", DIAG_PARALLEL)[0] == "correct"


def test_yaml_boolean_trap_no_off_stay_strings():
    # 'no' and 'off' in circuits.yaml must remain str, never bool
    assert "off" in DIAG_SERIES["exact"]
    assert all(isinstance(x, str) for x in DIAG_SERIES["exact"])
    assert "no" in DIAG_SERIES["misconceptions"][0]["counter"]["exact"]
    assert all(isinstance(x, str) for x in DIAG_SERIES["misconceptions"][0]["counter"]["exact"])


def test_sample_chips_grade_as_expected():
    samples = CIRCUITS["samples"]
    # Sample 0: misconception
    v0, m0 = classify(samples[0]["text"]["en"], DIAG_PARALLEL)
    assert v0 == "misconception" and m0 == "used_up"
    # Sample 1: correct
    v1, _ = classify(samples[1]["text"]["en"], DIAG_PARALLEL)
    assert v1 == "correct"
    # Sample 2: wrong (one wire only)
    v2, m2 = classify(samples[2]["text"]["en"], TEACH_PARALLEL)
    assert v2 == "misconception" and m2 == "one_wire_only"


def test_negation_sweep_never_correct():
    correct_phrases = [
        "each bulb has its own separate path",
        "the other bulbs keep glowing",
        "it is parallel",
        "current splits into branches",
        "தனி வழி உள்ளது",
    ]
    negators = ["not", "never", "nahi", "இல்லை"]
    for phrase in correct_phrases:
        for neg in negators:
            mutated = f"{neg} {phrase}"
            v, _ = classify(mutated, DIAG_PARALLEL)
            assert v != "correct", f"Negation sweep failed on {mutated!r} -> {v}"


def test_near_miss_suite_zero_false_correct():
    data = load_yaml(ROOT / "tests" / "near_miss.yaml")
    items = data["near_misses"]
    assert len(items) >= 40
    false_corrects = []
    for utt in items:
        v, _ = classify(utt, DIAG_PARALLEL)
        if v == "correct":
            false_corrects.append(utt)
    assert not false_corrects, f"False-corrects on near-miss suite: {false_corrects}"


def test_llm_veto_blocks_negation_and_misconception():
    assert can_llm_upgrade("maybe separate wires", DIAG_PARALLEL, "correct") is True
    assert can_llm_upgrade("no separate wires", DIAG_PARALLEL, "correct") is False
    assert can_llm_upgrade("first bulb uses all current", DIAG_PARALLEL, "correct") is False
