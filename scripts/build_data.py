from __future__ import annotations

import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
SECTIONS_DIR = DATA_DIR / "sections"
CATALOG_PATH = DATA_DIR / "catalog.json"
LEGACY_ITEMS_PATH = DATA_DIR / "items.json"
BASE_URL = "https://bindingofisaac.fandom.com"


CATALOG: list[dict[str, Any]] = [
    {
        "group": "Предметы",
        "title": "Артефакты / Брелоки",
        "slug": "items",
        "status": "active",
        "sections": ["artifacts", "trinkets"],
        "wiki_url": f"{BASE_URL}/ru/wiki/Артефакты",
        "icon": "✦",
    },
    {
        "group": "Предметы",
        "title": "Подбираемые предметы",
        "slug": "pickups",
        "status": "locked",
        "sections": [],
        "wiki_url": f"{BASE_URL}/ru/wiki/Сердца",
        "icon": "●",
    },
    {
        "group": "Предметы",
        "title": "Таблица артефактов",
        "slug": "artifact-table",
        "status": "locked",
        "sections": [],
        "wiki_url": f"{BASE_URL}/ru/wiki/Таблица_артефактов",
        "icon": "▦",
    },
    {
        "group": "Предметы",
        "title": "Интерактивная таблица",
        "slug": "interactive-table",
        "status": "locked",
        "sections": [],
        "wiki_url": f"{BASE_URL}/ru/wiki/Интерактивная_таблица",
        "icon": "▣",
    },
    {
        "group": "Предметы",
        "title": "Взаимодействия",
        "slug": "synergies",
        "status": "locked",
        "sections": [],
        "wiki_url": f"{BASE_URL}/ru/wiki/Взаимодействия_артефактов",
        "icon": "╱",
    },
    {"group": "Персонажи и враги", "title": "Персонажи", "slug": "characters", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Персонажи", "icon": "♟"},
    {"group": "Персонажи и враги", "title": "Малыши", "slug": "babies", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Малыши", "icon": "•"},
    {"group": "Персонажи и враги", "title": "Спутники", "slug": "familiars", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Спутники", "icon": "♙"},
    {"group": "Персонажи и враги", "title": "Боссы и Мини боссы", "slug": "bosses", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Боссы", "icon": "☠"},
    {"group": "Персонажи и враги", "title": "Монстры", "slug": "monsters", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Монстры", "icon": "◉"},
    {"group": "Окружение", "title": "Этажи и главы", "slug": "floors", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Главы_и_этажи", "icon": "▤"},
    {"group": "Окружение", "title": "Комнаты", "slug": "rooms", "status": "active", "sections": ["rooms"], "wiki_url": f"{BASE_URL}/ru/wiki/Комнаты", "icon": "▥"},
    {"group": "Окружение", "title": "Объекты", "slug": "objects", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Объекты_и_Лавочники", "icon": "▲"},
    {"group": "Окружение", "title": "Автоматы", "slug": "machines", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Автоматы", "icon": "▩"},
    {"group": "Окружение", "title": "Попрошайки", "slug": "beggars", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Попрошайки", "icon": "☻"},
    {"group": "Окружение", "title": "Лавочники", "slug": "shopkeepers", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Лавочники", "icon": "☹"},
    {"group": "Окружение", "title": "Отсылки", "slug": "references", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Отсылки", "icon": "⌁"},
    {"group": "Прогресс", "title": "Достижения", "slug": "achievements", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Достижения", "icon": "◇"},
    {"group": "Прогресс", "title": "Лист достижений", "slug": "completion-marks", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Лист_достижений_персонажа", "icon": "※"},
    {"group": "Прогресс", "title": "Испытания", "slug": "challenges", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Испытания", "icon": "▰"},
    {"group": "Прогресс", "title": "Финальные концовки", "slug": "endings", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Концовки", "icon": "▧"},
    {"group": "Прогресс", "title": "Навигационная карта", "slug": "navigation-map", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Навигационная_карта", "icon": "▨"},
    {"group": "Прогресс", "title": "Файлы сохранения", "slug": "save-files", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Прогресс_файла_сохранения", "icon": "◫"},
    {"group": "Механика", "title": "Превращения", "slug": "transformations", "status": "active", "sections": ["transformations"], "wiki_url": f"{BASE_URL}/ru/wiki/Превращения", "icon": "☽"},
    {"group": "Механика", "title": "Характеристики", "slug": "stats", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Характеристики", "icon": "↔"},
    {"group": "Механика", "title": "Проклятия", "slug": "curses", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Проклятия", "icon": "⌘"},
    {"group": "Механика", "title": "Сиды", "slug": "seeds", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Сиды", "icon": "▱"},
    {"group": "Механика", "title": "Эффекты", "slug": "effects", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Эффекты", "icon": "♦"},
    {"group": "Механика", "title": "Качество / Теги", "slug": "quality-tags", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Качество_артефактов", "icon": "✖"},
    {"group": "Режимы игры", "title": "Режим алчности", "slug": "greed-mode", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Режим_алчности", "icon": "◎"},
    {"group": "Режимы игры", "title": "Сложный режим", "slug": "hard-mode", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Сложный_режим", "icon": "◈"},
    {"group": "Режимы игры", "title": "Кооператив", "slug": "coop", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Кооператив", "icon": "♣"},
    {"group": "Режимы игры", "title": "Ежедневные испытания", "slug": "daily-runs", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Ежедневные_забеги", "icon": "▣"},
    {"group": "Режимы игры", "title": "Победный круг", "slug": "victory-lap", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Победный_круг", "icon": "⚑"},
    {"group": "Режимы игры", "title": "Пере-забег", "slug": "rerun", "status": "locked", "sections": [], "wiki_url": f"{BASE_URL}/ru/wiki/Пере-забег", "icon": "↺"},
]


SOURCES = [
    {
        "section": "artifacts",
        "section_title": "Артефакты",
        "type_label": "Артефакт",
        "page": "Артефакты",
        "wiki_url": f"{BASE_URL}/ru/wiki/Артефакты",
        "parser": "artifacts",
    },
    {
        "section": "trinkets",
        "section_title": "Брелоки",
        "type_label": "Брелок",
        "page": "Брелоки",
        "wiki_url": f"{BASE_URL}/ru/wiki/Брелоки",
        "parser": "trinkets",
    },
]


ROOM_SOURCES: list[dict[str, str]] = [
    {"name_ru": "Комната сокровищ", "name_en": "Treasure Room", "page": "Комната сокровищ", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_сокровищ", "skip_item_pool": "1"},
    {"name_ru": "Магазин", "name_en": "Shop", "page": "Магазин", "wiki_url": f"{BASE_URL}/ru/wiki/Магазин"},
    {"name_ru": "Библиотека", "name_en": "Library", "page": "Библиотека", "wiki_url": f"{BASE_URL}/ru/wiki/Библиотека"},
    {"name_ru": "Игровая комната", "name_en": "Arcade", "page": "Игровая комната", "wiki_url": f"{BASE_URL}/ru/wiki/Игровая_комната"},
    {"name_ru": "Хранилище", "name_en": "Vault", "page": "Хранилище", "wiki_url": f"{BASE_URL}/ru/wiki/Хранилище"},
    {"name_ru": "Комната игральной кости", "name_en": "Dice Room", "page": "Комната игральной кости", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_игральной_кости"},
    {"name_ru": "Планетарий", "name_en": "Planetarium", "page": "Планетарий", "wiki_url": f"{BASE_URL}/ru/wiki/Планетарий"},
    {"name_ru": "Спальня", "name_en": "Bedroom", "page": "Спальня", "wiki_url": f"{BASE_URL}/ru/wiki/Спальня"},
    {"name_ru": "Комната босса", "name_en": "Boss Room", "page": "Комната босса", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_босса"},
    {"name_ru": "Комната мини босса", "name_en": "Mini-Boss Room", "page": "Комната мини босса", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_мини_босса"},
    {"name_ru": "Комната дьявола", "name_en": "Devil Room", "page": "Комната дьявола", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_дьявола"},
    {"name_ru": "Комната ангела", "name_en": "Angel Room", "page": "Комната ангела", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_ангела"},
    {"name_ru": "Секретная комната", "name_en": "Secret Room", "page": "Секретные комнаты", "anchor": "Секретная_комната", "wiki_url": f"{BASE_URL}/ru/wiki/Секретные_комнаты#Секретная_комната"},
    {"name_ru": "Супер секретная комната", "name_en": "Super Secret Room", "page": "Секретные комнаты", "anchor": "Супер_секретная_комната", "wiki_url": f"{BASE_URL}/ru/wiki/Секретные_комнаты#Супер_секретная_комната"},
    {"name_ru": "Ультра секретная комната", "name_en": "Ultra Secret Room", "page": "Секретные комнаты", "anchor": "Ультра_секретная_комната", "wiki_url": f"{BASE_URL}/ru/wiki/Секретные_комнаты#Ультра_секретная_комната"},
    {"name_ru": "Комната испытаний", "name_en": "Challenge Room", "page": "Комната испытаний", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_испытаний"},
    {"name_ru": "Комната испытаний боссами", "name_en": "Boss Challenge Room", "page": "Комната испытаний боссами", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_испытаний_боссами"},
    {"name_ru": "Проклятая комната", "name_en": "Curse Room", "page": "Проклятая комната", "wiki_url": f"{BASE_URL}/ru/wiki/Проклятая_комната"},
    {"name_ru": "Комната жертвоприношений", "name_en": "Sacrifice Room", "page": "Комната жертвоприношений", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_жертвоприношений"},
    {"name_ru": "Я-ОШИБКА", "name_en": "I AM ERROR", "page": "Я-ОШИБКА", "wiki_url": f"{BASE_URL}/ru/wiki/Я-ОШИБКА"},
    {"name_ru": "Ретро сокровищница", "name_en": "Retro Treasure Room", "page": "Ретро сокровищница", "wiki_url": f"{BASE_URL}/ru/wiki/Ретро_сокровищница"},
    {"name_ru": "Чёрный рынок", "name_en": "Black Market", "page": "Чёрный рынок", "wiki_url": f"{BASE_URL}/ru/wiki/Чёрный_рынок"},
    {"name_ru": "Комната вызова", "name_en": "Challenge Room", "page": "Комната вызова", "wiki_url": f"{BASE_URL}/ru/wiki/Комната_вызова"},
    {"name_ru": "Прочие двери", "name_en": "Other Doors", "page": "Прочие двери", "wiki_url": f"{BASE_URL}/ru/wiki/Прочие_двери"},
]


class TransformationBlockParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[dict[str, str]] = []
        self.images: list[str] = []
        self.image_entries: list[dict[str, str]] = []
        self._current_link: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in {"br", "p", "div", "li", "tr"}:
            self.parts.append("\n")
        elif tag in {"td", "th"}:
            self.parts.append(" ")
        elif tag == "a":
            self._current_link = {"href": attrs_dict.get("href") or "", "text": attrs_dict.get("title") or ""}
        elif tag == "img":
            src = attrs_dict.get("data-src") or attrs_dict.get("src") or ""
            if src.startswith("http"):
                src = html.unescape(src)
                self.images.append(src)
                self.image_entries.append(
                    {
                        "src": src,
                        "alt": html.unescape(attrs_dict.get("alt") or ""),
                        "width": attrs_dict.get("width") or "0",
                        "height": attrs_dict.get("height") or "0",
                        "relevant": attrs_dict.get("data-relevant") or "",
                    }
                )

    def handle_endtag(self, tag: str) -> None:
        if tag in {"p", "div", "li", "tr", "table"}:
            self.parts.append("\n")
        elif tag == "a" and self._current_link is not None:
            text = normalize_text(self._current_link["text"])
            if text:
                self.links.append({"href": self._current_link["href"], "text": text})
            self._current_link = None

    def handle_data(self, data: str) -> None:
        self.parts.append(data)
        if self._current_link is not None:
            self._current_link["text"] += data

    def get_text(self) -> str:
        text = html.unescape("".join(self.parts))
        text = re.sub(r"[ \t\r\f\v]+", " ", text)
        text = re.sub(r"\n\s+", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


class WikiTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[dict[str, Any]]]] = []
        self._table_stack: list[list[list[dict[str, Any]]]] = []
        self._current_row: list[dict[str, Any]] | None = None
        self._current_cell: dict[str, Any] | None = None
        self._current_link: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "table":
            self._table_stack.append([])
        elif tag == "tr" and self._table_stack:
            self._current_row = []
        elif tag in {"td", "th"} and self._current_row is not None:
            self._current_cell = {"text": [], "links": [], "images": []}
        elif tag in {"br", "li"} and self._current_cell is not None:
            self._append_text("\n")
        elif tag == "a" and self._current_cell is not None:
            self._current_link = {"href": attrs_dict.get("href") or "", "text": ""}
        elif tag == "img" and self._current_cell is not None:
            src = attrs_dict.get("data-src") or attrs_dict.get("src") or ""
            alt = attrs_dict.get("alt") or ""
            if src.startswith("http"):
                self._current_cell["images"].append(html.unescape(src))
            if alt:
                self._append_text(f" {alt} ")

    def handle_endtag(self, tag: str) -> None:
        if tag == "table" and self._table_stack:
            table = self._table_stack.pop()
            if not self._table_stack:
                self.tables.append(table)
        elif tag == "tr" and self._table_stack and self._current_row is not None:
            if self._current_row:
                self._table_stack[-1].append(self._current_row)
            self._current_row = None
        elif tag in {"td", "th"} and self._current_row is not None and self._current_cell is not None:
            self._current_row.append(
                {
                    "text": normalize_cell_text("".join(self._current_cell["text"])),
                    "links": self._current_cell["links"],
                    "images": self._current_cell["images"],
                }
            )
            self._current_cell = None
        elif tag == "a" and self._current_cell is not None and self._current_link is not None:
            if self._current_link["text"].strip():
                self._current_cell["links"].append(dict(self._current_link))
            self._current_link = None

    def handle_data(self, data: str) -> None:
        self._append_text(data)
        if self._current_link is not None:
            self._current_link["text"] += data

    def _append_text(self, text: str) -> None:
        if self._current_cell is not None:
            self._current_cell["text"].append(text)


class SectionTextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        class_name = attrs_dict.get("class") or ""
        if self._skip_depth:
            self._skip_depth += 1
            return
        if "tb-old" in class_name.split():
            self._skip_depth = 1
            return
        if tag == "li":
            self.parts.append("\n- ")
        elif tag in {"br", "p", "tr", "div", "h3"}:
            self.parts.append("\n")
        elif tag in {"td", "th"}:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth:
            self._skip_depth -= 1
            return
        if tag in {"p", "tr", "div", "table", "ul", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        self.parts.append(data)

    def get_text(self) -> str:
        text = html.unescape("".join(self.parts))
        text = re.sub(r"\[\s*\]", "", text)
        text = re.sub(r"[ \t\r\f\v]+", " ", text)
        text = re.sub(r"\n\s+", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def normalize_cell_text(value: str) -> str:
    lines = [normalize_text(line) for line in html.unescape(value).splitlines()]
    return "\n".join(line for line in lines if line)


def fetch_page_html(page: str) -> str:
    query = urllib.parse.urlencode(
        {
            "action": "parse",
            "page": page,
            "prop": "text",
            "format": "json",
            "redirects": "1",
        }
    )
    request = urllib.request.Request(
        f"{BASE_URL}/ru/api.php?{query}",
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0 Safari/537.36"
            ),
            "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
            "Accept-Language": "ru,en;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8", errors="replace"))
    if "error" in payload:
        raise RuntimeError(payload["error"].get("info", "Fandom API error"))
    return payload["parse"]["text"]["*"]


def page_title_from_url(url: str, fallback: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    prefix = "/ru/wiki/"
    if parsed.path.startswith(prefix):
        return urllib.parse.unquote(parsed.path[len(prefix) :]).replace("_", " ")
    return fallback


def wiki_url_from_href(href: str | None) -> str:
    return urllib.parse.urljoin(BASE_URL, href or "")


def first_wiki_link(cell: dict[str, Any]) -> str:
    for link in cell.get("links", []):
        href = link.get("href", "")
        if href.startswith("/ru/wiki/"):
            return wiki_url_from_href(href)
    return ""


def first_link_text(cell: dict[str, Any]) -> str:
    for link in cell.get("links", []):
        text = normalize_text(link.get("text", ""))
        if text:
            return text
    return ""


def first_image_url(cell: dict[str, Any]) -> str:
    images = cell.get("images", [])
    return images[0] if images else ""


def split_name_cell(text: str) -> tuple[str, str]:
    lines = [normalize_text(line) for line in text.splitlines() if normalize_text(line)]
    if not lines:
        return "", ""
    if len(lines) == 1:
        return lines[0], ""
    return lines[0], lines[1]


def extract_optional_line(block: str, label: str) -> str:
    match = re.search(rf"(?m)^{re.escape(label)}:\s*(.+)$", block)
    return normalize_text(match.group(1)) if match else ""


def clean_description(lines: list[str]) -> str:
    kept: list[str] = []
    for line in lines:
        line = normalize_text(line)
        if not line:
            continue
        if line.startswith(("Разблокировка:", "Превращение:", "Превращения:")):
            continue
        if line.startswith(("Image:", "Категории", "Языки")):
            continue
        if "Разблокировка:" in line:
            line = line.split("Разблокировка:", 1)[0].strip()
        if line and line not in kept:
            kept.append(line)
    return "\n".join(kept)


def parse_effect_cell(text: str) -> tuple[str, str, str]:
    normalized = re.sub(r"\s*\n\s*", "\n", html.unescape(text)).strip()
    unlock = extract_optional_line(normalized, "Разблокировка")
    transformation = extract_optional_line(normalized, "Превращение") or extract_optional_line(normalized, "Превращения")
    description = clean_description(normalized.splitlines())
    return description, unlock, transformation


def clean_artifact_charge(text: str) -> str:
    value = normalize_text(re.sub(r"\b\d{3}collectibles\b", "", text))
    value = re.sub(r"\bBar\d+\b", "", value)
    value = re.sub(r"^[a-z]\s*", "", value).strip()
    charge_match = re.search(r"(\d+\s*(?:комнат[а-я]*|секунд[а-я]*|заряд[а-я]*))", value, re.IGNORECASE)
    return normalize_text(charge_match.group(1)) if charge_match else ""


def summary_from_description(description: str) -> str:
    first_line = normalize_text(description.splitlines()[0] if description else "")
    first_line = re.sub(r"^-+\s*", "", first_line)
    if len(first_line) <= 160:
        return first_line
    return first_line[:157].rstrip() + "..."


def strip_unwanted_html(fragment: str) -> str:
    fragment = re.sub(r"<aside\b.*?</aside>", "", fragment, flags=re.IGNORECASE | re.DOTALL)
    fragment = re.sub(r"<script\b.*?</script>", "", fragment, flags=re.IGNORECASE | re.DOTALL)
    fragment = re.sub(r"<style\b.*?</style>", "", fragment, flags=re.IGNORECASE | re.DOTALL)
    fragment = re.sub(r"<span class=\"mw-editsection\".*?</span>\s*</span>", "", fragment, flags=re.IGNORECASE | re.DOTALL)
    fragment = re.sub(r"<span class=\"mw-editsection\".*?</span>", "", fragment, flags=re.IGNORECASE | re.DOTALL)
    return fragment


def section_fragment(page_html: str, section_id: str) -> str:
    heading = re.search(
        rf"<h2\b[^>]*>.*?<span\b[^>]*class=\"mw-headline\"[^>]*id=\"{re.escape(section_id)}\"[^>]*>.*?</h2>",
        page_html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not heading:
        return ""
    next_heading = re.search(r"<h2\b", page_html[heading.end() :], flags=re.IGNORECASE)
    end = heading.end() + next_heading.start() if next_heading else len(page_html)
    return strip_unwanted_html(page_html[heading.end() : end])


def heading_blocks(page_html: str) -> list[dict[str, Any]]:
    headings = list(
        re.finditer(
            r"<h([2-4])\b[^>]*>.*?<span\b[^>]*class=\"mw-headline\"[^>]*id=\"([^\"]+)\"[^>]*>(.*?)</h\1>",
            page_html,
            flags=re.IGNORECASE | re.DOTALL,
        )
    )
    blocks: list[dict[str, Any]] = []
    for index, heading in enumerate(headings):
        level = int(heading.group(1))
        section_id = html.unescape(heading.group(2))
        title_parser = TransformationBlockParser()
        title_parser.feed(heading.group(3))
        title = normalize_text(title_parser.get_text().replace("[", "").replace("]", ""))
        end = len(page_html)
        for next_heading in headings[index + 1 :]:
            if int(next_heading.group(1)) <= level:
                end = next_heading.start()
                break
        blocks.append(
            {
                "level": level,
                "id": section_id,
                "title": title,
                "fragment": strip_unwanted_html(page_html[heading.end() : end]),
                "start": heading.start(),
                "end": end,
            }
        )
    return blocks


def html_to_section_text(fragment: str, stop_at_related: bool = False) -> str:
    if not fragment:
        return ""
    parser = SectionTextParser()
    parser.feed(fragment)
    text = parser.get_text()
    lines = []
    for line in text.splitlines():
        line = normalize_text(line)
        if stop_at_related and "Схожие по тематике" in line:
            break
        if is_empty_list_marker(line):
            continue
        if line and line not in lines:
            lines.append(line)
    return "\n".join(lines)


def html_fragment_links(fragment: str) -> list[dict[str, str]]:
    parser = TransformationBlockParser()
    parser.feed(strip_unwanted_html(fragment))
    links: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    blocked = {
        "",
        "Rebirth",
        "Afterbirth",
        "Afterbirth †",
        "Repentance",
        "DLC: Repentance",
        "DLC: Afterbirth",
        "DLC: Afterbirth +",
        "The Binding of Isaac",
        "Комнаты",
        "Редкие комнаты",
    }
    for link in parser.links:
        href = link.get("href", "")
        name = normalize_text(link.get("text", ""))
        if not href.startswith("/ru/wiki/") or name in blocked or name.startswith("DLC:"):
            continue
        key = (name.casefold(), href)
        if key in seen:
            continue
        seen.add(key)
        links.append({"name": name, "wiki_url": wiki_url_from_href(href)})
    return links


def first_matching_text(blocks: list[dict[str, Any]], title_patterns: tuple[str, ...]) -> str:
    collected: list[str] = []
    for block in blocks:
        title = str(block.get("title", "")).casefold()
        if any(pattern.casefold() in title for pattern in title_patterns):
            text = html_to_section_text(str(block.get("fragment", "")), stop_at_related=True)
            if text and text not in collected:
                collected.append(text)
    return "\n\n".join(collected)


def first_matching_links(blocks: list[dict[str, Any]], title_patterns: tuple[str, ...]) -> list[dict[str, str]]:
    links: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for block in blocks:
        title = str(block.get("title", "")).casefold()
        if not any(pattern.casefold() in title for pattern in title_patterns):
            continue
        for link in html_fragment_links(str(block.get("fragment", ""))):
            key = (link["name"].casefold(), link["wiki_url"])
            if key in seen:
                continue
            seen.add(key)
            links.append(link)
    return links


def is_empty_list_marker(line: str) -> bool:
    value = normalize_text(line)
    return value in {"-", "-.", "- .", "•", "•.", "• ."}


def fetch_detail_sections(item: dict[str, str], fallback_effect: str) -> dict[str, str]:
    page_title = page_title_from_url(item.get("wiki_url", ""), item.get("name_ru", ""))
    try:
        page_html = fetch_page_html(page_title)
    except (urllib.error.URLError, RuntimeError, TimeoutError) as error:
        print(f"detail fallback: {item.get('name_ru', '')}: {error}", file=sys.stderr)
        return {"effect": fallback_effect, "interactions": "", "achievements": ""}

    effect = html_to_section_text(section_fragment(page_html, "Эффект")) or fallback_effect
    interactions = html_to_section_text(section_fragment(page_html, "Взаимодействия"))
    achievements = html_to_section_text(section_fragment(page_html, "Связанные_достижения"), stop_at_related=True)
    return {"effect": effect, "interactions": interactions, "achievements": achievements}


def transformation_blocks(page_html: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    headings = list(
        re.finditer(
            r"<h3\b[^>]*>.*?<span\b[^>]*class=\"mw-headline\"[^>]*id=\"[^\"]+\"[^>]*>(.*?)</h3>",
            page_html,
            flags=re.IGNORECASE | re.DOTALL,
        )
    )
    for index, heading in enumerate(headings):
        raw_heading = heading.group(1)
        title_parser = TransformationBlockParser()
        title_parser.feed(raw_heading)
        title = normalize_text(title_parser.get_text().replace("[", "").replace("]", ""))
        if not title or title.lower() == "примечания":
            continue
        start = heading.end()
        end_candidates = []
        next_h3 = page_html.find("<h3", start)
        next_h2 = page_html.find("<h2", start)
        if next_h3 != -1:
            end_candidates.append(next_h3)
        if next_h2 != -1:
            end_candidates.append(next_h2)
        end = min(end_candidates) if end_candidates else len(page_html)
        blocks.append((title, page_html[start:end]))
    return blocks


def extract_labeled_text(text: str, label: str, stop_labels: tuple[str, ...]) -> str:
    match = re.search(rf"{re.escape(label)}:\s*(.*)", text, flags=re.IGNORECASE)
    if not match:
        return ""
    value = text[match.start(1) :]
    for stop_label in stop_labels:
        stop = re.search(rf"\n\s*{re.escape(stop_label)}:", value, flags=re.IGNORECASE)
        if stop:
            value = value[: stop.start()]
            break
    return normalize_text(value)


def parse_transformation_title(title: str) -> tuple[str, str]:
    match = re.match(r"^(.*?)\s*\((.*?)\)\s*$", title)
    if not match:
        return title, ""
    return normalize_text(match.group(1)), normalize_text(match.group(2))


def parse_transformations(existing_images: dict[tuple[str, str], str]) -> list[dict[str, Any]]:
    print("fetch: Превращения")
    page_html = fetch_page_html("Превращения")
    items: list[dict[str, Any]] = []
    for index, (title, fragment) in enumerate(transformation_blocks(page_html), start=1):
        parser = TransformationBlockParser()
        parser.feed(strip_unwanted_html(fragment))
        text = parser.get_text()
        name_ru, name_en = parse_transformation_title(title)
        condition = extract_labeled_text(text, "Условие", ("Эффект", "Список предметов"))
        effect = extract_labeled_text(text, "Эффект", ("Список предметов",))
        list_fragment = fragment[fragment.find("Список предметов") :] if "Список предметов" in fragment else fragment
        list_parser = TransformationBlockParser()
        list_parser.feed(strip_unwanted_html(list_fragment))
        item_links = []
        seen: set[str] = set()
        blocked_labels = {name_ru, name_en, "Rebirth", "Afterbirth", "Repentance", "DLC: Repentance", "DLC: Afterbirth", "DLC: Afterbirth +"}
        for link in list_parser.links:
            href = link.get("href", "")
            label = link.get("text", "")
            if not href.startswith("/ru/wiki/") or not label:
                continue
            if label in seen or label in blocked_labels or label.startswith("DLC:"):
                continue
            seen.add(label)
            item_links.append({"name": label, "wiki_url": wiki_url_from_href(href)})
        record = {
            "id": str(index),
            "section": "transformations",
            "type_label": "Превращение",
            "name_ru": name_ru,
            "name_en": name_en,
            "summary": condition or effect,
            "condition": condition,
            "effect": effect,
            "items": item_links,
            "wiki_url": f"{BASE_URL}/ru/wiki/Превращения#{urllib.parse.quote(title.replace(' ', '_'))}",
            "image_url": parser.images[0] if parser.images else "",
            "local_image": existing_images.get(("transformations", str(index)), ""),
        }
        if condition or effect or item_links:
            items.append(record)
    print(f"ok: {len(items)} превращения")
    return items


def room_page_fragment(page_html: str, anchor: str) -> str:
    if not anchor:
        return page_html
    tab_hashes = [html.unescape(match.group(1)) for match in re.finditer(r"data-hash=\"([^\"]+)\"", page_html)]
    tab_contents = list(re.finditer(r"<div class=\"wds-tab__content[^\"]*\"", page_html))
    if anchor in tab_hashes and tab_contents:
        tab_index = tab_hashes.index(anchor)
        if tab_index < len(tab_contents):
            start = tab_contents[tab_index].start()
            end = tab_contents[tab_index + 1].start() if tab_index + 1 < len(tab_contents) else len(page_html)
            return page_html[start:end]
    blocks = heading_blocks(page_html)
    for block in blocks:
        if str(block.get("id", "")) == anchor:
            return str(block.get("fragment", ""))
    return page_html


def room_intro_text(page_html: str, room: dict[str, str]) -> str:
    anchor = room.get("anchor", "")
    if anchor:
        fragment = room_page_fragment(page_html, anchor)
        text = html_to_section_text(fragment)
    else:
        first_heading = re.search(r"<h2\b", page_html, flags=re.IGNORECASE)
        fragment = page_html[: first_heading.start()] if first_heading else page_html
        text = html_to_section_text(fragment)

    lines: list[str] = []
    blocked_prefixes = (
        "Комнаты TBoI",
        "Смотрите также:",
        "Rebirth",
        "Flash",
        "Afterbirth",
        "Repentance",
    )
    for line in text.splitlines():
        line = normalize_text(line)
        if not line or line.startswith(blocked_prefixes):
            continue
        if line in {room.get("name_ru", ""), room.get("name_en", "")}:
            continue
        if " — " in line or " - " in line or len(line) > 80:
            lines.append(line)
        if len(lines) >= 3:
            break
    return "\n".join(lines)


def split_room_description_from_features(description: str, features: str) -> tuple[str, str]:
    if description or not features:
        return description, features
    lines = [line for line in features.splitlines() if normalize_text(line)]
    if not lines:
        return description, features
    description = normalize_text(lines[0].lstrip("- "))
    rest = "\n".join(lines[1:]).strip()
    return description, rest


def int_attr(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def room_images(page_html: str, room: dict[str, str]) -> tuple[str, str]:
    anchor = room.get("anchor", "")
    fragment = room_page_fragment(page_html, anchor) if anchor else page_html
    parser = TransformationBlockParser()
    parser.feed(strip_unwanted_html(fragment))
    entries = parser.image_entries
    if not entries:
        return "", ""

    names = {room.get("name_ru", "").casefold(), room.get("name_en", "").casefold()}
    icon = ""
    for entry in entries:
        alt = entry.get("alt", "").casefold()
        width = int_attr(entry.get("width", "0"))
        if alt in names and width <= 90:
            icon = entry["src"]
            break
    if not icon:
        icon = entries[0]["src"]

    example = ""
    for entry in entries:
        width = int_attr(entry.get("width", "0"))
        height = int_attr(entry.get("height", "0"))
        if entry.get("relevant") == "1" and width >= 120 and height >= 80:
            example = entry["src"]
            break
    if not example:
        for entry in entries:
            width = int_attr(entry.get("width", "0"))
            height = int_attr(entry.get("height", "0"))
            if width >= 120 and height >= 80:
                example = entry["src"]
                break
    if not example:
        example = icon
    return icon, example


def parse_rooms(existing_images: dict[tuple[str, str], str]) -> list[dict[str, Any]]:
    print("fetch: Комнаты")
    rooms: list[dict[str, Any]] = []
    for index, room in enumerate(ROOM_SOURCES, start=1):
        try:
            page_html = fetch_page_html(room["page"])
        except (urllib.error.URLError, RuntimeError, TimeoutError) as error:
            print(f"skip: room {room['name_ru']}: {error}", file=sys.stderr)
            continue
        blocks = heading_blocks(room_page_fragment(page_html, room.get("anchor", "")))
        description = room_intro_text(page_html, room)
        features = first_matching_text(blocks, ("Особенности", "Возможные", "Планировки", "Планировка", "Механика"))
        if not description:
            description = first_matching_text(blocks, ("Информация",))
        description, features = split_room_description_from_features(description, features)
        unlocks = first_matching_text(blocks, ("Разблокируемые артефакты", "Разблокируемые предметы"))
        achievements = first_matching_text(blocks, ("Связанные достижения", "Достижения"))
        notes = first_matching_text(blocks, ("Примечания",))
        item_pool: list[dict[str, str]] = []
        if not room.get("skip_item_pool"):
            item_pool = first_matching_links(
                blocks,
                (
                    "Артефакты, встречающиеся",
                    "Встречающиеся артефакты",
                    "Продаваемые артефакты",
                    "Продающиеся",
                    "Предметы",
                    "Содержимое",
                    "Пул",
                ),
            )[:80]
        image_url, example_image_url = room_images(page_html, room)
        detail_text = "\n\n".join(value for value in (description, features, unlocks, achievements, notes) if value)
        record = {
            "id": str(index),
            "section": "rooms",
            "type_label": "Комната",
            "name_ru": room["name_ru"],
            "name_en": room.get("name_en", ""),
            "summary": summary_from_description(description or features or notes),
            "description": detail_text,
            "details": {
                "room_description": description,
                "features": features,
                "unlocks": unlocks,
                "achievements": achievements,
                "item_pool": item_pool,
                "notes": notes,
            },
            "wiki_url": room["wiki_url"],
            "image_url": image_url,
            "example_image_url": example_image_url,
            "local_image": existing_images.get(("rooms", str(index)), ""),
            "local_example_image": "",
        }
        rooms.append(record)
        print(f"room: {index}/{len(ROOM_SOURCES)} {room['name_ru']}")
    print(f"ok: {len(rooms)} комнаты")
    return rooms


def base_record(source: dict[str, str], item_id: str, name_ru: str, name_en: str, description: str) -> dict[str, str]:
    return {
        "id": item_id,
        "section": source["section"],
        "type_label": source["type_label"],
        "name_ru": name_ru,
        "name_en": name_en,
        "summary": summary_from_description(description),
        "description": description,
        "details": {"effect": description, "interactions": "", "achievements": ""},
        "unlock": "",
        "transformation": "",
        "charge": "",
        "wiki_url": source["wiki_url"],
        "image_url": "",
        "local_image": "",
    }


def parse_artifacts(table: list[list[dict[str, Any]]], source: dict[str, str]) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for row in table:
        if len(row) < 4:
            continue
        item_id = normalize_text(str(row[0]["text"]))
        if not item_id.isdigit():
            continue
        name_ru = first_link_text(row[1])
        _, name_en = split_name_cell(str(row[1]["text"]))
        if not name_en and name_ru:
            name_en = normalize_text(str(row[1]["text"]).replace(name_ru, "", 1))
        description, unlock, transformation = parse_effect_cell(str(row[3]["text"]))
        if not name_ru or not description:
            print(f"skip: artifact {item_id} {name_ru!r}", file=sys.stderr)
            continue
        item = base_record(source, item_id, name_ru, name_en, description)
        item.update(
            {
                "unlock": unlock,
                "transformation": transformation,
                "charge": clean_artifact_charge(str(row[2]["text"])),
                "wiki_url": first_wiki_link(row[1]) or source["wiki_url"],
                "image_url": first_image_url(row[2]),
            }
        )
        items.append(item)
    return items


def parse_trinkets(table: list[list[dict[str, Any]]], source: dict[str, str]) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for row in table:
        if len(row) < 4:
            continue
        first = normalize_text(str(row[0]["text"]))
        if first in {"Название", ""}:
            continue
        name_ru = first_link_text(row[0]) or first
        name_en = normalize_text(str(row[1]["text"]))
        description = clean_description(str(row[3]["text"]).splitlines())
        if not name_ru or not description:
            print(f"skip: trinket {name_ru!r}", file=sys.stderr)
            continue
        image_text = normalize_text(str(row[2]["text"]))
        number_match = re.search(r"(\d{3})trinket", image_text)
        item_id = str(int(number_match.group(1))) if number_match else str(len(items) + 1)
        item = base_record(source, item_id, name_ru, name_en, description)
        item.update(
            {
                "wiki_url": first_wiki_link(row[0]) or source["wiki_url"],
                "image_url": first_image_url(row[2]),
            }
        )
        items.append(item)
    return items


def parse_source(source: dict[str, str]) -> list[dict[str, str]]:
    print(f"fetch: {source['section_title']}")
    parser = WikiTableParser()
    parser.feed(fetch_page_html(source["page"]))
    items: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()

    for table in parser.tables:
        parsed = parse_artifacts(table, source) if source["parser"] == "artifacts" else parse_trinkets(table, source)
        for item in parsed:
            key = (item["section"], item["id"], item["name_ru"])
            if key in seen:
                continue
            seen.add(key)
            items.append(item)

    items.sort(key=lambda item: int(item["id"]) if item["id"].isdigit() else 0)
    for index, item in enumerate(items, start=1):
        item["details"] = fetch_detail_sections(item, item.get("description", ""))
        detail_text = "\n\n".join(value for value in item["details"].values() if value)
        item["description"] = detail_text or item.get("description", "")
        item["summary"] = summary_from_description(item["details"].get("effect", item.get("description", "")))
        if index == 1 or index % 50 == 0 or index == len(items):
            print(f"details: {index}/{len(items)} {source['section_title'].lower()}")
    print(f"ok: {len(items)} {source['section_title'].lower()}")
    return items


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def load_existing_images() -> dict[tuple[str, str], str]:
    images: dict[tuple[str, str], str] = {}
    for path in SECTIONS_DIR.glob("*.json"):
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for item in items:
            local_image = str(item.get("local_image", "")).strip()
            if local_image:
                images[(str(item.get("section", "")), str(item.get("id", "")))] = local_image
            local_example = str(item.get("local_example_image", "")).strip()
            if local_example:
                images[(f"{item.get('section', '')}:example", str(item.get("id", "")))] = local_example
    return images


def main() -> int:
    existing_images = load_existing_images()
    try:
        all_items: list[dict[str, str]] = []
        if "--rooms-only" in sys.argv:
            for section_path in (SECTIONS_DIR / "artifacts.json", SECTIONS_DIR / "trinkets.json", SECTIONS_DIR / "transformations.json"):
                if section_path.exists():
                    all_items.extend(json.loads(section_path.read_text(encoding="utf-8")))
        else:
            for source in SOURCES:
                items = parse_source(source)
                for item in items:
                    item["local_image"] = existing_images.get((item["section"], item["id"]), item.get("local_image", ""))
                all_items.extend(items)
                write_json(SECTIONS_DIR / f"{source['section']}.json", items)
            transformations = parse_transformations(existing_images)
            all_items.extend(transformations)
            write_json(SECTIONS_DIR / "transformations.json", transformations)
        rooms = parse_rooms(existing_images)
        for room in rooms:
            room["local_image"] = existing_images.get((room["section"], room["id"]), room.get("local_image", ""))
            room["local_example_image"] = existing_images.get((f"{room['section']}:example", room["id"]), room.get("local_example_image", ""))
        all_items.extend(rooms)
        write_json(SECTIONS_DIR / "rooms.json", rooms)
    except (urllib.error.URLError, RuntimeError) as error:
        print(f"network error: {error}", file=sys.stderr)
        return 1

    catalog = {"version": 1, "groups": CATALOG}
    write_json(CATALOG_PATH, catalog)
    write_json(LEGACY_ITEMS_PATH, all_items)
    print(f"saved: {CATALOG_PATH}")
    print(f"saved: {SECTIONS_DIR} ({len(all_items)} records)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
