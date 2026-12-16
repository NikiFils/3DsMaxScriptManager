# Отчёт по задаче §7 — контракт `Installer`, перенос обработчиков, B22 и B24

**Scope Warning: изменено/создано > 5 файлов** — `installers.py` (новый), `main.pyw`,
`memory-bank\*` (6), `_exchange\report.md`, коммит §7 (+ `_exchange\task.md` — правка
Заказчика, как в §3–§6).

## 0. Pre-flight

| Проверка | Результат |
|---|---|
| `main.pyw` до правок | 1044 стр., 50 149 Б; `InstallWorker` 399–624: `_handle_mzp` 412–480, `run` 482–581, `_create_macro` 583–597 |
| `shutil`/`zipfile`/`tempfile` | только в `_handle_mzp`/`run`/`_create_macro` → после переноса импорты убраны |
| лимиты памяти до правок | backlog 7 918 Б, changelog 11 127 Б, project-map 11 665 Б |

**Трассировка:** способ установки выбирается только в `InstallWorker.run` (`main.pyw:525–573`);
`.mcr`-обёртка — только `_create_macro`; `extractall` — только `_handle_mzp`; `registry.json`
пишет `run`. `MaxDetector` не затрагивается, конфликтов нет.

**Варианты:** **A** — контракт внутри `main.pyw` (монолит, headless-тесты требуют PySide6 и
обхода `run_as_admin()`); **B (выбран)** — модуль `installers.py` без Qt + тонкий воркер в
`main.pyw` (как `app_meta.py`: импорт из той же папки, `py -3 main.pyw` уже даёт верный
`sys.path`, тесты — без Qt и без прав админа); **C** — пакет `installers\` с подпапками (объём §8).

## 1. Что изменено

| Файл:строка | Что именно |
|---|---|
| `installers.py` (новый, 473 стр.) | `Target:31`, `Report:61`, `Installer:76` (`can_handle:81`, `install:84`); `MsInstaller:119`, `PyInstallerFile:156`, `McrInstaller:192`, `PluginInstaller:228`, `_safe_extract:266` + `MzpInstaller:277`, `UnknownInstaller:403`; `HANDLERS:421`, `handler_scores:434`, `installer_for:444`, `install_file:452` |
| `main.pyw:70` | `from installers import Target, MzpInstaller, install_file`; `shutil/zipfile/tempfile` удалены |
| `main.pyw:405–411` | `InstallWorker.__init__`: + `self.target_obj = Target.from_dict(target_version)` |
| `main.pyw:413–422` | `_handle_mzp` → обёртка над `MzpInstaller`, возвращает реальный `ok` (мёртвая ветка «Ошибка распаковки MZP» убрана) |
| `main.pyw:424–495` | `run`: `install_file(src, target_obj)` → `Report` → «Отчёт установки»/«Журнал»; `registry.json` по `registry_type`/`registry_path`; `_create_macro` и прямые копии удалены (941 стр., 44 411 Б) |
| `memory-bank\*` | `requirements-audit.md` §5.8; `backlog.md` (B22/B24 → архив, B15 частично); `backlog_arch.md` (+B22, B24); `changelog.md` §7 сверху (§3 → `changelog_arch.md`); `project-map.md` (`installers.py`, 941 стр.; §9 → `project-map_arch.md`) |

## 2. Почему так

* Ядро — отдельным модулем: `main.pyw` на импорте требует PySide6 и просит UAC, поэтому
  Qt-независимый `installers.py` даёт headless-тесты и задел под CLI (вариант D аудита).
* `Report` расширен служебными полями: `dest_dir` (колонка «Куда установлено» — папка, как
  было), `registry_type`/`registry_path` (реестр пишет воркер — как в §5.7), `logs` (строки
  «Журнала»: сигнал `log` есть только у воркера). Поля эскиза сохранены.
* Fallback реализован (`install_file`: следующие кандидаты ≥ 0.3, каждый один раз; при полном
  отказе — отчёт лучшего по confidence, логи склеены), но в текущем наборе на формат ровно
  один кандидат ≥ 0.5 → no-op, задел §8.
* `can_handle` = 0.8 за расширение + содержимое (`macroScript`, `pymxs`, `MZ`-заголовок,
  zip-листинг с папками/`install.ms`; +0.1…0.2, лимит 1.0), прочее → 0.0.
* B22: `_safe_extract` проверяет каждый member (`resolve()` + `parents`) до `extractall`;
  файлы корня `.mzp` без `install.ms`/`setup.ms` → `scripts` (как в «Готово, когда» B22), не
  корень Max; Startup — `scripts\Startup`.
* B24: обёртка только у `MsInstaller` (`.ms/.mse`); `.py` — копия без обёртки (+пояснение в
  «Журнал»); `.dlu/.dlt/.flt` → `UnknownInstaller` (отказ, ничего не пишется); перезапись
  `.mcr` — предупреждение в «Журнал», без диалога (установка идёт в `QThread`).
* Поведение не менялось: папки, типы в отчёте (`SCRIPT/MACRO/PLUGIN/MZP-архив`), при ошибке
  тип = расширение (как было), `registry.json`, Startup-лаунчер, уведомление Max.

## 3. Как проверено

* `ast.parse` OK: `main.pyw` 941 стр. / 44 411 Б, `installers.py` 473 стр.
* Headless `test\_check7.py` (offscreen, `py -3 -B`, временный, удалён) — **110/110**:
  выбор и confidence по 11 расширениям (`a.ms` 0.9, `a.mse` 0.8, `a.py` 0.9, `a.mcr` 0.9,
  `a.mzp` 1.0, `a.dll` 0.9, `a.dlm` 0.8; `.dlu/.dlt/.flt/.txt` → `UnknownInstaller`, max
  < 0.5); порог 0.5; fallback (0.9 fail → 0.6 ok, 0.2 не тронут, «все упали»); zip-slip
  `../../`, `..\..\`, `/abs` отклонены, ничего не утекло; корневые файлы `.mzp` → `scripts`,
  `.mcr` → `usermacros`; карта папок + `install.ms` → `_AutoDeploy_Install/Run` в
  `scripts\Startup` (`needs_restart`); обёртка только `.ms/.mse`, `.py` без обёртки,
  `.dlu/.dlt/.flt` никуда не попали; перезапись `.mcr` — предупреждение; `InstallWorker.run`
  целиком (6 файлов: типы в отчёте, `registry.json` script/macro/plugin/mzp, прогресс,
  уведомление, `_handle_mzp` на битом архиве → `False`); 4 реальных образца
  `test\_скрипты на тест\` установлены в temp-цель.
* Smoke окна (offscreen, `test\_smoke7.py`, удалён): 3 версии Max, заголовок
  «3ds Max Script Manager (Администратор)», about/help, `APP_VERSION` = `1.0`, трейсбеков нет.
* `test\` и `old\` не изменены (SHA-256 4 образцов совпадают с картой); тестовые файлы и
  temp-папки удалены; лимиты: backlog 6 044 Б, changelog 11 454 Б, project-map 11 936 Б.

## 4. Ручная проверка

1. `py -3 main.pyw` → UAC, окно, 3 версии Max.
2. Перетащить `.ms` → «Отчёт установки»: `SCRIPT`, `scripts`, в `usermacros` появился
   `<имя>.mcr`; `.py` — `SCRIPT`, обёртки нет; `.flt` — «❌ Ошибка: Нет обработчика для
   формата «.flt»…»; `.mzp` — `MZP-архив`, лаунчер в `Scripts\Startup`.
3. `py -3 -c "import installers; print([h.name for h in installers.HANDLERS])"`.

## 5. Не делалось / осталось

* `.dlu/.dlt/.flt`, drag-and-drop на окно Max, менеджер скриптов — §8 (B15 открыта).
* `.py` по-прежнему только копируется в `scripts`: «своим способом» (Python-хост Max) не
  изобретал — открытый вопрос Заказчику.
* `macroScript` внутри `.ms` не отменяет обёртку (как было до §7) — оптимизация на выбор.
* Для `DluInstaller` (§8) нужны факты: куда реально ставить `.dlu/.dlt/.flt` (в `plugins`?).
* `APP_VERSION` не менялся (`1.0`).

---RETURN---
STATUS: ok
CHANGED_FILES: installers.py (новый), main.pyw, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md (+ _exchange/task.md в коммите)
VALIDATION: ast.parse OK; headless test\_check7.py 110/110 (offscreen, py -3 -B, удалён); smoke окна offscreen OK; лимиты памяти соблюдены; test\ и old\ не изменены; git status чистый
NEXT_ACTION: Проверить живой запуск `py -3 main.pyw` и установку `.mzp`/`.py` из `test\_скрипты на тест\` на тестовую версию Max
---END---
