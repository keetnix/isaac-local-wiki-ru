from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
SECTIONS_DIR = DATA_DIR / "sections"
IMAGES_DIR = DATA_DIR / "images"
LEGACY_ITEMS_PATH = DATA_DIR / "items.json"


SECTION_FILES = [
    SECTIONS_DIR / "artifacts.json",
    SECTIONS_DIR / "trinkets.json",
    SECTIONS_DIR / "transformations.json",
    SECTIONS_DIR / "rooms.json",
]


def load_json(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def write_json(path: Path, data: list[dict[str, Any]]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def repair_section(path: Path) -> list[dict[str, Any]]:
    items = load_json(path)
    for item in items:
        section = str(item.get("section", path.stem))
        item_id = str(item.get("id", "")).strip()
        if not item_id:
            continue
        image_path = IMAGES_DIR / section / f"{item_id}.png"
        if image_path.exists():
            item["local_image"] = image_path.relative_to(ROOT_DIR).as_posix()
        example_path = IMAGES_DIR / section / f"{item_id}_example.png"
        if example_path.exists():
            item["local_example_image"] = example_path.relative_to(ROOT_DIR).as_posix()
    write_json(path, items)
    return items


def main() -> int:
    all_items: list[dict[str, Any]] = []
    for path in SECTION_FILES:
        all_items.extend(repair_section(path))
    write_json(LEGACY_ITEMS_PATH, all_items)
    repaired = sum(1 for item in all_items if item.get("local_image"))
    print(f"repaired local_image: {repaired}/{len(all_items)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
