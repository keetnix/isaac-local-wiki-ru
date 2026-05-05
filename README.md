# isaac-local-wiki-ru

> В проект добавлен новый Tauri + React интерфейс. Python/Tkinter-версия пока остаётся как legacy fallback, а Python-скрипты продолжают отвечать за сбор JSON-базы и картинок.

Локальная русскоязычная вики по **The Binding of Isaac** с офлайн-базой предметов, брелоков, превращений и комнат.

Проект сделан как desktop-приложение на Python/Tkinter. Данные хранятся локально в JSON, а иконки предметов и превращений сохранены как PNG-файлы, поэтому основные разделы доступны без интернета после клона репозитория.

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

### Tauri + React MVP

Новая оболочка использует существующие файлы `data/sections/*.json` и `data/images/**`.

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

Не запускайте `.exe` прямо из zip-архива. В этом случае Windows копирует во временную папку только часть файлов, и приложение падает с ошибкой `Failed to load Python DLL`.

Python для готового `.exe` не требуется. Рядом с `.exe` должны лежать папки `_internal/` и `data/`: в `_internal/` находится встроенный Python runtime, а в `data/` находятся локальная база и картинки.

### Через BAT-файл

На Windows:

```bat
run.bat
```

Скрипт сначала пробует системный `python`, затем `py -3`, затем bundled Python из локального Codex runtime, если он есть на машине.

### Вручную

```powershell
python src/app.py
```

Требуется Python с рабочим Tkinter. Если окно не запускается из-за ошибки Tcl/Tk, установите Python с [python.org](https://www.python.org/downloads/).

## Структура проекта

```text
src/
  app.py                  # desktop UI на Tkinter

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
build_exe.bat
```

Он сам установит build-зависимости и соберёт приложение в `dist/IsaacLocalWikiRU`.

Ручной вариант через терминал:

```powershell
python -m pip install -r requirements-build.txt
```

Собрать приложение:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_exe.ps1
```

Результат:

```text
dist/
  IsaacLocalWikiRU/
    IsaacLocalWikiRU.exe
    data/
```

Папку `dist/IsaacLocalWikiRU` можно архивировать и выкладывать в GitHub Releases. Не рекомендуется коммитить `dist/` в репозиторий.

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
