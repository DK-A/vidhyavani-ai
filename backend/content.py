"""Safe YAML content loader that disables YAML 1.1 yes/no/on/off boolean coercion."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


class StrictBoolLoader(yaml.SafeLoader):
    """YAML loader that treats only true/false as booleans, keeping yes/no/on/off as strings."""


# Remove YAML 1.1 implicit bool resolvers and restrict strictly to true/false
for ch, resolvers in list(StrictBoolLoader.yaml_implicit_resolvers.items()):
    StrictBoolLoader.yaml_implicit_resolvers[ch] = [
        (tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:bool"
    ]
StrictBoolLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    yaml.resolver.Resolver.yaml_implicit_resolvers["t"][0][1]
    if False
    else __import__("re").compile(r"^(?:true|false|True|False)$"),
    list("tTfF"),
)


def load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML file using StrictBoolLoader."""
    with path.open("r", encoding="utf-8") as f:
        data = yaml.load(f, Loader=StrictBoolLoader)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping at root")
    return data


def _validate_pattern_strings(pat: Any, ctx: str) -> None:
    if isinstance(pat, dict):
        if "phrase" in pat:
            for item in pat["phrase"]:
                if not isinstance(item, str):
                    raise ValueError(f"{ctx}: phrase token {item!r} must be str, got {type(item).__name__}")
        if "all" in pat:
            for group in pat["all"]:
                for alt in group:
                    if not isinstance(alt, str):
                        raise ValueError(f"{ctx}: alternative {alt!r} must be str, got {type(alt).__name__}")


def validate_probe_strings(probe: dict[str, Any], ctx: str) -> None:
    """Fail if any exact/fuzzy/pattern alternative was parsed as a non-string (e.g. boolean)."""
    for field in ("exact", "fuzzy_terms"):
        for item in probe.get(field, []):
            if not isinstance(item, str):
                raise ValueError(f"{ctx}.{field}: {item!r} must be str, got {type(item).__name__}")
    for p in probe.get("correct", []):
        _validate_pattern_strings(p, f"{ctx}.correct")
    for m in probe.get("misconceptions", []):
        for p in m.get("patterns", []):
            _validate_pattern_strings(p, f"{ctx}.misconceptions.{m.get('id')}")
        if "counter" in m:
            validate_probe_strings(m["counter"], f"{ctx}.misconceptions.{m.get('id')}.counter")


def clip_key(lang: str, text: str) -> str:
    """Return deterministic 16-char hex clip key for (lang, text)."""
    return hashlib.sha1(f"{lang}|{text}".encode("utf-8")).hexdigest()[:16]


def load_content(content_dir: Path) -> dict[str, Any]:
    """Load ui.yaml, all topics/*.yaml, and audio/manifest.json."""
    ui = load_yaml(content_dir / "ui.yaml")
    topics: dict[str, dict[str, Any]] = {}
    topics_dir = content_dir / "topics"
    if topics_dir.exists():
        for p in sorted(topics_dir.glob("*.yaml")):
            t = load_yaml(p)
            tid = t["id"]
            for i, d in enumerate(t.get("diagnostic", [])):
                validate_probe_strings(d, f"{tid}.diagnostic[{i}]")
            for sub in t.get("subskills", []):
                validate_probe_strings(sub["teach"], f"{tid}.{sub['id']}.teach")
                validate_probe_strings(sub["transfer"], f"{tid}.{sub['id']}.transfer")
            topics[tid] = t

    manifest_path = content_dir / "audio" / "manifest.json"
    manifest: dict[str, Any] = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    return {"ui": ui, "topics": topics, "manifest": manifest}
