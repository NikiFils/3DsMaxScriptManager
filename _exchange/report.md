# Отчёт — §14: стабильность и гигиена (B23-остаток, B25, B26, логи)

> **Scope Warning:** создано/изменено > 5 файлов: `single_instance.py` (новый),
> `log_manager.py` (новый), `max_detect.py` (новый), `main.pyw`, `memory-bank/` (4 файла),
> `_exchange/report.md`.

## 0. Pre-flight

Трассировка: `main.pyw:92` `run_as_admin()` на импорте → лок до UAC; `main.pyw:96` `LOG_DIR`
(`:99–102` `LOG_FILE`…`REGISTRY_FILE`) → пути; `:105–134` `log_message`/`log_error`/`clear_logs`
→ дописывание + ротация; `:666` `clear_logs()` в `MainWindow.__init__` → `start_log_session()`;
`:177` `EXCLUDE_KEYWORDS`, `:180–187` `_is_valid_max_root`, `:319` Uninstall, `:348–378` обход
дисков → `max_detect.py`; `:457–459` `if block_if_running and is_max_running(): break` → B26;
`:1074` `closeEvent` → освобождение лока; `:615` справка (пути логов).

Конфликты: `%LOCALAPPDATA%\AutoDeploy` уже используют `registry_store.default_registry_file`
и `maxdrop` (`DropToMax`) → каталог данных **не переносится** (совместимость реестра §8/§9),
логи — подпапка `logs` того же профиля. `max_detect` не импортирует проект — цикла нет.

Варианты лока: (1) `QLockFile` — Qt до UAC и плохо тестируется headless; (2) лок-файл — после
падения «залипший» файл; (3) **выбран** именованный мьютекс `CreateMutexW` (ctypes/kernel32,
stdlib): `ERROR_ALREADY_EXISTS` до UAC, ОС снимает лок при любом завершении. Логи: (1) усечение
— теряется история; (2) бесконечный рост; (3) **выбран** дописывание + ротация 1 МиБ × 3 +
маркер сессии. B25: (1) убрать ключи — SDK/Utility снова ловятся; (2) **выбран** слово-ключ по
границе слова в имени папки/`DisplayName` + лог обхода. B26: (1) откат установленного —
удаляет уже проверенные целые файлы; (2) **выбран** строки отчёта на остаток, прогресс до
максимума, явная фиксация «Откат не требуется» в журнале.

## 1. Что изменено

* `single_instance.py` (новый, 112 стр., без Qt): `SingleInstanceLock` (`acquire`/`release`,
  `.acquired`/`.already_running`/`.error`), `default_name(app_code)` →
  `Local\<APP_NAME>_single_instance`, `already_running_message(title)`,
  `show_already_running(title)` (`MessageBoxW` без Qt).
* `log_manager.py` (новый, 103 стр., без Qt): `data_dir()` (`3DSM_DATA_DIR` или
  `%LOCALAPPDATA%\AutoDeploy`), `log_dir()` = `…\logs`, `append` (дописывание),
  `rotate`/`append_marker`/`session_marker` (`MAX_LOG_BYTES` = 1 МиБ, `LOG_BACKUPS` = 3).
* `max_detect.py` (новый, 173 стр., без Qt): `EXCLUDE_KEYWORDS`, `is_excluded_name` (граница
  слова `(?<![a-z])kw(?![a-z])`), `is_valid_max_root`, `drives`, `search_roots`,
  `root_version`, `discover_roots` (учёт `Program Files\Autodesk\3ds Max 20XX`, лог итога).
* `main.pyw` (1100 → 1110 стр.): импорты `:85/88/91`; лок `:101–109` (до `run_as_admin()`,
  сообщение + `sys.exit(0)`, `atexit`); `DATA_DIR`/`LOG_DIR` `:116–118`; `log_message`/`log_error`
  через `log_manager` `:126–136`; `start_log_session` `:138–143`, вызов `:674`; `clear_logs`
  удалён; `MaxDetector` → `max_detect` `:182/187/319/347–351`; `InstallWorker.ABORT_REASON` `:496`,
  `_abort_for_running_max` `:498–522`, вызов `:432`; `closeEvent` release `:1090/1095`;
  справка — логи/ротация/один экземпляр.
* Память: `requirements-audit.md` §5.11 (+ §5.1/§5.2 строки); `backlog.md` — B23/B25/B26 закрыты
  (дословно → `backlog_arch.md`); `changelog.md` — запись §14; `project-map.md` (новые модули,
  §8 и проверки §8/§9 → `project-map_arch.md`).

## 2. Почему так

