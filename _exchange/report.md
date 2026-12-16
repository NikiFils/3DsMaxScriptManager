# Отчёт — §9: `.dlu/.dlt/.flt` и пакеты, совместимость, drag-and-drop (B15 закрыта)

> **Scope Warning:** изменено/создано > 5 файлов: `compat.py` (новый), `maxdrop.py` (новый),
> `installers.py`, `main.pyw`, `memory-bank/` (6 файлов), `_exchange/report.md`.

## 0. Pre-flight

Трассировка: `installers.py:661` `HANDLERS` → место нового обработчика; `installers.py:145`
`allowed_uninstall_roots` (ApplicationPlugins уже разрешены) → `uninstall` пакета без правок
защиты; `installers.py:711` `_uninstall_handler_for` → ветка `package`; `installers.py:743`
`verify_install` → проверка манифеста пакета; `main.pyw:457` `ext`/`install_file` в
`InstallWorker.run` → точка вызова `compat.check`; `main.pyw:769` `add_report_row` → статус
«✅ Успешно ⚠️ …»; `main.pyw:756` `dropEvent`, `main.pyw:746` `browse_files`, `main.pyw:647`
область перетаскивания → `QUEUE_EXTENSIONS`; `main.pyw:539` `help_text` → разделы §9.
Конфликты: `import compat` в `installers.py` — только односторонняя связь (compat без
зависимостей от проекта), цикла нет. `registry_type="package"` не конфликтует с
`inventory.KIND_LABELS["package"]` («пакет»). Факты по машине (только чтение): 16 манифестов
в `ProgramData\Autodesk\ApplicationPlugins` — `SeriesMin/SeriesMax` = годы (`2024`);
ассоциации `.ms`/`.mcr` → только `Edit` (notepad), `.mzp` → `3dsmzp` без команды, `.mse` →
`NoOpen`, `.flt` → Adobe; COM `Max.Application` в HKCR нет.

Варианты drag-and-drop: (1) эмуляция OLE drop-target Max — недокументированно, роняет Max;
(2) `SendInput`-перетаскивание курсором — ломко; (3) ассоциации/`ShellExecute` — не работают
(факты выше); (4) **выбран** — подготовка папки `DropToMax` + Проводник, перетаскивает
пользователь. Менеджер скриптов: `ScriptPackager`/`fileIn`/`Run Script` — только в живой
сессии Max, COM-объекта нет, `3dsmaxbatch.exe` запрещён (§12) → **не автоматизируется**,
эквивалент уже есть (`MzpInstaller` + Startup-лаунчер), код не добавлялся.

## 1. Что изменено

* `compat.py` (новый, 284 стр., без Qt): `find_manifest`/`read_manifest` (`PackageContents.xml`,
  `SeriesMin`/`SeriesMax`, `series_year` понимает `2024`/`R2024`/`26`/`26000`), `script_hint`
  (эвристика `.ms/.mse`: `maxVersion()` и упоминание года), `check(file, version) ->
  CompatVerdict` (`level`/`message`/`source`/`series_min`/`series_max`/`log_line`).
* `installers.py` (790 → 936 стр.): `DluInstaller` (`installers.py:511`) — `.dlu/.dlt/.flt`:
  есть `PackageContents.xml` → пакет целиком в `ApplicationPlugins` (`package_install_roots:467`,
  `choose_package_root:501`; порядок ProgramData → Program Files → `%APPDATA%`), иначе
  `plugins`; `DLU` в `HANDLERS` (`:798`); `_uninstall_handler_for` — `package`/`.dlu/.dlt/.flt`
  (`:848`); `verify_install` — `PackageContents.xml` в папке пакета (`:926`).
* `maxdrop.py` (новый, 92 стр., без Qt): аудит 4 вариантов в докстринге + `prepare_drop_folder`
  (копия `.ms/.mcr/.mzp` в `%LOCALAPPDATA%\AutoDeploy\DropToMax`), `DropPrep`.
* `main.pyw` (1013 → 1100 стр.): `QUEUE_EXTENSIONS` (`:88`); `InstallWorker(check_compat=...)`
  + `compat.check` → «Журнал»/статус (`:472`); `add_report_row` — `✅ Успешно ⚠️ …` (`:821`);
  флажок «🔎 Проверять совместимость» и кнопка «📂 Подготовить перетаскивание в Max» (`:726`);
  `prepare_drop_to_max` (`:977`); справка — совместимость, новые типы, перетаскивание (`:562`).
* Память: `requirements-audit.md` §5.10; `backlog.md` (B15 → `backlog_arch.md`, заведена B28);
  `changelog.md` §9 (+ `changelog_arch.md` — §7, §6 дословно); `project-map.md` (+ `_arch`).

