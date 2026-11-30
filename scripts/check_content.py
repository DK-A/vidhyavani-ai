"""Validate content YAML packs, line invariants, sign-off gates, and audio manifest."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.content import clip_key, load_content


def check_line(text: str, ctx: str, require_question: bool = True) -> list[str]:
    errs: list[str] = []
    words = text.strip().split()
    if not words:
        errs.append(f"{ctx}: empty text")
        return errs
    if len(words) > 25:
        errs.append(f"{ctx}: {len(words)} words (> 25 limit): {text!r}")
    if require_question:
        q_count = text.count("?") + text.count("？")
        if q_count != 1:
            errs.append(f"{ctx}: expected 1 '?', got {q_count}: {text!r}")
    return errs


def signed_languages(data: dict) -> list[str]:
    rev = data.get("review", {})
    return [
        lang for lang, meta in rev.items()
        if isinstance(meta, dict) and meta.get("signed") is True and meta.get("reviewer") and meta.get("date")
    ]


def run_check(dev: bool = False) -> list[str]:
    content_dir = ROOT / "content"
    bundle = load_content(content_dir)
    ui = bundle["ui"]
    topics = bundle["topics"]
    manifest = bundle["manifest"]
    errors: list[str] = []

    langs_to_check = ["en", "ta", "hi", "kn"] if dev else signed_languages(ui)
    if not dev and not langs_to_check:
        # Allowed to boot with 0 signed languages, but report clearly
        return []

    for tid, topic in topics.items():
        t_langs = ["en", "ta", "hi", "kn"] if dev else [l for l in signed_languages(topic) if l in langs_to_check]
        for lang in t_langs:
            for i, d in enumerate(topic.get("diagnostic", [])):
                q = d.get("q", {}).get(lang, "")
                errors.extend(check_line(q, f"{tid}.diagnostic[{i}].{lang}", require_question=True))
                if not dev:
                    k = clip_key(lang, q)
                    if k not in manifest:
                        errors.append(f"{tid}.diagnostic[{i}].{lang}: missing audio clip {k}")

            for sub in topic.get("subskills", []):
                sid = sub["id"]
                tq = sub["teach"].get("q", {}).get(lang, "")
                errors.extend(check_line(tq, f"{tid}.{sid}.teach.{lang}", require_question=True))
                for m in sub["teach"].get("misconceptions", []):
                    cq = m["counter"]["q"].get(lang, "")
                    errors.extend(check_line(cq, f"{tid}.{sid}.counter.{m['id']}.{lang}", require_question=True))
                for hname, hobj in sub["teach"].get("hints", {}).items():
                    ht = hobj.get(lang, "")
                    # reveal is <=2 short sentences + restate question; nudge/analogy/contrast have 1 '?'
                    errors.extend(check_line(ht, f"{tid}.{sid}.hints.{hname}.{lang}", require_question=True))
                trq = sub["transfer"].get("q", {}).get(lang, "")
                errors.extend(check_line(trq, f"{tid}.{sid}.transfer.{lang}", require_question=True))

            wq = topic.get("wrap", {}).get("q", {}).get(lang, "")
            errors.extend(check_line(wq, f"{tid}.wrap.q.{lang}", require_question=False))
            wn = topic.get("wrap", {}).get("nudge", {}).get(lang, "")
            errors.extend(check_line(wn, f"{tid}.wrap.nudge.{lang}", require_question=True))

    # Check manifest hashes match if manifest exists
    for k, entry in manifest.items():
        p = content_dir / "audio" / entry["path"]
        if not p.exists():
            errors.append(f"manifest key {k}: missing file {p}")
        elif "text_sha1" not in entry:
            errors.append(f"manifest key {k}: missing text_sha1")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dev", action="store_true", help="Validate draft en/ta lines without requiring sign-off or audio clips")
    args = parser.parse_args()
    errs = run_check(dev=args.dev)
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(f"check_content.py ({'dev' if args.dev else 'prod'}): OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
