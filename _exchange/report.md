# Отчёт §25 — `.py` в 3ds Max (обёртка `python.ExecuteFile`), плагины §23, сверка справочника

> **Scope Warning:** > 5 файлов: `deployer\installers.py`, `main.pyw`, `README.md`,
> `system_requirements.json`, память (`requirements-audit.md`, `backlog*.md`, `changelog.md`,
> `project-map*.md`), `_exchange\report.md`; тест `test\_check25.py` создан, прогнан и удалён.
> Дополнительно: в git **не был закоммичен §24** (правки §24 висели в рабочем дереве) — они вошли
> в тот же коммит. Скриншоты не переснимались, `.exe` не пересобирался, `APP_VERSION` 1.0 не
> менялся; `old\`, `test\` (данные), `OUT\`, `GitHub\`, `стартовый пакет на изучение\` не трогались.

## 0. Pre-flight

Трассировка (до правок): `deployer\installers.py:807` (`HANDLERS`), `:529–530` `DluInstaller.
EXTENSIONS` (8 расширений — **уже §23, B28**), `:546–600` `DluInstaller.install/uninstall`,
`:349–385` `PyInstallerFile`, `:264–281` `_write_macro_wrapper` (`.ms` → `fileIn (getDir #scripts
…)`), `:924–927` `verify_install` (`.mcr`-обёртка `.ms`), `:857–877` `_uninstall_handler_for`;
`main.pyw:243–244` `QUEUE_EXTENSIONS` (15, `.dlo/.dlr/.dle/.dla/.gup` есть), `:693` справка «Куда
устанавливается»; `README.md:16`; `system_requirements.json:7` `checked_note`;
`deployer\max_detect.py:522–536` (`scripts` = `<root>\scripts`, `usermacros` — пользователя);
`test\_check13.py:52` (стиль тестов: `mkdtemp` в `test\`).

Конфликты/решения: 1) задача §25 (A) исходит из «`.dlo/…` → `UnknownInstaller`», но §23 (B28) их
уже добавил — код **не менялся**, только подтверждён тестами; 2) `.py`-обёртка не может называться
`<имя>.mcr` — заняла бы `.mcr` одноимённого `.ms` → суффикс `_py`; 3) имя файла с пробелом/цифрой/
кириллицей ломает идентификатор MAXScript → `_py_macro_name` (латиница/цифры/`_`, crc32, `py_`);
4) `getDir #scripts` в `.ms`-обёртке может не совпасть с `target.scripts` (`<root>\scripts`) — для
`.py` взят **абсолютный путь** установленного файла; 5) без лицензии живьём не проверить.
Варианты: (A) `.mcr` + `python.ExecuteFile` — **выбран**; (B) `.ms`-лаунчер в `scripts`;
(C) Startup-лаунчер; (D) оставить только копирование; (E) регистрация через `pymxs`.

## 1. Что изменено

* `deployer\installers.py:26–38` — `import re, zlib`; `:18–22` — докстринг §25 (B27).
* `:292–343` — `PY_MACRO_SUFFIX`, `_py_macro_name`, `_write_py_macro_wrapper` (`.mcr`:
  `macroScript <имя>_py`, `category:"AutoDeploy"`, `try ( python.ExecuteFile "<путь>" ) catch
  ( messageBox … )`).
* `:411–486` — `PyInstallerFile`: `.py` → `scripts` + `.mcr` в `usermacros` при `target.usermacros`
  (`Report.dest = [.py, .mcr]`, реестр `type=script`, `paths` — оба); `uninstall` удаляет `.py` и
  обёртку (в т. ч. по старой записи, где в реестре только `.py`), `.mcr` от `.ms` не трогает.
* `:1030–1033` — `verify_install`: для `PyInstallerFile` требует `.mcr` (если есть `usermacros`).
* `main.pyw:693–696` — справка «Куда устанавливается» (`.ms/.mse` — `.mcr`-обёртка; `.py` — макрос
  `<имя>_py` → `python.ExecuteFile`); `README.md:16` — строка «Установка».
* `system_requirements.json:7` — в `checked_note` попытка §25 (403/429/капча) — числа не менялись.
* Память: `requirements-audit.md` (§5.25: аудит, варианты, что не проверено), `backlog.md` (B27
  закрыта, новый B33), `backlog_arch.md` (B27 дословно), `backlog_frozen.md` (B27 убран),
  `changelog.md` (§25), `project-map.md` (§1/§2/§4/§10; п. 3–12 → `project-map_arch.md`).

## 2. Почему так

* **Аудит `.py`.** У Max свой Python-хост; `fileIn` читает файл как MAXScript (B24), поэтому `.py`
  из `scripts` сам не запускается. Штатный вход из MAXScript — `python.ExecuteFile "<путь>"`
  (`python.Execute` — строка кода); `pymxs`/`maxplus` — обратное направление, запуск файла не
  решает; Startup Max исполняет только `.ms`. Онлайн-документация недоступна (help.autodesk.com
  403) → опора на известный интерфейс MAXScript, **живьём не проверено** (нет лицензии).
* **Выбран (A) `.mcr` + `python.ExecuteFile`** — как у `.ms`: макрос категории AutoDeploy виден в
  Customize, сам `.py` остаётся копией в `scripts`, ошибка запуска — `try/catch` с сообщением,
  поведение остальных типов не меняется. (B) `.ms`-лаунчер — работает через Run Script, но без
  макроса; (C) Startup — автозапуск, его не просили; (D) без изменений — неудобно; (E) `pymxs` —
  всё равно нужен `.ms`-старт. B–E задокументированы, не реализованы.
