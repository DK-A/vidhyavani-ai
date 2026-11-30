"""Content sign-off gate and line invariant tests."""

from __future__ import annotations

from backend.main import available_languages
from scripts.check_content import run_check


def test_content_dev_check_passes():
    errs = run_check(dev=True)
    assert errs == [], f"Content dev check errors: {errs}"


def test_unsigned_languages_hidden_by_default(monkeypatch):
    monkeypatch.setenv("VV_DEV_SHOW_UNSIGNED", "0")
    # Until a human signs review.<lang>.signed=true, available_languages() hides unsigned languages
    assert available_languages() == []
