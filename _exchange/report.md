# Отчёт §30+§28 — шапка в две строки / без меню / подсказки по делу → скриншоты, `.exe`, релиз `v1.0`

> **Scope Warning:** > 5 файлов: `main.pyw`, `launcher.pyw`, `README.md`, `screenshots\` (9 PNG),
> память (7 файлов), `_exchange\report.md`; `OUT\*.exe` (не в git). `APP_VERSION` 1.0 не менялась;
> Max 2024 с мостом не закрывался; реальная установка моста не запускалась; `old\` и существующие
> файлы `test\` не менялись; `_exchange\task.md` не перезаписывался.

## 0. Pre-flight

Трассировка: `main.pyw` — `setup_ui` (`:944` меню `QMenuBar`, `:960` corner-виджет вкладок,
`~:1000–1420` `setToolTip`, `TAB_TOOLTIPS:250`, `help_text:821`), `closeEvent:2138`;
`launcher.pyw` — `BridgeState.label:380`, `LauncherWindow` (`bridge_bar:1268`, подсказки `:1295`,
`refresh_bridge:1389`, `help_text:1145`). Конфликты: дубли подсказок только раздражают; corner-виджет
отнимал ширину полосы вкладок — отсюда обрез «Оценка системы».

Варианты шапки: **A) `header` (QWidget) в `root_layout` до сплиттера — выбран** (вкладки на всю
ширину, минимум кода); B) `QToolBar` — лишняя панель и контекстное меню; C) оставить corner +
мельче шрифт — обрез остаётся. Подсказки: правило «добавляет информацию — оставить, иначе убрать»;
выключатель (`TooltipFilter`/`TOOLTIP_STATE`, `ui_settings.json`) не трогался. Лаунчер: короткая
строка = `label`, пояснение = новый `hint` (отдельный `ttk.Label` мелким серым). Скриншоты — приём
§26 (подмена ядра на `C:\TestMax`, `3DSM_DATA_DIR` → temp, захват PrintWindow).

## 1. Что изменено

* `main.pyw:944` — `QMenuBar` убран; `action_help` — `QAction` окна с `QKeySequence("F1")`
  (`self.addAction`), полосы меню нет. `:955–987` — шапка: `header` (строка 1: `chk_tooltips` +
  `btn_about` + `btn_help` справа) добавлен в `root_layout` до `main_splitter`; `setCornerWidget`
  удалён → вкладки на всю ширину. Подсказки: убраны 27 дублей (`btn_about`, `btn_help`, `drop`,
  `list`, `btn_deploy`, `prog`, `btn_clear_report`, 6 таблиц/строк, `btn_health_all/none/refresh`,
  `estimate_*`, `footer` и др.); переписаны по ТЗ `chk_max`, `chk_compat`, `btn_dropmax`;
  `TAB_TOOLTIPS[5]` — «оценка по справочнику, не гарантия»; сортировки — «Сортировка: …»; добавлен
  `health_search`; `log_view` — про сплиттер; `help_text:821` — шапка/подсказки.
* `launcher.pyw:378–403` — `BridgeState.label` коротко («доступен (3ds Max 2024 ENU, объектов: 0)» /
  «установлен · 3ds Max не запущен» / «не установлен») + `BridgeState.hint`; `:1268–1281` —
  `bridge_hint` (Segoe UI 8, `#777`) под строкой; `:1389–1396` — `refresh_bridge` ставит обе строки;
  `:1295–1314` — tooltip’ы только содержательные («Установить мост» — текст по ТЗ); `:1145` — справка.
