# История изменений (Changelog)

> Рабочая копия шаблона `_Starter-kit\memory-bank\changelog_template.md`.
>
> **Лимит файла — 12 КБ.** Перерос: старые записи дословно переносятся в
> `changelog_arch.md` (затем `changelog_arch2.md`), и только после этого живой
> файл сокращается. Архив не правится — только пополняется.

## Формат записи

    ## ДД.ММ.ГГГГ — <короткое название задачи>
    * <что сделано, по пунктам>
    * <какие файлы созданы или изменены>
    * <что и как проверено>

## Записи

## 17.12.2026 — §13: оценка системы под 3ds Max и под сцену (B20 закрыта)

* **Аудит источников железа (только чтение).** (A) только `platform`/`psutil` — без GPU → отказ;
  (B) WMI `Win32_VideoController` через PowerShell → медленно и внешний процесс; (C) **реестр
  Windows (`winreg`, stdlib) + `psutil` + `platform`** — **выбран**; (D) DXGI через `ctypes` →
  сложный COM. Марка CPU — `ProcessorNameString`; видеокарты —
  `…\Control\Class\{4d36e968-…}\000N`: `DriverDesc` + `HardwareInformation.qwMemorySize` (старый
  `MemorySize` — REG_DWORD, у ≥ 2 ГБ переполнен — не используется). Виртуальные адаптеры (RDP,
  зеркала, Basic Display, VMware/Parsec/AnyDesk/Citrix…) отсеиваются по имени; дубли схлопываются.
* **Факт на машине (17.12.2026):** Windows 10 (10.0.19045) 64-bit, Intel Core i7-14700KF
  (20 ядер / 28 потоков), RAM 63.8 ГБ, NVIDIA GeForce RTX 4080 SUPER 16.0 ГБ VRAM (+ 4 виртуальных
  адаптера — отсеяны), диски C: 573.5/953.2 ГБ, D: 174.9/465.8, E: 432.3/1862.9.
* `system_requirements.json` (новый, schema 1): требования Autodesk для 2014, 2021, 2022, 2023,
  2024 — ОС (сборка), RAM/рекомендуемая, CPU-порог (пометка `cores_evidence: "оценка"` — Autodesk
  число ядер не задаёт), GPU/VRAM/DirectX, диск; у каждой версии `source` и `evidence:
  документация`; общая пометка `checked_note` — онлайн-сверка не выполнена (autodesk.com 403,
  web.archive.org 429). Версии 2020 и 2025+ не добавлялись — «нет данных», без выдумок.
* `system_estimate.py` (новый, 963 стр., без Qt): `SystemInfo`/`GpuInfo`/`DiskInfo`,
  `collect_system` (подмены `gpu_entries`/`disks`/`memory`), `is_virtual_gpu`, `read_gpu_registry`,
  `gpus_from_entries`, `load_requirements`/`available_versions`/`requirements_for`,
  `estimate_for_max(version)` → `SystemEstimate` (потянет / на пределе / не потянет / нет данных;
  детали по ОС, RAM, CPU, GPU, диску «что / требуется / есть / оценка / примечание»; понимает `26.0`),
  `estimate_for_scene(scene_info)` → `SceneEstimate` (класс нагрузки по узлам 20 000/150 000 и
  тяжёлым подсистемам в именах классов; ориентир RAM 8/16/32 ГБ; нет анализа/ошибка/пустая сцена →
  «недостаточно данных»), `heavy_subsystems`, `format_system_estimate`, `format_scene_estimate`;
  оговорка «оценка, не гарантия» (`DISCLAIMER`) в каждом результате.
* `main.pyw` (1413 → 1582 стр.): пятая вкладка «🖥 Оценка системы» — строка железа, «🎯 Версия
  3ds Max» (установленные + справочник, подписи «(установлена)»/«(справочник)»), «🔄 Обновить
  железо» (`refresh_system_estimate`), «🧮 Оценить систему» (`run_system_estimate`, пересчёт при
  смене версии), вердикт и таблица 5 колонок «Параметр / Требуется / Есть / Оценка / Примечание»,
  блок «🎬 Оценка сцены» (`run_scene_estimate`, автообновление после анализа сцены), оговорка
  «оценка, не гарантия»; прежние 4 вкладки не менялись; справка — новый раздел.
* **Вердикты на машине Заказчика:** 2024 — потянет, 2022 — потянет, 2014 — потянет; 2020 — нет
  данных (версии нет в справочнике).
* Проверено: headless `test\_check13.py` — **145/145** (справочник, GPU-разбор, `collect_system`
  реальный и с подменами, вердикты ok/tight/low/unknown по каждому параметру, нет версии → «нет
  данных», оценки сцены: нет анализа / ошибка / timeout / пустая / лёгкая / средняя / тяжёлая /
  RAM 0 / недостающие плагины, отчёты, справочник не изменён, Qt не импортирован); smoke UI
  offscreen `test\_smoke13.py` — **48/48** (5 вкладок, список версий, реальное железо, сценарии
  «потянет/на пределе/не потянет/нет данных», «Обновить железо», автооценка сцены после анализа,
  справка и «О программе», `APP_VERSION` = 1.0). Временные файлы удалены.
