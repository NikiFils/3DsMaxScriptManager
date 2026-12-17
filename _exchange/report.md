# Отчёт §11 — Окружение 3ds Max (B19)

> **Scope Warning:** изменено/создано > 5 файлов — `environment_scan.py` (новый), `main.pyw`,
> `memory-bank/` (requirements-audit, backlog, backlog_arch, changelog, changelog_arch,
> project-map, project-map_arch), `_exchange/report.md`. `old\`, `test\` — не тронуты.

## 0. Pre-flight

Трассировка: `inventory.py` (скан папок Max — **не** трогаем), `max_detect.py:217-218`
(`UNINSTALL_KEYS` — образец чтения Uninstall), `compat.py:147` (`read_manifest` —
`PackageContents.xml`), `main.pyw:559-673` (`setup_ui`, один QVBoxLayout), `main.pyw:541-558`
(`MainWindow.__init__`), `main.pyw:442-509` (`help_text`).
Конфликты: окно уже занято (очередь/отчёт/журнал/установленные) → таблица «Окружение» не
влезает без перестройки → вкладки; `main_layout` стал layout страницы «Скрипты» (прежние
виджеты — те же атрибуты, поведение не менялось).
Обоснование: скан окружения — отдельный от `inventory` (там скрипты в папках Max, здесь
сторонний софт); ловушки — «License Server» есть у BarTender (Seagull) и «MAX» — мессенджер в
`Program Files\MAX`; поэтому правила по вендору/продукту, а не по слову «max».
Варианты: (A) только реестр Uninstall; (B) только файловая система; (C) **гибрид: Uninstall +
известные папки вендоров + `ApplicationPlugins`**; (D) WMI `Win32_Product`/PowerShell.
**Выбран C**: версии продукта из реестра/манифеста + версии Max из папок (`V-Ray\3ds Max 2024`),
источник виден у каждого поля, источники подменяются в тестах; D отклонён (медленно, трогает MSI).

## 1. Что изменено

| Файл | Что |
|---|---|
| `environment_scan.py` (новый, 684 стр., без Qt) | `classify(text)` (вендор/тип/продукт или `None`) + `RULES` (патчи `SP5`/`Service Pack`/`Hotfix`/`Update N`; `BASE_MAX_RE` отсеивает саму Max; `max_years`), `EnvComponent` (`name/vendor/kind/versions/max_versions/paths/sources/display_names` + `kind_label/version/max_version/path/source`), `_Collector` (один продукт = одна строка), `read_uninstall_entries`, `VENDOR_DIRS`, `package_roots`, `scan_environment(entries, env, package_roots_override, vendor_dirs, log)`, `summary/summary_line`, `format_report`, `to_json`, `write_report` |
| `main.pyw` (1037 → 1143 стр.) | `QTabWidget`: «📦 Скрипты» (весь прежний UI) + «🌍 Окружение Max» (`ENV_COLUMNS`, `env_summary`, `env_table` 7 колонок, `btn_env_refresh`, `btn_env_export`, `refresh_environment_table`, `export_environment_report`); скан при старте; справка — раздел про вкладку |
| `memory-bank/` | `requirements-audit.md` §5.13 + §2 (треб. 6 — закрыто); `backlog.md` — B19 закрыта (дословно в `backlog_arch.md`); `changelog.md` — запись §11, §9 и §14 дословно в `changelog_arch.md`; `project-map.md` — `environment_scan.py`, вкладки (подробности §4 → `project-map_arch.md`) |

## 2. Почему так

* **Три источника, один продукт — одна строка.** Uninstall даёт версии, но не даёт версий Max;
  папки вендоров дают версии Max (`3ds Max 2024`), но не версии; `ApplicationPlugins` дают
  `AppVersion` + `SeriesMin/Max` из манифеста. Слияние по `(тип, продукт)` — иначе V-Ray был бы
  тремя строками; путь из `DisplayIcon\…\uninstall` отброшен (это не место установки).
* **Неизвестное не выдумываем.** 559 из 599 записей Uninstall — посторонний софт; в список
  попадает только сматчившееся правилами, исключение — незнакомый пакет из
  `ApplicationPlugins` (место заведомо относится к Max → тип «пакет»).
* **Вкладка, а не пункт меню.** Окно 1100×900 уже занято: очередь, отчёт, журнал, таблица
  установленных; вкладка не ломает сценарий установки и даёт таблице место.
* **Экспорт одной кнопкой** (`txt`/`json` по фильтру диалога) — для переноса на другой ПК и
  оценки чужого компьютера; ошибка записи → предупреждение + строка в «Журнал», не исключение.
* `APP_VERSION` не менялась (`1.0`); скан — только чтение (ни установок, ни изменений).

## 3. Как проверено

* Аудит машины Заказчика (чтение): Uninstall — 599 записей, 40 совпадений; `Program Files\
  Autodesk` — 2014/2022/2024 + Maya2024/Composite2014; `ApplicationPlugins` — 16 в ProgramData
  (манифесты читаются: MAXtoA_2024 5.6.2.0, VRay3dsMax2024 6.10.06, CivilView 1.2.0.0,
  Advanced Modeling 1.3.0.329, Retopology 1.3.0.935, Curlipse 1.0.33 × 11) + 1 в %APPDATA%.
* **Живой скан:** 28 компонентов — рендер 3 (V-Ray 4.10.02/6.10.06 — 2014/2022/2024, Chaos
  Vantage 2.7.0, MAXtoA 5.0.0.93 + 5.6.2.0), плагин 11 (Chaos Scatter, CivilView, Advanced
  Modeling, Retopology, Curlipse 2014–2024, Relink Bitmaps, nPower/PowerTranslators, Polygon
  Cruncher, ColorCorrect, Populate Data, Scene Converter), мост 7 (Chaos Cosmos, HDR Light
  Studio, Substance 3D for 3ds Max 2022, DirectConnect, Revit Interoperability, Inventor Server
  Engine, Interoperability Engine Manager), софт 5 (Chaos License Server, Unified Login,
  Backburner, Megarender, Substance 3D Painter), патч 2 (3ds Max 2014 SP5/SP6). Не попали:
  сама 3ds Max, Photoshop, Adobe Bridge, Maya, Cinema 4D, Composite, Material Library,
  Seagull License Server.
* headless `test\_check11.py` — **106/106**; smoke UI offscreen `test\_smoke11.py` — **58/58**
  (вкладки, 7 колонок, обновление, экспорт json/txt/без расширения/отмена/ошибка записи,
  справка и «О программе», прежние виджеты, установка `.ms` и реестр, `APP_VERSION` = 1.0).
  Временные файлы удалены.
* Чек-лист интерфейса: «О программе»/«Справка» открываются из меню (`F1`), версии — из
  `app_meta.py`, строка версии не менялась.
* Память: `backlog.md` 5.9 КБ (≤ 8), `changelog.md` 11.4 КБ (≤ 12), `project-map.md` 12.0 КБ (≤ 12).

## 4. Ручная проверка

1. `py -3 main.pyw` → UAC → окно; вкладка «🌍 Окружение Max»: 28 строк, сводка «Компонентов: 28
   (рендер: 3, плагин: 11, мост: 7, софт: 5, патч: 2)».
2. «🔄 Обновить окружение» — строка в «Журнале»; «💾 Экспорт отчёта» → `environment_report.txt`
   или `.json` (открыть: раздел «== РЕНДЕР», V-Ray/MAXtoA, «== ПАТЧ» SP5/SP6).
3. Вкладка «📦 Скрипты» — установка/удаление/таблицы как раньше.
4. `py -3 -c "import environment_scan as es; print(es.summary_line(es.scan_environment()))"`.

## 5. Не делалось / осталось

* Вендоры вне `RULES` (новый продукт = строка в таблице правил; чужой вендор из папки не
  показывается); версии продукта у папок без реестра/манифеста не определяются; «годы Max» из
  имени — эвристика (`PowerTranslators_2021` → 2021).
* Скриншоты вкладки в `screenshots\` не делались (папка пустая).
* B28 (`.dlo/.dlr/.dle/.dla/.gup`) и B27 (`.py` в Max) не трогались; B18, B20 — в очереди.

---RETURN---
STATUS: ok
CHANGED_FILES: environment_scan.py (новый), main.pyw, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md
VALIDATION: _check11.py 106/106; _smoke11.py 58/58; живой скан 28 компонентов; лимиты памяти соблюдены; временные файлы удалены
NEXT_ACTION: Заказчик проверяет вкладку «Окружение Max» живым запуском (`py -3 main.pyw`); при необходимости новых вендоров — строка в `RULES` (`environment_scan.py`)
---END---

