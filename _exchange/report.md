# Отчёт по задаче §3 — синхронизация памяти, запуск, requirements.txt, git init, аудит требований

**Scope Warning: изменено/создано > 5 файлов** — `main.pyw`, `requirements.txt`,
`.gitignore`, `memory-bank\project-map.md`, `memory-bank\changelog.md`,
`memory-bank\backlog.md`, `memory-bank\backlog_arch.md`,
`memory-bank\requirements-audit.md`, `_exchange\report.md`, `.git\` (initial commit).

## 0. Pre-flight

**Трассировка (факты до правок)**

| Проверка | Команда | Результат |
|---|---|---|
| интерпретаторы | `py -0p` | 3.15 (по умолчанию, `C:\Python315`), 3.14 (`Python314`) |
| модули в 3.15 | `find_spec` | 3.15.2: `PySide6` — **нет**, `psutil` — есть |
| модули в 3.14 | `find_spec` | 3.14.6: `PySide6` — есть (6.11.2), `psutil` — **нет** |
| синтаксис/кодировка | `ast.parse` (UTF-8) | `main.pyw` (969 стр., 45 624 Б, SHA-256 `ac85cf692891…`) и `app_meta.py` (103 Б) — корректны |
| права | `IsUserAnAdmin()` | `0` → каждый запуск идёт через `ShellExecuteW("runas")` |
| аварийная ветка | `QMessageBox.critical(None, …)` без `QApplication` | `QWidget: Must construct a QApplication before a QWidget` → процесс падает |
| PySide6 для 3.15 | `pip install --dry-run PySide6` | доступен (6.12.1), но тянет Addons/WebEngine — сотни МБ |

**Причина «вообще не запускаются» (найдена).**
1. `py -3` (по умолчанию): `psutil` есть, `from PySide6…` → `ModuleNotFoundError`.
2. `py -3.14`: `import psutil` падает → аварийная ветка строит `QMessageBox` **без `QApplication`** → падение Qt.
3. `run_as_admin()` вызывается **до** проверок и перезапускает процесс через UAC, а у `.pyw` нет консоли → ошибка не видна. Итог: «ничего не происходит».

**Конфликты/риски:** `requirements.txt` нет (B03), `.git` нет (B10), `old\`/`test\` нельзя коммитить (нужен `.gitignore`), `APP_VERSION` не трогать, `_exchange\task.md` только читать.

**Варианты**
- **A (выбран):** поставить `psutil` в `py -3.14` (PySide6 там уже есть) **+** минимальная правка `main.pyw`: понятная проверка зависимостей с указанием интерпретатора, `run_as_admin()` после проверок, безопасный `input()` под pythonw.
- B: доставить `PySide6 6.12.1` в `py -3` (3.15) — долго (сотни МБ), решение Заказчика.
- C: переписать точку входа — избыточно, риск потери логики деплойера.

## 1. Что изменено

| Файл:место | Что именно |
|---|---|
| `main.pyw:10` | `import importlib.util` |
| `main.pyw:29-57` | проверка зависимостей: `_module_present()`, `_fail_missing_module()` (сообщение в stderr + подсказка `"<python>" -m pip install <модуль>`; окно — только если `QApplication` создаётся), цикл по `("PySide6", "psutil")`, затем `import psutil`. Старый `try/except` с `QMessageBox` без `QApplication` удалён |
| `main.pyw:72-73` | `run_as_admin()` перенесён после проверок и импорта `app_meta` (ошибки видны до UAC) |
| `main.pyw:993-994` | `input()` в `__main__` — только при интерактивном stdin (под `.pyw` не падает) |
| `requirements.txt` | новый: `PySide6>=6.6`, `psutil>=5.9` |
| `.gitignore:33-42` | добавлены `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc`, `*.pyo` (`OUT/`, `.env`, `__pycache__/` уже были) |
| `memory-bank\requirements-audit.md` | новый: аудит пп. 1–7 + 5 вариантов архитектуры |
| `memory-bank\project-map.md`, `changelog.md`, `backlog.md`, `backlog_arch.md`, `backlog_frozen.md` | синхронизация памяти (§3) |
| `.git\` | `git init` + initial (корневой) коммит — 18 файлов; `old\`, `test\` не попали |
| окружение | `py -3.14 -m pip install psutil` → `psutil 7.2.2` (PySide6 6.11.2 там уже был) |

Импорты `main.pyw`: `os`, `sys`, `shutil`, `winreg` (Windows), `zipfile`, `json`, `re`, `tempfile`,
`ctypes`, `importlib.util`, `pathlib`, `datetime`, `typing` — stdlib; сторонние: **PySide6**,
**psutil**. `app_meta.py` — без импортов.

## 2. Почему так

Логика деплойера работала (синтаксис/код целы) — ломалось окружение и аварийная ветка, поэтому
выбран минимальный фикс, а не переписывание. `psutil` доставлен в 3.14 (там уже PySide6),
`PySide6` в 3.15 не ставился: 6.12.1 тянет Addons/WebEngine — решение Заказчика. Требования
1–7 не реализовывались (запрет) — только аудит и план (B14–B20). Закрытые строки бэклога
вынесены в `backlog_arch.md`, чтобы живой файл остался ниже 8 КБ.

## 3. Как проверено

| Проверка | Результат |
|---|---|
| `ast.parse` (UTF-8) | OK; `main.pyw` 994 стр., 46 905 Б, CRLF, SHA-256 `803c61c4b0d4…`; `app_meta.py` 103 Б |
| headless `test\_check_main_import.py` (PySide6 6.11.2, offscreen) | **14/14**: импорт `main.pyw`, `_module_present`, оба диалога, заголовок, меню «Справка», `F1`, версия в комбобоксе, ветка «нет модуля» (код 1 + подсказка) |
| `py -3 main.pyw` (3.15, без PySide6) | `❌ Не найден модуль PySide6.` + команда установки, выход без UAC |
| `pip install --dry-run -r requirements.txt` (3.14) | оба требования `already satisfied` (PySide6 6.11.2, psutil 7.2.2) |
| `git` | один корневой коммит (18 файлов); `old\`/`test\`/`.vscode` в коммит не попали; `git status --short` пуст |
| `test\_скрипты на тест\` SHA-256 | `33ea01a61f64`, `8c2997d41e6f`, `6e765f2db27a`, `d5a6f2f62b6b` — как в §6 карты |
| `old\` | 16 файлов, 1 115 502 Б — без изменений |
| лимиты памяти | `project-map.md` ≤ 12 КБ, `changelog.md` 9 942 Б, `backlog.md` 5 730 Б |
| уборка | `test\_check_main_import.py` удалён, `__pycache__` нет (запуск с `-B`) |

**Чек-лист интерфейса:** «О программе» и «Справка» собираются и закрываются (headless, пункты
меню привязаны); литералов названия/версии в диалогах нет — тексты из `app_meta.py`; `APP_VERSION`
не менялся (`app_meta.py` в коммите — `1.0`); версия в «Справке» = версии в «О программе» (`1.0`);
скриншоты — **нет** (нужен живой запуск под UAC, B12).

## 4. Ручная проверка

1. `py -3.14 main.pyw` → UAC, окно «3ds Max Script Manager (Администратор)», меню «Справка» →
   «Справка» (`F1`) и «О программе».
2. `py -3 main.pyw` → сообщение «Не найден модуль PySide6…» и выход.
3. `git log --oneline` → один коммит; `git status --short` → пусто.

## 5. Не делалось / осталось

- Требования §3 C01 (пп. 1–7) **не реализовывались** — аудит в `memory-bank\requirements-audit.md`,
  подзадачи B14–B20 (реализация = `§4`).
- Живой запуск под UAC и скриншоты окон — B12.
- `PySide6` для `py -3` (3.15) не ставился (~сотни МБ) — решение Заказчика.
- `OUT\` и `GitHub\`: в корне обнаружены **пустые** папки (созданы 16.12.2026 14:37/14:38 —
  не Cline, в `main.pyw` ссылок на них нет). Не удалялись; обе в `.gitignore`, в коммит не
  попали. Наполнение — по правилам Заказчика (правила `.exe`/GitHub будут позже).
- Наборы `_Starter-kit` / `_exe` / `_github-kit` вне проекта не искались и не копировались.
- `old\` и `test\` не изменялись; `_exchange\task.md` не изменялся.
- `APP_VERSION` — `1.0`, не менялся. Вопрос Заказчику: для B18 (анализ сцены) допустим ли
  вызов установленного `3dsmaxbatch.exe`?

---RETURN---
STATUS: ok
CHANGED_FILES: main.pyw, requirements.txt, .gitignore, memory-bank/project-map.md, memory-bank/changelog.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/backlog_frozen.md, memory-bank/requirements-audit.md, _exchange/report.md, .git/
VALIDATION: ast.parse OK (994 стр., 46 905 Б, CRLF); headless 14/14 (PySide6 6.11.2, offscreen); `py -3 main.pyw` — понятное сообщение и выход без UAC; `pip --dry-run -r requirements.txt` — PySide6 6.11.2 + psutil 7.2.2 satisfied; git: один корневой коммит, 18 файлов, old\ и test\ не в коммите, git status пуст; SHA-256 test\ и состав old\ без изменений; лимиты памяти соблюдены; временный тест и __pycache__ удалены
NEXT_ACTION: запустить `py -3.14 main.pyw` под UAC и сверить окна «Справка» (F1) и «О программе» (B12), затем решить по B14–B20 (начать с B14/B15) и по вопросу о `3dsmaxbatch.exe` для B18
---END---
