# Отчёт §13 — Оценка системы под версию 3ds Max и под сцену (B20)

> **Scope Warning:** изменено/создано > 5 файлов — `system_estimate.py` (новый, 963 стр.),
> `system_requirements.json` (новый), `main.pyw` (1413 → 1582 стр.), `memory-bank/`
> (requirements-audit, backlog, backlog_arch, changelog, changelog_arch, project-map,
> project-map_arch), `_exchange/report.md`; тесты `test\_check13.py` / `test\_smoke13.py` — в
> `test\` (в коммит не идут). `old\` не тронут; `APP_VERSION` = 1.0 не менялся.

## 0. Pre-flight

Трассировка: `main.pyw:637-872` (`setup_ui`, `QTabWidget` — 4 вкладки), `load_versions`,
`on_scene_analysis_finished`, `scene_analysis.py:182-226` (`SceneAnalysisResult`: `nodes`,
`classes`, `missing`, `status`), `max_versions.internal_to_year`, `max_detect.detect_versions`.
Источники железа (факт машины, 17.12.2026): `psutil` (RAM 63.8 ГБ, 20 ядер / 28 потоков, диски
C/D/E), `platform` + `sys.getwindowsversion` (Windows 10, 19045), реестр `winreg` — марка CPU
(`ProcessorNameString` → Intel i7-14700KF) и GPU (`Control\Class\{4d36e968-…}`: `DriverDesc` +
`HardwareInformation.qwMemorySize` → RTX 4080 SUPER 16 ГБ; `MemorySize` переполнен; виртуальные
адаптеры RDP/DameWare/Basic Display отсеяны). Конфликты: окно уже с 4 вкладками → пятая вкладка
(существующие не трогал); `__init__` инициализирует вкладки по порядку →
`refresh_estimate_versions()` после `load_versions()`. Аудит (4 варианта): (A) только
`platform`/`psutil` — без GPU → отказ; (B) WMI через PowerShell — медленно, внешний процесс →
отказ; (C) **реестр Windows + `psutil` + `platform`** — **выбран** (stdlib, быстро, факт на
машине); (D) DXGI через `ctypes` — сложный COM → отказ.

## 1. Что изменено

| Файл | Что |
|---|---|
| `system_estimate.py` (новый, 963 стр., без Qt) | `SystemInfo`/`GpuInfo`/`DiskInfo`, `collect_system` (подмены `gpu_entries`/`disks`/`memory`), `is_virtual_gpu`, `read_gpu_registry`/`gpus_from_entries`, `load_requirements`/`available_versions`/`requirements_for`, `estimate_for_max` → `SystemEstimate` (ok/tight/low/unknown + `CheckDetail` по ОС/RAM/CPU/GPU/диску), `estimate_for_scene` → `SceneEstimate` (класс нагрузки по узлам 20 000/150 000 и тяжёлым подсистемам; ориентир RAM 8/16/32 ГБ; нет данных → «недостаточно данных»), `heavy_subsystems`, `format_system_estimate`/`format_scene_estimate`, `DISCLAIMER` («оценка, не гарантия») |
| `system_requirements.json` (новый) | справочник Autodesk: 2014, 2021, 2022, 2023, 2024 (ОС/сборка, RAM мин/рек, CPU-порог «оценка», GPU/VRAM/DirectX, диск), `source`, `evidence: документация`, `checked_note` (онлайн-сверка не выполнена: autodesk.com 403, web.archive.org 429); 2020/2025+ — нет данных, без выдумок |
| `main.pyw` | вкладка «🖥 Оценка системы»: строка железа, версия (установленные + справочник), «🔄 Обновить железо», «🧮 Оценить систему» (+ пересчёт при смене версии), вердикт, таблица 5 колонок «Параметр / Требуется / Есть / Оценка / Примечание», блок «🎬 Оценка сцены» (автообновление после анализа), оговорка; справка — раздел; 4 прежние вкладки не менялись |
| `memory-bank/` | `requirements-audit.md` §5.15 + §2 (треб. 7 — закрыто); `backlog.md` — B20 закрыта (дословно в `backlog_arch.md`); `changelog_arch.md` — +§11 (лимит 12 КБ); `changelog.md` — §13; `project-map.md`/`_arch` — новые файлы, вкладка, проверки |

## 2. Почему так

* **Реестр Windows для GPU** — без новых зависимостей (`winreg`), быстро и точно (RTX 4080 SUPER,
  16 ГБ из `qwMemorySize`); WMI/PowerShell — внешний процесс, DXGI — COM-маршалинг.
* **Виртуальные адаптеры отсеиваются:** RDP-сессия показывает 4 «видеокарты» (Remote Display,
  DameWare Mirror, Basic Display) — без фильтра VRAM была бы неверной.
* **Справочник — отдельный JSON с пометками:** требования — данные, а не код; у версии свой
  `source`, спорные поля — «оценка» (Autodesk число ядер не задаёт); 2020 и 2025+ не выдумывались —
  «нет данных». Онлайн-сверка недоступна (403/429) — это написано прямо в справочнике.
* **Оценка сцены — эвристика** по тому, что реально даёт `scene_analysis` (узлы, классы, недостающие
  плагины): класс нагрузки + ориентир RAM; нет анализа — «недостаточно данных». «Оценка, не
  гарантия» — в каждом результате и в UI.
* Только чтение; `APP_VERSION` = 1.0; `old\`/`test\` не в коммите.

## 3. Как проверено

* **Факт машины:** Windows 10 19045, i7-14700KF (20 ядер / 28 потоков), 63.8 ГБ RAM, RTX 4080 SUPER
  16 ГБ, C: 573.5/953.2 ГБ → **2024 — потянет, 2022 — потянет, 2014 — потянет**; 2020 — «нет
  данных» (версии нет в справочнике).
* headless `test\_check13.py` — **145/145** (справочник: файл/пометки/версии/битый путь/JSON/формат;
  GPU: `qwMemorySize` против переполненного DWORD, виртуальные адаптеры, дубли; `collect_system`
  реальный и с подменами; `estimate_for_max`: потянет/на пределе/не потянет по каждому параметру, нет
  версии → «нет данных», `26.0` → 2024, поле без чисел → «нет данных», пустые данные → unknown;
  `estimate_for_scene`: нет анализа / ошибка / timeout / пустая сцена / лёгкая / средняя / тяжёлая /
  RAM 0 / недостающие плагины; отчёты; справочник не изменён, Qt не импортирован).
* smoke UI offscreen `test\_smoke13.py` — **48/48** (5 вкладок, список версий, реальное железо,
  сценарии на подменённом железе, «нет данных» по 2020, «Обновить железо», автооценка сцены после
  анализа, справка, «О программе», `APP_VERSION` = 1.0).
* Регрессия: `test\_check12.py` — **123/123**; синтаксис `main.pyw`/`system_estimate.py` — OK.
  `test\_smoke12.py` ждёт 4 вкладки и не правился (правило `test\`) — актуальная проверка UI в
  `_smoke13.py`.
* Чек-лист интерфейса: «О программе»/«Справка» из меню (`F1`), версия из `app_meta.py`, строка
  версии не менялась. Лимиты: backlog 6.5 КБ, changelog 12.2 КБ, project-map 12.2 КБ (≤ 12 КБ =
  12 288 Б); архивы пополнены. Временные файлы удалены.

## 4. Ручная проверка

1. `py -3 main.pyw` → вкладка «🖥 Оценка системы» → «Версия 3ds Max» (2024/2022/2014 «(установлена)»)
   → «🧮 Оценить систему» → «Вердикт: потянет — все проверенные параметры в норме (оценка, не
   гарантия)» и таблица 5 строк; «🔄 Обновить железо» — перечитать.
2. Вкладка «🎬 Анализ сцены» → «Проверить сцену» (при пакетной лицензии) → на вкладке «Оценка
   системы» автоматически появится «🎬 Оценка сцены» (класс нагрузки, ориентир RAM, вердикт).
3. `py -3 -c "import system_estimate as se; print(se.estimate_for_max('2024').summary_line())"` →
   `3ds Max 2024: потянет — … (оценка, не гарантия)`.

## 5. Не делалось / осталось

* Онлайн-сверка требований Autodesk (403/429) — справочник помечен «по документации»; числа стоит
  выборочно сверить Заказчику при случае (правится один JSON).
* DirectX-версия GPU не проверяется; фактическое потребление RAM сценой не измеряется (эвристика по
  узлам/классам из анализа сцены).
* Версии 2020 и 2025+ в справочник не добавлялись (нет уверенных данных) → «нет данных».
* Скриншоты вкладки не делались (`screenshots\` пустая). B28 не трогалась.

---RETURN---
STATUS: ok
CHANGED_FILES: system_estimate.py (новый), system_requirements.json (новый), main.pyw, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md
VALIDATION: _check13.py 145/145; _smoke13.py 48/48; _check12.py 123/123; факт машины: 2024/2022/2014 — потянет, 2020 — нет данных; лимиты памяти соблюдены; временные файлы удалены
NEXT_ACTION: Заказчик открывает вкладку «🖥 Оценка системы» и при случае сверяет числа справочника system_requirements.json с документацией Autodesk (онлайн-сверка 17.12.2026 недоступна: 403/429)
---END---
