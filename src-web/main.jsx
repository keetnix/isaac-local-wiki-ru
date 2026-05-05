import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { ArrowLeft, ExternalLink, Home, RefreshCw, Search } from "lucide-react";
import { invoke } from "@tauri-apps/api/core";
import "./styles.css";

const SECTION_LABELS = {
  artifacts: "Артефакты",
  trinkets: "Брелоки",
  transformations: "Превращения",
  rooms: "Комнаты",
};

const TYPE_LABELS = {
  artifacts: "Артефакт",
  trinkets: "Брелок",
  transformations: "Превращение",
  rooms: "Комната",
};

const HOME_SECTIONS = [
  {
    id: "items",
    title: "Артефакты / Брелоки",
    subtitle: "Предметы, брелоки, эффекты, взаимодействия и достижения",
    sections: ["artifacts", "trinkets"],
  },
  {
    id: "transformations",
    title: "Превращения",
    subtitle: "Условия, эффекты и связанные предметы",
    sections: ["transformations"],
  },
  {
    id: "rooms",
    title: "Комнаты",
    subtitle: "Описание комнат, примеры, таблицы и списки предметов",
    sections: ["rooms"],
  },
];

const isTauri = () => Boolean(window.__TAURI_INTERNALS__);
const imageCache = new Map();

async function readDataFile(relativePath) {
  if (isTauri()) {
    return JSON.parse(await invoke("read_data_file", { relativePath }));
  }
  const response = await fetch(`/data/${relativePath}`);
  if (!response.ok) {
    throw new Error(`Не удалось загрузить data/${relativePath}`);
  }
  return response.json();
}

function stripDataPrefix(path) {
  return String(path || "").replace(/^data[\\/]/, "");
}

async function resolveImage(path) {
  if (!path) return "";
  if (imageCache.has(path)) return imageCache.get(path);
  let resolved = "";
  if (isTauri()) {
    const relativePath = stripDataPrefix(path);
    const bytes = await invoke("read_data_file_bytes", { relativePath });
    const blob = new Blob([new Uint8Array(bytes)], { type: imageMimeType(relativePath) });
    resolved = URL.createObjectURL(blob);
  } else {
    resolved = `/${String(path).replaceAll("\\", "/")}`;
  }
  imageCache.set(path, resolved);
  return resolved;
}

function imageMimeType(path) {
  const normalized = String(path).toLowerCase();
  if (normalized.endsWith(".jpg") || normalized.endsWith(".jpeg")) return "image/jpeg";
  if (normalized.endsWith(".gif")) return "image/gif";
  if (normalized.endsWith(".webp")) return "image/webp";
  return "image/png";
}

function AssetImage({ path, alt = "", className = "", fallback = "?" }) {
  const [src, setSrc] = useState("");

  useEffect(() => {
    let active = true;
    resolveImage(path).then((value) => {
      if (active) setSrc(value);
    });
    return () => {
      active = false;
    };
  }, [path]);

  if (!src) return <span className={`image-fallback ${className}`}>{fallback}</span>;
  return <img className={className} src={src} alt={alt} loading="lazy" />;
}

function normalize(value) {
  return String(value || "").trim().toLocaleLowerCase("ru-RU");
}

function itemKey(item) {
  return `${item?.section || ""}:${item?.id || ""}`;
}

