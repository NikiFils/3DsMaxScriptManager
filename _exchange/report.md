# Отчёт §29 — лаунчер: мост + «Установить мост»; подсказки (отключаемые); B34; CI; растягиваемые колонки

> **Scope Warning:** > 5 файлов: `deployer\ui_settings.py` (новый), `deployer\mcp_bridge.py`,
> `deployer\health_check.py`, `deployer\__init__.py`, `main.pyw`, `launcher.pyw`,
> `.github\workflows\ci.yml` (новый), `README.md`, память (6 файлов), `_exchange\report.md`;
> `test\` (вне git, удалено). `APP_VERSION` 1.0 не менялась, релиз не трогался, Max 2024 не
> закрывался, реальная установка моста не запускалась.

## 0. Pre-flight

Трассировка: `launcher.pyw` — `LauncherWindow` (шапка/кнопки/`set_busy`/`poll`), `run_pip`
(образец подпроцесса с логом), `data_dir`/`log_line`; `main.pyw:833–1427` `setup_ui` (6 таблиц
`Stretch`), `closeEvent`; `deployer\mcp_bridge.py:254` `execute_maxscript`/`maxscript_output`;
`deployer\health_check.py:491–584` `bridge_check`/`check_item` (`BRIDGE_KINDS`, `VISUAL_KINDS`);
типы реестра `script|macro|plugin|package|mzp`, `inventory.KIND_LABELS`. Живьём (мост, 373
команды, Max 2024 ENU): `macroScripts` в MAXScript нет, `macros.list()` печатает строки в
`output` моста и обрезается на ~32 КБ.

Варианты B34 (`requirements-audit.md` §5.29): A) `macros.list()` через `execute_maxscript` —
**выбран**; B) `macroScripts` — не существует; C) скан папок — не «виден в Max»; D) чтение
Listener — хрупко; E) команда моста (чужой репозиторий) — B35; F) `fileIn`/`macros.run` —
выполняет чужой код. Подсказки: галочка глушит `QEvent.ToolTip` фильтром на `QApplication` —
**выбран**. Мост в лаунчере — свой мини-клиент (stdlib) + официальный vino3dx `install.ps1`.

## 1. Что изменено

* `deployer\ui_settings.py` (новый) — `ui_settings.json` (`tooltips`, `columns`): `settings_path`/
  `load`/`save`, `tooltips_enabled`/`set_tooltips`, `column_widths`/`set_column_widths`.
* `deployer\mcp_bridge.py`: `parse_macros`/`list_macros` (`MACRO_LIST_CODE`, `MacroInfo`,
  `MacroList` с `truncated`/`find`).
* `deployer\health_check.py`: `MACRO_KINDS`, `_bridge_macros`, `_macro_keys`, `bridge_macro_check`;
  вызов в `check_item` после `bridge_check` (нашли → «загружен» + «макрос виден в 3ds Max»).
* `main.pyw`: `TooltipFilter`, `TAB_TOOLTIPS`, `DEFAULT_COLUMN_WIDTHS`, `ColumnKeeper`,
  `configure_table_columns`; галочка «Показывать подсказки» слева от About/Help; 6 таблиц →
  `_column_keepers[...]`; `on_tooltips_toggled`; подсказки на ~25 виджетов; `closeEvent`; справка.
* `launcher.pyw`: `BridgeState`/`probe_bridge`/`bridge_installed`/`max_running`/
  `bridge_install_command`/`run_bridge_install`; `WidgetTooltip`; строка-статус моста + кнопка
  «Установить мост»; галочка подсказок; ширины `Treeview`; `start_bridge_install`/`poll`
  (`bridge_done`), `on_close`; справка.
* `.github\workflows\ci.yml` (новый) — `syntax` (ubuntu, `ast.parse`) и `imports` (windows-latest,
  `app_meta` + `deployer\`); без тестов/сборки/pip/секретов. `README.md` — CI, мост, подсказки, колонки.
* Память: `requirements-audit.md` §5.29; `backlog.md` (B34 → архив; новые B35/B36), `changelog.md`
  (§29), `project-map.md` (+ переносы §20–§27 в архивы дословно).

## 2. Почему так

* **Мост.** Лаунчер — stdlib + tkinter (в `.exe` нет `deployer\`), поэтому мини-клиент
  `bridge_status` на сокете; установка — официальный `install.ps1` vino3dx через PowerShell
  (`irm … | iex`), без `--client` — установщик сам находит Max и программы; `max_running()`
  (`tasklist`) → «Закройте 3ds Max»; вывод в журнал и `launcher.log`; после — «перезапустите Max».
* **B34.** `macros.list()` — единственный рабочий способ в Max 2024; вывод — из `output` моста;
  обрезанный хвост отбрасывается, `truncated` → «не нашли» не доказательство. Матчинг: путь
  файла-источника → имя → `<основа>_py` (`.py`-обёртка). Без моста/совпадения — как раньше.
* **Подсказки.** Фильтр съедает только `QEvent.ToolTip` — тексты/вёрстка/строки таблиц целы;
  настройка — один `ui_settings.json` для программы и лаунчера.
* **Колонки.** `Interactive` + `stretchLastSection` + сохранение (400 мс/закрытие); прокрутка
  по пикселям (§20) не тронута.

## 3. Как проверено

`test\_check29.py` (удалён) — **130/130**: `ui_settings`; `parse_macros`/`list_macros` + `FakeBridge`
(и мёртвый порт); B34 `health_check` (макрос по файлу/имени, `.py` → `_py`, без совпадения —
«визуальная», плагин — по классам, без моста — прежнее, кэш `__macros__`); CI (YAML, 2 задания,
встроенный Python компилируется, без тестов/сборки/секретов); лаунчер (`BridgeState` ×3,
`probe_bridge`, команда vino3dx без `--client`, `run_bridge_install` на безопасной команде, GUI:
статус/кнопка, предупреждение при запущенном Max → установка не начата, фоновый запуск с
подменённой командой → лог/«перезапустите Max», подсказки вкл/выкл, ширины, `refresh()`);
`main.pyw` offscreen (6 вкладок, галочка слева от About/Help, фильтр съедает `ToolTip`, 6 таблиц
`Interactive`+`stretchLastSection`+хранители+прокрутка, сохранение/применение ширин); регресс
`.ms` install/uninstall; живой мост Max 2024 — `list_macros()` отдал список. Временные файлы и
тест удалены.

## 4. Ручная проверка

1. `py -3 launcher.pyw` → «Мост 3dsmax-mcp: доступен (3ds Max 2024 ENU, объектов: N)»; «Установить
   мост» при запущенном Max → «Закройте 3ds Max»; после закрытия — подтверждение с командой,
   лог в журнале, «перезапустите 3ds Max».
2. `py -3 main.pyw` → галочка «Показывать подсказки» левее About/Help: навести мышь на
   кнопку/таблицу/вкладку — подсказка; снять — не всплывает; перезапуск — помнит.
3. Потянуть границу колонки в таблице → перезапуск → ширина та же.
4. «Проверка работоспособности» при Max с мостом: макрос из `usermacros` → «загружен: макрос
   виден в 3ds Max: «…» (…) (мост 3dsmax-mcp)».

## 5. Не делалось / осталось

* Реальная установка моста кнопкой не запускалась (запрет задачи) — проверить вручную (§4 п. 1).
* B35: `macros.list()` обрезается мостом (~32 КБ) — полный список только если vino3dx отдаст его сам.
* B36: CI на GitHub Actions не запускался (локально YAML/шаги проверены).
* `APP_VERSION` 1.0 не менялась; рекомендаций нет; `.exe` не пересобирались (не просили).

---RETURN---
STATUS: ok
CHANGED_FILES: deployer/ui_settings.py (новый), deployer/mcp_bridge.py, deployer/health_check.py, deployer/__init__.py, main.pyw, launcher.pyw, .github/workflows/ci.yml (новый), README.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/requirements-audit.md, _exchange/report.md
VALIDATION: test/_check29.py — 130/130 (ui_settings; parse_macros/list_macros + FakeBridge; B34 health_check с мостом/без; CI YAML + компиляция шагов; лаунчер — статус/кнопка/команда vino3dx/run_bridge_install/предупреждение о Max/лог/подсказки/ширины; main.pyw offscreen — 6 вкладок, TooltipFilter, 6 таблиц Interactive+stretch+сохранение ширин; регресс .ms install/uninstall; живой мост Max 2024 — list_macros); временные файлы удалены
NEXT_ACTION: Закрыть 3ds Max и нажать в лаунчере «Установить мост» — проверить реальную установку и строку «доступен» после перезапуска Max.
---END---
