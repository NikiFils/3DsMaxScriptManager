# История изменений (Changelog)

> Рабочая копия шаблона `_Starter-kit\memory-bank\changelog_template.md`.
>
> **Лимит файла — 12 КБ.** Перерос: старые записи дословно переносятся в
> `changelog_arch.md` (затем `changelog_arch2.md`), и только после этого живой
> файл сокращается. Архив не правится — только пополняется.

## Формат записи

    ## ДД.ММ.ГГГГ — <короткое название задачи>
    * <что сделано, по пунктам>
    * <какие файлы созданы или изменены>
    * <что и как проверено>

## Записи

## 18.12.2026 — §33: единая панель фильтров и сортировка по заголовку во всех 6 вкладках, drag-and-drop из Проводника под администратором, `.exe` и релиз `v1.0`

* **Единая панель фильтров (`ui_widgets.py`, корень — Qt).** `FilterBar`: одна строка
  `[🔎 Поиск] [фильтры вкладки] [Сортировка: … ↑/↓]`; поиск слева и растягивается, комбобоксы
  сжимаются (`AdjustToMinimumContentsLengthWithIcon`), поэтому на 1000×700 и 900×620 строка не
  ломается. Подключена ко всем 6 вкладкам: «Установка» (отчёт: поиск/тип/статус), «Удаление»
  (своё-чужое/версия/тип), «Окружение Max» (версия Max/тип), «Анализ сцены» (статус-вердикт/тип
  файла), «Проверка» (лог Max/своё-чужое/тип), «Оценка системы» (оценка). Сигналы `changed`,
  `sortChanged`; выбор сортировки и направление сохраняются в `ui_settings.json` (`sort`).
* **Сортировка по заголовку (`HeaderSort`).** Клик по столбцу — по возрастанию, повторный — реверс,
  в заголовке `▲`/`▼`; согласование с комбобоксом «Сортировка»: последний выбор — приоритет
  (`sort_choice`, `clear()`, `activate()`). Все 6 таблиц; столбцы без ключа (флажок, путь, статус
  проверки) не сортируются.
* **Ядро.** `deployer\table_sort.py` (новый: `natural_key`/`text_key`/`date_key`/`version_key` —
  числа, версии, даты по смыслу, не строкой); `reverse` у `inventory.sort_installed`,
  `environment_scan.sort_components` (+ ключ `SORT_MAXVERSION`), `health_check.sort_items`;
  `scene_analysis.filter_plugins`/`sort_plugins`/`plugin_verdicts`/`plugin_categories`/
  `plugin_category` (категория по расширению); `system_estimate.filter_details`/`sort_details`/
  `detail_levels`; `ui_settings.table_sort`/`set_table_sort`.
* **Drag-and-drop (`deployer\dragdrop.py`, новый).** Обход UIPI: `ChangeWindowMessageFilterEx`
  (`WM_DROPFILES`, `WM_COPYDATA`, `0x0049`), `RevokeDragDrop`, `DragAcceptFiles`; `read_dropped_files`
  (`DragQueryFileW`/`DragFinish`); `handle_native_message` (разбор `MSG`); `main.pyw`:
  `QTimer.singleShot(0, setup_drag_and_drop)`, `nativeEvent` → `add_files_to_queue` (общий путь с
  кнопкой выбора и `dropEvent`; `setAcceptDrops`/`dropEvent` оставлены). Возврат из `nativeEvent` —
  `(False, 0)` без `super()`: в PySide6 базовый метод принимает только `shiboken6.VoidPtr`.
* **Проверено:** `test\_check33.py` (удалён) — **160/160**: ядро (natural/date/version, reverse,
  фильтры сцены/оценки, ui_settings), виджеты (порядок в строке, сигналы, ↑/↓, HeaderSort),
  6 таблиц offscreen (клик по заголовку мышью, повторный — реверс, стрелки, синхронизация панели,
  «показано: N из M», метаданные строки после сортировки), drag-drop (WinAPI-заглушки: 3 фильтра
  сообщений, RevokeDragDrop, DragAcceptFiles, DragQueryFileW/DragFinish, `nativeEvent` → очередь,
  пропуск неподдерживаемого), регресс (6 вкладок, справка, `APP_VERSION` 1.0); CI-эквивалент:
  AST 32 файла / 0 ошибок, импорт ядра 18/18 без Qt.
* **Сборка/релиз:** `py -3 build_exe.py` → `OUT\3Ds_Max_Script_Manager.exe` + `OUT\3DSM_Launcher.exe`
  (PyInstaller 6.22.3, иконка, `--add-data system_requirements.json`); релиз `v1.0` перезалит
  (`gh release upload --clobber`); коммит `§33`.
* **Файлы:** `deployer\table_sort.py` (новый), `deployer\dragdrop.py` (новый), `ui_widgets.py`
  (новый), `deployer\inventory.py`, `deployer\environment_scan.py`, `deployer\health_check.py`,
  `deployer\scene_analysis.py`, `deployer\system_estimate.py`, `deployer\ui_settings.py`,
  `main.pyw`, `README.md`, память (`changelog.md`, `backlog.md`, `project-map.md`,
  `requirements-audit.md`), `_exchange\report.md`. `APP_VERSION` 1.0 не менялась.

