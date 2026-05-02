from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
SECTIONS_DIR = DATA_DIR / "sections"
LEGACY_ITEMS_PATH = DATA_DIR / "items.json"


SECTION_FILES = [
    SECTIONS_DIR / "artifacts.json",
    SECTIONS_DIR / "trinkets.json",
    SECTIONS_DIR / "transformations.json",
]


def is_empty_list_marker(line: str) -> bool:
    value = " ".join(line.split())
    return value in {"-", "-.", "- .", "•", "•.", "• ."}


def clean_text(value: str) -> str:
    lines = [line for line in value.splitlines() if not is_empty_list_marker(line)]
    return "\n".join(lines).strip()


def clean_item(item: dict[str, Any]) -> None:
    if isinstance(item.get("description"), str):
        item["description"] = clean_text(item["description"])
    if isinstance(item.get("summary"), str):
        item["summary"] = clean_text(item["summary"])
    details = item.get("details")
    if isinstance(details, dict):
        for key, value in list(details.items()):
            if isinstance(value, str):
                details[key] = clean_text(value)


def load_json(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def write_json(path: Path, data: list[dict[str, Any]]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    all_items: list[dict[str, Any]] = []
    changed = 0
    for path in SECTION_FILES:
        items = load_json(path)
        before = json.dumps(items, ensure_ascii=False, sort_keys=True)
        for item in items:
            clean_item(item)
        after = json.dumps(items, ensure_ascii=False, sort_keys=True)
        if before != after:
            changed += 1
            write_json(path, items)
        all_items.extend(items)
    write_json(LEGACY_ITEMS_PATH, all_items)
    print(f"cleaned section files: {changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