* **Суффикс `_py` и `_py_macro_name`** — не затирать `.mcr` одноимённого `.ms` и дать годный
  идентификатор MAXScript; crc32 стабилен → `uninstall` и `verify_install` находят ту же обёртку.
* **Абсолютный путь** — не зависит от того, что вернёт `getDir #scripts` (для `.ms` это отдельный
  вопрос, занесён в B33, существующее поведение не менялось).
* **Сверка справочника** — autodesk.com/help.autodesk.com 403, web.archive.org 429, DuckDuckGo —
  капча, Bing — пусто/не по теме → числа не менялись, «оценка» осталась, попытка отмечена в JSON.
* **Лимиты памяти:** `project-map.md` перерос 12 КБ → п. 3–12 §10 дословно в `project-map_arch.md`.

## 3. Как проверено

* `test\_check25.py` (headless, удалён): **81/81**. Плагины: 5 расширений × (`can_handle ≥ 0.8`,
  выбор `DluInstaller` не `Unknown`, `install` → `plugins`, реестр `plugin`/путь, `verify_install`,
  `uninstall`), пакет `.gup` с `PackageContents.xml` → `ApplicationPlugins\TestBundle` (реестр
  `package`, пропажа манифеста ловится, `uninstall` папки), регресс `.ms/.mse/.mcr/.mzp/.dll/.dlm/
  .dlu/.dlt/.flt/.txt/.zip`. `.py`: `can_handle 0.9`, `_py_macro_name` (простое/пробел/цифры/
  кириллица — годный и стабильный), установка → `scripts\tool.py` + `usermacros\tool_py.mcr`
  (содержимое: `macroScript tool_py`, `AutoDeploy`, `python.ExecuteFile "<абсолютный путь>"`,
  `try/catch/messageBox`, нет `fileIn`), `verify_install` (и пропажа `.mcr`), реестр +
  `uninstall_record`, старая запись без `.mcr`, цель без `usermacros`, `My Tool.py`, `.ms` и `.py`
  рядом (два разных `.mcr`, удаление `.py` не трогает `.ms`, `.ms`-обёртка по-прежнему
  `fileIn (getDir #scripts …)`). Справочник: 2015–2020/2025–2027 — «оценка», числа не менялись,
  `checked_note` с §23/§25 и «не выполнена». `main.pyw` — AST: `QUEUE_EXTENSIONS` 15, справка про
  `python.ExecuteFile`; `APP_VERSION = "1.0"`; `PySide6` не импортирован.
* Обёртка просмотрена глазами (вывод в `test\` → прочитан → удалён): синтаксис MAXScript валиден
  по структуре, путь с двойными `\\`.
* Уборка: `test\_check25.py`, `test\_out25.txt`, `test\sdm25_*` удалены; `__pycache__` не создавался
  (`-B`); `APP_VERSION` не менялся. Память: backlog 6 637 Б, changelog 10 858 Б, project-map 11 952 Б.

## 4. Ручная проверка

1. Открыть 3ds Max 2022/2024 (с лицензией), установить любой `.py` через программу → в
   `…\ENU\usermacros` появился `<имя>_py.mcr`, в `…\scripts` — сам `.py`.
2. Customize → Customize User Interface → категория «AutoDeploy» → макрос `<имя>_py` → назначить
   на кнопку/панель, нажать: Python-скрипт выполняется; при ошибке — окно «Не удалось запустить…».
3. Проверить кириллицу в tooltip (UTF-8 в `.mcr`) — если «кракозябры», занести в B33.

## 5. Не делалось / осталось

* **Живьём не проверено (нет лицензии):** `python.ExecuteFile` в Max 2022/2024, загрузка
  `usermacros\*_py.mcr`, UTF-8 в `.mcr`, абсолютный путь при переносе/апгрейде Max → долг **B33**.
* `.ms`-обёртка использует `getDir #scripts` — совпадение с `target.scripts` (`<root>\scripts`) не
  проверялось живьём (тоже в B33; поведение `.ms` в §25 не менялось).
* Скриншоты не переснимались, `.exe` не пересобирался, на GitHub ничего не выкладывалось (по
  условию задачи). `§24` не был закоммичен ранее — закоммичен вместе с §25.
* `APP_VERSION` 1.0 не менялась; рекомендаций по версии нет.

---
RETURN---
STATUS: ok
CHANGED_FILES: deployer/installers.py, main.pyw, README.md, system_requirements.json, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/backlog_frozen.md, memory-bank/changelog.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md (+ закоммичены висевшие правки §24: launcher.pyw, .clinerules/screenshots.md, tools/, _screenshots/ удалён)
VALIDATION: test/_check25.py 81/81 (плагины .dlo/.dlr/.dle/.dla/.gup → DluInstaller: plugins / ApplicationPlugins / реестр / verify / uninstall; .py → scripts + usermacros/<имя>_py.mcr с python.ExecuteFile, verify/uninstall/старая запись/имя с пробелом/.ms рядом; справочник «оценка» и checked_note; main.pyw по AST; APP_VERSION = 1.0); обёртка просмотрена; временные файлы и тест удалены; память: backlog 6 637 Б, changelog 10 858 Б, project-map 11 952 Б
NEXT_ACTION: Проверить .py в живом 3ds Max 2022/2024 (макрос в Customize → скрипт запускается) — B33.
---END---
