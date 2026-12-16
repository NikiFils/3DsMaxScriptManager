# Карта проекта

> **Проект:** 3ds Max Script Manager (код `3DSM`), автор **NikiFils**, версия `1.0`.
> **Корень:** `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager`. Дата: 16.12.2026.
> `old\` — архив (только чтение). `test\` — контент для теста (только чтение).
> `D:\Vibe Coding projects\3D Max` — только проект; наборы (`_Starter-kit`, `_exe`,
> `_github-kit`, старые `memory-bank`, `.vscode`) удалены Заказчиком (§3). `.git` — репозиторий.

## 1. Что это за проект

GUI-деплойер скриптов для 3ds Max (Python + PySide6): находит установленные версии
Max в реестре Windows и раскладывает `*.ms/.mcr/.mzp/.py/.dlm/.dll/.mse` по
`scripts`, `plugins`, `usermacros`, `Scripts\Startup`, распаковывает `.mzp`,
генерирует Startup-скрипты и `.mcr`-обёртки, ведёт реестр установленного.

**Разделение «код» / «контент» / «архив»:**

* **код деплойера (`.py`)** — `main.pyw` (точка входа, 941 стр.), `installers.py`
  (контракт `Installer`, обработчики установки, ядро без Qt, §7), `app_meta.py`
  (метаданные), `templates\*.py` (образцы окон, не рабочие файлы);
* **контент / примеры (`.ms`, `.mcr`, `.mzp`)** — только в `test\_скрипты на тест\`
  (4 файла); папка не изменяется и не переименовывается;
* **архив** — `old\` (старые версии деплойера, логи, копия контента) — **только
  чтение** (правило: `.clinerules\workflow.md`, раздел «Архив `old\` — только чтение»).

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` — 941 стр., 44 411 Б (§7; §6 — 1044 стр., 50 149 Б); ядро установки — `installers.py` — 473 стр. |
| Интерпретатор (§5) | основной: **Python 3.15.2 — `py -3`** (`C:\Python315`, по умолчанию); резерв: 3.14.6 — `py -3.14` |
| Команда запуска | **`py -3 main.pyw`** (§5: в 3.15.2 `PySide6 6.12.1` + `psutil 7.2.2`, headless 18/18). `run_as_admin()` — после проверок; живой запуск под UAC — B12 |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3) |
| Git | `.git` — репозиторий (initial commit §3 + коммиты §4–§7); `old/`, `test/` в `.gitignore` |
| Сборка `.exe` | планируется `OUT\` (наборов в проекте нет) |

## 3. Структура папок

```text
3Ds Max Script Manager\      (общий уровень: только проект, наборы — вне проекта)
├─ main.pyw                 точка входа + окна «О программе»/«Справка» (941 стр., §7)
├─ installers.py            контракт `Installer` + реестр `HANDLERS`, ядро без Qt (473 стр., §7)
├─ app_meta.py              метаданные: APP_NAME / APP_TITLE / APP_AUTHOR / APP_VERSION
├─ requirements.txt         PySide6>=6.6, psutil>=5.9 (§3)
├─ .git\                    репозиторий, initial commit (§3) + коммиты §4–§7
├─ .gitignore               из _Starter-kit + old/, test/, GitHub/, .vscode/, *.pyc, *.pyo
├─ .clinerules\             workflow.md — правила Cline (+ раздел про old\)
├─ templates\               образцы окон — 5 файлов (не рабочие файлы)
├─ _exchange\               task.md (только чтение), report.md (перезаписывает Cline)
├─ memory-bank\             project-map, changelog, backlog, backlog_arch, backlog_frozen,
│                           requirements-audit.md (аудит требований 1–7 и варианты, §3),
│                           project-map_arch.md (разделы §5 и §7, §4)
├─ old\                     АРХИВ: старые версии деплойера, логи, копия контента — только чтение
├─ test\                    контент для теста (и временные проверки, потом удаляются)
│  └─ _скрипты на тест\     4 файла (.ms/.mcr/.mzp) — только чтение
└─ OUT\, GitHub\            пустые (созданы не Cline 16.12.2026) — сборка .exe и выкладка, в .gitignore
```

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | код деплойера; B11 — импорт `app_meta`, окна «О программе»/«Справка», меню «Справка» (`F1`), заголовок по `APP_TITLE`; §3 — проверка зависимостей с подсказкой (`_module_present`/`_fail_missing_module`), `run_as_admin()` после проверок, безопасный `input()` под pythonw; §6 — детект всех версий Max (`_to_year`, `_user_locale_dir`, путь из ключа версии и из Uninstall), кнопка «Закрыть», единый термин «скрипты»; §7 — `InstallWorker.run` на реестре `HANDLERS` (`install_file`), `_create_macro` убран, `_handle_mzp` — обёртка над `MzpInstaller` | Cline (только в объёме задачи) |
| `installers.py` | §7: контракт `Installer` (`can_handle` / `install`), `Target`, `Report`, обработчики `MsInstaller`, `PyInstallerFile`, `McrInstaller`, `MzpInstaller`, `PluginInstaller`, `UnknownInstaller`, реестр `HANDLERS`, выбор по confidence (порог 0.5) и fallback (≥ 0.3); ядро без Qt — тестируется headless | Cline (по задаче) |
| `app_meta.py` | `APP_NAME = "3DSM"`, `APP_TITLE = "3ds Max Script Manager"`, `APP_AUTHOR = "NikiFils"`, `APP_VERSION = "1.0"` — 4 строки, 103 Б, UTF-8/CRLF | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline (по задаче) |
| `.clinerules\workflow.md` | правила Cline; добавлен раздел «Архив `old\` — только чтение» | Cline (по задаче) |
| `templates\` | `app_meta_template.py`, `about_template.py`, `help_template.py`, `cli_output_template.py`, `README.md` — образцы | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__`; §3 дописаны `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc`, `*.pyo` | Cline (по задаче) |
| `memory-bank\*` | память проекта (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований 1–7 и варианты архитектуры | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§7`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |

## 5. `old\` — архив, только чтение

`old\` — прежняя рабочая папка «Скрипты в 3д Макс»: 16 файлов, 1 115 502 Б (состав —
`project-map_arch.md` §5). **Не изменять, удалять, перемещать и копировать оттуда без
указания «взять из `old\`».** Архив не чистится: B04–B06 — решение Заказчика.

## 6. Контент `test\_скрипты на тест\` — 4 файла, только чтение

| Файл | Расш. | Б | SHA-256 (нач. 12) |
|---|---|---|---|
| `dragNDropReferences11.ms` | .ms | 35 709 | `33ea01a61f64` |
| `sEdge.mcr` | .mcr | 14 925 | `8c2997d41e6f` |
| `sculptTool_v1.0.mzp` | .mzp | 199 720 | `6e765f2db27a` |
| `SplineCleaner_v1.86.mzp` | .mzp | 422 990 | `d5a6f2f62b6b` |

Имена и хеши совпадают с копией в `old\Скрипты в 3д Макс\срипты на тест\`. Файлы
для теста не изменяются и не перемещаются.

## 7. Окна «О программе» и «Справка» (B11, `main.pyw`)

`about_text()`, `help_text()`, `InfoDialog`, `build_about_dialog()`, `build_help_dialog()`;
вход — меню «Справка» (`F1`, «О программе»); заголовок — `APP_TITLE` (+ « (Администратор)»).
Тексты — только из `app_meta.py`. Таблица «что/где» — `project-map_arch.md`.

## 8. Целевая платформа

| Признак | Факт |
|---|---|
| Версии 3ds Max | константы нет; детект: реестр `HKLM\SOFTWARE\Autodesk\3dsMax` (+`WOW6432Node`) — `<ver>\Setup\Location` → значения `Location`/`Installdir` в ключе версии → `MAX-n:409`; Uninstall (`3ds Max <год>`); §6: на машине найдены **2014, 2022, 2024** (все ENU) |
| Язык | Python + PySide6 (деплойер) и MAXScript `.ms/.mcr/.mzp(.mse)` (контент) |
| Механизмы установки | реестр `HANDLERS` (`installers.py`, §7): копирование файлов; генерация `Scripts\Startup\_AutoDeploy_Install_<name>.ms`, `.mcr`-обёртка только для `.ms/.mse`; распаковка `.mzp` (zip-slip отклоняется); `registry.json` |
| `APP_VERSION` | `app_meta.py` → `1.0` (меняет только Заказчик) |

## 9. Не удалось прочитать / подозрительное

Вынесено в `project-map_arch.md` §9 (заметки §3–§7, лимит 12 КБ). Актуальное: `README.md`
в корне нет, `_exchange\task.md` — задача `§7` (только чтение), бинарные `.mzp` — только
метаданные и хеши, наборы `_Starter-kit`/`_exe`/`_github-kit` — вне проекта.

## 10. Как проверить, что всё работает

1. `py -3 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в списке
   «Версия 3ds Max» — все установленные версии (2014, 2022, 2024); в меню «Справка» —
   «Справка» (`F1`) и «О программе», кнопка закрытия — «Закрыть».
2. `py -3.14 main.pyw` — резерв (PySide6 6.11.2 + psutil 7.2.2), поведение то же.
3. `py -3 -m pip install -r requirements.txt` — зависимости основного интерпретатора.
4. `git status --short` — пусто; `git log --oneline` — коммиты §3–§7.
5. SHA-256 4 файлов `test\_скрипты на тест\` совпадает с §6; `old\` — как в §5.
6. `py -3 -c "import installers; print([h.name for h in installers.HANDLERS])"` — ядро
   установки без Qt: `MsInstaller, PyInstallerFile, McrInstaller, MzpInstaller,
   PluginInstaller, UnknownInstaller` (`Target`/`Report` — в `installers.py`, §7).

