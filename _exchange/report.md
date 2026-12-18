# Отчёт §33 — единая панель фильтров и сортировка по заголовку (6 вкладок), drag-and-drop из Проводника под администратором, `.exe`, релиз `v1.0`

> **Scope Warning:** > 5 файлов: `ui_widgets.py` (новый), `deployer\table_sort.py` (новый),
> `deployer\dragdrop.py` (новый), `deployer\inventory.py`, `deployer\environment_scan.py`,
> `deployer\health_check.py`, `deployer\scene_analysis.py`, `deployer\system_estimate.py`,
> `deployer\ui_settings.py`, `main.pyw`, `README.md`, память (`changelog.md` + архив,
> `backlog.md` + архив, `project-map.md` + архив, `requirements-audit.md`), `_exchange\report.md`.
> `APP_VERSION` 1.0 не менялась; `old\`, `test\`, `OUT\` (кроме `.exe`), `screenshots\`, `GitHub\`,
> `стартовый пакет`, `_exchange\task.md` не менялись.

## 0. Pre-flight

Трассировка: `main.pyw` — фильтры «Удаления» (:1166–1209), «Окружения» (:1232–1265), «Проверки»
(:1374–1419), таблицы (:1083–1091, :1161–1171, :1348–1365, :1392–1404, :1477–1499),
`add_report_row` (:1529), `browse_files`/`dropEvent` (:1510–1527), `apply_*_filters`; ядро —
`inventory.sort_installed`, `environment_scan.SORT_KEYS`/`sort_components`,
`health_check.sort_items`. Конфликты: `deployer\` без Qt (CI `imports`) → общий виджет в корень
(`ui_widgets.py`); в `nativeEvent` PySide6 6.12 `super()` не принимает указатель как `int`.
Варианты: (A) править фильтры по месту — разнобой; **(B) выбран** общий `FilterBar` +
`HeaderSort` + ключи сортировки в ядре; (C) только `setSortingEnabled` — строковая сортировка и
конфликт с комбобоксом. Drag-drop: (A) только кнопка; **(B) выбран** обход UIPI
(`ChangeWindowMessageFilterEx` ×3 + `RevokeDragDrop` + `DragAcceptFiles`, `WM_DROPFILES` в
`nativeEvent`); (C) запуск без прав — нельзя.

## 1. Что изменено

* `ui_widgets.py` (новый): `FilterBar` (одна строка: поиск → фильтры → сортировка ↑/↓;
  `changed`/`sortChanged`, `set_sort_key`/`set_descending`/`sort_choice`), `HeaderSort` (клик по
  заголовку: asc → повторный desc, `▲`/`▼`, `clear`/`activate`/`sort_choice`),
  `report_row`/`report_status_key`/`report_kinds`/`filter_report_rows`/`sort_report_rows`.
* `deployer\table_sort.py` (новый): `natural_key`/`text_key`/`date_key`/`version_key`.
* `deployer\dragdrop.py` (новый): `enable_drag_and_drop` (`ChangeWindowMessageFilterEx` для
  `WM_DROPFILES`/`WM_COPYDATA`/`0x0049`, `RevokeDragDrop`, `DragAcceptFiles`), `read_dropped_files`
  (`DragQueryFileW`/`DragFinish`), `message_from_native`/`handle_native_message`, `WinApi` (ctypes).
* Ядро: `reverse` у `inventory.sort_installed`, `environment_scan.sort_components` (+ ключ
  `SORT_MAXVERSION`), `health_check.sort_items`; `scene_analysis.filter_plugins`/`sort_plugins`/
  `plugin_verdicts`/`plugin_categories`/`plugin_category`; `system_estimate.filter_details`/
  `sort_details`/`detail_levels`; `ui_settings.table_sort`/`set_table_sort` (`sort` в json).
* `main.pyw`: 6 панелей + `HeaderSort` на всех 6 таблицах (`_wire_filter_bar`,
  `_on_filter_changed`, `_on_header_sorted`, `_restore/_remember_sort_state`,
  `_fill_filter_combo`), строки «Отчёта установки» → `_report_rows` (поиск/тип/статус),
  «Анализ сцены» → `_scene_plugins` (статус/тип/поиск + «показано: N из M»), «Оценка системы» →
  `_estimate_details`; `add_files_to_queue`, `setup_drag_and_drop`, `nativeEvent` (`WM_DROPFILES`
  → очередь, иначе `(False, 0)`); справка; `README.md`.

## 2. Почему так

* Единый вид — один класс `FilterBar`; порядок «поиск (растягивается) → фильтры → сортировка
  ↑/↓» одинаков во всех вкладках, комбобоксы сжимаются (`AdjustToMinimumContentsLength…`) — на
  1000×700 и 900×620 строка остаётся одной (проверено по геометрии offscreen).
* `HeaderSort`: стрелка в тексте заголовка; «последний выбор» — клик по заголовку синхронизирует
  комбобокс и ↑/↓, любое изменение в панели снимает стрелку; типы — `natural_key`/`date_key`/
  `version_key` («10» после «9», «6.10» после «6.9», «2026-12-18» после «2026-12-8»).
* Drag-drop: UIPI не пускает `WM_DROPFILES` от Проводника к окну с правами администратора —
  фильтр сообщений разрешает, `RevokeDragDrop` снимает OLE-цель, `DragAcceptFiles` включает
  `WM_DROPFILES`; пути идут в очередь тем же путём, что кнопка выбора. `super().nativeEvent` не
  зовём (PySide6 требует `VoidPtr`) — возврат `(False, 0)`.

## 3. Как проверено

`test\_check33.py` (удалён) — **160/160**: ядро (`table_sort`, `reverse`, фильтры/сортировка
сцены и оценки, `ui_settings.table_sort`); виджеты (порядок в строке, сигналы, ↑/↓, стрелки);
offscreen-окно — 6 панелей в одну строку на 1000×700 и 900×620, клик по заголовку во всех 6
таблицах (1-й — asc, 2-й — реверс, синхронизация панели), фильтры/поиск/счётчики, метаданные
строки «Удаления» после сортировки; drag-drop (заглушки WinAPI: 3 сообщения, `RevokeDragDrop`,
`DragAcceptFiles`, `DragQueryFileW`/`DragFinish`, `nativeEvent` → очередь, пропуск
неподдерживаемого, `setup_drag_and_drop`); регресс (6 вкладок, справка, `APP_VERSION` 1.0).
CI-эквивалент: AST 32 файла / 0 ошибок, импорт ядра 18/18 без Qt. Сборка: `py -3 build_exe.py`
→ `OUT\3Ds_Max_Script_Manager.exe` 48 683 009 Б (sha256 `b9cdd364…b0bf7`), `OUT\3DSM_Launcher.exe`
13 185 642 Б (sha256 `9644140b…a02aeb`); в корневом архиве `system_requirements.json`, в PYZ —
`ui_widgets`, `deployer.dragdrop`, `deployer.table_sort`; лаунчер `--version` → «3ds Max Script
Manager 1.0 (3DSM)», `--check` → «всё на месте». `gh release upload v1.0 … --clobber`,
`gh release view v1.0 --json`: 2 ассета, не draft, digest = sha256 локальных
(`b9cdd364935732caed382e8c0d2cc42231ceb1525c704bea261ba132cbcb0bf7` и
`9644140becf418ecf637e4def0b59faea3e0e6a308b09c09046b1b01afa02aeb`). Чек-лист интерфейса:
«О программе»/«Справка» открываются и закрываются (`InfoDialog` не менялся), литералов
названия/версии в диалогах нет (из `app_meta.py`), `git diff` по строке версии пуст, версия в
«Справке» = версии в «О программе»; новые диалоги не добавлялись — скриншоты `screenshots\` не
переснимались (`screenshots\` не наполнялся по условию задачи).

## 4. Ручная проверка

1. `py -3 main.pyw` → на каждой из 6 вкладок над таблицей одна строка: поиск, фильтры, сортировка ↑/↓.
2. Клик по заголовку — сортировка и `▲`; повторный — `▼`; выбор в «Сортировке» снимает стрелку;
   сортировка и направление запоминаются после перезапуска.
3. Перетащить `.ms`/`.dlu` из Проводника в окно (запуск от администратора) — файлы в очереди.

## 5. Не делалось / осталось

* Живая проверка drag-and-drop в окне от администратора (реальный Проводник + UAC) — B40.
* B37 (живой Max с мостом) и B38 (старые тесты §12) — как есть.

---RETURN---
STATUS: ok
CHANGED_FILES: ui_widgets.py, deployer/table_sort.py, deployer/dragdrop.py, deployer/inventory.py, deployer/environment_scan.py, deployer/health_check.py, deployer/scene_analysis.py, deployer/system_estimate.py, deployer/ui_settings.py, main.pyw, README.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/requirements-audit.md, _exchange/report.md
VALIDATION: test/_check33.py (удалён) — 160/160 (ядро: table_sort/reverse/фильтры сцены и оценки/ui_settings; FilterBar/HeaderSort; 6 таблиц offscreen: клик по заголовку, реверс, стрелки, одна строка на 1000×700 и 900×620, «показано: N из M», метаданные «Удаления»; drag-drop: WinAPI-заглушки, nativeEvent → очередь; регресс 6 вкладок/справка/APP_VERSION 1.0); CI-эквивалент AST 32/0, импорт ядра 18/18 без Qt; build_exe.py → OUT\3Ds_Max_Script_Manager.exe 48 683 009 Б + OUT\3DSM_Launcher.exe 13 185 642 Б, лаунчер --version/--check ок; gh release v1.0 перезалит --clobber, 2 ассета, digest = sha256
NEXT_ACTION: Запустить OUT\3Ds_Max_Script_Manager.exe от администратора и перетащить файл из Проводника в окно — проверить, что он попал в очередь (B40).
---END---

