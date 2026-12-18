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

## 18.12.2026 — §31: B35 (полный список макросов через файл-дамп), B36 (CI на GitHub — фикс UTF-8), `.exe`, релиз `v1.0`

* **B35 — аудит и реализация.** Причина обрезки: `mcpH_execute_maxscript` (mcp_system.ms) режет
  `output` жёстко на 32768 символах (`substring … + "\n...(truncated)"`), а `macros.list()` печатает
  ~296 КБ. Варианты: (A) `execute_maxscript` — упирается в лимит; (B) параметры/пагинация у
  `macros.list()` — их нет (`macros`: new/load/run/list/edit, `list()` возвращает `OkClass`, только
  печать); (C) `execute_python`/`list_max_classes` — не про макросы; (D) **выбран**: дамп в файл —
  MAXScript `openLog <файл> mode:"w" outputOnly:true` + `macros.list()` + `flushLog`/`closeLog`,
  Python читает файл локально (мост localhost) и удаляет; (E) чтение Listener через .NET/Win32 —
  хрупко; (F) скан папок — не «виден в Max»; (G) `read_text_file` моста (`maxChars` 200000) —
  не нужен, файл на этой же машине. Реализовано в `deployer\mcp_bridge.py`: `MACRO_DUMP_NAME`,
  `MACRO_DUMP_CODE`, `_dump_path_from_result`, `_read_dump`, `_list_macros_via_dump`; `list_macros`
  — сначала дамп (полный список, `truncated=False`), при неудаче — прежний путь по `output`
  (как §29, `truncated=True`); `BridgeUnavailable`/ошибки MAXScript — как раньше. Поведение
  `health_check.bridge_macro_check` и плагинов не менялось.
* **B36 — CI.** Оба прогона после §30+§28 — **красные**: `imports` (windows-latest) падал на
  `print("Импортировано модулей: …")` — cp1252 stdout → `UnicodeEncodeError` (в `syntax` на ubuntu
  всё зелено). Фикс: `env: PYTHONIOENCODING: utf-8` на уровне workflow + `sys.stdout.reconfigure(
  encoding="utf-8", errors="replace")` в обоих питон-шагах; импорт ядра и раньше проходил (16/16).
  Прогон после push: **50242446138** (`2d2ab18`) — `success`, оба задания зелёные (B36 закрыта).
* **Живая проверка B35:** Max 2024 ENU с мостом — `list_macros()`: **1946** макросов (1924 имени),
  `truncated=False`, файл-дамп удалён; прежний путь (`output`) — 221 строка, `truncated=True`.
* **Проверено:** `test\_check31.py` (удалён) — **35/35** (юнит: код дампа, разбор пути, полный
  список 1200 строк, fallback ×3, `BridgeUnavailable`, ошибка MAXScript; живой мост; `ci.yml`:
  `PYTHONIOENCODING`, `reconfigure` в 2 шагах, YAML, оба шага проходят под `PYTHONIOENCODING=cp1252`,
  без `reconfigure` — `UnicodeEncodeError`). `.exe` пересобраны, релиз `v1.0` перезалит (§31 C).
* **Файлы:** `deployer\mcp_bridge.py`, `.github\workflows\ci.yml`, `README.md`, память
  (`changelog.md`, `backlog.md`, `backlog_arch.md`, `project-map.md`, `project-map_arch.md`,
  `requirements-audit.md`), `_exchange\report.md`; `OUT\*.exe` (не в git).


> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §30+§28: шапка/меню/подсказки/лаунчер → скриншоты, пересборка `.exe`, релиз `v1.0`» (§32 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §29: лаунчер — мост + подсказки; B34; CI; растягиваемые колонки» (§30 — лимит 12 КБ).
> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §27: живая проверка `.py` в Max 2024 (B33) + мост `3dsmax-mcp` в программе» (§29 — лимит 12 КБ).

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §26: скриншоты без палева, пересборка `.exe`, релиз `v1.0`, шаблон-рыба лаунчера» и «17.12.2026 — §25: `.py` в 3ds Max (обёртка `python.ExecuteFile`, B27), подтверждение плагинов, сверка справочника» (§29 — лимит 12 КБ).

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §24: кнопки «О программе»/«Справка», две вкладки, лаунчер, `_screenshots\` → `tools\`» и «17.12.2026 — §23: плагины `.dlo/.dlr/.dle/.dla/.gup`, скриншоты окон, онлайн-сверка справочника» (§26 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §20: UI-порядок — вкладки `Установка`/`Удаление`, растяжение/скролл, фильтры/сортировка, футер, справочник 2025–2027, иконка `GitHub\icon\icon.ico`» (§24 — лимит 12 КБ).
