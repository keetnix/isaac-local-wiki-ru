# isaac-local-wiki-ru

Локальная русскоязычная вики по **The Binding of Isaac** с офлайн-базой предметов, брелоков, превращений и комнат.

Проект сделан как desktop-приложение на **Tauri + React**. Данные хранятся локально в JSON, а иконки предметов, превращений и комнат сохранены как PNG-файлы, поэтому основные разделы доступны без интернета после клона репозитория.

## Возможности

- Главный экран с разделами локальной вики.
- Доступные разделы:
  - `Артефакты / Брелоки`
  - `Комнаты`
  - `Превращения`
- Поиск по русскому и английскому названию.
- Карточка предмета с эффектами, взаимодействиями и связанными достижениями.
- Кликабельные ссылки на связанные предметы внутри текста взаимодействий.
- Кликабельная ссылка из предмета на связанное превращение.
- Карточка превращения с условием, эффектом и списком предметов.
- Карточка комнаты с описанием, особенностями, примером, разблокировками, достижениями, примечаниями и пулом предметов, если он есть на странице.
- Локальные PNG-иконки для предметов, брелоков, превращений и комнат.

## Запуск

### Разработка

Приложение использует файлы `data/sections/*.json` и `data/images/**`.

Для разработки нужны Node.js с npm и Rust/Cargo:

```powershell
npm install
npm run tauri:dev
```

Сборка standalone-приложения:

```powershell
npm run tauri:build
```

Если нужно только проверить web-интерфейс без desktop-оболочки:

```powershell
npm run dev
```

В текущем MVP обновление базы остаётся внешним: запускайте `python scripts/build_data.py` и `python scripts/download_images.py`.

### Готовый EXE

Если вы скачали собранный релиз, сначала полностью распакуйте zip-архив через `Extract All...` / `Извлечь всё...`.

После распаковки запустите:

```text
IsaacLocalWikiRU.exe
```

Не запускайте `.exe` прямо из zip-архива. В этом случае Windows может не дать приложению корректно прочитать соседнюю папку `data/`.

Python для готового `.exe` не требуется. Рядом с `.exe` должна лежать папка `data/`: в ней находятся локальная база и картинки.

## Структура проекта

```text
src-web/
  main.jsx                # новый React UI для Tauri
  styles.css

src-tauri/
  tauri.conf.json         # desktop shell и bundled data resources
  src/main.rs             # команды чтения локальной JSON-базы и картинок

scripts/
  build_data.py           # сбор текстовой базы через Fandom API
  download_images.py      # загрузка и конвертация иконок в PNG
  repair_local_images.py  # восстановление local_image по уже скачанным файлам
  clean_existing_data.py  # очистка уже собранных JSON от мусорных пунктов

data/
  catalog.json            # каталог разделов локальной вики
  items.json              # общий legacy-индекс всех записей
  sections/
    artifacts.json
    trinkets.json
    transformations.json
    rooms.json
  images/
    artifacts/
    trinkets/
    transformations/
    rooms/
```

## Обновление данных

Обновление текстовой базы:

```powershell
python scripts/build_data.py
```

Скрипт заново получает данные через Fandom API и пересобирает JSON-файлы. Уже скачанные локальные картинки сохраняются через поле `local_image`.

Обновление/дозагрузка картинок:

```powershell
python scripts/download_images.py
```

Принудительно перекачать все картинки:

```powershell
python scripts/download_images.py --force
```

Восстановить пути `local_image`, если JSON был пересобран, а файлы картинок уже есть:

```powershell
python scripts/repair_local_images.py
```

Очистить уже собранные JSON от пустых пунктов, оставшихся после удаления старого wiki-контента:

```powershell
python scripts/clean_existing_data.py
```

## Сборка Windows EXE

Самый простой вариант: запустить двойным кликом файл:

```bat
build_tauri.bat
```

Он установит npm-зависимости, соберёт Tauri-приложение и подготовит чистую папку релиза.

Ручной вариант через терминал:

```powershell
npm install
npm run tauri:build
```

Результат:

```text
dist/
  IsaacLocalWikiRU-Tauri/
    IsaacLocalWikiRU.exe
    data/
```

Папку `dist/IsaacLocalWikiRU-Tauri` можно архивировать и выкладывать в GitHub Releases. Не рекомендуется коммитить `dist/` в репозиторий.

## Данные и изображения

Текстовые данные и изображения получены из русской Binding of Isaac Wiki на Fandom:

- https://bindingofisaac.fandom.com/ru/wiki/Заглавная
- https://bindingofisaac.fandom.com/ru/wiki/Артефакты
- https://bindingofisaac.fandom.com/ru/wiki/Брелоки
- https://bindingofisaac.fandom.com/ru/wiki/Превращения

Wiki-контент принадлежит авторам соответствующей wiki и распространяется по условиям Fandom и лицензии wiki-контента, где применимо, включая Creative Commons Attribution-Share Alike.

Код приложения является отдельной частью проекта. Локальные JSON-данные и изображения сохраняют условия исходного источника.

## Неофициальный статус

Проект не является официальным продуктом Edmund McMillen, Nicalis, Fandom или авторов The Binding of Isaac. Это локальный справочник, собранный для удобного офлайн-поиска по данным публичной wiki.
