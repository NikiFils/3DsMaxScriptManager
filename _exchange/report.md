# Отчёт по задаче §5 — Python 3.15.2 подтверждён, проект переключён на `py -3`

**Scope Warning: изменено/создано > 5 файлов** — `requirements.txt`, `memory-bank/project-map.md`,
`memory-bank/changelog.md`, `memory-bank/changelog_arch.md`, `memory-bank/backlog.md`,
`_exchange/report.md`, коммит §5 (+ временные тесты в `test\`, удалены). **`main.pyw` не менялся.**

## 0. Pre-flight

| Проверка | Команда | Результат |
|---|---|---|
| интерпретаторы | `py -0p` | `py -3` → 3.15.2 (`C:\Python315`, по умолчанию); `py -3.14` → 3.14.6 |
| модули 3.15.2 | `py -3 -c "import PySide6, psutil"`, `pip show` | **PySide6 6.12.1** + **psutil 7.2.2** (user site `…\Roaming\Python\Python315\site-packages`; PySide6 тянет Addons/Essentials/Pdf/WebEngine) |
| модули 3.14.6 | `py -3.14 -c "import PySide6, psutil"` | PySide6 6.11.2 + psutil 7.2.2 (резерв) |
| права сессии | `IsUserAnAdmin()` | `0` (не админ) → импорт `main.pyw` без подмены ушёл бы в UAC |
| 3ds Max | `winreg HKLM\SOFTWARE\Autodesk\3dsMax` | установлен (24.0); комбобокс заполняется (`3ds Max 2014 (ENU)`) |
| `main.pyw` | `git diff`, размер | не менялся: 994 стр., 46 905 Б, SHA-256 `803c61c4b0d4…` |
| `git status` | `git status --short` | чисто, кроме `_exchange/task.md` (правка Заказчика — как в §4) |
| лимиты до правок | размеры | changelog 10 360 Б (запись §5 вывела за 12 КБ — сначала архив) |

**Варианты:** **A (выбран)** — проверить 3.15.2 headless + smoke, переключить карту/шапку/бэклог,
запись §5, коммит. **B** — оставить 3.14 основным — против решения Заказчика. **C** — живой запуск
`py -3 main.pyw` — требует клика в UAC (сессия без прав админа), не воспроизводимо неинтерактивно.

## 1. Что изменено

| Файл | Что именно |
|---|---|
| `requirements.txt:4-6` | шапка: факт §5 — `py -3` (3.15.2) PySide6 6.12.1 + psutil 7.2.2, headless 18/18; `py -3.14` — резерв; установка `py -3 -m pip install -r requirements.txt`; версии требований те же |
| `memory-bank/project-map.md` | §2 — интерпретатор/команда (`py -3 main.pyw`, §5), пометки «пока рабочий 3.14» убраны; §3, §4 — `§5`, коммиты §4/§5; §9 — факт 3.15 + offscreen-варнинг Qt; §10 — шаги; 11 259 Б |
| `memory-bank/changelog.md` | запись `§5` сверху; запись `§2` (B11) дословно → архив → 10 041 Б |
| `memory-bank/changelog_arch.md` | + запись B11 (дословно), пометка о переносе (2 621 → 5 122 Б) |
| `memory-bank/backlog.md` | **B21 закрыта** (`§5`, готово), B12 уточнён: живой запуск `py -3 main.pyw` под UAC + скриншоты; 6 385 Б |
| `_exchange/report.md` | этот отчёт |

## 2. Почему так

Код деплойера не трогал: на 3.15.2 он проходит все проверки без изменений (`main.pyw` не менялся,
SHA-256 `803c61c4b0d4…`). Причина прежнего сбоя была в окружении — теперь `PySide6 6.12.1`
установлен Заказчиком, и ветка «Не найден модуль» не срабатывает. Карта и changelog держатся в
лимитах: changelog после записи §5 стал 12 374 Б → по правилу сначала дословный перенос B11 в
`changelog_arch.md`, затем сокращение живого файла. Живой запуск `py -3 main.pyw` из терминала
невозможен без клика в UAC (сессия без прав админа), поэтому подготовлен smoke-прогон точки входа
в offscreen-режиме; сам UAC-запуск остаётся на B12.

## 3. Как проверено

| Проверка | Результат |
|---|---|
| окружение 3.15.2 | `PySide6 6.12.1`, `psutil 7.2.2` импортируются (`pip show` — user site Python315) |
| headless `test\_env_check5.py` (offscreen, `py -3 -B`, на 3.15.2) | **18/18 PASS**: Python 3.15.2; версии PySide6/psutil; импорт `main.pyw`; `_module_present` (PySide6 — да, psutil — да, отсутствующий — нет); `about_text` (название/версия/автор/код из `app_meta`); `help_text` (название, «справка», `F1`, версия); заголовки окон `О программе — 3ds Max Script Manager` / `Справка — 3ds Max Script Manager`; оба окна открываются и закрываются; заголовок главного окна `… (Администратор)`; меню `['Справка']` → пункты `['Справка', 'О программе']`; `F1`; привязка «Справка» → `show_help` и «О программе» → `show_about` (по 1 вызову); комбобокс версий (`QComboBox`, 1 элемент `3ds Max 2014 (ENU)`) |
| smoke точки входа `test\_smoke5.py` (3.15.2, offscreen, 5 с) | процесс жив (окно открыто), в выводе нет «Не найден модуль», трейсбеков нет; только предупреждение Qt offscreen о шрифтах |
| `main.pyw`, `APP_VERSION` | не менялись; версия `1.0` |
| `test\` / `old\` | SHA-256 4 файлов = §6 (`33ea01a61f64`, `8c2997d41e6f`, `6e765f2db27a`, `d5a6f2f62b6b`); `old\` не тронут |
| `git` | коммит §5; `old\`, `test\` в коммит не попали; `git status --short` пуст |
| лимиты | backlog 6 385 Б (≤8 КБ), changelog 10 041 Б (≤12 КБ), project-map 11 259 Б (≤12 КБ) |
| уборка | `test\_env_check5.py`, `test\_smoke5.py`, временные файлы в `%TEMP%` удалены; `__pycache__` нет (запуск с `-B`) |

**Чек-лист интерфейса:** «О программе» и «Справка» открываются/закрываются (headless, 3.15.2);
литералов названия/версии в диалогах нет — данные из `app_meta.py`; `APP_VERSION` (`1.0`) не
менялся; версия в «Справке» = версии в «О программе»; скриншоты — нет (B12, нужен живой запуск).

## 4. Ручная проверка

1. `py -3 main.pyw` → UAC, окно «3ds Max Script Manager (Администратор)»; меню «Справка» →
   «Справка» (`F1`) и «О программе» (B12: снять скриншоты в `screenshots\`).
2. `py -3.14 main.pyw` — резервный интерпретатор, поведение то же.
3. `git log --oneline` → коммиты §3, §4, §5; `git status --short` → пусто.

## 5. Не делалось / осталось

- Живой запуск `py -3 main.pyw` под UAC и скриншоты окон — **B12** (сессия без прав админа,
  нужен клик в UAC); headless 18/18 и smoke точки входа пройдены.
- B14–B20 (требования 1–7 из §3) — следующая задача; аудит в `requirements-audit.md`.
- `APP_VERSION` — `1.0`, не менялся; рекомендаций по смене версии нет.
- `old\`, `test\`, `_exchange\task.md` не изменялись; `OUT\`, `GitHub\` не наполнялись;
  `3dsmaxbatch.exe` не использовался. Побочный эффект smoke-запуска: приложение штатно
  перезаписало свои логи в `%LOCALAPPDATA%\AutoDeploy` (`clear_logs()` при старте).

---RETURN---
STATUS: ok
CHANGED_FILES: requirements.txt, memory-bank/project-map.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/backlog.md, _exchange/report.md, .git (коммит §5)
VALIDATION: py -3 = 3.15.2 (C:\Python315), PySide6 6.12.1 + psutil 7.2.2 импортируются; py -3.14 = 3.14.6 (PySide6 6.11.2 + psutil 7.2.2); headless test\_env_check5.py на 3.15.2 (offscreen, -B) — 18/18; smoke точки входа (runpy, offscreen, 5 с) — окно открыто, «Не найден модуль»/трейсбеков нет; main.pyw и APP_VERSION не менялись; test\ SHA-256 = §6, old\ не тронут; лимиты: backlog 6385 Б, changelog 10041 Б (B11 → changelog_arch.md), project-map 11259 Б; git: коммит §5, old\/test\ не в коммите, status чист; временные файлы удалены
NEXT_ACTION: выполнить живой запуск `py -3 main.pyw` (клик в UAC), проверить окна «Справка» (`F1`) и «О программе» и снять скриншоты в screenshots\ — закрытие B12
---END---
