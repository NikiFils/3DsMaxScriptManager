# Карта проекта — архив вынесенных разделов

> Архив пополняется, не правится. Перенос — по лимиту `project-map.md` (12 КБ).

## §5 `old\` — полный состав (перенесено 16.12.2026, задача §4)

`old\` — прежняя рабочая папка «Скрипты в 3д Макс»: 16 файлов, 1 115 502 Б.
**Не изменять, удалять, перемещать и копировать оттуда без указания «взять из `old\`».**

```text
old\
└─ Скрипты в 3д Макс\
   ├─ 3D Max — копия … ×7.py          40 127 Б — исходник main.pyw (§1)
   ├─ old\                            8 версий деплойера + логи + mzp:
   │    ├─ 3D Max.py                  9 762 Б — первая версия («… Script & Plugin Deployer»)
   │    ├─ 3D Max — копия … ×2…×8.py  10 279 … 36 271 Б — промежуточные версии (7 файлов)
   │    ├─ error_log.txt (37 Б), install_debug.log (230 Б) — старые логи запуска
   │    └─ sculptTool_v1.0.mzp        199 720 Б — дубль контента
   └─ срипты на тест\                 4 файла — копия контента (те же SHA-256, что в §6)
```

Архив не чистится: B04–B06 — решение Заказчика.

## §7 Окна «О программе» и «Справка» — таблица (перенесено 16.12.2026, задача §4)

| Что | Где (`main.pyw`) | Как |
|---|---|---|
| импорт метаданных | строка 70 | `from app_meta import APP_NAME, APP_TITLE, APP_AUTHOR, APP_VERSION` |
| тексты | `about_text()`, `help_text()` | только из `app_meta.py`, литералов названия/версии нет |
| окна | `InfoDialog`, `build_about_dialog()`, `build_help_dialog()` | `QDialog` + read-only `QTextEdit` + кнопка «Закрыть» |
| размещение | меню «Справка» главного окна | пункты «Справка» (клавиша `F1`) и «О программе» |
| заголовок | `MainWindow.__init__` | `APP_TITLE` + ` (Администратор)`, если `is_admin()` |

Проверено headless §4 (3.14.6): окна собираются, заголовки `О программе — 3ds Max Script
Manager` и `Справка — 3ds Max Script Manager`, меню `['Справка', 'О программе']`, `F1`.

## §9 «Не удалось прочитать / подозрительное» (перенесено 16.12.2026, задача §7)

* **§5 (16.12.2026): окружение 3.15.2 полное** — `PySide6 6.12.1` (user site, тянет
  Addons/Essentials/Pdf/WebEngine) + `psutil 7.2.2`; headless на 3.15 — 18/18, `main.pyw`
  не менялся. В offscreen Qt пишет «Cannot find font directory … lib\fonts» (косметика).
* Живой запуск `main.pyw` под UAC в §6 проверен Заказчиком — B12 закрыта (скриншоты отложены
  до README); headless: §3 — 14/14, §4 — 18/18, §5 — 18/18, §6 — 32/32.
* **§7 (16.12.2026):** контракт `Installer` вынесен в `installers.py` (473 стр., без Qt),
  `main.pyw` 941 стр.; headless `test\_check7.py` — **110/110**, smoke окна offscreen —
  3 версии Max, about/help, `APP_VERSION` = `1.0`; B22 и B24 закрыты.
* `_exchange\task.md` — задача `§7` (только чтение). `README.md` в корне нет.
* `templates\about_template.py` / `help_template.py` — образцы под tkinter/flet; в проекте
  свои диалоги в том же стиле (PySide6), образцы не правились.
* Бинарные `.mzp` — только метаданные и хеши, без распаковки и декомпиляции.
* Наборы `_Starter-kit` / `_exe` / `_github-kit` — вне проекта, не копировались.

## §6 Контент `test\_скрипты на тест\` — 4 файла, только чтение (перенесено 16.12.2026, задача §8)

| Файл | Расш. | Б | SHA-256 (нач. 12) |
|---|---|---|---|
| `dragNDropReferences11.ms` | .ms | 35 709 | `33ea01a61f64` |
| `sEdge.mcr` | .mcr | 14 925 | `8c2997d41e6f` |
| `sculptTool_v1.0.mzp` | .mzp | 199 720 | `6e765f2db27a` |
| `SplineCleaner_v1.86.mzp` | .mzp | 422 990 | `d5a6f2f62b6b` |

Имена и хеши совпадают с копией в `old\Скрипты в 3д Макс\срипты на тест\`. Файлы
для теста не изменяются и не перемещаются.

## §7 Окна «О программе» и «Справка» (B11, `main.pyw`; перенесено 16.12.2026, задача §8)

`about_text()`, `help_text()`, `InfoDialog`, `build_about_dialog()`, `build_help_dialog()`;
вход — меню «Справка» (`F1`, «О программе»); заголовок — `APP_TITLE` (+ « (Администратор)»).
Тексты — только из `app_meta.py`. Таблица «что/где» — выше в этом файле.

## §4 История строк таблицы «Файлы» (перенесено 16.12.2026, задача §8)

`main.pyw` — код деплойера; B11 — импорт `app_meta`, окна «О программе»/«Справка», меню
«Справка» (`F1`), заголовок по `APP_TITLE`; §3 — проверка зависимостей с подсказкой
(`_module_present`/`_fail_missing_module`), `run_as_admin()` после проверок, безопасный
`input()` под pythonw; §6 — детект всех версий Max (`_to_year`, `_user_locale_dir`, путь из
ключа версии и из Uninstall), кнопка «Закрыть», единый термин «скрипты»; §7 — `InstallWorker.run`
на реестре `HANDLERS` (`install_file`), `_create_macro` убран, `_handle_mzp` — обёртка над
`MzpInstaller`; §8 — реестр через `registry_store`, воркер пишет `paths=dest` и вызывает
`verify_install`, таблица «Установленные» с колонкой «Источник» и сканом, полное удаление в
`delete_selected` (блокировка при Max).

`installers.py` — §7: контракт `Installer` (`can_handle` / `install`), `Target`, `Report`,
обработчики `MsInstaller`, `PyInstallerFile`, `McrInstaller`, `MzpInstaller`, `PluginInstaller`,
`UnknownInstaller`, реестр `HANDLERS`, выбор по confidence (порог 0.5) и fallback (≥ 0.3);
§8: `uninstall(record, targets)` у всех обработчиков, `InstallRecord`, защита путей
(`allowed_uninstall_roots`, `is_safe_uninstall_path`), `uninstall_file`/`uninstall_record`,
`verify_install`; ядро без Qt.

§9: `main.pyw` — `QUEUE_EXTENSIONS` (+ `.dlu/.dlt/.flt`), флажок «Проверять совместимость» →
`InstallWorker(check_compat=...)`, `compat.check` → «Журнал» и статус «✅ Успешно ⚠️ …»,
кнопка «📂 Подготовить перетаскивание в Max» (`prepare_drop_to_max`), справка (совместимость,
новые типы, перетаскивание). `installers.py` — `DluInstaller`, `package_install_roots`,
`choose_package_root`, `_is_writable_dir`, ветка `package` в `_uninstall_handler_for` и
проверка `PackageContents.xml` в `verify_install`. Новые модули (без Qt): `compat.py` (284 стр.)
и `maxdrop.py` (92 стр.).

§10 (B16; перенесено 17.12.2026, задача §10 — ужаты строки таблицы «Файлы»):

* `main.pyw` — `MaxDetector.get_versions` → `max_detect.detect_versions` (кэш), `_add_version_from_path`
  и старый разбор реестра/Uninstall удалены (`winreg`/`re` больше не импортируются);
  `load_versions(force_refresh, interactive)`: все версии новые сверху, подпись 32-bit
  (`3ds Max 2012 (DEU, 32-bit)`), выбор в `version_selection.json` (`load_selected_version`/
  `save_selected_version`), 0 версий — `NO_MAX_MESSAGE` в комбобоксе + окно `NO_MAX_DETAIL` по кнопке,
  `_selection_index`/`_remember_version_selection`/`_version_label`; справка — про универсальный детект.
* `max_detect.py` — `detect_versions` (реестр `Autodesk\3dsMax`/`3dsMaxDesign`/`WOW6432Node`/`Uninstall`,
  `MAX-n:409`, обход дисков, сортировка новые сверху), `registry_candidates`/`_autodesk_key_candidates`/
  `_uninstall_candidates`, `pick_location` (значения ключа → подразделы, `MAX-*` первыми, заглушка
  `[ACADVERTICALID]-…:[ACADLOCALEID]`), `user_locale_dir`, `user_subpaths` (`UI\usermacros`),
  `build_version_entry` (+`bits`/`internal`/`source`), `app_plugin_packages`, `version_from_text`,
  `root_version` (и `3ds Max 9`).
* `max_versions.py` — `VersionInfo`/`KNOWN_VERSIONS` (9.0/9 … 29.0/2027), `internal_to_year`,
  `year_to_internal`, `bits_for`, `bits_from_paths`/`bits_from_name`, `is_locale_dir_name`,
  `LCID_LOCALES`/`locale_from_registry_subkey`, `user_folder_names`/`user_base_candidates`.
* `inventory.py` — `locale_dir_of` (порядок `startup` → `scripts_user` → `usermacros`), скан
  `usermacros` по фактическому пути из детекта (`target.usermacros`).

## §10 прежние пункты проверки (ужаты в живом файле; перенесено 16.12.2026, задача §9)

* `py -3.14 main.pyw` — резерв (PySide6 6.11.2 + psutil 7.2.2), поведение то же.
* `py -3 -m pip install -r requirements.txt` — зависимости основного интерпретатора.
* §8: строки «вне программы (вручную)» — то, что стоит в Max помимо реестра;
  `py -3 -c "import inventory, registry_store; print(len(inventory.scan_installed([])))"` —
  модули скана и реестра импортируются без Qt.
* §8: для «чужого» при удалении — предупреждение; результат — в «Журнале».

## §5, §6, §7, §9 в редакции до §9 (ужаты в живом файле; перенесено 16.12.2026, задача §9)

`old\` — архив, только чтение: состав — §5 этого файла (16 файлов, 1 115 502 Б). Не
изменять/удалять/копировать без указания «взять из `old\`»; не чистится (B04–B06 — Заказчик).

Контент `test\_скрипты на тест\` — 4 файла, только чтение: таблица файлов (размеры, SHA-256) —
§6 этого файла; коротко: 4 файла (`.ms/.mcr/.mzp`), не изменяются и не перемещаются.

Окна «О программе» и «Справка» (B11, `main.pyw`): `about_text()`/`help_text()`, `InfoDialog`,
`build_about_dialog()`/`build_help_dialog()`, меню «Справка» (`F1`), тексты — `app_meta.py`.

Не удалось прочитать / подозрительное: `README.md` в корне нет; `_exchange\task.md` — задача
`§8` (только чтение); бинарные `.mzp` — только метаданные и хеши; наборы — вне проекта;
16.12.2026 Max был запущен (UI-удаление проверено с подменой `is_max_running`).

## §8 Целевая платформа (перенесено 17.12.2026, задача §14)

| Признак | Факт |
|---|---|
| Версии 3ds Max | детект: реестр `HKLM\SOFTWARE\Autodesk\3dsMax` (+`WOW6432Node`) → `<ver>\Setup\Location` / `Location` / `Installdir` / `MAX-n:409`; Uninstall (`3ds Max <год>`); на машине — **2014, 2022, 2024** (ENU) |
| Язык | Python + PySide6 (деплойер) и MAXScript (контент) |
| Механизмы | `HANDLERS` (`installers.py`): копирование, `.mcr`-обёртка только для `.ms/.mse`, распаковка `.mzp` (zip-slip), `registry.json`; §8 — `uninstall`, `verify_install`, скан (`inventory.py`); §9 — `DluInstaller` (`.dlu/.dlt/.flt`, пакеты `ApplicationPlugins`), `compat.py` (предупреждение о совместимости), `maxdrop.py` |
| `APP_VERSION` | `app_meta.py` → `1.0` (меняет только Заказчик) |

## §10 проверки §8 и §9 (ужаты в живом файле; перенесено 17.12.2026, задача §14)

4. §8: таблица «Установленные скрипты» — колонка «Источник», «🔄 Обновить» пересканирует;
   удаление — выбрать строки → «❌ Удалить выбранное» (при запущенном Max блокируется);
   `py -3 -c "import inventory, registry_store"` — модули без Qt.
5. §9: `.dlu/.dlt/.flt` в очереди (`QUEUE_EXTENSIONS`); без `PackageContents.xml` — в
   `plugins`, пакет с манифестом — в `ApplicationPlugins` (ProgramData → Program Files →
   %APPDATA%); в реестре `type=plugin|package`.
6. §9: флажок «🔎 Проверять совместимость» → предупреждение в «Журнале» (`⚠️ Совместимость…`)
   и в «Отчёте установки» (`✅ Успешно ⚠️ …`), установка проходит;
   `py -3 -c "import compat; print(compat.check('x.ms', '2014').level)"` — модуль без Qt.
7. §9: «📂 Подготовить перетаскивание в Max» → `.ms/.mcr/.mzp` копируются в
   `%LOCALAPPDATA%\AutoDeploy\DropToMax` и папка открывается в Проводнике (эмуляции нет —
   `maxdrop.py`, аудит в `requirements-audit.md` §5.10).

## §3 Структура папок (перенесено 17.12.2026, задача §10 — дерево до §10)

```text
3Ds Max Script Manager\      (наборы — вне проекта)
├─ main.pyw                 точка входа, окна «О программе»/«Справка» (1100 стр.)
├─ installers.py            контракт `Installer`, `HANDLERS`, `DluInstaller` (936 стр.)
├─ compat.py                совместимость: манифест пакета, эвристика .ms/.mse (284 стр.)
├─ maxdrop.py               drag-and-drop: папка DropToMax, без эмуляции (92 стр.)
├─ registry_store.py        реестр `registry.json` (174 стр., §8)
├─ inventory.py             скан папок Max + удаление «чужого» (366 стр., §8)
├─ max_detect.py            §14 (B25): отсев по имени папки, обход дисков с логом (173 стр.)
├─ single_instance.py       §14: лок одного экземпляра — мьютекс `CreateMutexW` (112 стр.)
├─ log_manager.py           §14: логи — дописывание, ротация 1 МиБ × 3, `…\AutoDeploy\logs` (103)
├─ app_meta.py              метаданные: APP_NAME / APP_TITLE / APP_AUTHOR / APP_VERSION
├─ requirements.txt         PySide6>=6.6, psutil>=5.9 (§3)
├─ .git\                    репозиторий (коммиты §3–§9)
├─ .gitignore               секреты, артефакты, `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc`
├─ .clinerules\             `workflow.md` — правила Cline
├─ templates\               образцы окон, 5 файлов (не рабочие)
├─ _exchange\               task.md (только чтение), report.md (перезаписывает Cline)
├─ memory-bank\             project-map, changelog, backlog (+ _arch / _frozen), requirements-audit.md
├─ old\                     АРХИВ старых версий — только чтение
├─ test\                    контент для теста (временные проверки удаляются)
│  └─ _скрипты на тест\     4 файла (.ms/.mcr/.mzp) — только чтение
└─ OUT\, GitHub\            пустые (не наполнять): сборка .exe и выкладка, в .gitignore
```

## §4 Подробности модулей §8–§14 (перенесено 17.12.2026, задача §11)

Дословно из `project-map.md` §4 перед сокращением до лимита 12 КБ:

| Файл | Назначение |
|---|---|
| `main.pyw` | деплойер + окна «О программе»/«Справка»; §8 — реестр `registry_store`, `paths=dest`, `verify_install`, таблица «Источник», удаление; §9 — `QUEUE_EXTENSIONS`, флажок совместимости, кнопка перетаскивания; §14 — лок одного экземпляра до UAC (`_INSTANCE_LOCK`), `start_log_session` (логи через `log_manager`), `_abort_for_running_max` (B26); §10 — `MaxDetector` → `max_detect.detect_versions` (кэш), `load_versions`: все версии новые сверху, выбор в `version_selection.json`, 0 версий — сообщение; история §3–§10 — `project-map_arch.md` §4 |
| `installers.py` | `Installer` (`can_handle`/`install`/`uninstall`), `Target`, `Report`, `InstallRecord`, 6 обработчиков + `UnknownInstaller`, `HANDLERS`, `install_file`/`uninstall_record`, `verify_install`, защита путей; §9 — `DluInstaller`, `choose_package_root`; без Qt |
| `compat.py` | §9: `find_manifest`/`read_manifest` (`SeriesMin`/`SeriesMax`), `script_hint` (`.ms/.mse`), `check(file, version) -> CompatVerdict` (`level`/`message`/`source`/`log_line`); предупреждение, не запрет; без Qt |
| `maxdrop.py` | §9: аудит drag-and-drop (докстринг), `prepare_drop_folder`/`DropPrep`, `DROP_EXTS`, `%LOCALAPPDATA%\AutoDeploy\DropToMax`; без Qt |
| `registry_store.py` | §8: `load`/`save` (атомарно), `normalize_entry` (`path` → `paths`/`origin`), `add(paths=...)`, `remove`, `is_installed`, `remove_keys_for_paths`, `registry_paths`; без Qt |
| `inventory.py` | §8 (B17): `Component`, `KIND_LABELS`, `scan_installed`/`scan_target`/`scan_packages`, `find_by_name`, `remove_foreign`, `RemovalResult`; скан верхнего уровня папок Max, своё / «вне программы»; §10 — `locale_dir_of`, `usermacros` по пути из детекта; без Qt |
| `max_detect.py` | §14 (B25): `EXCLUDE_KEYWORDS`, `is_excluded_name`, `is_valid_max_root`, `drives`, `search_roots`, `root_version`, `discover_roots` (лог обхода); §10 (B16): `detect_versions` — реестр, `MAX-n:409`, обход дисков, пользовательские папки, локали, 32/64-bit, пакеты `ApplicationPlugins`; без Qt |
| `max_versions.py` | §10 (B16): матрица версий «внутренний номер ↔ год ↔ битность ↔ пути» (`KNOWN_VERSIONS` 9.0/9 … 29.0/2027, основание: машина/документация/формула), переводы номер↔год, битность, локали (LCID), кандидаты путей; без Qt |
| `single_instance.py` | §14: лок одного экземпляра — именованный мьютекс `CreateMutexW` (ctypes), `SingleInstanceLock` (`acquire`/`release`), `default_name(APP_CODE)`, `show_already_running(title)`; без Qt |
| `log_manager.py` | §14: `data_dir()` (`3DSM_DATA_DIR` / `%LOCALAPPDATA%\AutoDeploy`), `log_dir()` = `…\logs`, `append`, `rotate` (1 МиБ × 3), `session_marker`/`append_marker`; без Qt |

## §10 Проверки §14, §10, §11 (перенесено 17.12.2026, задача §12)

Дословно из `project-map.md` §10 перед сокращением до лимита 12 КБ:

5. §14: второй запуск `py -3 main.pyw` при открытом окне → сообщение «… уже запущен» и выход
   без UAC; логи — `%LOCALAPPDATA%\AutoDeploy\logs` (не стираются, `.1…3` — ротация);
   `py -3 -c "import single_instance, log_manager, max_detect"` — модули без Qt.
6. §10: `py -3 -c "import max_versions as mv; print(mv.internal_to_year('26.0'), mv.internal_to_year('9.0'), mv.year_to_internal('2027'))"`
   → `2024 9 29.0`; `py -3 -c "import max_detect as md; print([(v['version'], v['language'], v['bits']) for v in md.detect_versions()])"`
   → `[('2024','ENU',64), ('2022','ENU',64), ('2014','ENU',64)]` (на машине Заказчика); в окне
   выбор версии сохраняется в `%LOCALAPPDATA%\AutoDeploy\version_selection.json` и не сбрасывается
   кнопкой «Обновить список версий»; при 0 версий — сообщение в комбобоксе и окно по кнопке.
7. §11: `py -3 -c "import environment_scan as es; cs=es.scan_environment(); print(es.summary_line(cs))"`
   → `Компонентов: 28 (рендер: 3, плагин: 11, мост: 7, софт: 5, патч: 2)` (на машине Заказчика);
   в окне — вкладка «🌍 Окружение Max» (таблица, «🔄 Обновить окружение», «💾 Экспорт отчёта»
   txt/json), вкладка «📦 Скрипты» — как было. `test\` временные проверки удалены.

## §4 Подробности §11–§13 и строки таблицы «Файлы» до §13 (перенесено 17.12.2026, задача §13)

Дословно из `project-map.md` §4 перед сокращением до лимита 12 КБ (редакция после §12):

| Файл | Назначение |
|---|---|
| `main.pyw` | §12: `SceneAnalysisWorker`, вкладки «🎬 Анализ сцены» (`SCENE_COLUMNS`, `scene_table`, `choose_scene_file`, `start_scene_analysis`, `on_scene_analysis_finished`) и «🩺 Проверка работоспособности» (`HEALTH_COLUMNS`, `health_table`, `refresh_health_table`, `set_all_health_checked`, `run_health_check`); §11 — `QTabWidget`: «📦 Скрипты» + «🌍 Окружение Max» (`ENV_COLUMNS`, `env_table`, `env_summary`, `refresh_environment_table`, `export_environment_report`); §13 — пятая вкладка «🖥 Оценка системы» (`ESTIMATE_COLUMNS`, `estimate_version`, `system_summary`, `estimate_verdict`, `estimate_table`, `scene_estimate_label`/`scene_estimate_view`, `estimate_disclaimer`, `refresh_estimate_versions`, `refresh_system_estimate`, `on_estimate_version_changed`, `run_system_estimate`, `run_scene_estimate`), `_scene_result` → автооценка сцены в `on_scene_analysis_finished` |
| `scene_analysis.py` | §12 (B18): анализ сцены `.max` через `3dsmaxbatch.exe` + MAXScript-зонд (`loadMaxFile … quiet:true`, `SceneMissingPlugIns`), `build_probe_script`, `parse_probe_output`, `run_probe` (таймаут, снятие дерева процессов, консоль), `name_tokens`/`match_missing`, `installed_patches`, `resolve_max`, `analyze_scene`, `format_report`; без Qt |
| `health_check.py` | §12: проверка работоспособности в запущенном Max — `CheckItem`/`CheckContext`/`CheckResult`, `max_processes`, `max_log_candidates`/`latest_max_log` (`…\Network\Max.log`), `build_context`, `collect_items`, `check_item`/`check_items` (загружен / не видно / файлы на месте / нужна визуальная проверка / файлы не найдены), `summary_line`, `format_report`; без Qt |
| `environment_scan.py` | §11 (B19): `classify`/`RULES` (вендор + тип + продукт), `max_years`, `EnvComponent`, `_Collector`, `read_uninstall_entries`, `VENDOR_DIRS`, `package_roots`, `scan_environment`, `summary`/`summary_line`, `format_report`/`to_json`/`write_report`; без Qt |

§13 — детали модуля: `system_estimate.py` — `DISCLAIMER` («оценка, не гарантия»), `VERDICT_*`/
`LEVEL_*`/`LOAD_*`, `SCENE_RAM_GB` (8/16/32 ГБ), `SCENE_NODES_MODERATE` = 20 000,
`SCENE_NODES_HEAVY` = 150 000, `HEAVY_CLASS_RULES` (V-Ray, Corona, Arnold, Redshift, Octane,
FStorm, tyFlow, Forest Pack, Chaos Scatter, Phoenix FD, FumeFX, Krakatoa, Bifrost, Hair/Fur,
Cloth, частицы, Substance), `VIRTUAL_GPU_KEYWORDS`, `GPU_CLASS_KEY`, `CPU_NAME_KEY`,
`REQUIREMENTS_FILE`; `collect_system(gpu_entries=, disks=, memory=)`, `read_gpu_registry`
(ключ `…\Class\{4d36e968-…}\000N`: `DriverDesc`, `HardwareInformation.qwMemorySize`,
`HardwareInformation.MemorySize`), `gpus_from_entries`, `estimate_for_max(version, system=,
requirements=)` (год, `3ds Max 2024`, внутренний `26.0`; нет версии → unknown),
`estimate_for_scene(scene_info, system=)` (`SceneAnalysisResult` или словарь; нет анализа /
ошибка / timeout / пустая сцена / RAM 0 → «недостаточно данных»), `heavy_subsystems`,
`format_system_estimate`/`format_scene_estimate`. `system_requirements.json` — schema 1,
`evidence: по документации`, `checked_note` (autodesk.com 403, web.archive.org 429 — онлайн-сверка
не выполнена), версии 2014/2021/2022/2023/2024, `cores_evidence: "оценка"`. Факт машины:
Windows 10 19045, i7-14700KF (20 ядер / 28 потоков), 63.8 ГБ RAM, RTX 4080 SUPER 16 ГБ, диски
C/D/E; вердикты 2024/2022/2014 — потянет, 2020 — нет данных.

## §10 проверка §12 (ужата в живом файле; перенесено 17.12.2026, задача §13)

Дословно из `project-map.md` §10 перед сокращением до лимита 12 КБ:

6. §12: `py -3 -c "import scene_analysis as sa, health_check as hc; print(sa.STATUS_LABELS['ok'], len(hc.STATUS_LABELS))"`
   → `анализ выполнен 5`; `py -3 -c "import health_check as hc; print(hc.max_processes())"` —
   запущенный Max (`[]` — не запущен); в окне — вкладки «🎬 Анализ сцены» (выбрать `.max` →
   «Проверить сцену»; нужна пакетная лицензия Max) и «🩺 Проверка работоспособности» (запустить
   Max → «Выбрать все» → «Проверить отмеченные»). На машине Заказчика анализ сцены упирается в
   лицензию: Max 2022 — `License Error … NOT_CHECKED_OUT`, Max 2024 — таймаут (см.
   `requirements-audit.md` §5.14).


## §15: строки `project-map.md` §4 (перенесено 17.12.2026, задача §15)

Дословно из `project-map.md` §4 перед сокращением до лимита 12 КБ (в живом файле — одна сводная строка):

| `scene_analysis.py` | §12 (B18): анализ сцены `.max` через `3dsmaxbatch.exe` + зонд `SceneMissingPlugIns`; подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `health_check.py` | §12: проверка работоспособности в запущенном Max (процесс, лог, файлы); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `environment_scan.py` | §11 (B19): скан окружения Max (рендеры, плагины, мосты, софт, патчи); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `installers.py` | `Installer` (`can_handle`/`install`/`uninstall`), `Target`, `Report`, `InstallRecord`, обработчики + `UnknownInstaller`, `HANDLERS`, `install_file`/`uninstall_record`, `verify_install`, защита путей, `DluInstaller`; подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `compat.py` | §9: `find_manifest`/`read_manifest` (`SeriesMin`/`SeriesMax`), `script_hint`, `check(file, version) -> CompatVerdict`; предупреждение, не запрет; без Qt | Cline (по задаче) |
| `maxdrop.py` | §9: аудит drag-and-drop, `prepare_drop_folder`, `DROP_EXTS`; без Qt | Cline (по задаче) |
| `registry_store.py` | §8: `load`/`save` (атомарно), `normalize_entry`, `add(paths=...)`, `remove`, `is_installed`, `remove_keys_for_paths`, `registry_paths`; без Qt | Cline (по задаче) |
| `inventory.py` | §8 (B17): `Component`, `KIND_LABELS`, `scan_installed`/`scan_target`/`scan_packages`, `find_by_name`, `remove_foreign`, `RemovalResult`; своё / «вне программы»; без Qt | Cline (по задаче) |
| `max_detect.py` | §14 (B25): `is_excluded_name`, `is_valid_max_root`, `discover_roots`; §10 (B16): `detect_versions`, `registry_candidates`, `user_locale_dir`; без Qt | Cline (по задаче) |
| `max_versions.py` | §10 (B16): матрица `KNOWN_VERSIONS` 9.0/9 … 29.0/2027, переводы номер↔год, битность, локали (LCID), кандидаты путей; без Qt | Cline (по задаче) |
| `single_instance.py` | §14: именованный мьютекс `CreateMutexW`, `SingleInstanceLock`, `default_name`, `show_already_running`; без Qt | Cline (по задаче) |
| `log_manager.py` | §14: `data_dir()`, `log_dir()`, `append`, `rotate`, `session_marker`/`append_marker`; без Qt | Cline (по задаче) |

## §16: перенос в пакет `deployer\` (перенесено 17.12.2026, задача §16)

Дословно из `project-map.md` §1 и §2 перед сокращением до лимита 12 КБ:

**Разделение «код» / «контент» / «архив»:** код — `main.pyw` (1582 стр.), `system_estimate.py`
(963), `installers.py` (936), `scene_analysis.py` (882), `environment_scan.py` (684),
`max_detect.py` (642), `health_check.py` (408), `inventory.py` (372), `compat.py` (284),
`max_versions.py` (251), `registry_store.py` (174), `single_instance.py` (112), `log_manager.py`
(103), `maxdrop.py` (92), `app_meta.py`, `templates\*.py`; данные — `system_requirements.json`
(справочник требований Autodesk, 6 КБ); контент — только `test\_скрипты на тест\` (4 файла);
архив — `old\` — **только чтение** (`.clinerules\workflow.md`).

| Точка входа | `main.pyw` (1582 стр.) + ядро без Qt: `system_estimate.py` 963, `installers.py` 936, `scene_analysis.py` 882, `environment_scan.py` 684, `max_detect.py` 642, `health_check.py` 408, `inventory.py` 372, `compat.py` 284, `max_versions.py` 251, `registry_store.py` 174, `single_instance.py` 112, `log_manager.py` 103, `maxdrop.py` 92 |

Примечание §16 (не дословно): размеры — на момент §15; сами модули с §16 лежат в пакете
`deployer\` (логика не менялась, импорты относительные), `system_estimate.REQUIREMENTS_FILE` =
`<корень>\system_requirements.json` (в собранном `.exe` — `sys._MEIPASS`), `main.pyw` в корне.


Строки `project-map.md` §4 (дословно, ужаты при §16 для лимита 12 КБ):

| `main.pyw` | деплойер + окна «О программе»/«Справка»; §8–§14 — удаление, совместимость, перетаскивание, лок экземпляра, логи, детект версий; вкладки «📦 Скрипты», «🌍 Окружение Max», «🎬 Анализ сцены», «🩺 Проверка работоспособности»; §13 — вкладка «🖥 Оценка системы» (`ESTIMATE_COLUMNS`, `estimate_version`, `system_summary`, `estimate_verdict`, `estimate_table`, `scene_estimate_label`/`scene_estimate_view`, `refresh_estimate_versions`, `refresh_system_estimate`, `on_estimate_version_changed`, `run_system_estimate`, `run_scene_estimate`); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `system_estimate.py` | §13 (B20): оценка системы без Qt — `SystemInfo`/`GpuInfo`/`DiskInfo`, `collect_system` (psutil + platform + реестр), `is_virtual_gpu`, `read_gpu_registry`/`gpus_from_entries`, `load_requirements`/`available_versions`/`requirements_for`, `estimate_for_max` (ok/tight/low/unknown + `CheckDetail`), `estimate_for_scene` (`SceneEstimate`, `heavy_subsystems`), `format_system_estimate`/`format_scene_estimate` | Cline (по задаче) |


> §18 (17.12.2026): перенесено из `project-map.md` дословно при перерасходе лимита 12 КБ.


7. §13: `py -3 -c "from deployer import system_estimate as se; print(se.estimate_for_max('2024').summary_line())"`
   → `3ds Max 2024: потянет — … (оценка, не гарантия)` (на машине Заказчика); в окне — вкладка
   «🖥 Оценка системы» (версия → вердикт и таблица; «🎬 Оценить сцену» — по последнему анализу
   сцены); справочник — `system_requirements.json`; версии нет — «нет данных».
8. §15: `py -3 -c "import importlib.util as u; print(u.find_spec('PyInstaller') is not None)"` → `True`;
   `gh --version` → 2.105.0; `gh auth status` → «Logged in … NikiFils»; стартовый пакет —
   `memory-bank\starter-kit-audit.md` (48 файлов, 373 235 Б, только чтение); план §16–§19 —
   `requirements-audit.md` §5.16, `backlog.md` B29–B32.

### §18: строка §4 `project-map.md` дословно

| `стартовый пакет на изучение\` | §15: наборы `_exe\`, `_github-kit\`, `_Starter-kit\`, `wrk\`, `примеры из других программ\` — **на изучение, не часть кода; только чтение**; в git не идёт (`.gitignore`); разбор — `starter-kit-audit.md` | никто (только чтение) |

### §18: абзац §1 `project-map.md` дословно

**Разделение «код» / «контент» / «архив»:** §16 — ядро без Qt — пакет `deployer\` (13 модулей:
`installers`, `registry_store`, `inventory`, `compat`, `environment_scan`, `health_check`,
`log_manager`, `max_detect`, `max_versions`, `maxdrop`, `scene_analysis`, `single_instance`,
`system_estimate`), точка входа — `main.pyw` (корень), сборщик — `build_exe.py` + `build.bat`
(корень); размеры — `project-map_arch.md` «§16»; данные — `system_requirements.json`
(6 КБ); контент — только `test\_скрипты на тест\` (4 файла); архив — `old\` — **только чтение**.

### §18: строки §4 `project-map.md` дословно (сокращены в живом файле)

| `system_requirements.json` | §13: справочник требований Autodesk (2014, 2021–2024: ОС/RAM/CPU/GPU/диск, `source`, `evidence: документация`, `checked_note`: онлайн-сверка не выполнена; порог ядер — «оценка») | Cline (по задаче) |
| `deployer\` (пакет, §16) | ядро без Qt — 13 модулей (перечень — §1) + `__init__.py`; импорты относительные (`from . import ...`), логика не менялась; строки §4 с именами модулей — теперь внутри `deployer\`; подробности — §4 архива | Cline (по задаче) |

## §20: перенесено дословно из `project-map.md` §4 (лимит 12 КБ)

| `icon.ico` (§18) | PNG→ICO (Pillow: 16/32/48/64/128/256) из `GitHub\icon\*.png`; лежит в корне — иконка обоих `.exe` (`build_exe.find_icon`) и значок окна лаунчера; PNG не удалён | Cline (по задаче) |
| `стартовый пакет на изучение\` | §15: наборы `_exe\`, `_github-kit\`, `_Starter-kit\`, `wrk\`, образцы — только чтение; разбор — `starter-kit-audit.md`, подробности — `project-map_arch.md` §4 | никто (только чтение) |
| `memory-bank\starter-kit-audit.md` | §15: аудит стартового пакета (карта, разбор лаунчеров/сборщиков, 3 варианта + выбор, карта «что откуда брать», факты pyinstaller/gh, риски, план §16–§19) | Cline (по задаче) |

Строка §4 `main.pyw` (дословно до §20):

| `main.pyw` | деплойер + окна «О программе»/«Справка»; §8–§14 — удаление, совместимость, перетаскивание, лок экземпляра, логи, детект версий; 6 вкладок: «📥 Установка», «🗑 Удаление» (§20), «🌍 Окружение Max», «🎬 Анализ сцены», «🩺 Проверка работоспособности», «🖥 Оценка системы» (§13); §20 — общий журнал в `QSplitter`, футер с автором, `_stretch_table`, фильтры/сортировка/выбор версии; §16 — импорты `from deployer import ...`, `app_meta` из корня; подробности — `project-map_arch.md` §4 | Cline (по задаче) |

§5–7 и §9 `project-map.md` (дословно до §20): `old\` — 16 файлов, только чтение, B04–B06 — Заказчик; `test\_скрипты на тест\` — 4 файла, SHA-256; окна «О программе»/«Справка»; `README.md` в корне нет, `_exchange\task.md` — задача §18 (только чтение), бинарные `.mzp` — только метаданные и хеши, наборы — в `стартовый пакет на изучение\` (только чтение, в git не идёт), значение `.env` стартового пакета не выводилось (ключ только `REMOTE_PC_MCP_TOKEN`).

## §4 и §10 `project-map.md` — строки, перенесённые дословно §19+§17 (лимит 12 КБ)

Строки таблицы §4 (на момент §20; §19+§17 их сократил в живом файле):

* `main.pyw` | деплойер + окна «О программе»/«Справка»; 6 вкладок (§20: «📥 Установка», «🗑 Удаление» + 4 прежние «Окружение Max», «Анализ сцены», «Проверка работоспособности», «Оценка системы»), общий журнал в `QSplitter`, футер с автором, `_stretch_table`, фильтры/сортировка/выбор версии; полный текст строки — `project-map_arch.md` §20
* `launcher.pyw` (§18) | лаунчер tkinter (только stdlib): Python >= 3.15 (`py -3` → текущий → `python` из PATH), пакеты из `requirements.txt` (`Имя>=версия`, проверка версий), таблица «Пакет/Требуется/Есть/Состояние», «Проверить снова» / «Установить недостающее» (pip только недостающих) / «Запустить» (`.exe` рядом или `main.pyw`), «О программе»/«Справка» (F1, `app_meta.py`), значок `GitHub\icon\icon.ico` (§20), CLI `--check/--install/--version/--help`, лог `logs\launcher.log`; §19 — `PROBE_PACKAGES_CODE`/`query_python_packages`/`collect_for_python`: пакеты опрашиваются в найденном Python (в `.exe` `--check` был ложно «нет»), откат на `collect()`

Пункты §10 (проверки), перенесены дословно:

4. §8/§9 — в `project-map_arch.md` (§10 проверки §8 и §9).
5. §14, §10, §11 (логи/ротация, один экземпляр, матрица версий, скан окружения — 28
   компонентов) — проверки в `project-map_arch.md` §10.
6–7. §12, §13, §15 — проверки в `project-map_arch.md` §10 (анализ сцены, проверка
   работоспособности, оценка системы, PyInstaller/gh/стартовый пакет).
8. §18: `py -3 -B launcher.pyw --check` — таблица («Python 3.15.2 — есть», `PySide6`, `psutil`) + «ИТОГ: всё на месте»; `py -3 -B build_exe.py --dry-run --no-pause` — 2 цели + `--icon "<корень>\icon.ico"`; `main.pyw` — Python 3.15+ и зависимости до UAC (сообщение советует `3DSM_Launcher.exe`).
9. §20: `build_exe.py --dry-run --no-pause` → 2 цели + `--icon "<корень>\GitHub\icon\icon.ico"`; `py -3 main.pyw` — 6 вкладок, общий журнал в сплиттере, футер с автором; в корне `icon.ico` нет.

## §23: перенесено из `project-map.md` (лимит 12 КБ, дословно)

### §5–9 `project-map.md` — текст до §23

Дословно — `project-map_arch.md` §5–9 (`old\` — 16 файлов, только чтение, B04–B06;
`test\_скрипты на тест\` — SHA-256; окна «О программе»/«Справка»; целевая платформа §8;
замечания §9: `README.md` не было до §19+§17, `_exchange\task.md` — только чтение,
`.mzp` — только метаданные, `.env` пакета не выводился).

### §2 `project-map.md` — строки «Сборка `.exe`» / «Иконка» / «README» (дословно)

| Сборка `.exe` | §16–§20: `build_exe.py` + `build.bat` → `OUT\3Ds_Max_Script_Manager.exe` и `OUT\3DSM_Launcher.exe` (из `launcher.pyw`), иконка `GitHub\icon\icon.ico` (§20); `--dry-run` — 2 цели; PyInstaller 6.22.3; §19 — собрано: 48 591 419 Б и 13 032 048 Б, лог `OUT\build.log` (16 788 Б) |
| Иконка | `GitHub\icon\icon.ico` — единственное место (§20; в корне нет; в git — через исключение `.gitignore`) |
| README | `README.md` (§19+§17): описание, 6 вкладок, запуск/сборка, структура, «© 2026 NikiFils. All rights reserved.» (открытой лицензии нет) |

### §10, п. 10 `project-map.md` — проверки §19+§17 (дословно)

10. §19+§17: `OUT\3Ds_Max_Script_Manager.exe` и `OUT\3DSM_Launcher.exe` на месте (`OUT\build.log`); `3DSM_Launcher.exe --version` / `--check` / `--help` — rc 0 (вывод — в `%LOCALAPPDATA%\AutoDeploy\logs\launcher.log`: Python 3.15.2, PySide6, psutil — «есть», «ИТОГ: всё на месте»); `git remote -v` → `origin` GitHub, `git status --short` — пусто; `gh release view v1.0` — два ассета `.exe`; `system_requirements.json` внутри `.exe` (sha256 = исходник), `_MEIPASS` найден, иконка-ресурс у обоих.


## §1 История проекта (§1, §8–§14, §16–§23) — перенесено 17.12.2026, задача §24

GUI-деплойер скриптов для 3ds Max (Python + PySide6): находит установленные версии Max,
раскладывает скрипты/плагины/архивы по папкам Max, ведёт реестр установленного. §8–§14 —
удаление и техпроверка, `.dlu/.dlt/.flt` и пакеты, совместимость, перетаскивание, один
экземпляр, логи, универсальный детект версий (`max_detect.py`/`max_versions.py`), скан
окружения (`environment_scan.py`), анализ сцены `.max` и проверка работоспособности
(`scene_analysis.py`, `health_check.py`); §13 — оценка системы под версию Max и под сцену
(`system_estimate.py` + справочник `system_requirements.json`, B20, вкладка «🖥 Оценка системы»).

**Разделение «код» / «контент» / «архив»:** §16–§20 — ядро без Qt — пакет `deployer\`
(13 модулей), `main.pyw`, `launcher.pyw` (tkinter), `build_exe.py` + `build.bat`, иконка
`GitHub\icon\icon.ico` (§20), сборщик; подробности и размеры — `project-map_arch.md` («§16», «§18»).
§19+§17 — собраны оба `.exe` в `OUT\`, `README.md`, push в GitHub (`master`), релиз `v1.0`.
§23 (B28 закрыта): плагины `.dlo/.dlr/.dle/.dla/.gup` → `DluInstaller` (манифест →
`ApplicationPlugins`, иначе `plugins`); скриншоты `screenshots\` (7 PNG, вымышленные данные),
набор `_screenshots\` + `.clinerules\screenshots.md`; онлайн-сверка справочника недоступна
(403/429) — «оценка» оставлена.

> §24: набор `_screenshots\` переименован в `tools\` (`tools\tools\*.py`); `InfoDialog` — две
> вкладки; кнопки About/Help — сверху справа; лаунчер — название без версии, «Запустить …»
> disabled без Python/пакетов.

## §25: перенесено из `project-map.md` §10 (лимит 12 КБ, дословно) — пункты 3–12

3. §16/§18: `py -3 -c "from deployer import installers; print([h.name for h in installers.HANDLERS])"`
   — 7 обработчиков; `py -3 -B build_exe.py --dry-run --no-pause` — 2 цели (`3Ds_Max_Script_Manager.exe`
   с `--add-data "<корень>\system_requirements.json;."`, `3DSM_Launcher.exe`) и `--icon "<корень>\icon.ico"`.
4–10. Проверки §8–§20 — в `project-map_arch.md` §10 и там же «§23: перенесено из §10».
11. §23: `py -3 -c "from deployer import installers; print(installers.DLU.EXTENSIONS)"` — 8
   расширений; `screenshots\` — 7 PNG (вымышленные пути `C:\TestMax\...`, не `C:\Users`/`D:\Vibe`);
   `tools\tools\screenshot_window.py --list` — инструмент из набора на месте (§24: `tools\`).
12. §24: `main.pyw` — кнопки «О программе»/«Справка» сверху справа, `InfoDialog` с двумя
   вкладками; `launcher.pyw` — About/Help в шапке справа, «Запустить 3ds Max Script Manager»
   disabled без Python/пакетов; `tools\tools\*.py --help` — код 0.

## §27: перенесено из `project-map.md` §10 (лимит 12 КБ, дословно) — пункты 13–14

13. §25: `test\_check25.py` (удалён после проверки) — **81/81**: `.dlo/.dlr/.dle/.dla/.gup` →
   `plugins`/`ApplicationPlugins`, `.py` → `scripts` + `usermacros\<имя>_py.mcr`
   (`python.ExecuteFile`), реестр/`uninstall`/`verify_install`. Живьём в 3ds Max `.py` не
   проверялось (нет лицензии) — долг B33; подробности — `project-map_arch.md`.
14. §26: скриншоты 9 PNG (`screenshots\`, все просмотрены — палева нет); `py -3 build_exe.py
   --no-pause` → `OUT\*.exe` (48 596 052 / 13 032 888 Б), `3DSM_Launcher.exe --check/--version`
   — rc 0; `gh release view v1.0` — 2 ассета, не draft; шаблон лаунчера — AST + `--help`/
   `--version`/`--check` на пустом примере (rc 0).

## §26: перенесено из `project-map.md` §3 (дословно)

## 3. Структура папок

```text
Корень (§16–§20, минимум): main.pyw, launcher.pyw, app_meta.py, requirements.txt,
system_requirements.json, build.bat, build_exe.py, README.md (§19+§17); папки: deployer\ (13 модулей),
old\, test\, OUT\ (3Ds_Max_Script_Manager.exe, 3DSM_Launcher.exe, build.log — §19), build\ (временная,
удалена), GitHub\ (только icon\icon.ico — §20), screenshots\ (7 снимков — §23), tools\ (набор
скриншотов, скрипты в tools\tools\ — §23/§24), memory-bank\, _exchange\, .clinerules\, templates\, стартовый пакет на изучение\;
дерево до §10 — project-map_arch.md §3; old\ и test\ — только чтение; GitHub\ (иконка) — не наполнять.
```

## §27: перенесено из `project-map.md` §4 (лимит 12 КБ, дословно) — строки `build_exe.py`, `build.bat`, `launcher.pyw`

| `build_exe.py` (§16) | сборщик (адаптация кита `_exe\`): `main.pyw` → `OUT\3Ds_Max_Script_Manager.exe` (`--windowed`, hidden-import `PySide6`/`psutil`, `--add-data system_requirements.json;.`, иконка только `GitHub\icon\icon.ico` — §20, `icon_path`/`find_icon`), `launcher.pyw` → `OUT\3DSM_Launcher.exe` (нет файла — «launcher.pyw не найден, пропуск»); `--dry-run`, `--only`, `--onedir`, `--clean-all`, лог `OUT\build.log`, повтор `0xC0000142`, pip не вызывает | Cline (по задаче) |
| `build.bat` (§16) | двойной клик → `py -3 build_exe.py` (аргументы пробрасываются; ASCII-only) | Cline (по задаче) |
| `launcher.pyw` (§18) | лаунчер tkinter (только stdlib): Python >= 3.15, пакеты из `requirements.txt` («Проверить снова» / «Установить недостающее» / «Запустить»), «О программе»/«Справка» (F1), CLI `--check/--install/--version/--help`, лог `logs\launcher.log`; §19 — пакеты опрашиваются в найденном Python (`collect_for_python`); §24 — About/Help в шапке справа, заголовок без версии, «Запустить …» (`run_hint`) disabled без Python/пакетов; подробности — `project-map_arch.md` §4 | Cline (по задаче) |

## §29: перенесено из `project-map.md` §1 и §10 (лимит 12 КБ, дословно)

§23 — плагины `.dlo/.dlr/.dle/.dla/.gup` → `DluInstaller`, скриншоты
`screenshots\` (9 PNG), набор `tools\`. §24 — кнопки «О программе»/«Справка» сверху справа,
`InfoDialog` с двумя вкладками; лаунчер: About/Help справа, название без версии,
`_screenshots\` → `tools\`. §25 — `.py` → `scripts` + `.mcr`-обёртка `python.ExecuteFile` в
`usermacros` (B27; аудит — `requirements-audit.md` §5.25). §26 — скриншоты пересняты без
палева (9 PNG), `.exe` пересобраны, релиз `v1.0` перезалит, шаблон лаунчера — `стартовый
пакет на изучение\стартовый лаунчер\`. §27 — живая проверка `.py` в Max 2024 (B33: работает) +
мост `3dsmax-mcp` в программе (`mcp_bridge.py`, TCP 127.0.0.1:8765; `health_check` и
`scene_analysis` спрашивают запущенный Max; `3dsmaxbatch`/лог — fallback).

15. §27: `test\_check27.py` (удалён) — **82/82**: протокол моста (`FakeBridge`/мёртвый порт),
   `probe`/`execute_maxscript`/`list_max_classes`/`bridge_commands`; `health_check` — плагин
   через мост «загружен» (класс `VRayMtl`), без моста — лог, скрипт — «визуальная»;
   `scene_analysis` — открытая сцена через мост (без `3dsmaxbatch`), иначе `no_batch` (fallback);
   `.py/.ms` install/uninstall; живой мост (Max 2024, 26.1 ENU, 373 команды); UI offscreen —
   6 вкладок, статус с мостом, анализ сцены. Живьём B33: `.py` → `scripts`,
   `<имя>_py.mcr` → `usermacros`, `fileIn` + `macros.run "AutoDeploy" …` → `python.ExecuteFile`
   выполнил скрипт; путь с кириллицей — работает. Подробности — `requirements-audit.md` §5.27.

## §29: перенесено из `project-map.md` §4 и §10 (лимит 12 КБ, дословно)

| `deployer\system_estimate.py` | §13 (B20): оценка системы без Qt — `collect_system`, `estimate_for_max`, `estimate_for_scene`, отчёты; справочник — `system_requirements.json` (в `.exe` — `_MEIPASS`, §16); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `system_requirements.json` | §13/§20: справочник требований Autodesk (2014–2027; `документация`/`оценка`), подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `tools\`, `screenshots\` (§23, §24, §26) | набор скриншотов `tools\` (Win32 `PrintWindow`), правила `.clinerules\screenshots.md`; 9 снимков §26 (`01_main_window` … `09_launcher`; данные вымышленные `C:\TestMax\...`) | Cline (по задаче) |
| `GitHub\icon\icon.ico` (§20) | PNG→ICO (§18, Pillow) из `GitHub\icon\*.png`; единственное место иконки — оба `.exe` и окно лаунчера; в корне `icon.ico` нет; в git через исключение `.gitignore` | Cline (по задаче) |
| `.clinerules\workflow.md` | правила Cline (+ раздел «Архив `old\` — только чтение») | Cline |
| `templates\` | 5 образцов (`app_meta`, `about`, `help`, `cli_output` + README) | не правятся |
| `стартовый пакет на изучение\`, `memory-bank\starter-kit-audit.md` | §15: наборы/образцы (только чтение) и аудит стартового пакета — дословно в `project-map_arch.md` §4 | никто / Cline |

1. `py -3 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в списке — все
   версии Max (2014, 2022, 2024); меню «Справка» → «Справка» (`F1`) и «О программе».
