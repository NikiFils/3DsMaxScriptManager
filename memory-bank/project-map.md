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
при запущенном Max со строками отчёта и фиксацией отката.

**Разделение «код» / «контент» / «архив»:** код — `main.pyw` (1110 стр.), `installers.py`
(936), `compat.py` (284), `maxdrop.py` (92), `inventory.py` (366), `registry_store.py` (174),
`max_detect.py` (173), `single_instance.py` (112), `log_manager.py` (103), `app_meta.py`,
`templates\*.py`; контент — только `test\_скрипты на тест\` (4 файла);
архив — `old\` — **только чтение** (`.clinerules\workflow.md`).

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` (1110 стр.) + ядро без Qt: `installers.py` 936, `compat.py` 284, `maxdrop.py` 92, `registry_store.py` 174, `inventory.py` 366, `max_detect.py` 173, `single_instance.py` 112, `log_manager.py` 103 |
| Интерпретатор | основной **Python 3.15.2 — `py -3`**; резерв 3.14.6 — `py -3.14` (§5) |
| Команда запуска | **`py -3 main.pyw`** (`PySide6 6.12.1` + `psutil 7.2.2`); `run_as_admin()` — после проверок |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3) |
| Git | `.git` — репозиторий (коммиты §3–§14); `old/`, `test/` в `.gitignore` |
| Сборка `.exe` | планируется `OUT\` (наборов в проекте нет) |

## 3. Структура папок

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

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | деплойер + окна «О программе»/«Справка»; §8 — реестр `registry_store`, `paths=dest`, `verify_install`, таблица «Источник», удаление; §9 — `QUEUE_EXTENSIONS`, флажок совместимости, кнопка перетаскивания; §14 — лок одного экземпляра до UAC (`_INSTANCE_LOCK`), `start_log_session` (логи через `log_manager`), `_abort_for_running_max` (B26); история §3–§9 — `project-map_arch.md` §4 | Cline (по задаче) |
| `installers.py` | `Installer` (`can_handle`/`install`/`uninstall`), `Target`, `Report`, `InstallRecord`, 6 обработчиков + `UnknownInstaller`, `HANDLERS`, `install_file`/`uninstall_record`, `verify_install`, защита путей; §9 — `DluInstaller`, `choose_package_root`; без Qt | Cline (по задаче) |
| `compat.py` | §9: `find_manifest`/`read_manifest` (`SeriesMin`/`SeriesMax`), `script_hint` (`.ms/.mse`), `check(file, version) -> CompatVerdict` (`level`/`message`/`source`/`log_line`); предупреждение, не запрет; без Qt | Cline (по задаче) |
| `maxdrop.py` | §9: аудит drag-and-drop (докстринг), `prepare_drop_folder`/`DropPrep`, `DROP_EXTS`, `%LOCALAPPDATA%\AutoDeploy\DropToMax`; без Qt | Cline (по задаче) |
| `registry_store.py` | §8: `load`/`save` (атомарно), `normalize_entry` (`path` → `paths`/`origin`), `add(paths=...)`, `remove`, `is_installed`, `remove_keys_for_paths`, `registry_paths`; без Qt | Cline (по задаче) |
| `inventory.py` | §8 (B17): `Component`, `KIND_LABELS`, `scan_installed`/`scan_target`/`scan_packages`, `find_by_name`, `remove_foreign`, `RemovalResult`; скан верхнего уровня папок Max, своё / «вне программы»; без Qt | Cline (по задаче) |
| `max_detect.py` | §14 (B25): `EXCLUDE_KEYWORDS`, `is_excluded_name` (слово-ключ в имени папки), `is_valid_max_root`, `drives`, `search_roots`, `root_version`, `discover_roots` (лог обхода: папок/исключено/найдено/время); без Qt | Cline (по задаче) |
| `single_instance.py` | §14: лок одного экземпляра — именованный мьютекс `CreateMutexW` (ctypes), `SingleInstanceLock` (`acquire`/`release`), `default_name(APP_CODE)`, `show_already_running(title)`; без Qt | Cline (по задаче) |
| `log_manager.py` | §14: `data_dir()` (`3DSM_DATA_DIR` / `%LOCALAPPDATA%\AutoDeploy`), `log_dir()` = `…\logs`, `append`, `rotate` (1 МиБ × 3), `session_marker`/`append_marker`; без Qt | Cline (по задаче) |
| `app_meta.py` | `APP_NAME = "3DSM"`, `APP_TITLE = "3ds Max Script Manager"`, `APP_AUTHOR = "NikiFils"`, `APP_VERSION = "1.0"` — 4 строки, 103 Б, UTF-8/CRLF | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline |
| `.clinerules\workflow.md` | правила Cline (+ раздел «Архив `old\` — только чтение») | Cline |
| `templates\` | `app_meta_template.py`, `about_template.py`, `help_template.py`, `cli_output_template.py`, `README.md` — образцы | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__`, `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc` | Cline |
| `memory-bank\*` | память (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований и §5.10 | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§14`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |

## 5–7. `old\`, контент `test\`, окна «О программе»/«Справка»

Только чтение и подробности — `project-map_arch.md` §5 (16 файлов, 1 115 502 Б; не
изменять/копировать без указания «взять из `old\`»; не чистится, B04–B06 — Заказчик),
§6 (4 файла `test\_скрипты на тест\`, размеры и SHA-256), §7 (`about_text`/`help_text`,
`InfoDialog`, меню «Справка»/`F1`).

## 8. Целевая платформа

Перенесено в `project-map_arch.md` (§8: версии Max, язык, механизмы, `APP_VERSION = 1.0`).

## 9. Не удалось прочитать / подозрительное

Вынесено в `project-map_arch.md` §9. Актуальное: `README.md` в корне нет, `_exchange\task.md` —
задача `§14` (только чтение), бинарные `.mzp` — только метаданные и хеши, наборы — вне проекта.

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

