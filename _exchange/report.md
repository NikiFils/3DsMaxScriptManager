# Отчёт §16 — уборка корня, пакет `deployer\`, сборщик `build_exe.py` + `build.bat`

> **Scope Warning:** изменено/создано > 5 файлов: 13 модулей переехали в `deployer\` (+ `__init__.py`),
> `main.pyw`, `build_exe.py`, `build.bat`, `.gitignore`, память (`project-map.md` + архив,
> `backlog.md` + архив, `changelog.md`, `requirements-audit.md`), `_exchange\report.md`.
> `APP_VERSION` = 1.0; `OUT\` пуст (сборка `.exe` не выполнялась); `old\`, `test\` не тронуты;
> `стартовый пакет на изучение\` не тронут.

## 0. Pre-flight

Трассировка: `main.pyw:68–102` (импорты `installers`, `registry_store`, `inventory`, `compat`,
`maxdrop`, `single_instance`, `log_manager`, `max_detect`, `environment_scan`, `scene_analysis`,
`health_check`, `system_estimate`; `app_meta` — из корня), межмодульные импорты в 7 файлах
(`environment_scan`, `health_check`, `installers`, `inventory`, `max_detect`, `scene_analysis`,
`system_estimate`), `system_estimate.py:127` (`REQUIREMENTS_FILE = Path(__file__).parent / …`),
`test\_check12/_check13/_smoke12/_smoke13.py` (прямые импорты модулей; `main.pyw` грузится
`spec_from_file_location`, `run_as_admin` обходится подменой `IsUserAnAdmin`), кит
`_exe\build_exe.py` (972 стр.: автопоиск `*.pyw`, лончер → `<Имя>_launcher.exe`, `--add-data`
нет). Конфликты: (1) `__file__` у `system_estimate` после переезда указывал бы на `deployer\` —
путь справочника поправлен; (2) старые тесты импортируют модули по прежним именам — `test\`
не правится, поэтому сделаны адаптированные копии (прогнаны, удалены); (3) кит сам ищет
лончер и зовёт его `<Имя>_launcher.exe`, задача требует `3DSM_Launcher.exe` из `launcher.pyw` —
цели заданы явно. Варианты сборщика: (A) копия кита «как есть» — нет `--add-data`, имя лончера
не то; (B) **выбран** — `build_exe.py` в корне, адаптация кода кита (взяты `MIN_PYTHON` +
перезапуск `py -3`, `--dry-run` без следов на диске, `OUT\build.log`, повтор при `0xC0000142`,
`child_env`, pip не вызывает; цели фиксированные, `--add-data` и иконка `GitHub\icon\*.ico`
добавлены); (C) сборщик с нуля — теряется проверенная обвязка. Перенос: (A) **выбран**
`git mv` + относительные импорты; (B) копия + старые обёртки — дубли; (C) `sys.path`-хак —
неявный импорт.

## 1. Что изменено

| Файл | Что |
|---|---|
| `deployer\` (новый пакет) | `git mv` 13 модулей: `installers`, `registry_store`, `inventory`, `compat`, `environment_scan`, `health_check`, `log_manager`, `max_detect`, `max_versions`, `maxdrop`, `scene_analysis`, `single_instance`, `system_estimate` + `__init__.py` (описание пакета). Импорты внутри: `environment_scan.py:51`, `health_check.py:35–37`, `installers.py:32,34`, `inventory.py:30–32`, `max_detect.py:40`, `scene_analysis.py:47–48`, `system_estimate.py:40` — `from . import …` / `from .installers import Target`; `app_meta` — из корня |
| `deployer\system_estimate.py:126–137` | `_requirements_dir()`: в `.exe` — `sys._MEIPASS`, иначе корень (`parent.parent`); `REQUIREMENTS_FILE` — там; логика оценки не менялась |
| `main.pyw:68–103` | `from deployer.installers import …`, `from deployer.inventory import …`, `from deployer import …`; `from app_meta import …` без изменений |
| `build_exe.py` (корень, новый) | `main.pyw` → `OUT\3Ds_Max_Script_Manager.exe` (`--windowed`, `--hidden-import PySide6`, `psutil`, `--add-data "<корень>\system_requirements.json;."`), `launcher.pyw` → `OUT\3DSM_Launcher.exe` (нет файла — «launcher.pyw не найден, пропуск»), иконка `GitHub\icon\*.ico` (сейчас только PNG — без иконки), `--dry-run` (ничего не создаёт), `--only`, `--onedir`, `--clean-all`, `--no-pause`, `--name`, `--root`; пути — `__file__`/`pathlib` |
| `build.bat` (корень, новый) | двойной клик → `py -3 build_exe.py`, аргументы пробрасываются; ASCII-only |
| `.gitignore:14` | + `*.spec` (`__pycache__/`, `*.pyc` уже были) |
| `memory-bank\*` | `project-map.md` + `project-map_arch.md` (§16 дословно); `backlog.md` (B29 — «очередь (частично)») + `backlog_arch.md` (история §8–§15 дословно); `changelog.md` (§16); `requirements-audit.md` §5.17 |
| `_exchange\report.md` | этот отчёт |

## 2. Почему так

* **Перенос без изменения логики:** `git mv` сохраняет историю; внутри пакета — относительные
  импорты, снаружи остаётся только `app_meta` (в корне, как требует задача). Тела функций не
  менялись; единственная неизбежная правка — путь справочника: после переезда
  `Path(__file__).parent` — это `deployer\`, и `system_estimate` не нашёл бы
  `system_requirements.json`.
* **Сборщик — адаптация кита:** у кита нет `--add-data` (риск §9.1 аудита: в `.exe` оценка
  системы сказала бы «нет данных»), а лончер зовётся `<Имя>_launcher.exe`; задача требует
  `3DSM_Launcher.exe` и `3Ds_Max_Script_Manager.exe`. Взята проверенная обвязка кита, убраны
  flet-правила и автопоиск `*.pyw` (для проекта лишние), добавлены `--add-data`, иконка из
  `GitHub\icon\*.ico`, фиксированные цели.
* **Иконка:** в `GitHub\icon\` только PNG; ИИ PNG в ICO не конвертирует (правило `_github-kit`) —
  сборка без иконки молча; положит Заказчик `.ico` — подхватится.
* **Тесты:** `test\` не правится (правило) — сделаны временные копии с `from deployer import …`,
  прогнаны и удалены; старые файлы на месте.

## 3. Как проверено

* Headless: все 13 модулей `deployer.*` импортируются, `PySide6` не импортирован,
  `se.REQUIREMENTS_FILE` = `<корень>\system_requirements.json` (есть), версии справочника
  `['2024','2023','2022','2021','2014']`, `estimate_for_max("2024")` → «потянет».
* `py -3 -B build_exe.py --dry-run --no-pause`: 1 цель — `main.pyw` →
  `OUT\3Ds_Max_Script_Manager.exe` (`--windowed`, `--hidden-import PySide6`,
  `--hidden-import psutil`, `--add-data "<корень>\system_requirements.json;."`) + «launcher.pyw
  не найден, пропуск»; `OUT\`, `build\` не созданы; `APP_VERSION` = 1.0; `py_compile` без ошибок.
* Прежние тесты (адаптированные копии в `test\`, удалены): `_check12` **123/123**, `_check13`
  **145/145**, `_smoke12` **53/54** (S1 «вкладок 4» — известный: тест §12 не правился после §13),
  `_smoke13` **48/48** — не хуже, чем было.
* Уборка: `__pycache__` (корень, `deployer\`, `test\`) удалён, `test\sdm12_*` удалён, `_tmp_*`
  удалены; `git status --short` — пусто (после коммита).

## 4. Ручная проверка

1. `py -3 -B build_exe.py --dry-run --no-pause` — команда сборки + пропуск лончера.
2. `py -3 main.pyw` → UAC → окно, 5 вкладок (регресса нет).
3. `git log --oneline -2` — коммит §16; `git status --short` — пусто; `OUT\` пуст.

## 5. Не делалось / осталось

* **Фактическая сборка `.exe` не выполнялась** (по задаче) — `OUT\` пуст; сборка и проверка
  запуска `.exe` — §19 (B29 — частично).
* `launcher.pyw` ещё нет (B31, §18) — `3DSM_Launcher.exe` появится вместе с ним; dry-run уже
  печатает «launcher.pyw не найден, пропуск».
* Иконки `.ico` нет (в `GitHub\icon\` только PNG) — сборка без иконки; решение Заказчика.
* B28, B30–B32 не трогались; `APP_VERSION` не менялась.

---RETURN---
STATUS: ok
CHANGED_FILES: deployer/ (13 модулей + __init__.py), main.pyw, build_exe.py, build.bat, .gitignore, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/requirements-audit.md, _exchange/report.md, _exchange/task.md (текст задачи §16 от Заказчика — в коммите)
VALIDATION: 13 модулей deployer.* импортируются (Qt не импортирован); REQUIREMENTS_FILE = корень (найден); оценка 2024 — «потянет»; build_exe.py --dry-run --no-pause → 1 цель 3Ds_Max_Script_Manager.exe (--windowed, --hidden-import PySide6, psutil, --add-data system_requirements.json;.) + «launcher.pyw не найден, пропуск»; тесты: _check12 123/123, _check13 145/145, _smoke12 53/54 (известный S1), _smoke13 48/48; OUT/ и build/ не созданы; APP_VERSION = 1.0; временные файлы удалены
NEXT_ACTION: Заказчик запускает §17 (выкладка на GitHub) или §18 (лаунчер launcher.pyw); фактическая сборка .exe — §19; по желанию — положить .ico в GitHub\icon\
---END---