## 2. Почему так

Совместимость вынесена в отдельный модуль: установку существующих типов (`.ms/.mse/.py/.mcr/
.mzp/.dll/.dlm`) не трогали — `install_file`/`uninstall` не менялись, предупреждение лишь
пишется в журнал и статус. Пакет ставится копией всей папки (как его ставит Max), реестр
получает `type=package` и путь-папку — `uninstall` работает существующей защитой
(`ApplicationPlugins` уже в `allowed_uninstall_roots`). `compat` не импортирует проект —
`installers` импортирует `compat`, цикла нет.

## 3. Как проверено

* Headless `test\_check9.py` (`py -3 -B`, временный, удалён) — **72/72**: `series_year`,
  `find_manifest`/`read_manifest`, вердикты манифеста (2022–2024 на 2024 — ok, на 2014 —
  предупреждение), эвристика `maxVersion() >= 26000`, упоминание года, плагин без манифеста,
  `.dlu/.dlt/.flt` → `plugins`, пакет → `ProgramData\...\ApplicationPlugins\DemoPack`,
  порядок корней, пропуск недоступной папки, отказ без `plugins`, реестр `plugin`/`package`,
  `verify_install` (в т.ч. пропавший манифест), `uninstall` плагина и пакета, повторный
  `uninstall`, `maxdrop`.
* Smoke UI offscreen `test\_smoke9.py` (`run_as_admin()` вырезан, пути/реестр — temp) —
  **23/23**: флажок, кнопка, текст области перетаскивания, `✅ Успешно ⚠️`, «О программе»/
  «Справка» (версии совпадают, `APP_VERSION = 1.0`), `InstallWorker` с `check_compat=True/False`.
* Руками (только чтение): реальные манифесты машины — `MAXtoA_2024`, `VRay3dsMax2024`,
  `Curlipse 3ds Max 2024` → `SeriesMin/SeriesMax = 2024`; реальный `ArnoldMaterial.dlt`
  определяется как пакет с предупреждением на 2022. Чек-лист интерфейса: оба окна
  собираются из `app_meta`, литералов версии нет, `git diff` по `APP_VERSION` пуст.
* Временные файлы (`_tmp_*.py`, `_tmp_out.txt`, тесты) удалены; `old\`, `test\`, `OUT\`,
  `GitHub\`, `screenshots\` не менялись.

## 4. Ручная проверка

1. `py -3 main.pyw` → в очереди видны `.dlu/.dlt/.flt` (фильтр и перетаскивание).
2. Флажок «🔎 Проверять совместимость» вкл.; бросить `.dlu` без манифеста и пакет с
   `PackageContents.xml` → в «Журнале» `⚠️ Совместимость…`, в отчёте `✅ Успешно ⚠️ …`,
   файл всё равно установлен (плагин — в `plugins`, пакет — в `ApplicationPlugins`).
3. Снять флажок → предупреждений нет, установка та же.
4. «📂 Подготовить перетаскивание в Max» → открывается `%LOCALAPPDATA%\AutoDeploy\DropToMax`
   с копиями `.ms/.mcr/.mzp`; перетащить файл в окно Max вручную.
5. `F1` → «Справка» с разделами про совместимость, `.dlu/.dlt/.flt`, перетаскивание.

## 5. Не делалось / осталось

* Прочие расширения плагинов `.dlo/.dlr/.dle/.dla/.gup` (реальные пакеты MAXtoA/CivilView/
  VRay) по-прежнему `UnknownInstaller` — заведена **B28**.
* Эвристика `.ms/.mse` — только `maxVersion()` и упоминание года (без справочника функций).
* Эмуляция drag-and-drop и автоматизация менеджера скриптов — сознательно не делались
  (обоснование в `requirements-audit.md` §5.10).
* Скриншоты новых элементов окна — не делались (правило `screenshots\`).
* `APP_VERSION` не менялся (`1.0`); рекомендация: `APP_VERSION 1.0 → 1.1` (новые типы,
  совместимость, перетаскивание) — правку делает Заказчик.
* Живая установка на реальный 3ds Max не выполнялась (по ограничению задачи).

---RETURN---
STATUS: ok
CHANGED_FILES: compat.py (new), maxdrop.py (new), installers.py, main.pyw, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/requirements-audit.md, _exchange/report.md
VALIDATION: test\_check9.py 72/72; test\_smoke9.py 23/23 (offscreen); реальные манифесты машины читаются; B15 закрыта; временные файлы удалены; git status чистый
NEXT_ACTION: проверьте вручную по §4 (флажок совместимости, пакет .dlu, кнопка перетаскивания) и при необходимости обновите APP_VERSION (рекомендация: 1.0 → 1.1)
---END---
