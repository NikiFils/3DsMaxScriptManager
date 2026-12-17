# Карта проекта

> **Проект:** 3ds Max Script Manager (код `3DSM`), автор **NikiFils**, версия `1.0`.
> **Корень:** `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager`. Дата: 17.12.2026.
> `old\` и `test\` — только чтение. Наборы (`_Starter-kit`, `_exe`, `_github-kit`) и старые
> `memory-bank`, `.vscode` удалены Заказчиком (§3). `.git` — репозиторий.

## 1. Что это за проект

GUI-деплойер скриптов для 3ds Max (Python + PySide6): находит установленные версии Max,
раскладывает скрипты/плагины/архивы по папкам Max, ведёт реестр установленного. §8–§14 —
удаление и техпроверка, `.dlu/.dlt/.flt` и пакеты, совместимость, перетаскивание, один
экземпляр, логи, универсальный детект версий (`max_detect.py`/`max_versions.py`), скан
окружения (`environment_scan.py`), анализ сцены `.max` и проверка работоспособности
(`scene_analysis.py`, `health_check.py`); §13 — оценка системы под версию Max и под сцену
(`system_estimate.py` + справочник `system_requirements.json`, B20, вкладка «🖥 Оценка системы»).

**Разделение «код» / «контент» / «архив»:** код — `main.pyw` (1582 стр.), `system_estimate.py`
(963), `installers.py` (936), `scene_analysis.py` (882), `environment_scan.py` (684),
`max_detect.py` (642), `health_check.py` (408), `inventory.py` (372), `compat.py` (284),
`max_versions.py` (251), `registry_store.py` (174), `single_instance.py` (112), `log_manager.py`
(103), `maxdrop.py` (92), `app_meta.py`, `templates\*.py`; данные — `system_requirements.json`
(справочник требований Autodesk, 6 КБ); контент — только `test\_скрипты на тест\` (4 файла);
архив — `old\` — **только чтение** (`.clinerules\workflow.md`).

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` (1582 стр.) + ядро без Qt: `system_estimate.py` 963, `installers.py` 936, `scene_analysis.py` 882, `environment_scan.py` 684, `max_detect.py` 642, `health_check.py` 408, `inventory.py` 372, `compat.py` 284, `max_versions.py` 251, `registry_store.py` 174, `single_instance.py` 112, `log_manager.py` 103, `maxdrop.py` 92 |
| Справочник требований | `system_requirements.json`: 2014, 2021–2024 (ОС/RAM/CPU/GPU/диск), `source` Autodesk, пометка «по документации» — онлайн-сверка не выполнена (§13) |
| Интерпретатор | основной **Python 3.15.2 — `py -3`**; резерв 3.14.6 — `py -3.14` (§5) |
| Команда запуска | **`py -3 main.pyw`** (`PySide6 6.12.1` + `psutil 7.2.2`); `run_as_admin()` — после проверок |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3) |
| Git | `.git` — репозиторий (коммиты §3–§14); `old/`, `test/` в `.gitignore` |
| Сборка `.exe` | планируется `OUT\` (наборов в проекте нет) |

## 3. Структура папок

```text
Дерево папок (до §10) — project-map_arch.md §3. Коротко: код + app_meta.py, requirements.txt,
.clinerules\, .gitignore, templates\, _exchange\, memory-bank\; old\ и test\_скрипты на тест\
— только чтение; OUT\, GitHub\ — пустые (не наполнять).
```

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | деплойер + окна «О программе»/«Справка»; §8–§14 — удаление, совместимость, перетаскивание, лок экземпляра, логи, детект версий; вкладки «📦 Скрипты», «🌍 Окружение Max», «🎬 Анализ сцены», «🩺 Проверка работоспособности»; §13 — вкладка «🖥 Оценка системы» (`ESTIMATE_COLUMNS`, `estimate_version`, `system_summary`, `estimate_verdict`, `estimate_table`, `scene_estimate_label`/`scene_estimate_view`, `refresh_estimate_versions`, `refresh_system_estimate`, `on_estimate_version_changed`, `run_system_estimate`, `run_scene_estimate`); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `system_estimate.py` | §13 (B20): оценка системы без Qt — `SystemInfo`/`GpuInfo`/`DiskInfo`, `collect_system` (psutil + platform + реестр), `is_virtual_gpu`, `read_gpu_registry`/`gpus_from_entries`, `load_requirements`/`available_versions`/`requirements_for`, `estimate_for_max` (ok/tight/low/unknown + `CheckDetail`), `estimate_for_scene` (`SceneEstimate`, `heavy_subsystems`), `format_system_estimate`/`format_scene_estimate` | Cline (по задаче) |
| `system_requirements.json` | §13: справочник требований Autodesk (2014, 2021–2024: ОС/RAM/CPU/GPU/диск, `source`, `evidence: документация`, `checked_note`: онлайн-сверка не выполнена; порог ядер — «оценка») | Cline (по задаче) |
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
| `app_meta.py` | `APP_NAME`/`APP_TITLE`/`APP_AUTHOR`/`APP_VERSION` (`"1.0"`) — 4 строки, 103 Б | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline |
| `.clinerules\workflow.md` | правила Cline (+ раздел «Архив `old\` — только чтение») | Cline |
| `templates\` | 5 образцов (`app_meta`, `about`, `help`, `cli_output` + README) | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__`, `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc` | Cline |
| `memory-bank\*` | память (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований и §5.10 | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§13`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |

## 5–7. `old\`, контент `test\`, окна «О программе»/«Справка»

Подробности — `project-map_arch.md` §5–§7 (`old\` — 16 файлов, только чтение, B04–B06 —
Заказчик; `test\_скрипты на тест\` — 4 файла, SHA-256; окна «О программе»/«Справка»).

## 8. Целевая платформа

Перенесено в `project-map_arch.md` (§8: версии Max, язык, механизмы, `APP_VERSION = 1.0`).

## 9. Не удалось прочитать / подозрительное

Вынесено в `project-map_arch.md` §9. Актуальное: `README.md` в корне нет, `_exchange\task.md` —
задача `§13` (только чтение), бинарные `.mzp` — только метаданные и хеши, наборы — вне проекта.

## 10. Как проверить, что всё работает

1. `py -3 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в списке — все
   версии Max (2014, 2022, 2024); меню «Справка» → «Справка» (`F1`) и «О программе».
2. `git status --short` — пусто; `git log --oneline` — коммиты §3–§14. SHA-256 4 файлов
   `test\_скрипты на тест\` — как в `project-map_arch.md` §6; `old\` — как в §5.
3. `py -3 -c "import installers; print([h.name for h in installers.HANDLERS])"` — ядро без
   Qt: `MsInstaller, PyInstallerFile, McrInstaller, MzpInstaller, PluginInstaller,
   DluInstaller, UnknownInstaller`.
4. §8/§9 — в `project-map_arch.md` (§10 проверки §8 и §9).
5. §14, §10, §11 (логи/ротация, один экземпляр, матрица версий, скан окружения — 28
   компонентов) — проверки в `project-map_arch.md` §10.
6. §12 — проверки в `project-map_arch.md` §10 (анализ сцены и «Проверка работоспособности»).
7. §13: `py -3 -c "import system_estimate as se; print(se.estimate_for_max('2024').summary_line())"`
   → `3ds Max 2024: потянет — … (оценка, не гарантия)` (на машине Заказчика); в окне — вкладка
   «🖥 Оценка системы» (версия → вердикт и таблица; «🎬 Оценить сцену» — по последнему анализу
   сцены); справочник — `system_requirements.json`; версии нет — «нет данных».