## 18.12.2026 — §32: анализ сцены (MaxFind/мост, без `3dsmaxbatch`), фикс плашки, «Удаление» (фильтры/сортировка), памятка «где искать в Max»

* **Анализ сцены (`deployer\scene_analysis.py`).** `3dsmaxbatch.exe` убран целиком (`BATCH_EXE_NAME`,
  `run_probe`, `batch_command`, `_kill_process_tree`, `RunOutcome`, статусы `no_batch`/`timeout`).
  Закрытая сцена: `find_maxfind` находит `MaxFind.exe` в папке Max (корень/`plugins`/`stdplugs`),
  `scan_max_file` читает `.max` офлайн — блок File Summary Info «Used Plug-Ins» (имена DLL) + сводка
  (`Total`/`Objects`/`Faces`), `match_required` сверяет с `plugins`/`stdplugs` (рекурсивно, до 3
  уровней) и сканом окружения; новый вердикт `present` («есть в Max»). Нет Max/MaxFind → `no_max`/
  `no_maxfind` + «MaxFind не найден — анализ сцены невозможен». Открытая сцена: зонд моста +
  `pluginManager.plugins()/classes()` (сводка «что стоит»), `analyze_open_scene` (сцена из моста),
  `same_scene_path` (регистр/слэши/кириллица/`\\?\`/`realpath`/имя), `bridge_scene_decision` →
  «сцена не та» → диалог в UI (анализировать открытую / открыть в Max / открыть в MaxFind / офлайн).
* **Плашка `AutoDeploy_Notification`.** Весь код в блоке `( … )`, `local` внутри — `Compile error:
  no local declarations at top level` исправлен; текст: «Установлен / обновлён: `<имя>` — искать в
  Customize → Customize User Interface → Category AutoDeploy» (плагины — Plug-in Manager).
  `installers.build_notification_script`/`write_notification`/`is_broken_notification`/
  `remove_broken_notifications` (сломанные плашки из `Startup` удаляются при установке).
* **«Удаление».** `inventory.InstalledRow` + `installed_rows`/`filter_installed`/`sort_installed`
  (имя/тип/версия/дата/источник) + `installed_versions`/`installed_kinds`; в `main.pyw` — фильтры
  «Показать»/«Версия Max»/«Тип»/поиск и сортировка, счётчик «показано: N из M»; выбор/удаление и
  метаданные в `Qt.UserRole` не менялись.
* **Памятка.** `installers.where_to_find` (`.ms/.mse/.py` → Category «AutoDeploy», `.mcr` → категория
  из файла, `.dlu/.dlt/.flt/...` → Plug-in Manager, `.mzp` → что создал установщик); строка «🧭 … где
  искать в Max» в журнале и подсказка у строки «Отчёта установки».
* **Проверено:** `test\_check32.py` (удалён) — **138/138**: офлайн-разбор (реальная сцена: 44
  плагина, узлов 31; подмена MaxFind.exe и синтетика), «MaxFind не найден»/нет Max, мост (подмена:
  SceneMissingPlugIns + pluginManager, `analyze_open_scene`, «сцена не та», fallback), нормализация
  пути ×6, плашка (блок, `local` не сверху, скобки, текст, удаление сломанной), фильтры/сортировка
  (ядро + offscreen-таблица + удаление отфильтрованной строки), памятка по типам, регресс (6 вкладок,
  `.ms` install/uninstall, справка, `APP_VERSION` 1.0); CI-импорт 16/16.
* **Файлы:** `deployer\scene_analysis.py`, `deployer\installers.py`, `deployer\inventory.py`,
  `main.pyw`, `README.md`, память (`changelog.md`, `changelog_arch.md`, `backlog.md`,
  `project-map.md`, `project-map_arch.md`, `requirements-audit.md`), `_exchange\report.md`.
  `APP_VERSION` 1.0 не менялась.

> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §31: B35 (полный список макросов через файл-дамп), B36 (CI на GitHub — фикс UTF-8), `.exe`, релиз `v1.0`» (§33 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §30+§28: шапка/меню/подсказки/лаунчер → скриншоты, пересборка `.exe`, релиз `v1.0`» (§32 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §29: лаунчер — мост + подсказки; B34; CI; растягиваемые колонки» (§30 — лимит 12 КБ).
> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §27: живая проверка `.py` в Max 2024 (B33) + мост `3dsmax-mcp` в программе» (§29 — лимит 12 КБ).

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §26: скриншоты без палева, пересборка `.exe`, релиз `v1.0`, шаблон-рыба лаунчера» и «17.12.2026 — §25: `.py` в 3ds Max (обёртка `python.ExecuteFile`, B27), подтверждение плагинов, сверка справочника» (§29 — лимит 12 КБ).

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §24: кнопки «О программе»/«Справка», две вкладки, лаунчер, `_screenshots\` → `tools\`» и «17.12.2026 — §23: плагины `.dlo/.dlr/.dle/.dla/.gup`, скриншоты окон, онлайн-сверка справочника» (§26 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §20: UI-порядок — вкладки `Установка`/`Удаление`, растяжение/скролл, фильтры/сортировка, футер, справочник 2025–2027, иконка `GitHub\icon\icon.ico`» (§24 — лимит 12 КБ).
