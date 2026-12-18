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

## 18.12.2026 — §29: лаунчер — мост + подсказки; B34; CI; растягиваемые колонки

* **Лаунчер — мост (§29 A01):** строка-статус «Мост 3dsmax-mcp: доступен (3ds Max 2024 ENU,
  объектов: N)» / «установлен, но 3ds Max не отвечает» / «не установлен» (`BridgeState.label`)
  и кнопка «Установить мост». Команда — официальный установщик vino3dx:
  `powershell -NoProfile -ExecutionPolicy Bypass -Command "… irm https://raw.githubusercontent.com/
  vino3dx/3dsmax-mcp/main/scripts/install.ps1 | iex"` (без `--client`/`--yes` — работает на любом
  ПК с любым набором программ); перед установкой проверка `max_running()` (tasklist) — Max
  запущен → предупреждение «Закройте 3ds Max», установка не начинается; вывод установки — в
  журнал окна и `launcher.log`; после — «перезапустите 3ds Max». Реальная установка в задаче
  не запускалась (в тестах команда подменена). Python/пакеты/«Запустить» не сломаны.
* **Подсказки (§29 A02):** лаунчер — свой `WidgetTooltip` (задержка 450 мс, показ/скрытие) на
  кнопки, таблицу, журнал, строку моста; программа — тексты через `setToolTip` (кнопки, поля,
  фильтры, таблицы, вкладки `TAB_TOOLTIPS`) + `TooltipFilter` на `QApplication`: галочка снята —
  события `QEvent.ToolTip` съедаются (ничего не всплывает, тексты и вёрстка целы). Галочка
  «Показывать подсказки» — слева от «О программе»/«Справка» в обоих окнах; настройка —
  `deployer\ui_settings.py` (`%LOCALAPPDATA%\AutoDeploy\ui_settings.json`, ключ `tooltips`).
* **B34 (§29 B01):** аудит (варианты — `requirements-audit.md` §5.29); `mcp_bridge.parse_macros`/
  `list_macros` (`macros.list()` через `execute_maxscript`, вывод в поле `output`, обрезанный
  хвост отбрасывается и помечается `truncated`); `health_check.bridge_macro_check` — макросы и
  скрипты (`MACRO_KINDS`): поиск по файлу-источнику и по имени (`.py` → обёртка `<имя>_py`) →
  «загружен» с пометкой «макрос виден в 3ds Max»; не нашли / мост недоступен — прежний статус.
* **CI (§29 C01):** `.github\workflows\ci.yml` — `syntax` (ubuntu, `ast.parse` всех `.py`/`.pyw`,
  без `old/`, `test/`, `OUT/`, `build/`) и `imports` (windows-latest, импорт `app_meta` и модулей
  `deployer\`); без тестов, сборки, pip и секретов. `README.md` — раздел «CI».
* **Колонки (§29 D01):** `configure_table_columns` + `ColumnKeeper` — `QHeaderView.Interactive`,
  `stretchLastSection`, сохранение ширин (`ui_settings.json`, ключи `report`, `installed`, `env`,
  `scene`, `health`, `estimate`) с задержкой 400 мс и при закрытии; лаунчер — ширины `Treeview`
  (`launcher_packages`); прокрутка по пикселям и растяжение §20 сохранены.
* **Файлы:** `deployer\ui_settings.py` (новый), `deployer\mcp_bridge.py`, `deployer\health_check.py`,
  `deployer\__init__.py`, `main.pyw`, `launcher.pyw`, `.github\workflows\ci.yml` (новый),
  `README.md`, память (`backlog.md`, `backlog_arch.md`, `changelog.md`, `changelog_arch.md`,
  `project-map.md`, `project-map_arch.md`, `requirements-audit.md`).
* **Проверено:** `test\_check29.py` — **130/130** (ui_settings; `parse_macros`/`list_macros` +
  `FakeBridge`; B34 `health_check` с мостом/без, `.py`→`_py`, плагины; CI YAML + компиляция
  встроенного Python; лаунчер — `BridgeState`, `probe_bridge`, команда vino3dx, `run_bridge_install`
  на безопасной команде, GUI: кнопка/статус/предупреждение о запущенном Max/лог/«перезапустите
  Max»/подсказки вкл-выкл/ширины; `main.pyw` offscreen: 6 вкладок, галочка слева от About/Help,
  фильтр подсказок съедает `ToolTip`, 6 таблиц Interactive+stretch+хранители, сохранение/применение
  ширин; регресс: `.ms` install/uninstall; живой мост Макса — `list_macros` отдал список). Временные
  файлы и тест удалены; `APP_VERSION` 1.0 не менялась.

> В `changelog_arch.md` перенесена дословно запись «18.12.2026 — §27: живая проверка `.py` в Max 2024 (B33) + мост `3dsmax-mcp` в программе» (§29 — лимит 12 КБ).

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §26: скриншоты без палева, пересборка `.exe`, релиз `v1.0`, шаблон-рыба лаунчера» и «17.12.2026 — §25: `.py` в 3ds Max (обёртка `python.ExecuteFile`, B27), подтверждение плагинов, сверка справочника» (§29 — лимит 12 КБ).

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §24: кнопки «О программе»/«Справка», две вкладки, лаунчер, `_screenshots\` → `tools\`» и «17.12.2026 — §23: плагины `.dlo/.dlr/.dle/.dla/.gup`, скриншоты окон, онлайн-сверка справочника» (§26 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §20: UI-порядок — вкладки `Установка`/`Удаление`, растяжение/скролл, фильтры/сортировка, футер, справочник 2025–2027, иконка `GitHub\icon\icon.ico`» (§24 — лимит 12 КБ).