* `README.md` — шапка в две строки, подсказки по делу, строка моста + пояснение. `screenshots\` —
  9 PNG пересняты на вымышленных данных (`C:\TestMax\…`, `DemoScript.ms` …). Память: `changelog.md`
  (§29 → `changelog_arch.md`), `project-map.md` (§2/§3/§4/§10 → `project-map_arch.md`), `backlog.md`,
  `requirements-audit.md` §5.30.

## 2. Почему так

* **Шапка.** Отдельный `header` над сплиттером: вкладки получают всю ширину, шапка — свою строку
  справа; `setCornerWidget` больше не участвует (`tabRect(5)` проверялся offscreen и глазами на снимке).
* **Подсказки.** Дубль не несёт информации — убран; содержательные — «что делает / зачем / чем
  ограничено» (в т.ч. «оценка по справочнику, не гарантия»). Механизм выключения и сохранения
  настройки не менялся.
* **Лаунчер.** Короткая строка статуса + серое пояснение: «необязателен · что даёт» / «запустите
  3ds Max — тогда мост заработает» — без дублирования надписи кнопки.
* **Скриншоты.** Данные только вымышленные, папка `C:\TestMax` и временный `3DSM_DATA_DIR` удалены
  драйвером; лаунчер запущен из копии в `C:\TestMax\Launcher`, чтобы в кадре не было путей проекта.

## 3. Как проверено

`test\_check30.py` (удалён) — **43/43**: AST; `menuBar` в коде нет; offscreen `MainWindow` — 6 вкладок,
corner пуст, шапка выше вкладок, кнопки About/Help в шапке, дубли подсказок убраны, содержательные
на месте, `TooltipFilter` глушит/пропускает `QEvent.ToolTip`, настройка пишется, вкладки влезают на
1000×700 и 900×620; лаунчер — 3 состояния (`label` + `hint` построчно), окно Tk: `bridge_hint`
обновляется, дублей нет, tooltip «Установить мост» по ТЗ. Скриншоты: 9 PNG, каждый просмотрен
глазами — реальных путей/имён нет. Сборка: `OUT\3Ds_Max_Script_Manager.exe` **48 629 205 Б**
(SHA-256 `c00aa684cd0d8fa5105c055f7c76fac48b38e8095250b5c652665ec3b81581eb`),
`OUT\3DSM_Launcher.exe` **13 186 478 Б** (SHA-256 `7a92fc2afda8f49122cc2b72f6c89e4eb4205d5dd3b1f3e546f4dd0e4156ac24`);
`OUT\build.log` — `system_requirements.json`, `icon.ico`; `CArchiveReader`: `system_requirements.json`
в корне архива, в PYZ — `app_meta`, `deployer`, `deployer.installers`, `PySide6`;
`3DSM_Launcher.exe --version` rc 0 («3ds Max Script Manager 1.0 (3DSM)»), `--check` rc 0 (Python 3.15.2,
PySide6 6.12.1, psutil 7.2.2). `build\`, `__pycache__` удалены. Релиз `v1.0`: `gh release upload …
--clobber`, `gh release view v1.0 --json` — 2 ассета, не draft, digest = локальный SHA-256; `.exe`
в git не идут; `git status` чистый; `git push` — `master`.

## 4. Ручная проверка

1. `py -3 main.pyw`: меню слева нет; сверху справа — галочка «Показывать подсказки» + «О программе» +
   «Справка»; ниже — 6 вкладок на всю ширину; `F1` открывает «Справку».
2. Навести мышь на «Блок если Max запущен», «Проверять совместимость», «Подготовить перетаскивание
   в Max», вкладки, сортировки/поиск — содержательные подсказки; на «Установить», «О программе»,
   «Обновить» — пусто; галочка снята — подсказок нет; перезапуск — помнит.
3. `py -3 launcher.pyw`: под строкой моста серое пояснение; «Установить мост» — длинная подсказка;
   при закрытом Max — «установлен · 3ds Max не запущен» + «запустите 3ds Max — тогда мост заработает».

## 5. Не делалось / осталось

* B35 (обрезка `macros.list()` мостом ~32 КБ) и B36 (CI на GitHub Actions не запускался) — идеи,
  без изменений; `APP_VERSION 1.0` не менялась, рекомендаций по версии нет.
* Приложение `.exe` не запускалось на реальные установки Max (запрет задачи) — проверены только
  артефакты сборки и консольные режимы лаунчера.

---RETURN---
STATUS: ok
CHANGED_FILES: main.pyw, launcher.pyw, README.md, screenshots/01_main_window.png, screenshots/02_installed.png, screenshots/03_environment.png, screenshots/04_scene.png, screenshots/05_health.png, screenshots/06_estimate.png, screenshots/08_help.png, screenshots/09_launcher.png, memory-bank/backlog.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/requirements-audit.md, _exchange/report.md (OUT/*.exe — не в git)
VALIDATION: test/_check30.py — 43/43 (меню убрано, шапка две строки, подсказки без дублей, фильтр+сохранение, вкладки влезают на 1000x700/900x620, лаунчер — 3 состояния моста + bridge_hint); 9 скриншотов просмотрены (без палева); OUT/3Ds_Max_Script_Manager.exe 48 629 205 Б, OUT/3DSM_Launcher.exe 13 186 478 Б, build.log (json+icon), PYZ (app_meta/deployer/PySide6), лаунчер --version/--check rc 0; gh release v1.0 — 2 ассета, не draft, SHA-256 = digest; build/ и __pycache__ удалены
NEXT_ACTION: Открыть `py -3 main.pyw` и `py -3 launcher.pyw` — глазами проверить шапку, подсказки и серое пояснение под строкой моста.
---END---
