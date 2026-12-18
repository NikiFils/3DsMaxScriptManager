# Отчёт §27 — живая проверка `.py` в Max 2024 (B33) + мост `3dsmax-mcp` в программе

> **Scope Warning:** > 5 файлов: `deployer\mcp_bridge.py` (новый), `deployer\health_check.py`,
> `deployer\scene_analysis.py`, `deployer\__init__.py`, `main.pyw`, память (`backlog.md`,
> `backlog_arch.md`, `changelog.md`, `project-map.md`, `project-map_arch.md`,
> `requirements-audit.md`), `_exchange\report.md`; `test\` (вне git, удалено).
> `APP_VERSION` 1.0 не менялась, релиз не трогался, Max не закрывался.

## 0. Pre-flight

Трассировка (до правок): `deployer\installers.py:296–343` `_py_macro_name`/`_write_py_macro_wrapper`,
`:411–520` `PyInstallerFile`, `:933` `install_file`, `:56–83` `Target.from_dict`;
`deployer\health_check.py:163–189` `CheckContext`, `:300–321` `build_context`, `:426–452`
`check_item`, `:485–503` `format_report`; `deployer\scene_analysis.py:182–225` `SceneAnalysisResult`,
`:274–338` `build_probe_script`, `:349–382` `parse_probe_output`, `:609–650` `match_missing`,
`:735–844` `analyze_scene`; `main.pyw:784–806` `SceneAnalysisWorker`, `:1485–1517`
`start_scene_analysis`/`on_scene_analysis_finished`, `:1533–1619` проверка работоспособности.
Мост: `maxmcp\bridge.py` (построчный JSON), `config.py` (`127.0.0.1:8765`), `wire.py` (`\u00XX` =
ANSI); в Max — `…\ENU\scripts\3dsmax-mcp\mcp_*.ms`. Живьём: `bridge_status` — Max 2024, 26.1 ENU,
`handlerCount 373`; `execute_maxscript` → `{success,result,output}`; `list_max_classes`
(`vray` → 10 классов); `getAllPluginFiles` в Max 2024 нет, `macros.list()` печатает в Listener и
возвращает `OK`.

Варианты: **клиент моста** — A) свой TCP-клиент `deployer\mcp_bridge.py` (stdlib) — **выбран**;
B) MCP-сервер `python -m maxmcp` как stdio-прокси (лишний процесс/зависимость); C) брать
`maxmcp.bridge.MaxBridge` (внешний пакет, в `.exe` не попадёт). **Health check** — A) через мост
`bridge_status` + `list_max_classes` (плагин: класс найден → «загружен»), иначе прежний лог —
**выбран**. **Анализ сцены** — A) через мост разбираем **уже открытую** сцену (тот же файл), иначе
`3dsmaxbatch` (fallback) — **выбран**; B) грузить сцену в чужой Max — нельзя.

## 1. Что изменено

* `deployer\mcp_bridge.py` (новый, 322 стр.) — клиент моста `3dsmax-mcp`: `probe`/`call`/
  `execute_maxscript`/`maxscript_output`/`list_max_classes`/`does_class_exist`/`list_scene_classes`/
  `bridge_commands`, `BridgeInfo`/`label`/`scene_file`, `to_wire`/`from_wire`, `BridgeError`/
  `BridgeUnavailable`; stdlib, без Qt.
* `deployer\health_check.py`: `CheckContext.bridge`/`bridge_cache`/`bridge_available`/`bridge_label`;
  `build_context(..., bridge=None)` (`bridge=False` — не спрашивать); `class_keywords` +
  `_bridge_classes` + `bridge_check` (плагины/пакеты по классам Max, `bridge_check` в `check_item`);
  строка моста в `format_report`.
* `deployer\scene_analysis.py`: `BRIDGE_SOURCE`, `build_open_scene_probe`, `_norm_scene_path`,
  `_bridge_kwargs`, `probe_open_scene_via_bridge`, `analyze_open_scene_via_bridge`;
  `analyze_scene(..., bridge=None)` — мост первым, `3dsmaxbatch` — fallback.
* `deployer\__init__.py` — описание `mcp_bridge`; `main.pyw` — `bridge_label` в строке статуса
  проверки, подсказка про мост в ожидании анализа сцены.
* Память: `backlog.md` (B33 закрыта → `backlog_arch.md`; B34 — идея; §27), `changelog.md` (§27),
  `project-map.md` (14 модулей, `mcp_bridge.py`, §27; §4/§10 → `project-map_arch.md`),
  `requirements-audit.md` §5.27.

## 2. Почему так

* **B33 живьём.** Тестовый `b33probe27.py` установлен `install_file` → `ENU\scripts\b33probe27.py`
  и `ENU\usermacros\b33probe27_py.mcr`; без UAC в `Program Files\Autodesk\3ds Max 2024\scripts` —
  `PermissionError`, поэтому цель — пользовательская `scripts` (`target.scripts_user`). Через мост:
  `fileIn` .mcr → OK (UTF-8 с кириллицей читается), `macros.run "AutoDeploy" "b33probe27_py"` →
  Python-скрипт записал маркер («python.ExecuteFile OK») — **`python.ExecuteFile` в Max 2024
  работает, правок в `PyInstallerFile` не потребовалось**. Путь с кириллицей/пробелами — работает
  (в Listener кириллица `?` — кодировка Listener).
* **Почему свой клиент.** MCP-сервер — stdio-прослойка для Cline; мост в Max — обычный TCP-сервер,
  запрос `{"id","method","params","lang"}` строкой JSON, ответ `{"id","ok","result"}`; ходим прямо
  в него: без внешних пакетов и дочерних процессов.
* **Почему классы, а не «плагины».** MAXScript 2024 не отдаёт список файлов плагинов
  (`getAllPluginFiles` нет), а `macros.list()` только печатает; зато `list_max_classes` даёт классы,
  которые видит Max. Совпадение — только по началу класса (`vray2024.dlt` → `VRayMtl`), общие слова
  (`scene`, `material`, …) отброшены: «Scene Converter» ≠ «загружен» из-за класса `Scene`
  (проверено на живом Max: CivilView распознан, Scene Converter — нет).
* **Почему не грузим сцену в Max.** «Анализ сцены» разбирает сцену через мост, только если она уже
  открыта (сравнение путей) — чужую сессию не ломаем; иначе прежний `3dsmaxbatch`.
* **Лимиты:** `project-map.md` перерос 12 КБ → строки §4 и пункты §10 дословно в
  `project-map_arch.md`; `backlog.md` 7,8 КБ, `changelog.md` 10,5 КБ.

## 3. Как проверено

* `test\_check27.py` (удалён) — **82/82**: `FakeBridge` (мини-сервер на свободном порту, тот же
  JSON-протокол) — протокол/ошибки/мёртвый порт; `health_check` — плагин через мост «загружен»
  (класс `VRayMtl`), без моста — лог, скрипт — «визуальная», «Scene»/«ChaosScatterObject» — не
  совпадение; `scene_analysis` — через мост (`nodes 7`, 1 плагин, источник «мост»), другая
  сцена/bridge=False/нет моста → fallback (`no_batch`); `.py/.ms` install+uninstall; живой мост
  (probe, `2+2=4`, 373 команды, `list_max_classes`); UI offscreen — 6 вкладок, статус с мостом,
  «загружен»/«визуальная», анализ сцены, журнал.
* Живьём: `test\_b33_live.py` + `test\_b33_cyr.py` (удалены) — см. §2; реальные 17 пакетов с
  живым мостом — 1.05 с, CivilView распознан.
* Уборка: тестовые `test\_*.py`, `test\sdm27_*`, `%TEMP%\*27*` удалены; `test\` — как был; `old\`
  не трогался; `__pycache__` не создавался (`-B`).

## 4. Ручная проверка

1. `py -3 main.pyw` → вкладка «Проверка работоспособности»: отметить пакет/плагин → «Проверить» →
   в статусе «мост 3dsmax-mcp: доступен (3ds Max 2024 ENU, объектов: N)», у плагина — «загружен:
   плагин виден в 3ds Max: класс «…» (мост 3dsmax-mcp)». Закрыть Max → «мост недоступен», статусы
   как раньше (лог / «файлы на месте»).
2. «Анализ сцены»: открыть сцену в Max → выбрать тот же `.max` → результат сразу, в журнале
   «Источник: мост 3dsmax-mcp (сцена открыта в 3ds Max)»; выбрать другую сцену → `3dsmaxbatch`.
3. B33 на повторе: установить `.py` (с правами администратора) → `usermacros\<имя>_py.mcr`;
   перезапустить Max → Customize → категория `AutoDeploy` → макрос `<имя>_py` запускает скрипт.

## 5. Не делалось / осталось

* Список макросов/скриптов через мост не проверяется (`macros.list()` — только печать) → B34.
* B33 проверена в Max 2024; Max 2014 (нет Python-хоста — сообщение из `catch`) и 2022 живьём не
  прогонялись.
* `APP_VERSION` 1.0 не менялась; рекомендаций нет. `.exe` не пересобирались (не просили).

---RETURN---
STATUS: ok
CHANGED_FILES: deployer/mcp_bridge.py (новый), deployer/health_check.py, deployer/scene_analysis.py, deployer/__init__.py, main.pyw, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/requirements-audit.md, _exchange/report.md
VALIDATION: test/_check27.py — 82/82 (FakeBridge, health_check/сцена с мостом и fallback, installers, живой мост, UI offscreen); B33 живьём в Max 2024 через мост: .py → scripts + usermacros/b33probe27_py.mcr, fileIn + macros.run "AutoDeploy" → python.ExecuteFile выполнил скрипт, путь с кириллицей работает; temp/test-файлы удалены
NEXT_ACTION: Проверить вкладки «Проверка работоспособности» и «Анализ сцены» при запущенном Max (мост доступен) и при закрытом (fallback).
---END---

