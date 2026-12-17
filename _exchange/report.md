# Отчёт §12 — Анализ сцены .max (3dsmaxbatch.exe) и вкладка «Проверка работоспособности» (B18)

> **Scope Warning:** изменено/создано > 5 файлов — `scene_analysis.py` (новый, 882 стр.),
> `health_check.py` (новый, 408 стр.), `main.pyw` (1143 → 1413 стр.), `memory-bank/`
> (requirements-audit, backlog, backlog_arch, changelog, changelog_arch, project-map,
> project-map_arch), `_exchange/report.md`; тесты `test\_check12.py` / `test\_smoke12.py` —
> в `test\` (в коммит не идут). `old\` не тронут; `APP_VERSION` = 1.0 не менялся.

## 0. Pre-flight

Трассировка: `main.pyw:583-610` (`setup_ui`, `QTabWidget`), `max_detect.detect_versions:564`,
`environment_scan.scan_environment:565`, `inventory.scan_installed:254`,
`installers.Target:45`; `%LOCALAPPDATA%\Autodesk\3dsMax\2024 - 64bit\ENU\Network\Max.log` (лог
Max, факт машины); `MacroScripts\Macro_MissingPlugInEntitiesExplorer.mcr:22` —
`SceneMissingPlugIns.GetMissingPlugInCount()`.
Конфликты: окно уже с 2 вкладками → ещё 2 вкладки (не ломаем «Скрипты»/«Окружение Max»);
анализ идёт минутами → `SceneAnalysisWorker(QThread)`.
Аудит анализа сцены: (A) офлайн-разбор `.max` — таблицу «class ID ↔ плагин» знает только Max
→ отказ; (B) лог Max после ручного открытия — «до» не проверить; (C) **вызов
`3dsmaxbatch.exe`** с MAXScript-зондом `loadMaxFile quiet:true` → `SceneMissingPlugIns.*`
(только чтение, сцена не сохраняется) — **выбран**; (D) `3dsmaxcmd.exe` — рендер, отказ.

## 1. Что изменено

| Файл | Что |
|---|---|
| `scene_analysis.py` (новый, без Qt) | `build_probe_script`/`parse_probe_output` (`SDM_*`), `batch_command` (`-log -listenerlog -v 3`), `run_probe` (таймаут, stdout+stderr в файл, снятие дерева процессов psutil/taskkill, добивает `3dsmax.exe -batch`), `name_tokens`/`match_missing` (вердикты: не хватает / файл есть, не загружен / другая версия Max / стоит, но не загружен), `installed_patches`, `resolve_max`, `analyze_scene` (статусы ok/load_failed/no_scene/no_max/no_batch/timeout/error, без исключений), `_license_note`, `format_report` |
| `health_check.py` (новый, без Qt) | `CheckItem`/`CheckContext`/`CheckResult`, `max_processes` (`-batch` не считается), `max_log_candidates`/`latest_max_log` (`…\Network\Max.log`), `build_context`, `collect_items` (реестр + `inventory.scan_installed`), `check_item`/`check_items` (загружен / не видно / файлы на месте / нужна визуальная проверка / файлы не найдены), `summary_line`, `format_report` |
| `main.pyw` | `SceneAnalysisWorker`; вкладка «🎬 Анализ сцены» (выбор `.max`, «Сравнивать с установленным», «Проверить сцену», таблица 5 колонок, сводка, отчёт в журнал); вкладка «🩺 Проверка работоспособности» (подсказка, таблица 7 колонок с флажками, «Выбрать все»/«Снять выбор»/«Обновить список»/«Проверить отмеченные», статус Max/лог); справка — 2 раздела; `closeEvent` ждёт воркер |
| `memory-bank/` | `requirements-audit.md` §5.14 + §2 (треб. 5 — закрыто); `backlog.md` — B18 закрыта (дословно в `backlog_arch.md`); `changelog_arch.md` — +§10; `project-map.md`/`_arch` — новые модули, вкладки, проверки |

## 2. Почему так

* **Только Max знает, чего не хватает сцене.** `.max` — OLE-контейнер без разбираемой таблицы
  «class ID ↔ плагин»; зонд спрашивает сам Max (`SceneMissingPlugIns`, как стоковый макрос).
* **`3dsmaxbatch.exe` — лаунчер** (`3dsmax.exe -batch …` через pipe) → ждём файл результата и
  снимаем всё дерево процессов (иначе остаётся сирота); таймаут обязателен.
* **Лицензия — не падение.** Живой факт машины: Max 2022 — `License Error … NOT_CHECKED_OUT`
  (код −8, 7 с), Max 2024 — висит («Not logged in») → снят по таймауту. Модуль отдаёт понятное
  сообщение (`_license_note`, разбор консоли UTF-16), статус `timeout`/`error`, без исключений.
* **Проверка — зеркало блокировки установки:** установка/удаление требуют закрытого Max,
  проверка — запущенного. Честность: где лог Max ничего не пишет (макросы, Startup, `scripts`) —
  «нужна визуальная проверка», а не выдуманный «загружен». Техпроверка §8 не менялась.
* Версия `1.0` не менялась; `old\`/`test\` не в коммите.

## 3. Как проверено

* **Факт машины (17.12.2026):** `3dsmaxbatch.exe` есть у Max 2022 (332 960 Б) и 2024 (158 816 Б),
  у 2014 нет (появился в 2018.4); `-help` — код 0 (ключи `-log`, `-listenerlog`, `-v`, `-dm`,
  `-mxsString`). Живой прогон модуля: 2022 — 7 с, ошибка лицензии в сообщении и хвосте консоли;
  2024 — таймаут 26.7 с, процессов-сирот не осталось (`PROCESSES LEFT: []`).
* headless `test\_check12.py` — **123/123** (зонд: нет `saveMaxFile`/рендера, экранирование
  путей; разбор `SDM_*`; вердикты и патчи; `analyze_scene` с заглушкой вместо 3dsmaxbatch
  на Python: ok/load_failed/timeout/нет результата/нет Max/нет batch/не `.max`/лицензия
  UTF-16/`compare=False`/автоудаление temp; `health_check`: кандидаты лога, контекст,
  5 статусов, сводка, отчёт, `collect_items`). Заглушка `.cmd` заблокирована групповой
  политикой → заглушкой служит `sys.executable`.
* smoke UI offscreen `test\_smoke12.py` — **54/54** (4 вкладки, анализ через воркер,
  `compare=False`, таймаут, флажки/выбор, Max запущен/не запущен, справка и «О программе»,
  `APP_VERSION` = 1.0). Временные файлы удалены.
* Чек-лист интерфейса: «О программе»/«Справка» из меню (`F1`), версия из `app_meta.py`,
  строка версии не менялась. Память: backlog 6.1 КБ, changelog 12.2 КБ, project-map 12.2 КБ
  (≤ лимитов; §10 и архивы пополнены).

## 4. Ручная проверка

1. `py -3 main.pyw` → вкладка «🎬 Анализ сцены» → «📁 Выбрать .max» → «🔍 Проверить сцену».
   При входе в учётную запись Autodesk: таблица «не хватает / стоит, но не загружен / другая
   версия Max / файл есть, не загружен», сводка и отчёт в «Журнале». Без лицензии — сообщение
   про лицензию/таймаут (не падает).
2. Вкладка «🩺 Проверка работоспособности»: запустить 3ds Max → «🔄 Обновить список» →
   «✅ Выбрать все» → «🩺 Проверить отмеченные» → статусы и примечания; без Max — «файлы на
   месте» и подсказка «запустите Max».
3. `py -3 -c "import scene_analysis as sa, health_check as hc; print(sa.STATUS_LABELS['ok'], len(hc.STATUS_LABELS))"`
   → `анализ выполнен 5`.

## 5. Не делалось / осталось

* Живой разбор сцены на настоящем Max не проверен: на машине нет пакетной лицензии
  (2022 — License Error, 2024 — висит); проверять Заказчику при входе в учётную запись.
  Тесты покрывают протокол заглушкой.
* Офлайн-разбор `.max` не делался (нереалистично); патчи сценой не задаются (справочно из
  скана окружения); скриншоты вкладок не делались (`screenshots\` пустая); B20 в очереди.

---RETURN---
STATUS: ok
CHANGED_FILES: scene_analysis.py (новый), health_check.py (новый), main.pyw, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md
VALIDATION: _check12.py 123/123; _smoke12.py 54/54; живой прогон 3dsmaxbatch: 2022 — ошибка лицензии 7 с, 2024 — таймаут 26.7 с, сирот нет; лимиты памяти соблюдены; временные файлы удалены
NEXT_ACTION: Заказчик открывает «🎬 Анализ сцены» на сцене .max при входе в учётную запись Autodesk (пакетная лицензия) и вкладку «🩺 Проверка работоспособности» при запущенном 3ds Max
---END---
