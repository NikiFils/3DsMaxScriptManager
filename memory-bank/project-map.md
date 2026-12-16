# Карта проекта

> **Проект:** 3ds Max Script Manager (код `3DSM`), автор **NikiFils**, версия `1.0`.
> **Корень:** `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager`. Дата: 16.12.2026.
> `old\` и `test\` — только чтение. Наборы (`_Starter-kit`, `_exe`, `_github-kit`) и старые
> `memory-bank`, `.vscode` удалены Заказчиком (§3). `.git` — репозиторий.

## 1. Что это за проект

GUI-деплойер скриптов для 3ds Max (Python + PySide6): находит установленные версии
Max в реестре Windows и раскладывает `*.ms/.mcr/.mzp/.py/.dlm/.dll/.mse` по
`scripts`, `plugins`, `usermacros`, `Scripts\Startup`, распаковывает `.mzp`,
генерирует Startup-скрипты и `.mcr`-обёртки, ведёт реестр установленного. С §8 —
полное удаление установленного (файлы, обёртки, Startup, запись реестра), техпроверка
после установки и скан стандартных папок Max (своё / «вне программы»).

**Разделение «код» / «контент» / «архив»:**

* **код (`.py`)** — `main.pyw` (1013 стр.), `installers.py` (790), `registry_store.py` (174),
  `inventory.py` (366), `app_meta.py`, `templates\*.py` (образцы окон);
* **контент** — только `test\_скрипты на тест\` (4 файла; не изменяется);
* **архив** — `old\` — **только чтение** (`.clinerules\workflow.md`).

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` — 1013 стр., 51 954 Б (§8; §7 — 941 стр., 44 411 Б); ядро — `installers.py` 790 стр., `registry_store.py` 174 стр., `inventory.py` 366 стр. |
| Интерпретатор (§5) | основной: **Python 3.15.2 — `py -3`** (`C:\Python315`, по умолчанию); резерв: 3.14.6 — `py -3.14` |
| Команда запуска | **`py -3 main.pyw`** (§5: в 3.15.2 `PySide6 6.12.1` + `psutil 7.2.2`, headless 18/18). `run_as_admin()` — после проверок; живой запуск под UAC — B12 |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3) |
| Git | `.git` — репозиторий (initial commit §3 + коммиты §4–§7); `old/`, `test/` в `.gitignore` |
| Сборка `.exe` | планируется `OUT\` (наборов в проекте нет) |

## 3. Структура папок

```text
3Ds Max Script Manager\      (общий уровень: только проект, наборы — вне проекта)
├─ main.pyw                 точка входа + окна «О программе»/«Справка» (1013 стр., §8)
├─ installers.py            контракт `Installer` (install/uninstall) + `HANDLERS`, техпроверка (790 стр., §8)
├─ registry_store.py        реестр `registry.json`: атомарная запись, старый формат (174 стр., §8)
├─ inventory.py             скан стандартных папок Max + удаление «чужого» (366 стр., §8)
├─ app_meta.py              метаданные: APP_NAME / APP_TITLE / APP_AUTHOR / APP_VERSION
├─ requirements.txt         PySide6>=6.6, psutil>=5.9 (§3)
├─ .git\                    репозиторий, initial commit (§3) + коммиты §4–§8
├─ .gitignore               из _Starter-kit + old/, test/, GitHub/, .vscode/, *.pyc, *.pyo
├─ .clinerules\             workflow.md — правила Cline (+ раздел про old\)
├─ templates\               образцы окон — 5 файлов (не рабочие файлы)
├─ _exchange\               task.md (только чтение), report.md (перезаписывает Cline)
├─ memory-bank\             project-map, changelog, backlog (+ _arch / _frozen), requirements-audit.md
├─ old\                     АРХИВ: старые версии деплойера, логи, копия контента — только чтение
├─ test\                    контент для теста (и временные проверки, потом удаляются)
│  └─ _скрипты на тест\     4 файла (.ms/.mcr/.mzp) — только чтение
└─ OUT\, GitHub\            пустые (созданы не Cline 16.12.2026) — сборка .exe и выкладка, в .gitignore
```

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | код деплойера + окна «О программе»/«Справка» (`app_meta`); §8 — реестр через `registry_store`, `paths=dest` + `verify_install` в воркере, таблица «Установленные» с колонкой «Источник» и сканом, полное удаление в `delete_selected`; история §3–§8 — `project-map_arch.md` §4 | Cline (только в объёме задачи) |
| `installers.py` | контракт `Installer` (`can_handle`/`install`/`uninstall`), `Target`, `Report`, `InstallRecord`, 5 обработчиков + `UnknownInstaller`, `HANDLERS`, `install_file`/`uninstall_file`/`uninstall_record`, `verify_install`, защита путей; ядро без Qt. История — `project-map_arch.md` §4 | Cline (по задаче) |
| `registry_store.py` | §8: `load`/`save` (атомарно: tmp + `os.replace`), `normalize_entry` (старый формат `path` → `paths`/`origin`), `add(paths=...)`, `remove`, `is_installed`, `remove_keys_for_paths`, `registry_paths`; без Qt | Cline (по задаче) |
| `inventory.py` | §8 (B17): `Component`, `KIND_LABELS`, `scan_installed`/`scan_target`/`scan_packages`, `target_locations`, `find_by_name`, `remove_foreign`, `RemovalResult`; скан верхнего уровня стандартных папок Max, своё / «вне программы»; без Qt | Cline (по задаче) |
| `app_meta.py` | `APP_NAME = "3DSM"`, `APP_TITLE = "3ds Max Script Manager"`, `APP_AUTHOR = "NikiFils"`, `APP_VERSION = "1.0"` — 4 строки, 103 Б, UTF-8/CRLF | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline (по задаче) |
| `.clinerules\workflow.md` | правила Cline; добавлен раздел «Архив `old\` — только чтение» | Cline (по задаче) |
| `templates\` | `app_meta_template.py`, `about_template.py`, `help_template.py`, `cli_output_template.py`, `README.md` — образцы | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__`; §3 дописаны `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc`, `*.pyo` | Cline (по задаче) |
| `memory-bank\*` | память проекта (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований 1–7 и варианты архитектуры | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§8`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |

## 5. `old\` — архив, только чтение

Состав — `project-map_arch.md` §5 (16 файлов, 1 115 502 Б). Не изменять/удалять/копировать
без указания «взять из `old\`»; не чистится (B04–B06 — Заказчик).

## 6. Контент `test\_скрипты на тест\` — 4 файла, только чтение

Таблица файлов (размеры, SHA-256) — `project-map_arch.md` §6. Коротко: 4 файла
(`.ms/.mcr/.mzp`), только чтение, не изменяются и не перемещаются.

## 7. Окна «О программе» и «Справка» (B11, `main.pyw`)

Перенесено в `project-map_arch.md` §7: `about_text()`/`help_text()`, `InfoDialog`,
`build_about_dialog()`/`build_help_dialog()`, меню «Справка» (`F1`), тексты — `app_meta.py`.

## 8. Целевая платформа

| Признак | Факт |
|---|---|
| Версии 3ds Max | детект: реестр `HKLM\SOFTWARE\Autodesk\3dsMax` (+`WOW6432Node`) → `<ver>\Setup\Location` / `Location` / `Installdir` / `MAX-n:409`; Uninstall (`3ds Max <год>`); на машине — **2014, 2022, 2024** (ENU) |
| Язык | Python + PySide6 (деплойер) и MAXScript (контент) |
| Механизмы | `HANDLERS` (`installers.py`): копирование, `.mcr`-обёртка только для `.ms/.mse`, распаковка `.mzp` (zip-slip), `registry.json`; §8 — `uninstall`, `verify_install`, скан (`inventory.py`) |
| `APP_VERSION` | `app_meta.py` → `1.0` (меняет только Заказчик) |

## 9. Не удалось прочитать / подозрительное

Вынесено в `project-map_arch.md` §9 (заметки §3–§8). Актуальное: `README.md` в корне нет,
`_exchange\task.md` — задача `§8` (только чтение), бинарные `.mzp` — только метаданные и
хеши, наборы — вне проекта; 16.12.2026 Max был запущен (UI-удаление проверено с подменой
`is_max_running`).

## 10. Как проверить, что всё работает

1. `py -3 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в списке
   «Версия 3ds Max» — все установленные версии (2014, 2022, 2024); в меню «Справка» —
   «Справка» (`F1`) и «О программе», кнопка закрытия — «Закрыть».
2. `py -3.14 main.pyw` — резерв (PySide6 6.11.2 + psutil 7.2.2), поведение то же.
3. `py -3 -m pip install -r requirements.txt` — зависимости основного интерпретатора.
4. `git status --short` — пусто; `git log --oneline` — коммиты §3–§8.
5. SHA-256 4 файлов `test\_скрипты на тест\` совпадает с `project-map_arch.md` §6;
   `old\` — как в §5.
6. `py -3 -c "import installers; print([h.name for h in installers.HANDLERS])"` — ядро
   установки без Qt: `MsInstaller, PyInstallerFile, McrInstaller, MzpInstaller,
   PluginInstaller, UnknownInstaller` (`Target`/`Report` — в `installers.py`, §7).
7. §8: в таблице «Установленные скрипты» — колонка «Источник»; строки «вне программы
   (вручную)» — то, что стоит в Max помимо реестра; «🔄 Обновить» пересканирует;
   `py -3 -c "import inventory, registry_store; print(len(inventory.scan_installed([])))"`
   — модули скана и реестра импортируются без Qt.
8. §8: удаление — выбрать строки → «❌ Удалить выбранное»; при запущенном Max удаление
   блокируется, для «чужого» — предупреждение; результат — в «Журнале».

