# Карта проекта

> **Проект:** 3ds Max Script Manager (код `3DSM`), автор **NikiFils**, версия `1.0`.
> **Корень:** `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager`. Дата: 17.12.2026.
> `old\` и `test\` — только чтение. Наборы (`_Starter-kit`, `_exe`, `_github-kit`) и старые
> `memory-bank`, `.vscode` удалены Заказчиком (§3). `.git` — репозиторий.

## 1. Что это за проект

GUI-деплойер скриптов для 3ds Max (Python + PySide6): находит установленные версии
Max в реестре Windows и раскладывает `*.ms/.mcr/.mzp/.py/.dlm/.dll/.mse` по
`scripts`, `plugins`, `usermacros`, `Scripts\Startup`, распаковывает `.mzp`,
генерирует Startup-скрипты и `.mcr`-обёртки, ведёт реестр установленного. С §8 —
полное удаление установленного (файлы, обёртки, Startup, запись реестра), техпроверка
после установки и скан стандартных папок Max (своё / «вне программы»). С §9 — новые
типы `.dlu/.dlt/.flt` и пакеты `ApplicationPlugins`, предупреждение о совместимости
(не запрет) и подготовка перетаскивания в окно Max. С §14 — один экземпляр программы
(именованный мьютекс), логи без усечения + ротация, отсев Max по имени папки, прерывание
при запущенном Max со строками отчёта и фиксацией отката. С §10 — универсальный детект версий
3ds Max (`max_versions.py` + `max_detect.detect_versions`): любой компьютер, любое количество
версий, старые (до 2013) и новые (2025+), 32/64-bit, локали, `MAX-n:409`, «нестандартные» без
`3dsmax.exe` — не установка; в UI выбор версии сохраняется (`version_selection.json`).

**Разделение «код» / «контент» / «архив»:** код — `main.pyw` (1037 стр.), `installers.py`
(936), `max_detect.py` (642), `inventory.py` (372), `compat.py` (284), `max_versions.py` (251),
`registry_store.py` (174), `single_instance.py` (112), `log_manager.py` (103), `maxdrop.py` (92),
`app_meta.py`, `templates\*.py`; контент — только `test\_скрипты на тест\` (4 файла);
архив — `old\` — **только чтение** (`.clinerules\workflow.md`).

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` (1037 стр.) + ядро без Qt: `installers.py` 936, `max_detect.py` 642, `inventory.py` 372, `compat.py` 284, `max_versions.py` 251, `registry_store.py` 174, `single_instance.py` 112, `log_manager.py` 103, `maxdrop.py` 92 |
| Интерпретатор | основной **Python 3.15.2 — `py -3`**; резерв 3.14.6 — `py -3.14` (§5) |
| Команда запуска | **`py -3 main.pyw`** (`PySide6 6.12.1` + `psutil 7.2.2`); `run_as_admin()` — после проверок |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3) |
| Git | `.git` — репозиторий (коммиты §3–§14); `old/`, `test/` в `.gitignore` |
| Сборка `.exe` | планируется `OUT\` (наборов в проекте нет) |

## 3. Структура папок

```text
Дерево папок (до §10, с размерами) — перенесено в project-map_arch.md §3.
Коротко: main.pyw (точка входа) + ядро без Qt (installers, max_detect, inventory, compat,
max_versions, registry_store, single_instance, log_manager, maxdrop), app_meta.py,
requirements.txt, .clinerules\, .gitignore, templates\, _exchange\, memory-bank\;
old\ и test\_скрипты на тест\ — только чтение; OUT\, GitHub\ — пустые (не наполнять).
```

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | деплойер + окна «О программе»/«Справка»; §8 — реестр `registry_store`, `paths=dest`, `verify_install`, таблица «Источник», удаление; §9 — `QUEUE_EXTENSIONS`, флажок совместимости, кнопка перетаскивания; §14 — лок одного экземпляра до UAC (`_INSTANCE_LOCK`), `start_log_session` (логи через `log_manager`), `_abort_for_running_max` (B26); §10 — `MaxDetector` → `max_detect.detect_versions` (кэш), `load_versions`: все версии новые сверху, выбор в `version_selection.json`, 0 версий — сообщение; история §3–§10 — `project-map_arch.md` §4 | Cline (по задаче) |
| `installers.py` | `Installer` (`can_handle`/`install`/`uninstall`), `Target`, `Report`, `InstallRecord`, 6 обработчиков + `UnknownInstaller`, `HANDLERS`, `install_file`/`uninstall_record`, `verify_install`, защита путей; §9 — `DluInstaller`, `choose_package_root`; без Qt | Cline (по задаче) |
| `compat.py` | §9: `find_manifest`/`read_manifest` (`SeriesMin`/`SeriesMax`), `script_hint` (`.ms/.mse`), `check(file, version) -> CompatVerdict` (`level`/`message`/`source`/`log_line`); предупреждение, не запрет; без Qt | Cline (по задаче) |
| `maxdrop.py` | §9: аудит drag-and-drop (докстринг), `prepare_drop_folder`/`DropPrep`, `DROP_EXTS`, `%LOCALAPPDATA%\AutoDeploy\DropToMax`; без Qt | Cline (по задаче) |
| `registry_store.py` | §8: `load`/`save` (атомарно), `normalize_entry` (`path` → `paths`/`origin`), `add(paths=...)`, `remove`, `is_installed`, `remove_keys_for_paths`, `registry_paths`; без Qt | Cline (по задаче) |
| `inventory.py` | §8 (B17): `Component`, `KIND_LABELS`, `scan_installed`/`scan_target`/`scan_packages`, `find_by_name`, `remove_foreign`, `RemovalResult`; скан верхнего уровня папок Max, своё / «вне программы»; §10 — `locale_dir_of`, `usermacros` по пути из детекта (подробно — `project-map_arch.md` §4); без Qt | Cline (по задаче) |
| `max_detect.py` | §14 (B25): `EXCLUDE_KEYWORDS`, `is_excluded_name`, `is_valid_max_root`, `drives`, `search_roots`, `root_version`, `discover_roots` (лог обхода); §10 (B16): `detect_versions` — реестр, `MAX-n:409`, обход дисков, пользовательские папки, локали, 32/64-bit, пакеты `ApplicationPlugins`; без Qt (подробно — `project-map_arch.md` §4) | Cline (по задаче) |
| `max_versions.py` | §10 (B16): матрица версий «внутренний номер ↔ год ↔ битность ↔ пути» (`KNOWN_VERSIONS` 9.0/9 … 29.0/2027, основание: машина/документация/формула), переводы номер↔год, битность, локали (LCID), кандидаты путей; без Qt (подробно — `project-map_arch.md` §4) | Cline (по задаче) |
| `single_instance.py` | §14: лок одного экземпляра — именованный мьютекс `CreateMutexW` (ctypes), `SingleInstanceLock` (`acquire`/`release`), `default_name(APP_CODE)`, `show_already_running(title)`; без Qt | Cline (по задаче) |
| `log_manager.py` | §14: `data_dir()` (`3DSM_DATA_DIR` / `%LOCALAPPDATA%\AutoDeploy`), `log_dir()` = `…\logs`, `append`, `rotate` (1 МиБ × 3), `session_marker`/`append_marker`; без Qt | Cline (по задаче) |
| `app_meta.py` | `APP_NAME`/`APP_TITLE`/`APP_AUTHOR`/`APP_VERSION` (`"1.0"`) — 4 строки, 103 Б | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline |
| `.clinerules\workflow.md` | правила Cline (+ раздел «Архив `old\` — только чтение») | Cline |
| `templates\` | 5 образцов (`app_meta`, `about`, `help`, `cli_output` + README) | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__`, `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc` | Cline |
| `memory-bank\*` | память (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований и §5.10 | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§10`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |

## 5–7. `old\`, контент `test\`, окна «О программе»/«Справка»

Подробности — `project-map_arch.md` §5 (`old\` — 16 файлов, 1 115 502 Б, только чтение,
B04–B06 — Заказчик), §6 (`test\_скрипты на тест\` — 4 файла, SHA-256), §7 (окна «О программе»/«Справка»).

## 8. Целевая платформа

Перенесено в `project-map_arch.md` (§8: версии Max, язык, механизмы, `APP_VERSION = 1.0`).

## 9. Не удалось прочитать / подозрительное

Вынесено в `project-map_arch.md` §9. Актуальное: `README.md` в корне нет, `_exchange\task.md` —
задача `§10` (только чтение), бинарные `.mzp` — только метаданные и хеши, наборы — вне проекта.

## 10. Как проверить, что всё работает

1. `py -3 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в списке — все
   версии Max (2014, 2022, 2024); меню «Справка» → «Справка» (`F1`) и «О программе».
2. `git status --short` — пусто; `git log --oneline` — коммиты §3–§14. SHA-256 4 файлов
   `test\_скрипты на тест\` — как в `project-map_arch.md` §6; `old\` — как в §5.
3. `py -3 -c "import installers; print([h.name for h in installers.HANDLERS])"` — ядро без
   Qt: `MsInstaller, PyInstallerFile, McrInstaller, MzpInstaller, PluginInstaller,
   DluInstaller, UnknownInstaller`.
4. §8/§9 — в `project-map_arch.md` (§10 проверки §8 и §9).
5. §14: второй запуск `py -3 main.pyw` при открытом окне → сообщение «… уже запущен» и выход
   без UAC; логи — `%LOCALAPPDATA%\AutoDeploy\logs` (не стираются, `.1…3` — ротация);
   `py -3 -c "import single_instance, log_manager, max_detect"` — модули без Qt.
6. §10: `py -3 -c "import max_versions as mv; print(mv.internal_to_year('26.0'), mv.internal_to_year('9.0'), mv.year_to_internal('2027'))"`
   → `2024 9 29.0`; `py -3 -c "import max_detect as md; print([(v['version'], v['language'], v['bits']) for v in md.detect_versions()])"`
   → `[('2024','ENU',64), ('2022','ENU',64), ('2014','ENU',64)]` (на машине Заказчика); в окне
   выбор версии сохраняется в `%LOCALAPPDATA%\AutoDeploy\version_selection.json` и не сбрасывается
   кнопкой «Обновить список версий»; при 0 версий — сообщение в комбобоксе и окно по кнопке.

