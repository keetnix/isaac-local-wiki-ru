from __future__ import annotations

import json
import queue
import re
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def bundled_root() -> Path:
    return Path(getattr(sys, "_MEIPASS", app_root()))


ROOT_DIR = app_root()
BUNDLED_ROOT = bundled_root()
DATA_DIR = ROOT_DIR / "data"
CATALOG_PATH = DATA_DIR / "catalog.json"
SECTIONS_DIR = DATA_DIR / "sections"
LEGACY_ITEMS_PATH = DATA_DIR / "items.json"
SCRIPT_DIR = BUNDLED_ROOT / "scripts"


COLORS = {
    "bg": "#121c29",
    "bg_2": "#172435",
    "panel": "#1b2a3d",
    "panel_2": "#22344a",
    "line": "#314860",
    "text": "#d8e8f7",
    "muted": "#91a8bd",
    "heading": "#f1f4f7",
    "accent": "#b7d7f4",
    "accent_hot": "#e33b2f",
    "locked": "#5f7183",
    "select": "#2e4f71",
    "paper": "#eef4fa",
    "paper_text": "#13202e",
}


GROUP_ORDER = [
    "Предметы",
    "Персонажи и враги",
    "Окружение",
    "Прогресс",
    "Механика",
    "Режимы игры",
]


class IsaacWikiApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Isaac Local Wiki")
        self.geometry("1100x720")
        self.minsize(920, 580)
        self.configure(bg=COLORS["bg"])

        self.catalog: list[dict[str, object]] = []
        self.section_items: list[dict[str, str]] = []
        self.results: list[dict[str, str]] = []
        self.selected_item: dict[str, str] | None = None
        self.selected_key: tuple[str, str] = ("", "")
        self.current_image: tk.PhotoImage | None = None
        self.example_image: tk.PhotoImage | None = None
        self.related_images: list[tk.PhotoImage] = []
        self.list_images: list[tk.PhotoImage] = []
        self.item_name_index: list[tuple[str, dict[str, str]]] = []
        self.related_cache: dict[tuple[str, str], list[dict[str, str]]] = {}
        self.photo_cache: dict[tuple[str, int], tk.PhotoImage] = {}
        self.name_lookup: dict[str, list[dict[str, str]]] = {}
        self.related_pattern: re.Pattern[str] | None = None
        self.linkable_items_cache: list[dict[str, str]] | None = None
        self.transformations_cache: list[dict[str, str]] | None = None
        self.transformation_lookup: dict[str, dict[str, str]] = {}
        self.rebuild_running = False
        self.rebuild_queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.current_sections: list[str] = []
        self.query = tk.StringVar()
        self.filter_section = tk.StringVar(value="all")
        self.status = tk.StringVar(value="")

        self._configure_style()
        self._load_catalog()
        self._show_home()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Wiki.Treeview",
            background=COLORS["paper"],
            fieldbackground=COLORS["paper"],
            foreground=COLORS["paper_text"],
            borderwidth=0,
            relief=tk.FLAT,
            rowheight=38,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Wiki.Treeview.Heading",
            background=COLORS["panel_2"],
            foreground=COLORS["text"],
            borderwidth=0,
            relief=tk.FLAT,
            padding=(10, 8),
            font=("Segoe UI", 10, "bold"),
        )
        style.map("Wiki.Treeview", background=[("selected", "#c9dff2")], foreground=[("selected", COLORS["paper_text"])])
        style.map(
            "Wiki.Treeview.Heading",
            background=[("active", COLORS["select"]), ("pressed", COLORS["select"])],
            foreground=[("active", COLORS["text"]), ("pressed", COLORS["text"])],
            relief=[("pressed", tk.FLAT), ("active", tk.FLAT)],
        )

    def _clear(self) -> None:
        for child in self.winfo_children():
            child.destroy()

    def _load_catalog(self) -> None:
        if CATALOG_PATH.exists():
            try:
                payload = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
                self.catalog = list(payload.get("groups", []))
                return
            except (OSError, json.JSONDecodeError):
                pass
        self.catalog = self._fallback_catalog()

    def _fallback_catalog(self) -> list[dict[str, object]]:
        return [
            {
                "group": "Предметы",
                "title": "Артефакты / Брелоки",
                "slug": "items",
                "status": "active",
                "sections": ["artifacts", "trinkets"],
                "wiki_url": "https://bindingofisaac.fandom.com/ru/wiki/Артефакты",
                "icon": "✦",
            }
        ]

    def _show_home(self) -> None:
        self._clear()
        shell = tk.Frame(self, bg=COLORS["bg"], padx=34, pady=26)
        shell.pack(fill=tk.BOTH, expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        header = tk.Frame(shell, bg=COLORS["bg"])
        header.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header.columnconfigure(0, weight=1)

        tk.Label(header, text="The Binding of Isaac", bg=COLORS["bg"], fg=COLORS["heading"], font=("Georgia", 24, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(header, text="локальная энциклопедия", bg=COLORS["bg"], fg=COLORS["muted"], font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", pady=(2, 0))
        tk.Button(
            header,
            text="Обновить базу",
            command=self._rebuild_data,
            bg=COLORS["panel_2"],
            fg=COLORS["text"],
            activebackground=COLORS["select"],
            activeforeground=COLORS["text"],
            bd=0,
            padx=16,
            pady=9,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        board = tk.Frame(shell, bg=COLORS["bg_2"], padx=22, pady=18)
        board.grid(row=1, column=0, sticky="nsew")
        for col in range(3):
            board.columnconfigure(col, weight=1, uniform="groups")
        for row in range(2):
            board.rowconfigure(row, weight=1)

        grouped = {group: [] for group in GROUP_ORDER}
        for entry in self.catalog:
            grouped.setdefault(str(entry.get("group", "")), []).append(entry)

        for index, group in enumerate(GROUP_ORDER):
            self._group_panel(board, group, grouped.get(group, []), index // 3, index % 3)

        tk.Label(shell, textvariable=self.status, bg=COLORS["bg"], fg=COLORS["muted"], font=("Segoe UI", 9)).grid(row=2, column=0, sticky="ew", pady=(14, 0))
        active_count = sum(1 for entry in self.catalog if entry.get("status") == "active")
        self.status.set(f"Доступно разделов: {active_count}. Остальные разделы подготовлены как будущая карта приложения.")

    def _group_panel(self, parent: tk.Frame, title: str, entries: list[dict[str, object]], row: int, column: int) -> None:
        panel = tk.Frame(parent, bg=COLORS["bg_2"], padx=18, pady=12)
        panel.grid(row=row, column=column, sticky="nsew", padx=8, pady=8)
        panel.columnconfigure(0, weight=1)

        tk.Label(panel, text=title.upper(), bg=COLORS["bg_2"], fg=COLORS["heading"], font=("Segoe UI Black", 13)).pack(fill=tk.X)
        tk.Frame(panel, bg=COLORS["line"], height=1).pack(fill=tk.X, pady=(3, 10))

        for entry in entries:
            self._section_row(panel, entry)

    def _section_row(self, parent: tk.Frame, entry: dict[str, object]) -> None:
        active = entry.get("status") == "active"
        row = tk.Frame(parent, bg=COLORS["bg_2"], cursor="hand2" if active else "arrow")
        row.pack(fill=tk.X, pady=4)
        icon_color = COLORS["accent_hot"] if active else COLORS["locked"]
        text_color = COLORS["accent"] if active else COLORS["locked"]

        tk.Label(row, text=str(entry.get("icon", "•")), bg=COLORS["bg_2"], fg=icon_color, width=3, font=("Segoe UI", 13, "bold")).pack(side=tk.LEFT)
        tk.Label(row, text=str(entry.get("title", "")), bg=COLORS["bg_2"], fg=text_color, anchor="w", font=("Segoe UI", 12)).pack(side=tk.LEFT, fill=tk.X, expand=True)
        if not active:
            tk.Label(row, text="позже", bg=COLORS["bg_2"], fg=COLORS["locked"], font=("Segoe UI", 8)).pack(side=tk.RIGHT)

        if active:
            row.bind("<Button-1>", lambda _event, current=entry: self._open_catalog_entry(current))
            for child in row.winfo_children():
                child.bind("<Button-1>", lambda _event, current=entry: self._open_catalog_entry(current))

    def _open_catalog_entry(self, entry: dict[str, object]) -> None:
        sections = [str(section) for section in entry.get("sections", [])]
        self._load_sections(sections)
        if sections == ["transformations"]:
            self._show_transformations_section(str(entry.get("title", "Превращения")))
            return
        self._show_items_section(str(entry.get("title", "Раздел")), sections)

    def _load_linkable_items(self) -> list[dict[str, str]]:
        if self.linkable_items_cache is not None:
            return self.linkable_items_cache
        items: list[dict[str, str]] = []
        for section in ("artifacts", "trinkets"):
            path = SECTIONS_DIR / f"{section}.json"
            if not path.exists():
                continue
            try:
                items.extend(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                pass
        self.linkable_items_cache = items
        return items

    def _find_item_by_name_or_url(self, name: str, wiki_url: str = "") -> dict[str, str] | None:
        normalized_name = name.casefold()
        normalized_url = wiki_url.rstrip("/")
        for item in self._load_linkable_items():
            if normalized_url and item.get("wiki_url", "").rstrip("/") == normalized_url:
                return item
            if item.get("name_ru", "").casefold() == normalized_name or item.get("name_en", "").casefold() == normalized_name:
                return item
        return None

    def _load_transformations(self) -> list[dict[str, str]]:
        if self.transformations_cache is not None:
            return self.transformations_cache
        path = SECTIONS_DIR / "transformations.json"
        try:
            items = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        except (OSError, json.JSONDecodeError):
            items = []
        self.transformations_cache = items
        self.transformation_lookup = {}
        for item in items:
            for name in (item.get("name_ru", ""), item.get("name_en", "")):
                if name:
                    self.transformation_lookup[name.casefold()] = item
            # Some wiki rows use aliases before comma, e.g. "Сросшийся, Соединённый".
            for part in item.get("name_ru", "").split(","):
                part = part.strip()
                if part:
                    self.transformation_lookup[part.casefold()] = item
        return items

    def _find_transformation(self, name: str) -> dict[str, str] | None:
        self._load_transformations()
        return self.transformation_lookup.get(name.casefold())

    def _load_sections(self, sections: list[str]) -> None:
        items: list[dict[str, str]] = []
        for section in sections:
            path = SECTIONS_DIR / f"{section}.json"
            if path.exists():
                try:
                    items.extend(json.loads(path.read_text(encoding="utf-8")))
                    continue
                except (OSError, json.JSONDecodeError):
                    pass

        if not items and LEGACY_ITEMS_PATH.exists():
            try:
                legacy = json.loads(LEGACY_ITEMS_PATH.read_text(encoding="utf-8"))
                for item in legacy:
                    section = item.get("section") or ("artifacts" if item.get("type") == "artifact" else "trinkets")
                    if section in sections:
                        item["section"] = section
                        item.setdefault("summary", item.get("description", "").splitlines()[0] if item.get("description") else "")
                        item.setdefault("image_url", "")
                        item.setdefault("local_image", "")
                        items.append(item)
            except (OSError, json.JSONDecodeError):
                pass

        self.section_items = items
        self._rebuild_item_name_index()
        self._precompute_related_items()

    def _rebuild_item_name_index(self) -> None:
        names: list[tuple[str, dict[str, str]]] = []
        seen: set[tuple[str, str]] = set()
        for item in self.section_items:
            for name in (item.get("name_ru", ""), item.get("name_en", "")):
                normalized = name.strip()
                if len(normalized) < 2:
                    continue
                key = (normalized.casefold(), item.get("section", ""))
                if key in seen:
                    continue
                seen.add(key)
                names.append((normalized, item))
        names.sort(key=lambda pair: len(pair[0]), reverse=True)
        self.item_name_index = names
        self.name_lookup = {}
        for name, item in names:
            self.name_lookup.setdefault(name.casefold(), []).append(item)
        if names:
            joined = "|".join(re.escape(name.casefold()) for name, _item in names)
            self.related_pattern = re.compile(rf"(?<![\wа-яё])({joined})(?![\wа-яё])", re.IGNORECASE)
        else:
            self.related_pattern = None

    def _item_key(self, item: dict[str, str] | None) -> tuple[str, str]:
        if not item:
            return "", ""
        return item.get("section", ""), item.get("id", "")

    def _precompute_related_items(self) -> None:
        self.related_cache = {}
        for item in self.section_items:
            details = item.get("details", {})
            if not isinstance(details, dict):
                details = {}
            interactions = str(details.get("interactions", "")).strip()
            self.related_cache[self._item_key(item)] = self._find_related_items_uncached(interactions, item)

    def _show_items_section(self, title: str, sections: list[str]) -> None:
        self._clear()
        self.current_sections = sections
        self.query.set("")
        self.filter_section.set("all")

        shell = tk.Frame(self, bg=COLORS["bg"], padx=22, pady=18)
        shell.pack(fill=tk.BOTH, expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(2, weight=1)

        top = tk.Frame(shell, bg=COLORS["bg"])
        top.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        top.columnconfigure(1, weight=1)
        tk.Button(top, text="← Главная", command=self._show_home, bg=COLORS["panel_2"], fg=COLORS["text"], bd=0, padx=14, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2").grid(row=0, column=0, sticky="w")
        tk.Label(top, text=title, bg=COLORS["bg"], fg=COLORS["heading"], font=("Georgia", 22, "bold")).grid(row=0, column=1, sticky="w", padx=(18, 0))

        controls = tk.Frame(shell, bg=COLORS["panel"], padx=14, pady=12)
        controls.grid(row=1, column=0, sticky="ew")
        controls.columnconfigure(0, weight=1)
        search = tk.Entry(controls, textvariable=self.query, bg=COLORS["paper"], fg=COLORS["paper_text"], insertbackground=COLORS["paper_text"], bd=0, font=("Segoe UI", 13))
        search.grid(row=0, column=0, sticky="ew", ipady=8, padx=(0, 12))
        search.focus_set()
        self.query.trace_add("write", lambda *_: self._apply_search())

        filters = tk.Frame(controls, bg=COLORS["panel"])
        filters.grid(row=0, column=1, sticky="e")
        self._filter_button(filters, "Все", "all")
        for section in sections:
            label = "Артефакты" if section == "artifacts" else "Брелоки" if section == "trinkets" else "Комнаты" if section == "rooms" else section
            self._filter_button(filters, label, section)

        content = tk.Frame(shell, bg=COLORS["bg"])
        content.grid(row=2, column=0, sticky="nsew", pady=(14, 0))
        content.columnconfigure(0, weight=2)
        content.columnconfigure(1, weight=3)
        content.rowconfigure(0, weight=1)

        left = tk.Frame(content, bg=COLORS["panel"], padx=10, pady=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)

        columns = ("type", "name")
        self.tree = ttk.Treeview(left, columns=columns, show="tree headings", selectmode="browse", style="Wiki.Treeview")
        self.tree.heading("#0", text="Иконка", anchor=tk.CENTER)
        self.tree.heading("type", text="Тип", anchor=tk.W)
        self.tree.heading("name", text="Название", anchor=tk.W)
        self.tree.column("#0", width=74, minwidth=64, stretch=False, anchor=tk.CENTER)
        self.tree.column("type", width=90, minwidth=80, stretch=False)
        self.tree.column("name", width=320, minwidth=180, stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", lambda _event: self._show_selected())
        scroll = tk.Scrollbar(left, orient=tk.VERTICAL, command=self.tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)

        self.detail = tk.Frame(content, bg=COLORS["paper"], padx=22, pady=20)
        self.detail.grid(row=0, column=1, sticky="nsew")
        self.detail.columnconfigure(1, weight=1)
        self.detail.rowconfigure(4, weight=1)

        self.image_box = tk.Canvas(self.detail, width=92, height=92, bg="#d5e2ed", highlightthickness=0)
        self.image_box.grid(row=0, column=0, rowspan=3, sticky="nw", padx=(0, 18))
        self.type_label = tk.Label(self.detail, text="", bg=COLORS["paper"], fg="#53687a", font=("Segoe UI", 10))
        self.type_label.grid(row=0, column=1, sticky="w")
        self.title_label = tk.Label(self.detail, text="", bg=COLORS["paper"], fg=COLORS["paper_text"], anchor="w", justify=tk.LEFT, wraplength=470, font=("Segoe UI", 22, "bold"))
        self.title_label.grid(row=1, column=1, sticky="ew", pady=(4, 0))
        self.name_en_label = tk.Label(self.detail, text="", bg=COLORS["paper"], fg="#53687a", font=("Segoe UI", 11))
        self.name_en_label.grid(row=2, column=1, sticky="w")
        self.meta_label = tk.Text(self.detail, wrap=tk.WORD, bd=0, height=2, bg=COLORS["paper"], fg="#6f6258", font=("Segoe UI", 10), padx=0, pady=0)
        self.meta_label.tag_configure("meta_link", foreground="#164f86", font=("Segoe UI", 10, "bold", "underline"))
        self.meta_label.configure(state=tk.DISABLED)
        self.meta_label.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(16, 12))
        self.description = tk.Text(self.detail, wrap=tk.WORD, bd=0, bg=COLORS["paper"], fg=COLORS["paper_text"], font=("Segoe UI", 11), padx=0, pady=0)
        self.description.grid(row=4, column=0, columnspan=2, sticky="nsew")
        self.description.tag_configure("heading", font=("Segoe UI", 12, "bold"), spacing1=8, spacing3=4)
        self.description.tag_configure("item_link", foreground="#164f86", font=("Segoe UI", 11, "bold", "underline"))
        self.description.tag_configure("table_card", background="#dde9f3", lmargin1=10, lmargin2=10, rmargin=10, spacing1=5, spacing3=5)
        self.description.tag_configure("table_label", foreground="#53687a", font=("Segoe UI", 10, "bold"))
        self.description.tag_configure("table_muted", foreground="#758698")
        self.description.tag_configure("achievement_name", font=("Segoe UI", 11, "bold"))
        self.description.configure(state=tk.DISABLED)

        self.open_link = tk.Button(self.detail, text="Открыть на вики", command=self._open_selected_link, bg=COLORS["select"], fg="#ffffff", activebackground=COLORS["panel_2"], activeforeground="#ffffff", bd=0, padx=16, pady=10, font=("Segoe UI", 10, "bold"), cursor="hand2")
        self.open_link.grid(row=5, column=0, columnspan=2, sticky="w", pady=(16, 0))

        tk.Label(shell, textvariable=self.status, bg=COLORS["bg"], fg=COLORS["muted"], font=("Segoe UI", 9)).grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self._apply_search()

    def _filter_button(self, parent: tk.Frame, text: str, value: str) -> None:
        button = tk.Radiobutton(
            parent,
            text=text,
            value=value,
            variable=self.filter_section,
            command=self._apply_search,
            indicatoron=False,
            bg=COLORS["panel_2"],
            fg=COLORS["text"],
            selectcolor=COLORS["select"],
            activebackground=COLORS["select"],
            activeforeground=COLORS["text"],
            bd=0,
            padx=12,
            pady=8,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        button.pack(side=tk.LEFT, padx=(0, 8))

    def _show_transformations_section(self, title: str) -> None:
        self._clear()
        self.current_sections = ["transformations"]
        self.query.set("")
        self.selected_key = ("", "")

        shell = tk.Frame(self, bg=COLORS["bg"], padx=22, pady=18)
        shell.pack(fill=tk.BOTH, expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(2, weight=1)

        top = tk.Frame(shell, bg=COLORS["bg"])
        top.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        top.columnconfigure(1, weight=1)
        tk.Button(top, text="← Главная", command=self._show_home, bg=COLORS["panel_2"], fg=COLORS["text"], bd=0, padx=14, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2").grid(row=0, column=0, sticky="w")
        tk.Label(top, text=title, bg=COLORS["bg"], fg=COLORS["heading"], font=("Georgia", 22, "bold")).grid(row=0, column=1, sticky="w", padx=(18, 0))

        controls = tk.Frame(shell, bg=COLORS["panel"], padx=14, pady=12)
        controls.grid(row=1, column=0, sticky="ew")
        controls.columnconfigure(0, weight=1)
        search = tk.Entry(controls, textvariable=self.query, bg=COLORS["paper"], fg=COLORS["paper_text"], insertbackground=COLORS["paper_text"], bd=0, font=("Segoe UI", 13))
        search.grid(row=0, column=0, sticky="ew", ipady=8)
        search.focus_set()
        self.query.trace_add("write", lambda *_: self._apply_transformation_search())

        content = tk.Frame(shell, bg=COLORS["bg"])
        content.grid(row=2, column=0, sticky="nsew", pady=(14, 0))
        content.columnconfigure(0, weight=2)
        content.columnconfigure(1, weight=3)
        content.rowconfigure(0, weight=1)

        left = tk.Frame(content, bg=COLORS["panel"], padx=10, pady=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(left, columns=("name", "summary"), show="headings", selectmode="browse", style="Wiki.Treeview")
        self.tree.heading("name", text="Превращение", anchor=tk.W)
        self.tree.heading("summary", text="Условие", anchor=tk.W)
        self.tree.column("name", width=190, minwidth=140, stretch=True)
        self.tree.column("summary", width=260, minwidth=160, stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", lambda _event: self._show_selected_transformation())
        scroll = tk.Scrollbar(left, orient=tk.VERTICAL, command=self.tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)

        self.detail = tk.Frame(content, bg=COLORS["paper"], padx=22, pady=20)
        self.detail.grid(row=0, column=1, sticky="nsew")
        self.detail.columnconfigure(1, weight=1)
        self.detail.rowconfigure(4, weight=1)
        self.image_box = tk.Canvas(self.detail, width=116, height=116, bg="#d5e2ed", highlightthickness=0)
        self.image_box.grid(row=0, column=0, rowspan=3, sticky="nw", padx=(0, 18))
        self.type_label = tk.Label(self.detail, text="", bg=COLORS["paper"], fg="#53687a", font=("Segoe UI", 10))
        self.type_label.grid(row=0, column=1, sticky="w")
        self.title_label = tk.Label(self.detail, text="", bg=COLORS["paper"], fg=COLORS["paper_text"], anchor="w", justify=tk.LEFT, wraplength=470, font=("Segoe UI", 22, "bold"))
        self.title_label.grid(row=1, column=1, sticky="ew", pady=(4, 0))
        self.name_en_label = tk.Label(self.detail, text="", bg=COLORS["paper"], fg="#53687a", font=("Segoe UI", 11))
        self.name_en_label.grid(row=2, column=1, sticky="w")
        self.meta_label = tk.Label(self.detail, text="", bg=COLORS["paper"], fg="#6f6258", justify=tk.LEFT, wraplength=600, font=("Segoe UI", 10))
        self.meta_label.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(16, 8))
        self.description = tk.Text(self.detail, wrap=tk.WORD, bd=0, bg=COLORS["paper"], fg=COLORS["paper_text"], font=("Segoe UI", 11), padx=0, pady=0)
        self.description.grid(row=4, column=0, columnspan=2, sticky="nsew")
        self.description.tag_configure("heading", font=("Segoe UI", 12, "bold"), spacing1=8, spacing3=4)
        self.description.tag_configure("item_link", foreground="#164f86", font=("Segoe UI", 11, "bold", "underline"))
        self.description.configure(state=tk.DISABLED)
        self.open_link = tk.Button(self.detail, text="Открыть на вики", command=self._open_selected_link, bg=COLORS["select"], fg="#ffffff", activebackground=COLORS["panel_2"], activeforeground="#ffffff", bd=0, padx=16, pady=10, font=("Segoe UI", 10, "bold"), cursor="hand2")
        self.open_link.grid(row=5, column=0, columnspan=2, sticky="w", pady=(16, 0))
        tk.Label(shell, textvariable=self.status, bg=COLORS["bg"], fg=COLORS["muted"], font=("Segoe UI", 9)).grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self._apply_transformation_search()

    def _apply_transformation_search(self) -> None:
        if not hasattr(self, "tree"):
            return
        query = self.query.get().strip().casefold()
        pool = self.section_items
        if query:
            pool = [
                item
                for item in pool
                if query in item.get("name_ru", "").casefold()
                or query in item.get("name_en", "").casefold()
                or query in item.get("condition", "").casefold()
                or query in item.get("effect", "").casefold()
            ]
        self.results = pool
        self.tree.delete(*self.tree.get_children())
        for index, item in enumerate(self.results):
            self.tree.insert("", tk.END, iid=str(index), values=(self._compact_name(item), item.get("condition", "")))
        if self.results:
            self.tree.selection_set("0")
            self.tree.focus("0")
            self._show_transformation(self.results[0])
        else:
            self._show_empty("Ничего не найдено")
        self.status.set(f"Найдено: {len(self.results)} из {len(self.section_items)}")

    def _apply_search(self) -> None:
        if not hasattr(self, "tree"):
            return
        query = self.query.get().strip().casefold()
        section_filter = self.filter_section.get()
        pool = [item for item in self.section_items if section_filter == "all" or item.get("section") == section_filter]
        if query:
            pool = [
                item
                for item in pool
                if query in item.get("name_ru", "").casefold()
                or query in item.get("name_en", "").casefold()
                or query in item.get("summary", "").casefold()
                or query in item.get("description", "").casefold()
            ]
        self.results = pool[:300]

        self.tree.delete(*self.tree.get_children())
        self.list_images = []
        for index, item in enumerate(self.results):
            image = self._load_tk_image(item.get("local_image", ""), max_size=26)
            if image:
                self.list_images.append(image)
            self.tree.insert(
                "",
                tk.END,
                iid=str(index),
                text="",
                image=image,
                values=(item.get("type_label", ""), self._compact_name(item)),
            )
        if self.results:
            self.tree.selection_set("0")
            self.tree.focus("0")
            self._show_item(self.results[0])
        else:
            self._show_empty("Ничего не найдено")
        self.status.set(f"Найдено: {len(self.results)} из {len(pool)}")

    def _compact_name(self, item: dict[str, str]) -> str:
        english = item.get("name_en", "")
        return f"{item.get('name_ru', '')} / {english}" if english else item.get("name_ru", "")

    def _show_selected(self) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        index = int(selection[0])
        if 0 <= index < len(self.results):
            self._show_item(self.results[index])

    def _show_selected_transformation(self) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        index = int(selection[0])
        if 0 <= index < len(self.results):
            self._show_transformation(self.results[index])

    def _draw_placeholder(self, item: dict[str, str] | None) -> None:
        self.image_box.delete("all")
        self.current_image = None
        width = int(self.image_box.cget("width"))
        height = int(self.image_box.cget("height"))
        center_x = width // 2
        center_y = height // 2
        if item and item.get("local_image"):
            image = self._load_tk_image(item["local_image"], max_size=min(width, height) - 18)
            if image:
                self.current_image = image
                self.image_box.create_rectangle(0, 0, width, height, fill="#d5e2ed", outline="")
                self.image_box.create_image(center_x, center_y, image=image)
                return
        self.image_box.create_rectangle(0, 0, width, height, fill="#d5e2ed", outline="")
        self.image_box.create_rectangle(12, 12, width - 12, height - 12, fill="#c1d2e1", outline="#9eb5c8")
        text = "IMG" if item and item.get("image_url") else "?"
        self.image_box.create_text(center_x, center_y, text=text, fill="#587089", font=("Segoe UI", 15, "bold"))

    def _show_item(self, item: dict[str, str]) -> None:
        item_key = self._item_key(item)
        if item_key == self.selected_key:
            return
        if item.get("section") == "rooms":
            self._show_room(item, item_key)
            return
        self.selected_key = item_key
        self.selected_item = item
        self._draw_placeholder(item)
        self.type_label.configure(text=f"#{item.get('id', '')}")
        self.title_label.configure(text=item.get("name_ru", ""))
        self.name_en_label.configure(text=item.get("name_en", ""))
        meta = []
        if item.get("charge"):
            meta.append(f"Заряд: {item['charge']}")
        if item.get("unlock"):
            meta.append(f"Разблокировка: {item['unlock']}")
        self._render_item_meta(meta, item.get("transformation", ""))
        self.description.configure(state=tk.NORMAL)
        self.description.delete("1.0", tk.END)
        self.related_images = []
        details = item.get("details", {})
        if not isinstance(details, dict):
            details = {}
        blocks = [
            ("Эффект", str(details.get("effect", "")).strip()),
            ("Взаимодействия", str(details.get("interactions", "")).strip()),
            ("Связанные достижения", str(details.get("achievements", "")).strip()),
        ]
        rendered = False
        for heading, body in blocks:
            if not body:
                continue
            if rendered:
                self.description.insert(tk.END, "\n\n")
            self.description.insert(tk.END, f"{heading}\n", ("heading",))
            if heading == "Взаимодействия":
                self._insert_rich_interactions(body, item)
            else:
                self.description.insert(tk.END, body)
            rendered = True
        if not rendered:
            self.description.insert(tk.END, item.get("description", "").strip() or "Описание не найдено.")
        self.description.configure(state=tk.DISABLED)

    def _show_room(self, item: dict[str, str], item_key: tuple[str, str]) -> None:
        self.selected_key = item_key
        self.selected_item = item
        self._draw_placeholder(item)
        self.type_label.configure(text=f"#{item.get('id', '')}")
        self.title_label.configure(text=item.get("name_ru", ""))
        self.name_en_label.configure(text=item.get("name_en", ""))
        self._clear_meta()
        self.description.configure(state=tk.NORMAL)
        self.description.delete("1.0", tk.END)
        self.related_images = []
        self.example_image = None

        details = item.get("details", {})
        if not isinstance(details, dict):
            details = {}
        blocks = details.get("blocks", [])
        rendered = False
        rendered = self._insert_room_example(item, rendered)
        if isinstance(blocks, list) and blocks:
            for block in blocks:
                if isinstance(block, dict):
                    rendered = self._insert_room_block(block, rendered)
        else:
            fallback_blocks = [
                ("Описание комнаты", str(details.get("room_description", "")).strip()),
                ("Особенности комнаты", str(details.get("features", "")).strip()),
            ]
            for heading, body in fallback_blocks:
                rendered = self._insert_text_block(heading, body, rendered)

        if not blocks:
            rendered = self._insert_text_block("Разблокируемые артефакты", str(details.get("unlocks", "")).strip(), rendered)
            rendered = self._insert_text_block("Связанные достижения", str(details.get("achievements", "")).strip(), rendered)
            item_pool = details.get("item_pool", [])
            if isinstance(item_pool, list) and item_pool:
                if rendered:
                    self.description.insert(tk.END, "\n\n")
                self.description.insert(tk.END, "Предметы комнаты\n", ("heading",))
                self._insert_link_records(item_pool)
                rendered = True
            rendered = self._insert_text_block("Примечания", str(details.get("notes", "")).strip(), rendered)

        if not rendered:
            self.description.insert(tk.END, item.get("description", "").strip() or "Описание комнаты не найдено.")
        self.description.configure(state=tk.DISABLED)

    def _insert_room_example(self, item: dict[str, str], rendered: bool) -> bool:
        example = self._load_tk_image(item.get("local_example_image", ""), max_size=360)
        if not example:
            return rendered
        if rendered:
            self.description.insert(tk.END, "\n\n")
        self.description.insert(tk.END, "Пример комнаты\n", ("heading",))
        self.example_image = example
        self.description.image_create(tk.END, image=example)
        return True

    def _insert_room_block(self, block: dict[str, object], rendered: bool) -> bool:
        block_type = str(block.get("type", "text"))
        title = str(block.get("title", "")).strip()
        if block_type == "text":
            return self._insert_text_block(title, str(block.get("body", "")).strip(), rendered)
        if block_type == "item_list":
            items = block.get("items", [])
            if not isinstance(items, list) or not items:
                return rendered
            if rendered:
                self.description.insert(tk.END, "\n\n")
            self.description.insert(tk.END, f"{title}\n", ("heading",))
            self._insert_link_records(items)
            return True
        if block_type == "linked_item_list":
            items = block.get("items", [])
            if not isinstance(items, list) or not items:
                return rendered
            if rendered:
                self.description.insert(tk.END, "\n\n")
            self.description.insert(tk.END, f"{title}\n", ("heading",))
            self._insert_linked_item_records(items)
            return True
        if block_type == "achievement_list":
            items = block.get("items", [])
            if not isinstance(items, list) or not items:
                return rendered
            if rendered:
                self.description.insert(tk.END, "\n\n")
            self.description.insert(tk.END, f"{title}\n", ("heading",))
            self._insert_achievement_records(items)
            return True
        if block_type == "grouped_item_list":
            groups = block.get("groups", [])
            if not isinstance(groups, list) or not groups:
                return rendered
            if rendered:
                self.description.insert(tk.END, "\n\n")
            self.description.insert(tk.END, f"{title}\n", ("heading",))
            self._insert_grouped_item_records(groups)
            return True
        if block_type == "table":
            columns = block.get("columns", [])
            rows = block.get("rows", [])
            muted_columns = block.get("muted_columns", [])
            if not isinstance(columns, list) or not isinstance(rows, list) or not columns or not rows:
                return rendered
            if rendered:
                self.description.insert(tk.END, "\n\n")
            self.description.insert(tk.END, f"{title}\n", ("heading",))
            self._insert_table(columns, rows, muted_columns if isinstance(muted_columns, list) else [])
            return True
        return rendered

    def _insert_table(self, columns: list[object], rows: list[object], muted_columns: list[object] | None = None) -> None:
        normalized_rows = []
        for row in rows:
            if isinstance(row, list):
                normalized_rows.append([str(value) for value in row])
        headers = [str(value) for value in columns]
        muted = {str(value) for value in (muted_columns or [])}
        if not headers or not normalized_rows:
            return
        width = max(len(headers), *(len(row) for row in normalized_rows))
        headers += [""] * (width - len(headers))
        normalized_rows = [row + [""] * (width - len(row)) for row in normalized_rows]
        for row_index, row in enumerate(normalized_rows, start=1):
            if row_index > 1:
                self.description.insert(tk.END, "\n")
            for column, value in zip(headers, row):
                value = value.strip()
                if not value:
                    continue
                self.description.insert(tk.END, f"{column}: ", ("table_card", "table_label"))
                tags = ("table_card", "table_muted") if column in muted else ("table_card",)
                self.description.insert(tk.END, value.replace("\n", " "), tags)
                self.description.insert(tk.END, "\n", ("table_card",))

    def _insert_text_block(self, heading: str, body: str, rendered: bool) -> bool:
        if not body:
            return rendered
        if rendered:
            self.description.insert(tk.END, "\n\n")
        self.description.insert(tk.END, f"{heading}\n", ("heading",))
        self.description.insert(tk.END, body)
        return True

    def _show_empty(self, message: str) -> None:
        self.selected_item = None
        self.selected_key = ("", "")
        self._draw_placeholder(None)
        self.type_label.configure(text="")
        self.title_label.configure(text=message)
        self.name_en_label.configure(text="")
        self._clear_meta()
        self.description.configure(state=tk.NORMAL)
        self.description.delete("1.0", tk.END)
        self.description.configure(state=tk.DISABLED)

    def _show_transformation(self, item: dict[str, str]) -> None:
        item_key = self._item_key(item)
        if item_key == self.selected_key:
            return
        self.selected_key = item_key
        self.selected_item = item
        self._draw_placeholder(item)
        self.type_label.configure(text=f"#{item.get('id', '')}")
        self.title_label.configure(text=item.get("name_ru", ""))
        self.name_en_label.configure(text=item.get("name_en", ""))
        self.meta_label.configure(text=f"Условие: {item.get('condition', '')}")
        self.description.configure(state=tk.NORMAL)
        self.description.delete("1.0", tk.END)
        self.related_images = []
        self.description.insert(tk.END, "Эффект\n", ("heading",))
        self.description.insert(tk.END, item.get("effect", "") or "Эффект не найден.")
        self.description.insert(tk.END, "\n\nСписок предметов\n", ("heading",))
        self._insert_transformation_items(item)
        self.description.configure(state=tk.DISABLED)

    def _clear_meta(self) -> None:
        if isinstance(self.meta_label, tk.Text):
            self.meta_label.configure(state=tk.NORMAL)
            self.meta_label.delete("1.0", tk.END)
            self.meta_label.configure(state=tk.DISABLED)
        else:
            self.meta_label.configure(text="")

    def _render_item_meta(self, meta_parts: list[str], transformation_name: str) -> None:
        self.meta_label.configure(state=tk.NORMAL)
        self.meta_label.delete("1.0", tk.END)
        if meta_parts:
            self.meta_label.insert(tk.END, " | ".join(meta_parts))
        if transformation_name:
            if meta_parts:
                self.meta_label.insert(tk.END, " | ")
            self.meta_label.insert(tk.END, "Превращение: ")
            transformation = self._find_transformation(transformation_name)
            if transformation:
                tag = f"meta_transformation_{transformation.get('id', '')}"
                self.meta_label.tag_configure(tag, foreground="#164f86", font=("Segoe UI", 10, "bold", "underline"))
                self.meta_label.tag_bind(tag, "<Button-1>", lambda _event, item=transformation: self._jump_to_transformation(item))
                self.meta_label.tag_bind(tag, "<Enter>", lambda _event: self.meta_label.configure(cursor="hand2"))
                self.meta_label.tag_bind(tag, "<Leave>", lambda _event: self.meta_label.configure(cursor=""))
                self.meta_label.insert(tk.END, transformation_name, ("meta_link", tag))
            else:
                self.meta_label.insert(tk.END, transformation_name)
        self.meta_label.configure(state=tk.DISABLED)

    def _insert_transformation_items(self, transformation: dict[str, str]) -> None:
        items = transformation.get("items", [])
        if not isinstance(items, list) or not items:
            self.description.insert(tk.END, "Предметы не найдены.")
            return
        self._insert_link_records(items)

    def _insert_link_records(self, links: list[object]) -> None:
        for index, link in enumerate(links):
            if not isinstance(link, dict):
                continue
            target = self._find_item_by_name_or_url(str(link.get("name", "")), str(link.get("wiki_url", "")))
            if index:
                self.description.insert(tk.END, "\n")
            self.description.insert(tk.END, "- ")
            if target:
                image = self._load_tk_image(target.get("local_image", ""), max_size=24)
                if image:
                    self.related_images.append(image)
                    self.description.image_create(tk.END, image=image, padx=2)
                    self.description.insert(tk.END, " ")
                tag = f"item_link_{target.get('section', '')}_{target.get('id', '')}"
                self.description.tag_configure(tag, foreground="#164f86", font=("Segoe UI", 11, "bold", "underline"))
                self.description.tag_bind(tag, "<Button-1>", lambda _event, item=target: self._jump_to_item(item))
                self.description.tag_bind(tag, "<Enter>", lambda _event: self.description.configure(cursor="hand2"))
                self.description.tag_bind(tag, "<Leave>", lambda _event: self.description.configure(cursor=""))
                self.description.insert(tk.END, str(link.get("name", "")), ("item_link", tag))
            else:
                self.description.insert(tk.END, str(link.get("name", "")))

    def _insert_linked_item_records(self, links: list[object]) -> None:
        for index, link in enumerate(links):
            if not isinstance(link, dict):
                continue
            target = self._find_item_by_name_or_url(str(link.get("name", "")), str(link.get("wiki_url", "")))
            description = str(link.get("description", "")).strip()
            if index:
                self.description.insert(tk.END, "\n")
            self.description.insert(tk.END, "- ")
            if target:
                image = self._load_tk_image(target.get("local_image", ""), max_size=24)
                if image:
                    self.related_images.append(image)
                    self.description.image_create(tk.END, image=image, padx=2)
                    self.description.insert(tk.END, " ")
                tag = f"item_link_{target.get('section', '')}_{target.get('id', '')}"
                self.description.tag_configure(tag, foreground="#164f86", font=("Segoe UI", 11, "bold", "underline"))
                self.description.tag_bind(tag, "<Button-1>", lambda _event, item=target: self._jump_to_item(item))
                self.description.tag_bind(tag, "<Enter>", lambda _event: self.description.configure(cursor="hand2"))
                self.description.tag_bind(tag, "<Leave>", lambda _event: self.description.configure(cursor=""))
                self.description.insert(tk.END, str(link.get("name", "")), ("item_link", tag))
            else:
                self.description.insert(tk.END, str(link.get("name", "")))
            if description:
                self.description.insert(tk.END, f" - {description}")

    def _insert_achievement_records(self, records: list[object]) -> None:
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                continue
            name = str(record.get("name", "")).strip()
            description = str(record.get("description", "")).strip()
            if not name:
                continue
            if index:
                self.description.insert(tk.END, "\n")
            self.description.insert(tk.END, "- ")
            self.description.insert(tk.END, name, ("achievement_name",))
            if description:
                self.description.insert(tk.END, f" - {description}")

    def _insert_grouped_item_records(self, groups: list[object]) -> None:
        rendered_group = False
        for group in groups:
            if not isinstance(group, dict):
                continue
            title = str(group.get("title", "")).strip()
            items = group.get("items", [])
            if not isinstance(items, list) or not items:
                continue
            if rendered_group:
                self.description.insert(tk.END, "\n\n")
            if title:
                self.description.insert(tk.END, f"{title}\n", ("table_label",))
            self._insert_link_records(items)
            rendered_group = True

    def _find_related_items_uncached(self, interactions: str, current_item: dict[str, str] | None) -> list[dict[str, str]]:
        if not interactions or not self.related_pattern:
            return []
        found: list[tuple[int, dict[str, str]]] = []
        used: set[tuple[str, str]] = set()
        text = interactions.casefold()
        current_key = self._item_key(current_item)
        for match in self.related_pattern.finditer(text):
            for item in self.name_lookup.get(match.group(1).casefold(), []):
                key = self._item_key(item)
                if key == current_key or key in used:
                    continue
                used.add(key)
                found.append((match.start(), item))
                break
        found.sort(key=lambda pair: pair[0])
        return [item for _, item in found[:12]]

    def _insert_rich_interactions(self, text: str, current_item: dict[str, str]) -> None:
        pattern = self.related_pattern
        if not pattern:
            self.description.insert(tk.END, text)
            return
        current_key = self._item_key(current_item)
        position = 0
        active_tags: set[str] = set()
        rendered_links = 0
        for match in pattern.finditer(text.casefold()):
            if rendered_links >= 40:
                break
            item = self._matched_item(match.group(1), current_key)
            if not item:
                continue
            self.description.insert(tk.END, text[position : match.start()])
            image = self._load_tk_image(item.get("local_image", ""), max_size=22)
            if image:
                self.related_images.append(image)
                self.description.image_create(tk.END, image=image, padx=2)
                self.description.insert(tk.END, " ")
            tag = f"item_link_{item.get('section', '')}_{item.get('id', '')}"
            if tag not in active_tags:
                self.description.tag_configure(tag, foreground="#164f86", font=("Segoe UI", 11, "bold", "underline"))
                self.description.tag_bind(tag, "<Button-1>", lambda _event, target=item: self._jump_to_item(target))
                self.description.tag_bind(tag, "<Enter>", lambda _event: self.description.configure(cursor="hand2"))
                self.description.tag_bind(tag, "<Leave>", lambda _event: self.description.configure(cursor=""))
                active_tags.add(tag)
            self.description.insert(tk.END, text[match.start() : match.end()], ("item_link", tag))
            position = match.end()
            rendered_links += 1
        self.description.insert(tk.END, text[position:])

    def _matched_item(self, matched_name: str, current_key: tuple[str, str]) -> dict[str, str] | None:
        for item in self.name_lookup.get(matched_name.casefold(), []):
            key = self._item_key(item)
            if key != current_key:
                return item
        return None

    def _load_tk_image(self, local_image: str, max_size: int) -> tk.PhotoImage | None:
        if not local_image:
            return None
        cache_key = (local_image, max_size)
        if cache_key in self.photo_cache:
            return self.photo_cache[cache_key]
        image_path = ROOT_DIR / local_image
        if not image_path.exists():
            return None
        try:
            image = tk.PhotoImage(file=str(image_path))
        except tk.TclError:
            return None
        factor = max(1, (max(image.width(), image.height()) + max_size - 1) // max_size)
        cached = image.subsample(factor, factor) if factor > 1 else image
        self.photo_cache[cache_key] = cached
        return cached

    def _jump_to_item(self, item: dict[str, str] | None) -> None:
        if not item:
            return
        if item.get("section") not in self.current_sections:
            self._load_sections(["artifacts", "trinkets"])
            self._show_items_section("Артефакты / Брелоки", ["artifacts", "trinkets"])
            self.query.set(item.get("name_ru", ""))
            self._apply_search()
        self._show_item(item)
        if self._select_tree_item(item):
            return
        self.filter_section.set("all")
        self.query.set(item.get("name_ru", ""))
        self._apply_search()
        self._show_item(item)
        self._select_tree_item(item)

    def _jump_to_transformation(self, item: dict[str, str]) -> None:
        if self.current_sections != ["transformations"]:
            self._load_sections(["transformations"])
            self._show_transformations_section("Превращения")
            self.query.set(item.get("name_ru", ""))
            self._apply_transformation_search()
        self._show_transformation(item)
        self._select_tree_item(item)

    def _select_tree_item(self, item: dict[str, str]) -> bool:
        for iid in self.tree.get_children():
            try:
                candidate = self.results[int(iid)]
            except (ValueError, IndexError):
                continue
            if self._item_key(candidate) == self._item_key(item):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
                return True
        return False

    def _open_selected_link(self) -> None:
        if self.selected_item and self.selected_item.get("wiki_url"):
            webbrowser.open(self.selected_item["wiki_url"])

    def _rebuild_data(self) -> None:
        if self.rebuild_running:
            self.status.set("Обновление уже выполняется...")
            return
        self.rebuild_running = True
        self.status.set("Обновляю локальную базу в фоне...")
        thread = threading.Thread(target=self._rebuild_worker, daemon=True)
        thread.start()
        self.after(150, self._poll_rebuild_queue)

    def _rebuild_worker(self) -> None:
        command = [sys.executable, str(SCRIPT_DIR / "build_data.py")]
        try:
            process = subprocess.Popen(
                command,
                cwd=str(ROOT_DIR),
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=1,
            )
        except OSError as error:
            self.rebuild_queue.put(("error", str(error)))
            return

        assert process.stdout is not None
        last_line = ""
        for line in process.stdout:
            last_line = line.strip()
            if last_line:
                self.rebuild_queue.put(("log", last_line))
        return_code = process.wait()
        if return_code:
            self.rebuild_queue.put(("error", last_line or f"build_data.py завершился с кодом {return_code}"))
        else:
            self.rebuild_queue.put(("done", "Локальная база обновлена."))

    def _poll_rebuild_queue(self) -> None:
        should_continue = self.rebuild_running
        while True:
            try:
                kind, message = self.rebuild_queue.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self.status.set(message)
            elif kind == "error":
                self.rebuild_running = False
                should_continue = False
                self.status.set("Обновление базы не удалось.")
                messagebox.showerror("Ошибка обновления", message)
            elif kind == "done":
                self.rebuild_running = False
                should_continue = False
                self._load_catalog()
                self.status.set(message)
                messagebox.showinfo("Готово", message)
                self._show_home()
        if should_continue:
            self.after(150, self._poll_rebuild_queue)


if __name__ == "__main__":
    app = IsaacWikiApp()
    app.mainloop()
