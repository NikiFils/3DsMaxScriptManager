# Отчёт §31 — B35 (полный список макросов через мост), B36 (CI на GitHub), `.exe`, релиз `v1.0`

> **Scope Warning:** > 5 файлов: `deployer\mcp_bridge.py`, `.github\workflows\ci.yml`, `README.md`,
> память (6 файлов), `_exchange\report.md`; `OUT\*.exe` (не в git). `APP_VERSION` 1.0 не менялась;
> Max 2024 с мостом не закрывался/не ломался (только чтение: `bridge_status`, `execute_maxscript`
> readOnly, `macros.list()`); `old\`, существующие файлы `test\`, `screenshots\`, `GitHub\`,
> `стартовый пакет` не менялись; `_exchange\task.md` не перезаписывался.

## 0. Pre-flight

Трассировка: `deployer\mcp_bridge.py` — `list_macros` (`:414`→ теперь `:496`), `parse_macros`,
`MACRO_LIST_CODE/MACRO_LIST_TIMEOUT`; `deployer\health_check.py:560–638` (`_bridge_macros`,
`bridge_macro_check`); `.github\workflows\ci.yml` (шаг `imports`, windows-latest);
Max-side моста `mcp_system.ms` (`mcpH_execute_maxscript`: `openLog` → «`outText.count > 32768` →
`substring` + `...(truncated)`», `mcpH_read_text_file`: `maxChars` 200000). Живой мост
(`bridge_status`): Max 2024 26.1 ENU, 373 команды. GitHub: `gh run list` — оба прогона §30+§28
`failure`; `gh run view --json jobs/log-failed` — `syntax` success, `imports` failure
(`UnicodeEncodeError` cp1252 на `print(f"Импортировано модулей: …")`).

**B35 — варианты:** A) `execute_maxscript` (как §29) — жёсткий лимит 32768 симв. (реальный вывод
`macros.list()` — 296 214 Б / 1946 макросов, доходит ~221 строка); B) параметры/пагинация
`macros.list()` — их нет (`macros`: new/load/run/list/edit; `list()` вернул `OkClass` и печать);
C) `execute_python`/`list_max_classes` — не про макросы; **D) дамп в файл** (`openLog` +
`macros.list()` + `flushLog`/`closeLog`, чтение файла локально) — **выбран**; E) чтение Listener
через .NET/Win32 — хрупко; F) скан папок — не «виден в Max»; G) `read_text_file` моста
(`maxChars` 200000) — не нужен (файл локальный). **B36:** сначала посмотреть лог (`gh run view`),
потом минимальный фикс.

## 1. Что изменено

* `deployer\mcp_bridge.py`: `from pathlib import Path`; §31-блок `MACRO_DUMP_NAME`,
  `MACRO_DUMP_CODE` (MAXScript: `(getDir #temp) + "\\sdm_macros_dump.txt"`, `deleteFile` до,
  `openLog p mode:"w" outputOnly:true`, `macros.list()`, `flushLog`, `closeLog`, `doesFileExist`,
  вернуть путь); `_dump_path_from_result`, `_read_dump` (UTF-8 → ANSI → replace, файл удаляется),
  `_list_macros_via_dump`; `list_macros` — сначала дамп (`truncated=False`), иначе прежний путь
  `MACRO_LIST_CODE` по `output`; модульный docstring (B35).
* `.github\workflows\ci.yml`: `env: PYTHONIOENCODING: utf-8`; в оба питон-шага —
  `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`.
* `README.md`: мост — полный список макросов через файл-дамп, fallback. Память: `changelog.md`
  (§31), `backlog.md` + `backlog_arch.md` (B35/B36 закрыты, строки дословно), `project-map.md` +
  `project-map_arch.md` (§31, п.17 §30 → архив), `requirements-audit.md` §5.31.

## 2. Почему так

* **B35.** `openLog … outputOnly:true` перенаправляет вывод Listener в файл, `macros.list()` пишет
  туда целиком; файл лежит на этой же машине → Python читает напрямую, лимит моста не участвует,
  файл удаляется. Пометки `truncated` больше нет при дампе; не вышло (файл не открылся/пуст) —
  честный fallback на прежний `output` с `truncated=True`, поведение не сломано.
  `health_check.bridge_macro_check` не менялся: найден → «загружен (виден в 3ds Max)», не найден →
  прежняя логика (лог/визуальная).
* **B36.** Красный CI — не импорт ядра (16/16), а кодировка stdout windows-раннера (cp1252):
  кириллица в `print()` роняла шаг всегда. Фикс минимальный: `PYTHONIOENCODING: utf-8` +
  `reconfigure` в самих скриптах; состав шагов/тестов не менялся.

