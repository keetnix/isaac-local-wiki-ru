from __future__ import annotations

import json
import mimetypes
import sys
import time
import urllib.error
import urllib.request
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image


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
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: list[dict[str, Any]]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def extension_from_response(url: str, content_type: str) -> str:
    guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
    if guessed in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        return ".jpg" if guessed == ".jpeg" else guessed
    lowered = url.lower()
    for extension in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
        if extension in lowered:
            return ".jpg" if extension == ".jpeg" else extension
    return ".png"


def extension_from_bytes(payload: bytes, fallback_url: str, fallback_content_type: str) -> str:
    if payload.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if payload.startswith(b"GIF87a") or payload.startswith(b"GIF89a"):
        return ".gif"
    if payload.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if payload.startswith(b"RIFF") and payload[8:12] == b"WEBP":
        return ".webp"
    return extension_from_response(fallback_url, fallback_content_type)


def download(url: str) -> tuple[bytes, str]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0 Safari/537.36"
            ),
            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
        return payload, extension_from_bytes(payload, url, response.headers.get("Content-Type", ""))


def normalize_for_tk(payload: bytes, extension: str) -> tuple[bytes, str]:
    if extension in {".png", ".gif"}:
        return payload, extension
    image = Image.open(BytesIO(payload))
    if image.mode not in {"RGB", "RGBA"}:
        image = image.convert("RGBA")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue(), ".png"


def image_stem(item: dict[str, Any]) -> str:
    item_id = str(item.get("id", "")).strip() or str(item.get("name_en") or item.get("name_ru"))
    return "".join(char if char.isalnum() else "_" for char in item_id).strip("_") or "image"


def download_item_image(item: dict[str, Any], url_field: str, local_field: str, suffix: str, force: bool) -> str:
    url = str(item.get(url_field, "")).strip()
    if not url:
        return "skipped"
    existing = str(item.get(local_field, "")).strip()
    if not force and existing and (ROOT_DIR / existing).exists():
        return "skipped"
    payload, extension = download(url)
    payload, extension = normalize_for_tk(payload, extension)
    section = str(item.get("section", "images"))
    target_dir = IMAGES_DIR / section
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{image_stem(item)}{suffix}{extension}"
    target.write_bytes(payload)
    item[local_field] = target.relative_to(ROOT_DIR).as_posix()
    return "downloaded"


def download_section(path: Path, force: bool) -> tuple[int, int, int]:
    items = load_json(path)
    downloaded = 0
    skipped = 0
    failed = 0

    for index, item in enumerate(items, start=1):
        section = str(item.get("section", path.stem))
        try:
            for url_field, local_field, suffix in (
                ("image_url", "local_image", ""),
                ("example_image_url", "local_example_image", "_example"),
            ):
                result = download_item_image(item, url_field, local_field, suffix, force)
                if result == "downloaded":
                    downloaded += 1
                else:
                    skipped += 1
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            failed += 1
            print(f"fail: {section} #{item.get('id')} {item.get('name_ru')}: {error}", file=sys.stderr)
            continue

        if index == 1 or index % 50 == 0 or index == len(items):
            print(f"{path.stem}: {index}/{len(items)} downloaded={downloaded} skipped={skipped} failed={failed}")
        time.sleep(0.03)

    write_json(path, items)
    return downloaded, skipped, failed


def refresh_legacy_items() -> None:
    all_items: list[dict[str, Any]] = []
    for path in SECTION_FILES:
        all_items.extend(load_json(path))
    if all_items:
        write_json(LEGACY_ITEMS_PATH, all_items)


def main() -> int:
    total_downloaded = 0
    total_skipped = 0
    total_failed = 0
    force = "--force" in sys.argv
    section_files = [SECTIONS_DIR / "rooms.json"] if "--rooms-only" in sys.argv else SECTION_FILES
    for path in section_files:
        downloaded, skipped, failed = download_section(path, force)
        total_downloaded += downloaded
        total_skipped += skipped
        total_failed += failed

    refresh_legacy_items()
    print(f"done: downloaded={total_downloaded} skipped={total_skipped} failed={total_failed}")
    return 1 if total_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
