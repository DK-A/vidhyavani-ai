"""Measure real inference timings and ablation metrics for README & plots."""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path

os.environ["VV_DEV_SHOW_UNSIGNED"] = "1"
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
import yaml

from backend.content import load_content
from backend.llm import explore_socratic_reply
from backend.main import app
from backend.matcher import classify, norm, tokens


def main() -> None:
    bundle = load_content(ROOT / "content")
    nm_cases = yaml.safe_load((ROOT / "tests" / "near_miss.yaml").read_text(encoding="utf-8"))["near_misses"]
    sub = next(s for s in bundle["topics"]["circuits_parallel"]["subskills"] if s["id"] == "parallel_independence")
    probe = sub["teach"]

    # Ablation 1: Naive keyword overlap (without negation/self-correction) vs Full matcher.classify()
    naive_safe = 0
    full_safe = 0
    pos_tokens = set()
    for p in probe.get("correct", []):
        for alt in p.get("alts", []):
            pos_tokens.update(tokens(norm(alt)))

    for utt in nm_cases:
        # Naive: marks correct if >=2 positive tokens appear
        utt_toks = set(tokens(norm(utt)))
        if len(utt_toks & pos_tokens) < 2:
            naive_safe += 1
        # Full: negation-aware + self-correction
        verdict, _ = classify(utt, probe)
        if verdict != "correct":
            full_safe += 1

    # Inference timings (ms)
    def time_fn(fn, n: int = 20) -> float:
        ts = []
        for _ in range(n):
            t0 = time.perf_counter()
            fn()
            ts.append((time.perf_counter() - t0) * 1000.0)
        return round(statistics.median(ts), 2)

    t_matcher = time_fn(lambda: classify("each bulb has its own wire to the battery", probe), n=50)
    t_explore_curated = time_fn(lambda: explore_socratic_reply("Why is the sky blue?", "en", "Class 8", 0), n=20)
    t_explore_greeting = time_fn(lambda: explore_socratic_reply("hello", "en", "Class 8", 0), n=20)

    client = TestClient(app)
    t_wiki_start = time.perf_counter()
    client.post("/api/explore", json={"utterance": "What is a black hole?", "lang": "en", "grade": "Class 8", "step_idx": 0})
    t_explore_wiki = round((time.perf_counter() - t_wiki_start) * 1000.0, 2)

    # Cached TTS timing
    client.get("/api/tts?lang=en&text=Hello%20student")
    t_tts_cached = time_fn(lambda: client.get("/api/tts?lang=en&text=Hello%20student"), n=10)

    out = {
        "ablation": {
            "total_near_miss": len(nm_cases),
            "naive_keyword_safe": naive_safe,
            "naive_keyword_pct": round(100.0 * naive_safe / len(nm_cases), 1),
            "full_matcher_safe": full_safe,
            "full_matcher_pct": round(100.0 * full_safe / len(nm_cases), 1),
        },
        "inference_ms": {
            "matcher_classify_ms": t_matcher,
            "explore_greeting_ms": t_explore_greeting,
            "explore_curated_ms": t_explore_curated,
            "explore_wikipedia_ms": t_explore_wiki,
            "tts_cached_ms": t_tts_cached,
        },
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