## 3. Как проверено

`test\_check31.py` (удалён) — **35/35**: юнит B35 (код дампа: `openLog outputOnly`, `macros.list()`,
`flushLog`/`closeLog`, `getDir #temp`; разбор пути из `resultText`/`result`; полный список 1200
строк, `truncated=False`, файл удалён; fallback ×3 — пустой путь/нет файла/пустой файл;
`BridgeUnavailable` пробрасывается; ошибка MAXScript → `error` в `MacroList`); **живой мост**:
`list_macros()` — 1946 макросов (1924 имени), `truncated=False`, дамп удалён, прежний путь — 221
строка (`truncated=True`); **CI**: `PYTHONIOENCODING` в `ci.yml`, `reconfigure` в 2 шагах, YAML
(jobs = imports, syntax), оба шага под `PYTHONIOENCODING=cp1252` — rc 0 («Импортировано модулей:
16 из 16»), без `reconfigure` — `UnicodeEncodeError` (причина подтверждена).
**CI на GitHub:** было — `failure` (50239261754 e9f67ed, 50239764182 f039b02; `imports` — cp1252);
после push §31 — **run 50242446138 (2d2ab18) — `success`**: оба задания зелёные (`Синтаксис (ast)` +
`Импорт ядра (без Qt)`, шаг «Импорт app_meta и модулей deployer» — success; 18.12.2026 06:44–06:45Z).
**Сборка:** `py -3 build_exe.py --no-pause` → `OUT\3Ds_Max_Script_Manager.exe` **48 631 622 Б**
(SHA-256 `89757b49f3987ede528d13b7f59dd2b5facf85eeffa9cd7504508c66486a9b11`),
`OUT\3DSM_Launcher.exe` **13 186 181 Б** (SHA-256 `8209e35700298b9ef027e394dbb3a8e86e1832a412addffc2c585ef85bfca4f9`);
`OUT\build.log` — `system_requirements.json`, `icon.ico`; `CArchiveReader`: JSON в корне архива,
в PYZ — `app_meta`, `deployer`, `deployer.mcp_bridge`, `PySide6`; `3DSM_Launcher.exe --version`
rc 0, `--check` rc 0 (Python 3.15.2, PySide6 6.12.1, psutil 7.2.2). `build\`, `__pycache__` удалены.
**Релиз `v1.0`:** `gh release upload v1.0 … --clobber` → `gh release view v1.0 --json`:
2 ассета, не draft, SHA-256 = digest; `.exe` в git не идут; `git status` чистый; `git push` — master.

## 4. Ручная проверка

1. При запущенном Max с мостом: «Проверка работоспособности» → макрос, лежащий в `usermacros`
   и загруженный в Max (в т.ч. из «хвоста» списка) → «загружен … макрос виден в 3ds Max».
2. В `%LOCALAPPDATA%\Autodesk\3dsMax\2024 - 64bit\ENU\temp\` после проверки нет `sdm_macros_dump.txt`.
3. GitHub → Actions → последний `CI`: оба задания зелёные.

## 5. Не делалось / осталось

* `health_check` по-прежнему трактует «не нашли в списке макросов» как «нужна визуальная проверка» —
  при полном списке это достоверно, но смена статусов запрещена задачей (поведение не менял).
* Запись дампа в `getDir #temp` Max: если каталог недоступен для записи — сработает fallback
  (обрезанный `output`), ничего не падает.
* B04 (уборка `old\`) — идея; других открытых долгов нет; `APP_VERSION 1.0` не менялась.

---RETURN---
STATUS: ok
CHANGED_FILES: deployer/mcp_bridge.py, .github/workflows/ci.yml, README.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/requirements-audit.md, _exchange/report.md (OUT/*.exe — не в git)
VALIDATION: test/_check31.py — 35/35 (B35 юнит + живой мост: 1946 макросов, truncated=False, дамп удалён, старый путь 221 строка; B36: ci.yml, эмуляция шагов под cp1252 — rc 0, без reconfigure — UnicodeEncodeError); CI после push — run 50242446138 success (оба задания зелёные); OUT/3Ds_Max_Script_Manager.exe 48 631 622 Б, OUT/3DSM_Launcher.exe 13 186 181 Б; build.log (json+icon), PYZ (app_meta/deployer.mcp_bridge/PySide6), лаунчер --version/--check rc 0; gh release v1.0 — 2 ассета, не draft, SHA-256 = digest; build/ и __pycache__ удалены; git status чистый
NEXT_ACTION: GitHub → Actions → CI: убедиться, что оба задания зелёные (run после push §31).
---END---
