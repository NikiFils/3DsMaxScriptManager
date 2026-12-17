# Отчёт §23 — B28 (`.dlo/.dlr/.dle/.dla/.gup`), скриншоты окон, онлайн-сверка справочника

> **Scope Warning:** > 5 файлов: код (`deployer\installers.py`, `deployer\compat.py`,
> `deployer\inventory.py`, `main.pyw`, `README.md`), справочник (`system_requirements.json`),
> набор скриншотов (`_screenshots\`, `.clinerules\screenshots.md`), 7 снимков (`screenshots\`),
> память (`memory-bank\*`), `_exchange\report.md`. `APP_VERSION` = 1.0 не менялся; `old\`, `test\`
> (данные), `OUT\`, `GitHub\` не трогались.

## 0. Pre-flight

Трассировка (до правок): `deployer\installers.py:10–12` (докстринг `DluInstaller`), `:511–535`
(`EXTENSIONS = (".dlu", ".dlt", ".flt")`, `can_handle` 0.8 + 0.1 `MZ` + 0.1 манифест, `install` →
`_install_package`/`_install_plugin`), `:589–591` (`uninstall`), `:794–795` (`DLU`), `:858–868`
(`_uninstall_handler_for`), `:884–936` (`verify_install`); `deployer\compat.py:16,33–34`
(`PLUGIN_EXTS`); `deployer\inventory.py:55–56` (`FIND_NAME_EXTS`); `main.pyw:232–233`
(`QUEUE_EXTENSIONS`), `:681–687` (справка), `:829,1237–1253` (надпись/диалог/drop); `README.md:16`;
`system_requirements.json:7` (`checked_note`); `main.pyw:246` (`run_as_admin()` на импорте),
`:782–788` (скан реальных папок при старте).

Конфликты и решения: 1) сейчас новые расширения получают 0.0 → `UnknownInstaller` → добавить их
в `DluInstaller.EXTENSIONS` (ровно семантика «манифест → `ApplicationPlugins`, иначе `plugins`»);
2) без `QUEUE_EXTENSIONS` окно отбросит файлы ещё до обработчика → дополнить; 3) `compat.PLUGIN_EXTS`
(+5) — иначе нет предупреждения «плагин без манифеста»; 4) `inventory.FIND_NAME_EXTS` (+
`.dlu/.flt/.dlo/.dle/.dla`) — поиск одноимённых при удалении «чужого»; 5) скриншоты: UAC и скан
реальных папок → временный драйвер в `test\` (удалён): `IsUserAnAdmin` → 1, `3DSM_DATA_DIR` —
временная папка, `detect_versions`/`scan_environment`/`collect_system`/`scan_installed` —
вымышленные данные (`C:\TestMax\...`), съёмка `PrintWindow` из набора; 6) онлайн-сверка:
autodesk.com/help.autodesk.com — 403, web.archive.org — 429 → числа не менять, «оценка» оставить.
Варианты: (A) **выбран** `DluInstaller` / (B) новый класс; скриншоты — (A) **выбран** набор из
`стартовый пакет` + драйвер / (B) снимок экрана целиком.

## 1. Что изменено

* `deployer\installers.py:14–16` — докстринг §23; `:469` комментарий; `:516–530` —
  `DluInstaller.EXTENSIONS = (".dlu", ".dlt", ".flt", ".dlo", ".dlr", ".dle", ".dla", ".gup")` +
  докстринг (`.gup` — GUP-плагины, `.dlo/.dlr/.dle/.dla` — плагины Max); `:803`, `:875` — коммент.
* `deployer\compat.py:16,33–34` — `PLUGIN_EXTS` + `.dlo/.dlr/.dle/.dla/.gup`.
* `deployer\inventory.py:54–56` — `FIND_NAME_EXTS` + `.dlu/.flt/.dlo/.dle/.dla`.
* `main.pyw:231–233` — `QUEUE_EXTENSIONS` + 5 расширений; `:685–687` — справка «Куда ставится».
* `README.md:16` — список расширений; `:27–38` — раздел «Скриншоты»; `:94–95` — структура.
* `system_requirements.json:7` — в `checked_note` дописана попытка §23 (403/429, «недоступна»).
* `_screenshots\` (7 файлов: README, requirements.txt, `.clinerules\screenshots.md`, `tools\*.py`,
  `templates\task_screenshots.md`) — копия набора из `стартовый пакет`; `.clinerules\screenshots.md`.
* `screenshots\01_main_window.png` … `07_launcher.png` — 7 снимков (вымышленные данные).
* `memory-bank\project-map.md` (+`project-map_arch.md` — §5–9, §2, §10 дословно), `backlog.md`
  (+`backlog_arch.md` — строка B28), `changelog.md` (+`changelog_arch.md` — §19+§17 дословно),
  `requirements-audit.md` §5.23.

## 2. Почему так

* **B28 — в `DluInstaller`, без нового класса:** он уже делает ровно «манифест → пакет в
  `ApplicationPlugins`, иначе `plugins`»; `_uninstall_handler_for` и `verify_install` работают по
  `EXTENSIONS`/`registry_type`, поэтому новые расширения подхватываются без правок логики.
  Существующие типы (`.ms/.py/.mcr/.mzp/.dll/.dlu/.dlt/.flt`) не менялись — регресс в тесте.
* **`QUEUE_EXTENSIONS` важен не меньше обработчика:** окно (drop, диалог, надпись) режет файлы по
  нему — без правки новые плагины не попали бы в очередь.
* **Скриншоты — механизм из `стартовый пакет`:** окно рисует сам Windows (`PrintWindow`), поэтому
  в кадре нет обоев, панели задач и чужих окон; окно не выводится на передний план. Единственная
  зависимость — Pillow (уже есть). `_screenshots\` — копия набора: корень проекта = родитель
  папки на `_`, абсолютных путей нет.
* **Без палева:** `C:\TestMax\...` вместо реальных путей, реестр/логи — во временной папке,
  лаунчер — из копии в `C:\TestMax\Launcher` с `LOCALAPPDATA=C:\TestMax\AppData\Local` (сам он
  печатает путь к `requirements.txt` и логу — в проекте это палево); `APPDATA` не подменялся
  (иначе Pillow из user site-packages «пропадает»). Все 7 снимков просмотрены глазами.
* **Сверка не выдумана:** autodesk.com / help.autodesk.com — 403, web.archive.org — 429; API
  доступности отвечает (снимки 2016/2018/2019/2020 есть), но страницы не отдаются → числа не
  менялись, «оценка» осталась, в `checked_note` — пометка «онлайн-сверка недоступна».

## 3. Как проверено

* `test\_check23.py` (headless, временный — удалён): **128/128** — 5 расширений × (`can_handle`
  0.9 с `MZ`, `install` → `plugins`, `install` пакета → `ApplicationPlugins`, `verify_install`,
  `uninstall`, повторный `uninstall`); реестр `plugin`/`package`; регресс `.ms` (+`.mcr`), `.py`,
  `.mcr`, `.dll`, `.dlu/.dlt/.flt`, `.mzp`, неизвестного; `QUEUE_EXTENSIONS` и справка — по
  `main.pyw`; `_uninstall_handler_for`; пакет без манифеста → проблема.
* `test\_shots23.py` (временный — удалён): 6 снимков через `PrintWindow` (окна 1102×932, диалоги
  642×552); лаунчер — `make_screens.py` (`07_launcher.png`).
* Кадры просмотрены: `01_main_window.png` (очередь `C:\TestMax\SourceFiles\...`, дроп-надпись уже
  с `.dlo/.dlr/.dle/.dla/.gup`, Max 2024 ENU), `02_installed.png` (3 записи реестра,
  `C:\TestMax\...`), `03_environment.png` (6 вымышленных компонентов), `04_estimate.png`
  (Windows 11 / Test CPU / Тестовая видеокарта, 2024 — «потянет», «требования: документация»),
  `05_about.png`, `06_help.png` (справка с новыми расширениями), `07_launcher.png`
  (`C:\TestMax\Launcher\requirements.txt`, `C:\TestMax\AppData\Local\...`). Реальных путей
  (`C:\Users`, `D:\Vibe Coding`), имён пользователя, рабочего стола в кадрах нет.
* Уборка: `test\_check23.py`, `test\_shots23.py`, `test\sdm23_*`, `_tmp_*.txt`, `C:\TestMax` удалены;
  `__pycache__` не создавался (`-B`); процессы лаунчера/драйвера закрыты.
* Память: `project-map.md` 12 138 Б (≤ 12 КБ), `changelog.md` 10 733 Б, `backlog.md` 5 157 Б.

## 4. Ручная проверка

1. `py -3 -c "from deployer import installers; print(installers.DLU.EXTENSIONS)"` → 8 расширений.
2. Открыть `screenshots\01_main_window.png` … `07_launcher.png` — нет реальных путей/имён.
3. `py -3 main.pyw` → перетащить `.gup`/`.dlo` — в очереди; установка → `plugins` (или пакет с
   `PackageContents.xml` → `ApplicationPlugins`).

## 5. Не делалось / осталось

* Онлайн-сверка справочника не выполнена (403/429) — числа 2015–2020 и 2025–2027 остались
  «оценка»; нужен доступ к документации Autodesk или сверка Заказчиком.
* Живой запуск `main.pyw` под UAC и реальная установка в 3ds Max не выполнялись (запрещено
  задачей); вкладки проверены в реальном окне без UAC (подменён `IsUserAnAdmin`).
* Вкладки «Анализ сцены» и «Проверка работоспособности» не снимались (нужны Max и его лог).
* `APP_VERSION` 1.0 не менялась; новых долгов нет.

---
RETURN---
STATUS: ok
CHANGED_FILES: deployer/installers.py, deployer/compat.py, deployer/inventory.py, main.pyw, README.md, system_requirements.json, .clinerules/screenshots.md, _screenshots/ (7 файлов), screenshots/ (7 PNG), memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/requirements-audit.md, _exchange/report.md
VALIDATION: test/_check23.py 128/128 (5 расширений × can_handle/install/package/verify/uninstall + регресс .ms/.py/.mcr/.dll/.dlu/.dlt/.flt/.mzp/unknown + QUEUE_EXTENSIONS по AST); 7 снимков PrintWindow (6 драйвером + лаунчер make_screens.py) — просмотрены, реальных путей нет; онлайн-сверка: autodesk.com 403, help.autodesk.com 403, web.archive.org 429 — «оценка» оставлена; память: project-map 12 138 Б, changelog 10 733 Б, backlog 5 157 Б; временные файлы, test/sdm23_*, C:\TestMax удалены; APP_VERSION = 1.0
NEXT_ACTION: Открыть `screenshots\` и README → «Скриншоты», проверить кадры; при доступе к документации Autodesk — выдать задачу на онлайн-сверку 2015–2020 и 2025–2027.
---END---