2. `git status --short` — пусто; `git log --oneline` — коммиты §3–§14. SHA-256 4 файлов
   `test\_скрипты на тест\` — как в `project-map_arch.md` §6; `old\` — как в §5.

§23 (B28): `DluInstaller.EXTENSIONS` = `.dlu/.dlt/.flt/.dlo/.dlr/.dle/.dla/.gup`, `compat.PLUGIN_EXTS` и `inventory.FIND_NAME_EXTS` дополнены; §25 (B27): `PyInstallerFile` — `.py` в `scripts` + `.mcr`-обёртка `python.ExecuteFile` в `usermacros`; §27 (B01): `health_check` — мост `3dsmax-mcp` (`bridge_check` по классам Max, fallback на лог), `scene_analysis` — открытая сцена через мост `analyze_open_scene_via_bridge`; 


## §30: перенесено из `project-map.md` (дословно, §30+§28)

Корень: `main.pyw`, `launcher.pyw`, `app_meta.py`, `requirements.txt`, `system_requirements.json`,
`build.bat`, `build_exe.py`, `README.md`; папки: `deployer\` (15 модулей), `old\`, `test\`,
`OUT\` (оба `.exe`, `build.log` — §26), `GitHub\` (`icon\icon.ico`), `screenshots\` (9 снимков — §26),
`tools\` (набор скриншотов), `memory-bank\`, `_exchange\`, `.clinerules\`, `templates\`,
`.github\workflows\ci.yml` (§29 — CI, в git), `стартовый пакет на изучение\` (в т.ч.
`стартовый лаунчер\` — шаблон §26, в git не идёт).
`old\`, `test\` — только чтение; `GitHub\` кроме иконки — не наполнять. Дословно (дерево §23/§24) —
`project-map_arch.md` §3.

16. §29: `test\_check29.py` (удалён) — **130/130**: `ui_settings`; `parse_macros`/`list_macros`
    (`FakeBridge`); B34 `health_check` (макрос по файлу/по имени, `.py` → `_py`, скрипт без
    совпадения — «визуальная», плагин — по классам, без моста — прежнее); CI YAML + компиляция
    встроенного Python; лаунчер: `BridgeState`, `probe_bridge`, команда vino3dx, `run_bridge_install`
    (безопасная команда), GUI — статус/кнопка/предупреждение о запущенном Max/лог/«перезапустите
    Max»/подсказки/ширины; `main.pyw` offscreen: 6 вкладок, галочка слева от About/Help,
    `TooltipFilter` съедает `QEvent.ToolTip`, 6 таблиц `Interactive` + `stretchLastSection` +
    хранители, сохранение/применение ширин; регресс: `.ms` install/uninstall; живой мост Max
    2024 — `list_macros` отдал список. Подробности — `requirements-audit.md` §5.29.

| `deployer\mcp_bridge.py` (§27, §29) | клиент моста `3dsmax-mcp` (без Qt, stdlib): TCP `127.0.0.1:8765`, построчный JSON; `probe`/`call`/`execute_maxscript`/`list_max_classes`/`does_class_exist`/`list_scene_classes`/`bridge_commands`, `BridgeInfo`/`label`, `to_wire`/`from_wire`; §29 (B34): `parse_macros`/`list_macros` (`macros.list()` → `MacroList`/`MacroInfo`, обрезанный хвост → `truncated`), `MACRO_LIST_CODE`/`MACRO_LIST_TIMEOUT`; MCP-сервер не используется | Cline (по задаче) |

| `deployer\ui_settings.py` (§29) | настройки интерфейса без Qt: `settings_path`/`load`/`save`, `tooltips_enabled`/`set_tooltips`, `column_widths`/`set_column_widths`/`normalize_widths`, `TABLE_*`; файл `<каталог данных>\ui_settings.json` (тот же формат читает лаунчер) | Cline (по задаче) |

| `build_exe.py`, `build.bat` (§16) | сборщик → `OUT\` (`--windowed`, `--add-data system_requirements.json;.`, иконка `GitHub\icon\icon.ico`, `--dry-run/--only/--onedir/--clean-all`, лог `OUT\build.log`); строки — `project-map_arch.md` (перенос §27) | Cline (по задаче) |

| `README.md` (§19+§17, §29) | описание, 6 вкладок, установка/запуск (`py -3 main.pyw`, `3DSM_Launcher.exe`), сборка (`build.bat`/`build_exe.py` → `OUT\`), структура, §29 — раздел «CI» и мост/подсказки/колонки, «© 2026 NikiFils. All rights reserved.» | Cline (по задаче) |


## §30: перенесено из `project-map.md` §2 (дословно)

| Справочник требований | `system_requirements.json`: 2014, 2021–2024 (`документация`), 2015–2020 и 2025–2027 (`оценка` по аналогии, §20); ОС/RAM/CPU/GPU/диск; онлайн-сверка недоступна: 403/429 (§13, §23, §25) |

| Сборка, иконка, README | §16–§20: `build_exe.py` + `build.bat` → 2 `.exe` в `OUT\` (`--dry-run` — 2 цели, PyInstaller 6.22.3); иконка `GitHub\icon\icon.ico`; `README.md` (6 вкладок, запуск/сборка, §29 — CI) — строки §23 в `project-map_arch.md` |


## §31: перенесено из `project-map.md` §10 (дословно)

17. §30+§28: `test\_check30.py` (удалён) — **43/43**: AST, нет `menuBar`; offscreen `MainWindow` —
    6 вкладок, corner пуст, шапка выше вкладок, дубли подсказок убраны, содержательные на месте,
    фильтр подсказок + сохранение настройки, вкладки влезают на 1000×700 и 900×620; лаунчер —
    3 состояния моста (строка + пояснение), `bridge_hint`, дублей подсказок нет; 9 скриншотов
    (`screenshots\`), пересборка `OUT\*.exe` (build.log, `--check`/`--version`), релиз `v1.0`
    (`gh release view --json` — 2 ассета, SHA-256 = digest). Подробности — `requirements-audit.md` §5.30.

## §32: перенесено из `project-map.md` §10 (дословно)

18. §31: `test\_check31.py` (удалён) — **35/35**: B35 (код дампа, полный список
    1200 строк, fallback ×3, `BridgeUnavailable`, ошибка MAXScript; живой мост —
    1946 макросов, `truncated=False`, дамп удалён, старый путь 221 строка); B36
    (`ci.yml`: `PYTHONIOENCODING`, `reconfigure` ×2, YAML, оба шага под cp1252 — rc 0,
    без `reconfigure` — `UnicodeEncodeError`). Подробности — `requirements-audit.md` §5.31.

## §32: перенесено из `project-map.md` §1 (дословно)

§31: B35 — полный список макросов (файл-дамп `openLog` + `macros.list()`; `mcp_bridge.list_macros`,
fallback — `output`); B36 — CI на GitHub зелёный (`PYTHONIOENCODING: utf-8` +
`sys.stdout.reconfigure`); `.exe` пересобраны, релиз `v1.0` перезалит.

§30: меню `QMenuBar` убрано (кнопки справа, `F1` — `QAction` окна), шапка в две строки (подсказки +
«О программе»/«Справка» справа, ниже 6 вкладок на всю ширину), подсказки только по делу, лаунчер —
короткая строка моста + серое пояснение (`BridgeState.hint`); §28 — 9 снимков, `.exe` пересобраны,
релиз `v1.0` перезалит.

## §33: перенесено из `project-map.md` §1 (дословно)

§32: анализ сцены без `3dsmaxbatch` — закрытая через `MaxFind.exe` + офлайн-разбор `.max`
(«Used Plug-Ins»), открытая — через мост (`SceneMissingPlugIns` + `pluginManager`), «сцена не та» →
диалог; плашка `AutoDeploy_Notification` в блоке `( … )` (компилируется) + сломанные из `Startup`
убираются; «Удаление» — фильтры/сортировка; памятка «где искать в Max» (`where_to_find`).

## §33: перенесено из `project-map.md` §10 (дословно)

19. §32: `test\_check32.py` (удалён) — **138/138**: офлайн-разбор `.max` (реальная сцена —
    44 плагина, узлов 31; подмена MaxFind.exe), «MaxFind не найден», мост (подмена:
    `SceneMissingPlugIns` + `pluginManager`, `analyze_open_scene`, «сцена не та»), нормализация
    пути ×6, плашка (`local` не сверху, удаление сломанной), фильтры/сортировка «Удаления»
    (ядро + offscreen), памятка по типам, регресс (6 вкладок, install/uninstall, справка).
    Подробности — `requirements-audit.md` §5.32.

## §33: перенесено из `project-map.md` §4 (дословно)

| `launcher.pyw` (§18, §29, §30) | лаунчер tkinter: Python >= 3.15, `requirements.txt`, «О программе»/«Справка» (F1), CLI `--check/--install/--version/--help`; §29: `BridgeState`/`probe_bridge`/`bridge_installed`/`max_running`/`bridge_install_command` (vino3dx `install.ps1`, без `--client`)/`run_bridge_install`, строка-статус моста + кнопка «Установить мост» (предупреждение «закройте Max», лог, «перезапустите Max»), `WidgetTooltip`/`attach_tooltip` + галочка «Показывать подсказки», ширины колонок `Treeview` (`launcher_packages`); §30: `BridgeState.label` коротко + `BridgeState.hint`, `bridge_hint` (мелкий серый под строкой), подсказки без дублей; строки §24–§27 — `project-map_arch.md` (перенос §27) | Cline (по задаче) |