Лок — мьютекс, а не файл/Qt: проверка идёт до UAC (второй запуск не поднимает каскад запросов
прав) и не требует Qt; ОС освобождает мьютекс при любом завершении процесса. Имя — из
`app_meta.APP_NAME`, литералов названия нет. Отказ `CreateMutexW` — fail-open с предупреждением
в stderr (лучше запустить программу, чем заблокировать). Логи: `%LOCALAPPDATA%\AutoDeploy` —
это и есть профиль пользователя (`C:\Users\<user>\AppData\Local`), там же реестр §8 и
`DropToMax` §9 — каталог данных оставлен (совместимость существующих установок), а логи
вынесены в `logs`; `3DSM_DATA_DIR` — перенос/тесты. Усечения нет: сессия дописывается маркером,
ротация по размеру ограничивает объём (3 архивные копии × 1 МиБ на лог). B25: ключ — только имя
папки установки/`DisplayName` (путь `C:\Users\Server\…` больше не отбрасывает Max), граница
слова — `ServerFarm`/`Licenses` не исключаются; обход дисков по-прежнему только при
`force_refresh`/пустом списке, но логирует, что обошли/нашли/сколько времени, и теперь находит
реальную раскладку `Program Files\Autodesk\3ds Max 20XX` (раньше — только реестр). B26: откат
установленного до обрыва опаснее, чем полезен — файлы записаны целиком и прошли
`verify_install`, а откат удалил бы их (в т.ч. перезаписанные) без спроса; поэтому на каждый
остаток — строка отчёта с причиной, прогресс до максимума и явная запись в журнале, что откат
не требуется.

## 3. Как проверено

* Headless `test\_check14.py` (`py -3 -B`, удалён) — **56/56**: лок (повторный `acquire` →
  `already_running`, `release` идемпотентен, два процесса через `subprocess`: «ALREADY» →
  после release «ACQUIRED», `default_name`, текст сообщения); `log_manager` (`3DSM_DATA_DIR`,
  путь по умолчанию `AppData\Local\AutoDeploy\logs`, дописывание, маркер + пустая строка,
  ротация порог 200 Б / 2 копии: `.1/.2` есть, `.3` нет, старейшая строка вытеснена, `rotate`
  ниже порога → `None`, `backups=0`, ошибка записи → `False`); `max_detect` (10 имён,
  Max в пути `…\Server\Manager\…` принимается, `SDK` отклоняется, `search_roots`, `drives`,
  `root_version`, `discover_roots` на temp-дереве: 3 установки, SDK отсеян, итог/время в логе).
* Smoke UI offscreen `test\_smoke14.py` (`run_as_admin` подменён, `3DSM_DATA_DIR` — temp) —
  **54/54**: пути `DATA_DIR/LOG_DIR/REGISTRY_FILE`, лок взят при импорте и держит имя
  `Local\3DSM_single_instance`, повторный `acquire` → `already_running`, `clear_logs` удалён,
  логи не усекаются при `start_log_session()` (install/debug/error), B25 в `MaxDetector`,
  B26: (A) Max запущен с начала — 0 установлено, 2 строки отчёта с причиной, прогресс = max,
  «Установка прервана», «откат не требуется»; (B) Max стартует в середине — b1 установлен
  (файл + `.mcr`, запись реестра), b2 — строка отчёта с причиной, «Откат не требуется … b1.ms»;
  (C) блокировка снята — 2/2 установлены; справка/«О программе» (версия из `app_meta`,
  `APP_VERSION = 1.0`), освобождение лока.
* Живой детект (чтение реестра): `MaxDetector.get_versions()` → 2024, 2022, 2014
  (`C:\Program Files\Autodesk\…`) — поведение как до §14. Временные файлы и тесты удалены;
  `old\`, `test\_скрипты на тест\`, `OUT\`, `GitHub\`, `screenshots\` не менялись.

## 4. Ручная проверка

1. Запустить `py -3 main.pyw`, не закрывая окно — второй запуск: сообщение «… уже запущен»
   и выход, без окна UAC. Закрыть окно → запуск снова работает.
2. `%LOCALAPPDATA%\AutoDeploy\logs`: после двух запусков в `install_log.txt` два маркера
   «НОВАЯ СЕССИЯ», старые строки на месте; при размере ≥ 1 МиБ появляются `…txt.1`.
3. Установка при запущенном Max (с включённым «Блок если Max запущен»): в отчёте на каждый
   оставшийся файл — «❌ Ошибка: не установлено: 3ds Max запущен — установка прервана»,
   в журнале — «⛔ Установка прервана…», «ℹ️ Откат не требуется…» (или «До прерывания ничего
   не установлено»), прогресс до максимума.
4. «Обновить список версий» → в `install_log.txt` строка «🔎 Обход дисков: папок проверено —
   …, найдено установок — …, время — … с»; версии Max в списке — 2014/2022/2024.

## 5. Не делалось / осталось

* Скриншоты окон — не делались (`screenshots\` не наполняется).
* B28 (`.dlo/.dlr/.dle/.dla/.gup`) — не трогалась, остаётся в бэклоге.
* `APP_VERSION` не менялся (`1.0`); рекомендация: `APP_VERSION 1.0 → 1.1` (второй экземпляр,
  ротация логов, уточнённый детект) — правку делает Заказчик.
* Живая установка в 3ds Max и живой второй запуск окна (п. 4.1–4.2) — по ограничению задачи не
  выполнялись, покрыто offscreen/high-level тестами.

---RETURN---
STATUS: ok
CHANGED_FILES: single_instance.py (new), log_manager.py (new), max_detect.py (new), main.pyw, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md
VALIDATION: test\_check14.py 56/56; test\_smoke14.py 54/54 (offscreen); живой детект версий 2024/2022/2014; B23/B25/B26 закрыты; временные файлы удалены; лимиты памяти соблюдены; git status чистый
NEXT_ACTION: проверьте вручную по §4 (второй запуск, логи в AutoDeploy\logs, прерывание при Max) и при необходимости обновите APP_VERSION (рекомендация: 1.0 → 1.1)
---END---
