"""Export/import CSV review sheet for human native-speaker sign-off."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.content import load_yaml


def _iter_bilingual_lines(obj, prefix: str):
    if isinstance(obj, dict):
        if "en" in obj and "ta" in obj and isinstance(obj["en"], str) and isinstance(obj["ta"], str):
            yield prefix, obj
            return
        for k, v in obj.items():
            if k == "review":
                continue
            yield from _iter_bilingual_lines(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            yield from _iter_bilingual_lines(item, f"{prefix}[{idx}]")


def export_csv(out_path: Path) -> None:
    content_dir = ROOT / "content"
    rows: list[list[str]] = []
    files = [content_dir / "ui.yaml", *sorted((content_dir / "topics").glob("*.yaml"))]
    for fp in files:
        data = load_yaml(fp)
        rel = fp.relative_to(ROOT).as_posix()
        for key, pair in _iter_bilingual_lines(data, rel):
            rows.append([key, pair["en"], pair["ta"], "", ""])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "english", "tamil_draft", "reviewer_fix", "ok"])
        w.writerows(rows)
    print(f"Exported {len(rows)} lines to {out_path}")


def _set_by_id(data: dict, path_expr: str, new_ta: str) -> bool:
    parts = []
    for seg in path_expr.split("."):
        if "[" in seg:
            name, rest = seg.split("[", 1)
            if name:
                parts.append(name)
            parts.append(int(rest.rstrip("]")))
        else:
            parts.append(seg)
    cur = data
    for p in parts:
        cur = cur[p]
    if isinstance(cur, dict) and "ta" in cur:
        cur["ta"] = new_ta
        return True
    return False


def import_csv(csv_path: Path) -> None:
    updates: dict[str, list[tuple[str, str]]] = {}
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            fix = (row.get("reviewer_fix") or "").strip()
            if not fix:
                continue
            full_id = row["id"]
            file_rel, key_path = full_id.split(".", 1)
            # Re-attach .yaml if split on file extension
            if file_rel.endswith("yaml"):
                pass
            else:
                file_rel, key_path = full_id.split(".yaml.", 1)
                file_rel = f"{file_rel}.yaml"
            updates.setdefault(file_rel, []).append((key_path, fix))

    applied = 0
    for rel, items in updates.items():
        fp = ROOT / rel
        data = load_yaml(fp)
        for kp, fix in items:
            if _set_by_id(data, kp, fix):
                applied += 1
        with fp.open("w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)
    print(f"Applied {applied} reviewer fixes (signed flags untouched).")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["export", "import"])
    p.add_argument("--file", default=str(ROOT / "docs" / "review_sheet.csv"))
    args = p.parse_args()
    if args.action == "export":
        export_csv(Path(args.file))
    else:
        import_csv(Path(args.file))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