* Память: `requirements-audit.md` §5.15 + §2 (треб. 7 — закрыто); `backlog.md` — B20 закрыта
  (дословно в `backlog_arch.md`); `changelog_arch.md` — +§11 (дословно, лимит 12 КБ);
  `project-map.md` — `system_estimate.py`, `system_requirements.json`, вкладка, проверки.
  Git: коммит §13; `old\`, `test\` в коммит не попали; `git status` чистый.

## 17.12.2026 — §12: анализ сцены .max (3dsmaxbatch.exe) и вкладка «Проверка работоспособности» (B18 закрыта)

* **Аудит анализа сцены (варианты).** (A) офлайн-разбор `.max` — OLE-контейнер, имён DLL и
  таблицы «class ID ↔ плагин» в разбираемом виде нет, знает только Max → отказ; (B) парсинг
  лога Max после ручного открытия сцены — «до» не проверить, лога недостаточно; (C) **вызов
  `3dsmaxbatch.exe`** с MAXScript-зондом — **выбран**; (D) `3dsmaxcmd.exe` — утилита рендера,
  риск рендера → отказ. Зонд: `loadMaxFile … quiet:true`, затем
  `SceneMissingPlugIns.GetMissingPlugInCount()/GetMissingPlugInFileName()/…` (тот же API, что
  у стокового `Macro_MissingPlugInEntitiesExplorer.mcr`; имена найдены в `3dsmax.exe`), сцена
  **не сохраняется**.
* **Факт на машине (17.12.2026):** `3dsmaxbatch.exe` есть у Max 2022 и 2024 (у 2014 нет —
  с 2018.4); `-help` — код 0 (ключи `-log`, `-listenerlog`, `-v`, `-dm`, `-mxsString`);
  лаунчер запускает `3dsmax.exe -batch` (снимать надо дерево процессов). Живой запуск:
  2022 — 7 с, `License Error … ADLSDK_STATUS_LICENSE_NOT_CHECKED_OUT`, код −8; 2024 — висит
  после `License tampering checks passed` («Not logged in»), снят по таймауту, сирот нет.
* `scene_analysis.py` (новый, 882 стр., без Qt): `build_probe_script`, `parse_probe_output`
  (`SDM_*`), `batch_command`, `run_probe` (таймаут, stdout в `sdm_probe_console.txt`, снятие
  дерева), `name_tokens`/`match_missing` (вердикты: не хватает / файл есть, не загружен /
  другая версия Max / стоит, но не загружен), `installed_patches`, `resolve_max`,
  `analyze_scene` (статусы ok/load_failed/no_scene/no_max/no_batch/timeout/error, без
  исключений), `_license_note`, `format_report`.
* `health_check.py` (новый, 408 стр., без Qt): `CheckItem`/`CheckContext`/`CheckResult`,
  `max_processes` (`-batch` не считается), `max_log_candidates`/`latest_max_log` (лог Max —
  `…\3dsMax\<версия> - 64bit\<язык>\Network\Max.log`), `build_context`, `collect_items`
  (реестр + `inventory.scan_installed`), `check_item`/`check_items` (загружен / не видно /
  файлы на месте / нужна визуальная проверка / файлы не найдены), `summary_line`,
  `format_report`.
* `main.pyw` (1143 → 1413 стр.): вкладки «🎬 Анализ сцены» (выбор `.max`, «Сравнивать с
  установленным», «Проверить сцену» → `SceneAnalysisWorker(QThread)`, таблица 5 колонок,
  сводка, отчёт в журнал) и «🩺 Проверка работоспособности» (подсказка «Запустите 3ds Max…»,
  таблица 7 колонок с флажками, «Выбрать все»/«Снять выбор»/«Обновить список»/«Проверить
  отмеченные», статус-строка Max/лог); справка — два новых раздела.
* Проверено: headless `test\_check12.py` — **123/123**; smoke UI offscreen `test\_smoke12.py` —
  **54/54** (4 вкладки, воркер, compare=False, таймаут, флажки, Max запущен/не запущен,
  справка, `APP_VERSION` = 1.0). Живой прогон: 2022 — ошибка лицензии за 7 с, 2024 — таймаут
  26.7 с, процессов-сирот нет. Временные файлы удалены.
* Память: `requirements-audit.md` §5.14 + §2 (треб. 5 — закрыто); `backlog.md` — B18 закрыта
  (дословно в `backlog_arch.md`); `changelog_arch.md` — +§10 (дословно, лимит 12 КБ);
  `project-map.md` — `scene_analysis.py`, `health_check.py`, вкладки. Git: коммит §12;
  `old\`, `test\` в коммит не попали; `git status` чистый.

> В `changelog_arch.md` перенесены дословно: «17.12.2026 — §11: окружение 3ds Max —
> рендеры, плагины, мосты, софт, патчи (B19 закрыта)» (§13 — лимит 12 КБ);
> «16.12.2026 — §7: контракт `Installer`,
> перенос обработчиков, B22 и B24» и «16.12.2026 — §6: детект всех версий 3ds Max,
> «Закрыть», единый термин «скрипты», аудит `main.pyw`» (§9 — лимит 12 КБ);
> «16.12.2026 — §8: полное удаление, реестр (paths/origin, атомарность), скан (B17),
> техпроверка» (§10 — лимит 12 КБ); «16.12.2026 — §9: `.dlu/.dlt/.flt` и пакеты
> `ApplicationPlugins`, совместимость, drag-and-drop, B15 закрыта» и «17.12.2026 — §14:
> второй экземпляр, логи без усечения + ротация, B25, B26» (§11 — лимит 12 КБ);
> «17.12.2026 — §10: универсальный детект версий 3ds Max (B16 закрыта)» (§12 — лимит 12 КБ).