function App() {
  const [allItems, setAllItems] = useState([]);
  const [view, setView] = useState("home");
  const [activeSections, setActiveSections] = useState([]);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(null);
  const [status, setStatus] = useState("Загружаю локальную базу...");

  useEffect(() => {
    Promise.all(
      ["artifacts", "trinkets", "transformations", "rooms"].map(async (section) => {
        const records = await readDataFile(`sections/${section}.json`);
        return records.map((item) => ({ ...item, section: item.section || section }));
      }),
    )
      .then((groups) => {
        const items = groups.flat();
        setAllItems(items);
        setStatus(`Загружено записей: ${items.length}`);
      })
      .catch((error) => setStatus(`Ошибка загрузки базы: ${formatError(error)}`));
  }, []);

  const linkableItems = useMemo(
    () => allItems.filter((item) => ["artifacts", "trinkets"].includes(item.section)),
    [allItems],
  );

  const nameLookup = useMemo(() => {
    const map = new Map();
    for (const item of linkableItems) {
      for (const name of [item.name_ru, item.name_en]) {
        if (name) map.set(normalize(name), item);
      }
    }
    return map;
  }, [linkableItems]);

  const namePattern = useMemo(() => {
    const names = [...nameLookup.keys()].filter(Boolean).sort((a, b) => b.length - a.length);
    if (!names.length) return null;
    return new RegExp(`(${names.map(escapeRegExp).join("|")})`, "giu");
  }, [nameLookup]);

  const results = useMemo(() => {
    const pool = allItems.filter((item) => activeSections.includes(item.section));
    const q = normalize(query);
    if (!q) return pool;
    return pool.filter((item) =>
      [item.name_ru, item.name_en, item.summary, item.description, item.type_label]
        .map(normalize)
        .some((value) => value.includes(q)),
    );
  }, [activeSections, allItems, query]);

  function openSection(sectionConfig) {
    setActiveSections(sectionConfig.sections);
    setView(sectionConfig.id);
    setQuery("");
    const first = allItems.find((item) => sectionConfig.sections.includes(item.section));
    setSelected(first || null);
  }

  function jumpToItem(item) {
    if (!item) return;
    if (!activeSections.includes(item.section)) {
      const target = item.section === "transformations" ? HOME_SECTIONS[1] : item.section === "rooms" ? HOME_SECTIONS[2] : HOME_SECTIONS[0];
      setActiveSections(target.sections);
      setView(target.id);
    }
    setSelected(item);
    setQuery(item.name_ru || "");
  }

  const currentTitle = HOME_SECTIONS.find((section) => section.id === view)?.title || "";

  if (view === "home") {
    return (
      <main className="home-screen">
        <section className="home-hero">
          <div>
            <p className="eyebrow">Локальная база</p>
            <h1>Isaac Local Wiki RU</h1>
            <p>Офлайн-поиск по русской Binding of Isaac Wiki: предметы, брелоки, превращения и комнаты.</p>
          </div>
          <button className="ghost-button" type="button" title="Обновление базы пока выполняется через Python-скрипты">
            <RefreshCw size={17} />
            Обновление базы через scripts
          </button>
        </section>

        <section className="section-grid">
          {HOME_SECTIONS.map((section) => (
            <button key={section.id} className="section-tile" type="button" onClick={() => openSection(section)}>
              <span>{section.title}</span>
              <small>{section.subtitle}</small>
            </button>
          ))}
        </section>
        <p className="status-line">{status}</p>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <button className="nav-button" type="button" onClick={() => setView("home")}>
          <ArrowLeft size={17} />
          Главная
        </button>
        <h1>{currentTitle}</h1>
      </header>

      <section className="search-row">
        <Search size={18} />
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Начните вводить название..." />
      </section>

      <section className="workspace">
        <aside className="result-list">
          {results.map((item) => (
            <button
              key={itemKey(item)}
              className={`result-row ${itemKey(item) === itemKey(selected) ? "active" : ""}`}
              type="button"
              onClick={() => setSelected(item)}
            >
              <AssetImage path={item.local_image} alt={item.name_ru} className="result-icon" />
              <span className="result-title">
                {item.name_ru}
                {item.name_en ? <small>{item.name_en}</small> : null}
              </span>
            </button>
          ))}
        </aside>

        <article className="detail-panel">
          {selected ? (
            <DetailCard item={selected} nameLookup={nameLookup} namePattern={namePattern} onJump={jumpToItem} />
          ) : (
            <div className="empty-state">Выберите запись слева.</div>
          )}
        </article>
      </section>
      <p className="status-line">Найдено: {results.length}</p>
    </main>
  );
}

function DetailCard({ item, nameLookup, namePattern, onJump }) {
  if (item.section === "rooms") {
    return <RoomCard item={item} nameLookup={nameLookup} onJump={onJump} />;
  }
  if (item.section === "transformations") {
    return <TransformationCard item={item} nameLookup={nameLookup} onJump={onJump} />;
  }
  return <ItemCard item={item} nameLookup={nameLookup} namePattern={namePattern} onJump={onJump} />;
}

function CardHeader({ item }) {
  const typeLabel = item.type_label || TYPE_LABELS[item.section] || "";
  return (
    <header className="card-header">
      <AssetImage path={item.local_image} alt={item.name_ru} className="hero-icon" />
      <div>
        <p className="id-line">#{item.id}{typeLabel ? ` ${typeLabel}` : ""}</p>
        <h2>{item.name_ru}</h2>
        {item.name_en ? <p className="english-name">{item.name_en}</p> : null}
      </div>
    </header>
  );
}

function ItemCard({ item, nameLookup, namePattern, onJump }) {
  const details = item.details || {};
  return (
    <>
      <CardHeader item={item} />
      <MetaLine item={item} />
      <TextSection title="Эффект" body={details.effect || item.description} />
      <RichTextSection title="Взаимодействия" body={details.interactions} nameLookup={nameLookup} namePattern={namePattern} onJump={onJump} />
      <TextSection title="Связанные достижения" body={details.achievements} />
      <WikiLink url={item.wiki_url} />
    </>
  );
}

function TransformationCard({ item, nameLookup, onJump }) {
  return (
    <>
      <CardHeader item={item} />
      <p className="meta-line">Условие: {item.condition}</p>
      <TextSection title="Эффект" body={item.effect} />
      <section className="detail-section">
        <h3>Список предметов</h3>
        <LinkedGrid items={item.items || []} nameLookup={nameLookup} onJump={onJump} />
      </section>
      <WikiLink url={item.wiki_url} />
    </>
  );
}

function RoomCard({ item, nameLookup, onJump }) {
  const blocks = Array.isArray(item.details?.blocks) ? item.details.blocks : [];
  return (
    <>
      <CardHeader item={item} />
      {item.local_example_image ? (
        <section className="detail-section">
          <h3>Пример комнаты</h3>
          <AssetImage path={item.local_example_image} alt={`Пример: ${item.name_ru}`} className="room-example" />
        </section>
      ) : null}
      {blocks.map((block, index) => (
        <RoomBlock key={`${block.title || block.type}-${index}`} block={block} nameLookup={nameLookup} onJump={onJump} />
      ))}
      <WikiLink url={item.wiki_url} />
    </>
  );
}

function RoomBlock({ block, nameLookup, onJump }) {
  if (block.type === "text") return <TextSection title={block.title} body={block.body} />;
  if (block.type === "item_list" || block.type === "linked_item_list") {
    return (
      <section className="detail-section">
        <h3>{block.title}</h3>
        <LinkedList items={block.items || []} nameLookup={nameLookup} onJump={onJump} showDescription={block.type === "linked_item_list"} />
      </section>
    );
  }
  if (block.type === "grouped_item_list") {
    return (
      <section className="detail-section">
        <h3>{block.title}</h3>
        <div className="grouped-list">
          {(block.groups || []).map((group) => (
            <div className="item-group" key={group.title}>
              <h4>{group.title}</h4>
              <LinkedGrid items={group.items || []} nameLookup={nameLookup} onJump={onJump} />
            </div>
          ))}
        </div>
      </section>
    );
  }
  if (block.type === "achievement_list") {
    return (
      <section className="detail-section">
        <h3>{block.title}</h3>
        <ul className="plain-list">
          {(block.items || []).map((achievement, index) => (
            <li key={`${achievement.name}-${index}`}>
              <strong>{achievement.name}</strong>
              {achievement.description ? ` - ${achievement.description}` : ""}
            </li>
          ))}
        </ul>
      </section>
    );
  }
  if (block.type === "table") return <TableCards block={block} />;
  return null;
}

function TableCards({ block }) {
  const muted = new Set(block.muted_columns || []);
  return (
    <section className="detail-section">
      <h3>{block.title}</h3>
      <div className="table-card-list">
        {(block.rows || []).map((row, rowIndex) => (
          <div className="table-card" key={rowIndex}>
            {(block.columns || []).map((column, columnIndex) => {
              const value = row[columnIndex];
              if (!value) return null;
              return (
                <p key={column}>
                  <strong>{column}:</strong>
                  <span className={muted.has(column) ? "muted-value" : ""}>{String(value).replaceAll("\n", " ")}</span>
                </p>
              );
            })}
          </div>
        ))}
      </div>
    </section>
  );
}

function MetaLine({ item }) {
  const values = [];
  if (item.charge) values.push(`Заряд: ${item.charge}`);
  if (item.unlock) values.push(`Разблокировка: ${item.unlock}`);
  if (item.transformation) values.push(`Превращение: ${item.transformation}`);
  if (!values.length) return null;
  return <p className="meta-line">{values.join(" | ")}</p>;
}

function TextSection({ title, body }) {
  if (!body) return null;
  return (
    <section className="detail-section">
      <h3>{title}</h3>
      <TextBody body={body} />
    </section>
  );
}

function RichTextSection({ title, body, nameLookup, namePattern, onJump }) {
  if (!body) return null;
  return (
    <section className="detail-section">
      <h3>{title}</h3>
      <div className="text-body">
        {splitLines(body).map((line, index) => (
          <p key={index}>{renderInlineLinks(line, nameLookup, namePattern, onJump)}</p>
        ))}
      </div>
    </section>
  );
}

function TextBody({ body }) {
  return (
    <div className="text-body">
      {splitLines(body).map((line, index) => (
        <p key={index}>{line}</p>
      ))}
    </div>
  );
}

function splitLines(body) {
  return String(body || "")
    .split(/\n+/)
    .map((line) => line.trim())
    .filter(Boolean);
}

function renderInlineLinks(line, nameLookup, namePattern, onJump) {
  if (!namePattern) return line;
  const parts = [];
  let lastIndex = 0;
  for (const match of line.matchAll(namePattern)) {
    const matched = match[0];
    const start = match.index || 0;
    const item = nameLookup.get(normalize(matched));
    if (!item) continue;
    if (start > lastIndex) parts.push(line.slice(lastIndex, start));
    parts.push(<InlineItemLink key={`${start}-${matched}`} item={item} label={matched} onJump={onJump} />);
    lastIndex = start + matched.length;
  }
  if (lastIndex < line.length) parts.push(line.slice(lastIndex));
  return parts.length ? parts : line;
}

function InlineItemLink({ item, label, onJump }) {
  return (
    <button className="inline-item-link" type="button" onClick={() => onJump(item)}>
      <AssetImage path={item.local_image} alt="" className="inline-icon" />
      {label}
    </button>
  );
}

function LinkedList({ items, nameLookup, onJump, showDescription = false }) {
  return (
    <ul className="linked-list">
      {items.map((link, index) => {
        const target = findLocalItem(link, nameLookup);
        return (
          <li key={`${link.name}-${index}`}>
            <LinkedItem item={target} label={link.name} onJump={onJump} />
            {showDescription && link.description ? <span className="item-description"> - {link.description}</span> : null}
          </li>
        );
      })}
    </ul>
  );
}

function LinkedGrid({ items, nameLookup, onJump }) {
  return (
    <div className="linked-grid">
      {items.map((link, index) => {
        const target = findLocalItem(link, nameLookup);
        return <LinkedItem key={`${link.name}-${index}`} item={target} label={link.name} onJump={onJump} boxed />;
      })}
    </div>
  );
}

function LinkedItem({ item, label, onJump, boxed = false }) {
  if (!item) return <span className={boxed ? "linked-chip" : "missing-link"}>{label}</span>;
  return (
    <button className={boxed ? "linked-chip" : "linked-text"} type="button" onClick={() => onJump(item)}>
      <AssetImage path={item.local_image} alt="" className="chip-icon" />
      <span>{label}</span>
    </button>
  );
}

function findLocalItem(link, nameLookup) {
  if (!link) return null;
  return nameLookup.get(normalize(link.name)) || null;
}

function WikiLink({ url }) {
  if (!url) return null;
  const handleOpen = async () => {
    if (isTauri()) {
      await invoke("open_external_url", { url });
      return;
    }
    window.open(url, "_blank", "noopener,noreferrer");
  };
  return (
    <button className="wiki-link" type="button" onClick={handleOpen}>
      <ExternalLink size={16} />
      Открыть на вики
    </button>
  );
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function formatError(error) {
  if (typeof error === "string") return error;
  if (error?.message) return error.message;
  try {
    return JSON.stringify(error);
  } catch {
    return String(error);
  }
}

createRoot(document.getElementById("root")).render(<App />);
