# Отчёт §32 — анализ сцены (MaxFind/мост, без `3dsmaxbatch`), фикс `AutoDeploy_Notification`, «Удаление» (сортировка/фильтры), памятка «где искать в Max», плашка

> **Scope Warning:** > 5 файлов: `deployer\scene_analysis.py`, `deployer\installers.py`,
> `deployer\inventory.py`, `main.pyw`, `README.md`, память (`changelog.md`, `changelog_arch.md`,
> `backlog.md`, `project-map.md`, `project-map_arch.md`, `requirements-audit.md`),
> `_exchange\report.md`. `APP_VERSION` 1.0 не менялась; `old\`, существующие файлы `test\`,
> `OUT\`, `screenshots\`, `GitHub\`, `стартовый пакет` не менялись; Max не запускался/не
> трогался (мост `127.0.0.1:8765` был недоступен); `_exchange\task.md` не перезаписывался.

## 0. Pre-flight

Трассировка до правок: `scene_analysis.py`: `BATCH_EXE_NAME` (:52), `run_probe`/`batch_command`/
`_kill_process_tree`/`_license_note` (:534–674), `analyze_scene` (:884), `_norm_scene_path` (:439),
`build_open_scene_probe` (:391); `main.pyw`: `_create_notification_script` (:643–668, `local
installedFiles` верхнего уровня → `Compile error: no local declarations at top level`),
`refresh_installed_table` (:1476), `delete_selected` (:1847, метаданные строки в `Qt.UserRole`);
`installers.py`: `_write_macro_wrapper` (:272, Category `AutoDeploy`). Факты (только чтение):
`MaxFind.exe` — «External MAX File Finder» 26.1.0.2270, окно-диалог (CLI/результата нет); в
`test\_сцена на тест\64995_16 cm Blister.max` есть «Used Plug-Ins» (44 DLL: 36 в Max 2024, 8 нет —
V-Ray ×6, `mrmaterialattribs.gup`, `quad chamfer.dlm`) и `Total: 31`.

**Варианты закрытого анализа:** A) запускать `MaxFind.exe` — GUI без CLI; B) `3dsmaxbatch.exe` —
запрещён; **C) логика MaxFind офлайн**: `MaxFind.exe` как признак + чтение «Used Plug-Ins» из
`.max` и сверка с `plugins`/`stdplugs` и сканом окружения — **выбран**; D) полный разбор OLE
(CFB, `DllDirectory`) — тяжело и хрупко.

## 1. Что изменено

* `deployer\scene_analysis.py`: `3dsmaxbatch`-путь убран целиком; `MAXFIND_EXE_NAME`,
  `MAXFIND_NOT_FOUND_MESSAGE`, `find_maxfind`, `MaxFileScan`, `scan_max_file` (ASCII+UTF‑16LE
  строки: имена плагинов, `Total`/`Objects`/`Faces`), `installed_plugin_files` (рекурсивно, до 3
  уровней), `match_required` (+ вердикт `present` «есть в Max»), `_decide_verdict`,
  `analyze_open_scene`, `bridge_scene_decision`, `same_scene_path`/`_norm_scene_path` (регистр,
  слэши, кириллица, `\\?\`, `realpath`, имя/хвост), статусы `no_maxfind`/`bridge_unavailable`/
  `no_open_scene`; зонд моста + `pluginManager.plugins()/classes()` (`SDM_PLUGIN_COUNT`/
  `SDM_CLASS_COUNT`); `format_report`/`summary` обновлены.
* `deployer\installers.py`: `where_to_find`, `macro_category`, `build_notification_script`,
  `write_notification`, `is_broken_notification`, `remove_broken_notifications`.
* `deployer\inventory.py`: `InstalledRow`, `installed_rows`, `filter_installed`, `sort_installed`,
  `installed_versions`, `installed_kinds`, `ORIGIN_*`.
* `main.pyw`: кнопка «🧿 Открытая сцена (мост)», диалог «сцена не та» (`ask_other_scene`:
  анализировать открытую / открыть в Max / открыть в MaxFind / офлайн / отмена), `_open_in_maxfind`,
  `_open_scene_in_max`, `SceneAnalysisWorker(open_scene=True)`, фильтры/сортировка «Удаления»
  (`del_origin`/`del_version`/`del_kind`/`del_sort`/`del_search`, `apply_installed_filters`),
  строка «🧭 … где искать в Max» в журнале и подсказка у строки «Отчёта установки», плашка через
  ядро, справка; `README.md` — строки «Анализ сцены»/«Удаление». Память: `changelog.md` (+архив),
  `backlog.md` (B37–B39), `project-map.md` (+архив), `requirements-audit.md` §5.32.

## 2. Почему так

* Закрытая сцена: `MaxFind.exe` — GUI, а `.max` сам хранит список «Used Plug-Ins»; офлайн-разбор
  даёт тот же ответ без запуска Max и без лицензии (проверено на реальной сцене: 36/44 в Max 2024).
  Нет Max/MaxFind → честное «MaxFind не найден — анализ сцены невозможен».
* Открытая сцена: зонд моста (`SceneMissingPlugIns`) + сводка `pluginManager` (в try/catch —
  если методы отличаются, сводка просто пустая); путь сравнивается нормализованно, «сцена не та» —
  диалог, а не молчаливый выбор.
* Плашка: весь код в блоке `( … )`, `local` внутри — `Compile error` ушёл; сломанные плашки
  прежних запусков удаляются при установке (`remove_broken_notifications`).
* «Удаление»: чистые функции в ядре (headless-тесты), метаданные строки в `Qt.UserRole` не
  менялись — выбор и удаление работают как раньше.
* Память: `project-map.md` был на пределе 12 КБ — блоки §31/§30 перенесены дословно в архив.

## 3. Как проверено

`test\_check32.py` (удалён) — **138/138**: офлайн-разбор (реальная сцена — 44 плагина/31 узел;
синтетика; подмена `MaxFind.exe`; 36 `present` + 8 «не хватает» на реальных папках Max 2024);
«MaxFind не найден»/нет Max; мост (подмена `execute_maxscript`): `SceneMissingPlugIns` +
`pluginManager`, `analyze_open_scene` (123/456), «сцена не та» → `other_scene` + fallback на
MaxFind, обрыв моста → fallback; нормализация пути ×6 (кириллица/регистр/слэши/`\\?\`/realpath/
имя); плашка (первая строка кода `(`, `local` не в нулевой колонке, скобки, текст «Customize →
Customize User Interface → Category AutoDeploy», самоудаление, старый формат распознан сломанным,
удаляется только сломанный); «Удаление» — фильтры/сортировка (ядро) + offscreen-таблица
(«показано: 2 из 3», поиск, дата, версия) + удаление отфильтрованной строки (верный `meta`);
памятка по типам (.ms/.mse/.py/.mcr/.dlu/.dlt/.flt/.dlo/.dlr/.gup/.dll/.mzp); регресс: 6 вкладок,
`.ms` install → `.mcr` Category AutoDeploy → `verify_install` → `uninstall_record`, справка,
`APP_VERSION` 1.0. CI-импорт ядра — 16/16. Временные файлы и тест удалены.

## 4. Ручная проверка

1. Вкладка «Анализ сцены» → «Выбрать .max» → «Проверить сцену»: таблица плагинов с вердиктами
   «есть в Max» / «не хватает», сводка «плагинов в сцене: N; не хватает: K».
2. Запустить Max с мостом и открыть сцену → «🧿 Открытая сцена (мост)» → плагинов/классов в отчёте;
   при другой открытой сцене «Проверить сцену» показывает диалог выбора.
3. Вкладка «Удаление»: фильтры/сортировка/поиск, счётчик «показано: N из M», «Удалить выбранное».
4. Установить `.ms` в Max → в журнале «🧭 … где искать в Max», при запуске Max — плашка без ошибки
   компиляции.

## 5. Не делалось / осталось

* Живой Max с мостом в этой задаче не проверялся (мост был недоступен): `pluginManager.plugins()/
  classes()` и `loadMaxFile … quiet:true` («Открыть выбранную в Max») — заведено B37.
* Старые тесты §12 (`test\_check12.py`, `_smoke12.py`) привязаны к удалённому `3dsmaxbatch`-пути —
  B38 (test\ — чтение, решает Заказчик).
* Пересборка `OUT\*.exe` и перезалив релиза `v1.0` — B39 (в §32 не делалось).
* `APP_VERSION 1.0` не менялась; лицензия не менялась.

---RETURN---
STATUS: ok
CHANGED_FILES: deployer/scene_analysis.py, deployer/installers.py, deployer/inventory.py, main.pyw, README.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/backlog.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/requirements-audit.md, _exchange/report.md
VALIDATION: test/_check32.py (удалён) — 138/138 (офлайн-разбор .max: реальная сцена 44 плагина/31 узел, MaxFind-подмена, «MaxFind не найден», мост-подмена SceneMissingPlugIns+pluginManager, «сцена не та»/fallback, нормализация пути ×6, плашка без top-level local + удаление сломанной, фильтры/сортировка «Удаления» в ядре и offscreen, удаление отфильтрованной строки, памятка по типам, регресс 6 вкладок/install-uninstall/справка/APP_VERSION 1.0); CI-импорт ядра 16/16; test/_check32.py и временные файлы удалены; git status — только изменённые файлы
NEXT_ACTION: Запустить Max 2024 с мостом и проверить «🧿 Открытая сцена (мост)» (плагинов/классов > 0) и «Проверить сцену» на реальной сцене (B37).
---END---
