"""Dev-time audio clip generator for bundled offline playback (uses gTTS)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from gtts import gTTS

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.content import clip_key, load_content


def collect_strings(bundle: dict, langs: list[str]) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    ui = bundle["ui"]["ui"]
    sum_cfg = bundle["ui"]["summary"]

    for lang in langs:
        for key in ("say_again", "clarify", "moving_on", "thinking_prompt", "done_message"):
            items.append((lang, ui[key][lang]))
        for fb in ui["feedback"].values():
            items.append((lang, fb[lang]))
        for n in range(8):
            items.append((lang, sum_cfg["days_practised"][lang].format(n=n)))
        for lvl in range(6):
            items.append((lang, sum_cfg["level_explain"][str(lvl)][lang]))
        items.append((lang, sum_cfg["closing"][lang]))

        for topic in bundle["topics"].values():
            t_title = topic["title"][lang]
            for lvl in range(6):
                items.append((lang, sum_cfg["topic_level"][lang].format(topic=t_title, level=lvl)))
            for d in topic.get("diagnostic", []):
                items.append((lang, d["q"][lang]))
                for m in d.get("misconceptions", []):
                    items.append((lang, m["counter"]["q"][lang]))
            for sub in topic.get("subskills", []):
                items.append((lang, sub["teach"]["q"][lang]))
                for m in sub["teach"].get("misconceptions", []):
                    items.append((lang, m["counter"]["q"][lang]))
                for h in sub["teach"].get("hints", {}).values():
                    items.append((lang, h[lang]))
                items.append((lang, sub["transfer"]["q"][lang]))
                for m in sub["transfer"].get("misconceptions", []):
                    items.append((lang, m["counter"]["q"][lang]))
            items.append((lang, topic["wrap"]["q"][lang]))
            items.append((lang, topic["wrap"]["nudge"][lang]))

    seen: set[tuple[str, str]] = set()
    uniq: list[tuple[str, str]] = []
    for pair in items:
        if pair not in seen and pair[1].strip():
            seen.add(pair)
            uniq.append(pair)
    return uniq


def synthesize_all(langs: list[str]) -> None:
    content_dir = ROOT / "content"
    bundle = load_content(content_dir)
    audio_root = content_dir / "audio"
    manifest_path = audio_root / "manifest.json"
    manifest: dict[str, dict[str, str]] = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    pairs = collect_strings(bundle, langs)
    print(f"Synthesizing {len(pairs)} audio clips for {langs}...")
    for lang, text in pairs:
        key = clip_key(lang, text)
        rel = f"{lang}/{key}.mp3"
        out_file = audio_root / rel
        out_file.parent.mkdir(parents=True, exist_ok=True)
        text_sha1 = hashlib.sha1(text.encode("utf-8")).hexdigest()
        if key in manifest and manifest[key].get("text_sha1") == text_sha1 and out_file.exists():
            continue
        tts = gTTS(text=text, lang=lang, tld="co.in" if lang == "en" else "com")
        tts.save(str(out_file))
        manifest[key] = {"path": rel, "text_sha1": text_sha1, "lang": lang}

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    total_bytes = sum(p.stat().st_size for p in audio_root.rglob("*.mp3"))
    print(f"Done. Manifest entries: {len(manifest)} | Total MP3 size: {total_bytes / (1024 * 1024):.2f} MB")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--langs", nargs="+", default=["en", "ta", "hi", "kn"], choices=["en", "ta", "hi", "kn"])
    args = parser.parse_args()
    synthesize_all(args.langs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
