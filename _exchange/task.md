# §16: Уборка корня, пакет deployer\, сборщик build.bat/build_exe.py (без финальной сборки .exe)

## Context
Проект: `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager` — «3ds Max Script Manager» / `3DSM`, автор `NikiFils`, версия `1.0` (**не менять**). Python 3.15.2 (`py -3`), PySide6 6.12.1, psutil 7.2.2, PyInstaller 6.22.3, `gh 2.105.0` (авторизован `NikiFils`), git (`master`, remote нет). После §15: `memory-bank\starter-kit-audit.md` (выбор — сборка китом `_exe\`), план §16–§19 (B29–B32). Стартовый пакет: `стартовый пакет на изучение\` (только чтение, в `.gitignore`). `OUT\`, `GitHub\` (внутри `icon\`), `screenshots\` — не наполнять, кроме чтения иконки. `old\` (read-only), `test\` (тесты только здесь), `APP_VERSION = 1.0`.

**Машина Заказчика (факты):** Windows 10 (19045); i7-14700KF; 64 ГБ RAM; RTX 4080 SUPER 16 ГБ; Max 2014/2022/2024 (ENU, 64-bit); `3dsmaxbatch.exe` у 2022/2024 (у 2014 нет); пакетной лицензии нет (2022 — License Error, 2024 — Not logged in/таймаут — ожидаемо); `APP_VERSION = 1.0` не менять.

**Цель §16 — порядок в корне + сборщик, БЕЗ финальной сборки `.exe`:**
- В корне минимум файлов: `main.pyw`, `app_meta.py`, `requirements.txt`, `system_requirements.json`, `build.bat`, `build_exe.py` + папки (`deployer\`, `old\`, `test\`, `OUT\`, `GitHub\`, `screenshots\`, `memory-bank\`, `_exchange\`, `.clinerules\`, `templates\`, `стартовый пакет на изучение\`).
- **Пакет `deployer\`** — все модули переезжают туда: `installers.py`, `registry_store.py`, `inventory.py`, `compat.py`, `environment_scan.py`, `health_check.py`, `log_manager.py`, `max_detect.py`, `max_versions.py`, `maxdrop.py`, `scene_analysis.py`, `single_instance.py`, `system_estimate.py` + `__init__.py`. `app_meta.py` остаётся в корне.
- **Сборщик** `build.bat` + `build_exe.py` в корне: собирает два `.exe` в `OUT\` — `3Ds_Max_Script_Manager.exe` (из `main.pyw`) и `3DSM_Launcher.exe` (из `launcher.pyw`; если `launcher.pyw` нет — пропуск с сообщением). Иконка — из `GitHub\icon\` (`*.ico`); `--add-data` для `system_requirements.json`. «Руками» — двойной клик по `build.bat`.

## Objective
1. **Уборка корня (§16 A01).** Удали `__pycache__\` (если есть). Проверь `.gitignore` (`__pycache__/`, `*.pyc`). `стартовый пакет на изучение\` — не трогать. Рабочие `.py`-модули — перенести в `deployer\` (п.2).
2. **Пакет `deployer\` (§16 A02).** Создай `deployer\__init__.py`; перенеси в `deployer\` все перечисленные модули (кроме `main.pyw`, `app_meta.py`). Обнови импорты: в `main.pyw` — `from deployer import ...` (или `from deployer.installers import ...`); внутри пакета — относительные (`from . import ...` / `from .max_detect import ...`). `app_meta.py` — в корне, импорт в `main.pyw` — `from app_meta import ...`. Никакой логики не менять — только перенос/импорты. Убедись, что `python -c "import main"`/headless-импорт работает (с учётом `run_as_admin` — в тестах обходить, как раньше).
3. **Сборщик `build_exe.py` + `build.bat` (§16 A03).** `build_exe.py` (в корне) — на основе `_exe\build_exe.py` (кит, копировать/адаптировать): собирает `OUT\3Ds_Max_Script_Manager.exe` из `main.pyw` (`--windowed`, hidden-import `PySide6`, `psutil`, `--name 3Ds_Max_Script_Manager`, `--icon` из `GitHub\icon\*.ico` если есть, `--add-data system_requirements.json;.`), и `OUT\3DSM_Launcher.exe` из `launcher.pyw` (если файл есть; иначе — сообщение «launcher.pyw не найден, пропуск»). Поддержать `--dry-run` (показать команды, не собирать). `build.bat` (в корне) — запускает `py -3 build_exe.py` (двойной клик). Пути — от корня проекта (не хардкодить диск, использовать `__file__`/`pathlib`). **Фактическую сборку `.exe` в этой задаче НЕ выполнять** (только `--dry-run`/проверка импортов); сборка — §19.
4. **Проверка после рефакторинга.** Headless-импорт `main.pyw` (обход `run_as_admin`), все модули из `deployer\` импортируются; прежние headless-тесты (адаптировать пути/импорты, только в `test\`, уборка) — не хуже, чем было (перечень в отчёте). `system_requirements.json` доступен по относительному пути (рядом с `main.pyw`/корень) — проверь, что `system_estimate` его находит.
5. **Память и git.** `requirements-audit.md` — актуализировать (пакет `deployer\`, сборщик). `backlog.md`: B29 — **частично** (уборка/пакет/сборщик готовы; фактическая сборка `.exe` — §19), B30–B32 не трогать. `changelog.md` — запись `§16`. `project-map.md` — обновить (структура `deployer\`, сборщик, корень). Коммит `§16`; `old\`, `test\` не в коммите; `git status` чистый.
6. **Отчёт.** Перезапиши `_exchange\report.md` (≤ 1 стр., Return Block). В отчёте: что перенесено в `deployer\`, как обновлены импорты, что с `__pycache__`, `build_exe.py`/`build.bat` (что делает, `--dry-run`), результаты проверки импортов/тестов, статус B29, git.

## Constraints
- `APP_VERSION` **не менять** (`1.0`).
- Логику не менять — только перенос/импорты; поведение должно остаться тем же.
- `app_meta.py` — в корне (не переносить).
- `стартовый пакет на изучение\` — только чтение (копировать можно, изменять — нет); `_exe\build_exe.py` — источник для адаптации.
- `old\` — только чтение; `test\` — файлы не изменять/не перемещать; тесты только в `test\` с уборкой.
- `_exchange\task.md` не перезаписывать.
- `OUT\` (кроме будущего), `GitHub\` (кроме чтения иконки), `screenshots\` не наполнять. Фактическую сборку `.exe` не выполнять.
- `3dsmaxbatch.exe` не использовать.
- Ничего не запускать на реальную установку в 3ds Max.
- Удали все временные и тестовые файлы, созданные для проверки.
- Лимиты памяти: `backlog.md` ≤ 8 КБ, `changelog.md` ≤ 12 КБ; при превышении — перенос в `*_arch.md`.
- Отчёт — не больше одной страницы; если изменяемых/создаваемых файлов > 5 — «Scope Warning» в начале.

## Acceptance Criteria
- `__pycache__` удалён; `.gitignore` покрывает `__pycache__/`, `*.pyc`.
- Пакет `deployer\` создан, все модули перенесены, `app_meta.py` — в корне; импорты обновлены; headless-импорт работает; логика не изменена.
- `build_exe.py` + `build.bat` в корне; `--dry-run` показывает сборку `3Ds_Max_Script_Manager.exe` (и `3DSM_Launcher.exe`, если `launcher.pyw` есть; иначе пропуск); иконка из `GitHub\icon\` (если есть); `--add-data` для `system_requirements.json`; пути от корня.
- Прежние тесты (адаптированные) пройдены не хуже, чем было (перечень в отчёте); `system_requirements.json` находится.
- Фактическая сборка `.exe` не выполнялась; `OUT\` пуст (или только будущее); `.exe` не в коммите.
- B29 — частично (отмечено); память обновлена (`§16`), лимиты соблюдены; коммит `§16`, `git status` чистый.
- Временные/тестовые файлы удалены.
- Return Block: STATUS / CHANGED_FILES / VALIDATION / NEXT_ACTION.