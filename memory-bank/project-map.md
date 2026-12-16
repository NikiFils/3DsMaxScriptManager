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

* **код деплойера (`.py`)** — `main.pyw` (точка входа, 969 стр.), `app_meta.py`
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
| Точка входа | `main.pyw` — 994 стр., 46 905 Б, UTF-8, CRLF, SHA-256 `803c61c4b0d4…` (§3; в §4 не менялся) |
| Интерпретатор (§4) | основной (цель): **Python 3.15.2 — `py -3`** (`C:\Python315`, по умолчанию); резервный: 3.14.6 — `py -3.14` |
| Команда запуска | **`py -3 main.pyw`** (§4). Факт 16.12.2026: в 3.15.2 `psutil 7.2.2` есть, **PySide6 нет** → «Не найден модуль PySide6» и выход без UAC, поэтому рабочий запуск пока **`py -3.14 main.pyw`** (PySide6 6.11.2 + psutil 7.2.2). `run_as_admin()` — после проверок |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3) |
| Git | `.git` — репозиторий (initial commit §3 + коммит §4); `old/`, `test/` в `.gitignore` |
| Сборка `.exe` | планируется `OUT\` (наборов в проекте нет) |

## 3. Структура папок

```text
3Ds Max Script Manager\      (общий уровень: только проект, наборы — вне проекта)
├─ main.pyw                 точка входа + окна «О программе»/«Справка» (994 стр.)
├─ app_meta.py              метаданные: APP_NAME / APP_TITLE / APP_AUTHOR / APP_VERSION
├─ requirements.txt         PySide6>=6.6, psutil>=5.9 (§3)
├─ .git\                    репозиторий, initial commit (§3)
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
| `main.pyw` | код деплойера; B11 — импорт `app_meta`, окна «О программе»/«Справка», меню «Справка» (`F1`), заголовок по `APP_TITLE`; §3 — проверка зависимостей с подсказкой (`_module_present`/`_fail_missing_module`), `run_as_admin()` после проверок, безопасный `input()` под pythonw | Cline (только в объёме задачи) |
| `app_meta.py` | `APP_NAME = "3DSM"`, `APP_TITLE = "3ds Max Script Manager"`, `APP_AUTHOR = "NikiFils"`, `APP_VERSION = "1.0"` — 4 строки, 103 Б, UTF-8/CRLF | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline (по задаче) |
| `.clinerules\workflow.md` | правила Cline; добавлен раздел «Архив `old\` — только чтение» | Cline (по задаче) |
| `templates\` | `app_meta_template.py`, `about_template.py`, `help_template.py`, `cli_output_template.py`, `README.md` — образцы | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__`; §3 дописаны `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc`, `*.pyo` | Cline (по задаче) |
| `memory-bank\*` | память проекта (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований 1–7 и варианты архитектуры | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§4`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |

## 5. `old\` — архив, только чтение

`old\` — прежняя рабочая папка «Скрипты в 3д Макс»: 16 файлов, 1 115 502 Б (исходник
`… ×7.py` 40 127 Б, `old\` — 8 версий + 2 лога + дубль `.mzp`, копия контента 4 файла).
**Не изменять, удалять, перемещать и копировать оттуда без указания «взять из `old\`».**
Полный состав — `memory-bank/project-map_arch.md`. Архив не чистится: B04–B06 — решение Заказчика.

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
| Версии 3ds Max | константы нет; детект из реестра `HKLM\SOFTWARE\Autodesk\3dsMax` (+`WOW6432Node`): старые — `<ver>\Setup\Location`, **2024+** — `MAX-1:409 … MAX-4:409` |
| Язык | Python + PySide6 (деплойер) и MAXScript `.ms/.mcr/.mzp(.mse)` (контент) |
| Механизмы установки | копирование файлов; генерация `Scripts\Startup\_AutoDeploy_Install_<name>.ms`, `.mcr` в `usermacros`; распаковка `.mzp`; `registry.json` |
| `APP_VERSION` | `app_meta.py` → `1.0` (меняет только Заказчик) |

## 9. Не удалось прочитать / подозрительное

* **§4 (16.12.2026): в `py -3` (3.15.2) `psutil 7.2.2` есть, а `PySide6` НЕТ** — ни в
  `C:\Python315\Lib\site-packages`, ни в user site (`pip show PySide6` → not found);
  `pip index versions PySide6` для 3.15 отдаёт 6.12.1/6.12.0. Пакеты не ставились (запрет
  задачи) → **GUI на 3.15 не проверялся**, `main.pyw` не менялся, headless на 3.14 — 18/18.
* Живой запуск `main.pyw` не выполнялся (UAC + установка на реальный Max): §3 — headless
  14/14 (PySide6 6.11.2, Python 3.14). Сбой запуска (§3): `py -3` без `PySide6`,
  `py -3.14` без `psutil` (доставлен 7.2.2), аварийная ветка строила `QMessageBox` без
  `QApplication`, `run_as_admin()` уходил в UAC до проверок — подробно `changelog.md` §3.
* `PySide6 6.12.1` для 3.15 тянет Addons/WebEngine — не ставился.
* `_exchange\task.md` — задача `§4` (только чтение). `README.md` в корне нет.
* `templates\about_template.py` / `help_template.py` — образцы под tkinter/flet; в проекте
  свои диалоги в том же стиле (PySide6), образцы не правились.
* Бинарные `.mzp` — только метаданные и хеши, без распаковки и декомпиляции.
* Наборы `_Starter-kit` / `_exe` / `_github-kit` — вне проекта, не копировались.

## 10. Как проверить, что всё работает

1. `py -3.14 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в меню
   «Справка» — пункты «Справка» (`F1`) и «О программе». Пока в 3.15.2 нет PySide6 — это
   рабочий запуск.
2. `py -3 main.pyw` → сообщение «Не найден модуль PySide6…» и выход без UAC. После
   `py -3 -m pip install PySide6` (решение Заказчика) та же команда — цель §4.
3. `py -3 -m pip install -r requirements.txt` — зависимости основного интерпретатора.
4. `git status --short` — пусто; `git log --oneline` — initial commit (§3) + коммит §4.
5. SHA-256 4 файлов `test\_скрипты на тест\` совпадает с §6; `old\` — как в §5.

