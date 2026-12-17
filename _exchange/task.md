# §19+§17: Фактическая сборка .exe в OUT\ и выкладка на GitHub (B29, B30)

## Context
Проект: `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager` — «3ds Max Script Manager» / `3DSM`, автор `NikiFils`, версия `1.0` (**не менять**). Python 3.15.2 (`py -3`), PySide6 6.12.1, psutil 7.2.2, PyInstaller 6.22.3, Pillow. После §20: 6 вкладок («Установка», «Удаление», «Окружение Max», «Анализ сцены», «Проверка работоспособности», «Оценка системы»), общий журнал в `QSplitter`, футер с автором; `deployer\` (13 модулей), `main.pyw`, `launcher.pyw` (tkinter; «О программе»/«Справка»), `app_meta.py`, `requirements.txt`, `system_requirements.json` (2014–2027, часть — «оценка»), `build_exe.py` + `build.bat` (цели: `OUT\3Ds_Max_Script_Manager.exe` из `main.pyw`, `OUT\3DSM_Launcher.exe` из `launcher.pyw`; `--add-data system_requirements.json;.`; `--icon GitHub\icon\icon.ico`), `.gitignore` (`GitHub/*` + `!GitHub/icon/icon.ico`), `icon.ico` — только `GitHub\icon\icon.ico` (в корне нет), `old\` (read-only), `test\` (тесты только здесь), `memory-bank\starter-kit-audit.md`, `OUT\` (пуст), `screenshots\` (пусто), `GitHub\` (только `icon\icon.ico`, остальное в игноре). §8–§18, §20 закрыты; B29 — частично; B30 (GitHub) — эта задача; B27/B28 — не трогать. `APP_VERSION = 1.0`.

**Машина Заказчика (факты):** Windows 10 (19045); i7-14700KF; 64 ГБ RAM; RTX 4080 SUPER 16 ГБ; Max 2014/2022/2024 (ENU, 64-bit); `3dsmaxbatch.exe` у 2022/2024; пакетной лицензии нет (2022 — License Error, 2024 — Not logged in/таймаут — ожидаемо); `APP_VERSION = 1.0` не менять.

**Репозиторий GitHub (создан Заказчиком):** `https://github.com/NikiFils/3DsMaxScriptManager` (пустой, без README/.gitignore/license). `gh` авторизован (`NikiFils`, keyring). Локальный git: ветка `master`, remote пока нет. Владелец — `NikiFils`.

**Решения Заказчика:**
- **Лицензия:** `No license` → **все права защищены**; MIT/Apache/GPL не добавлять; файл `LICENSE` не создавать; в README — строка «© 2026 NikiFils. All rights reserved.».
- **Тег релиза:** `v1.0`.
- **Иконка:** `GitHub\icon\icon.ico` (единственное место; в корне нет); сборщик/лаунчер уже берут её; `GitHub/icon/icon.ico` версионируется (исключение в `.gitignore`).
- **Скриншоты:** по желанию (Заказчик снимал скриншоты вкладок; в `screenshots\` пока пусто — можно не наполнять, если нет файлов; не выдумывать).
- `APP_VERSION` не менять.

## Objective
### Часть A — §19: сборка `.exe`
1. **Сборка.** Запусти `py -3 build_exe.py` (или `build.bat`) — собери `OUT\3Ds_Max_Script_Manager.exe` и `OUT\3DSM_Launcher.exe` (PyInstaller, `--windowed`, hidden-import `PySide6`/`psutil`, `--add-data system_requirements.json;.`, `--icon GitHub\icon\icon.ico`). Логи — `OUT\build.log` (или лог кита). Оба файла в `OUT\`.
2. **Проверка `.exe` (без реальной установки в Max).**
   - `3Ds_Max_Script_Manager.exe`: аккуратный запуск/`--version`/`--help` (если есть) или `pyi-archive_viewer`/распаковка — убедиться, что `system_requirements.json` внутри и `_MEIPASS` найден (оценка системы не «нет данных»); без UAC/установок. Если падает — исправь минимально (пути/`_MEIPASS`/иконка), либо зафиксируй.
   - `3DSM_Launcher.exe`: `--check`/`--version` (поддерживает CLI) — работает; окно — по возможности; иконка.
   - Иконка: `.exe` использует `GitHub\icon\icon.ico` (метаданные/ресурс — если можно; иначе зафиксируй).
3. **Уборка.** `build\`/`dist\` (если созданы) — удалить/оставить по киту (обоснуй; в `.gitignore`); `__pycache__` — убрать. `OUT\` — оставить с `.exe` (результат).

### Часть B — §17: выкладка на GitHub
4. **Remote/push.** `git remote add origin https://github.com/NikiFils/3DsMaxScriptManager.git` (если ещё нет); `git push -u origin master` (ветка `master`; если решишь `main` — `git branch -M main` и пуш `main`, обоснуй; не ломать). Проверь, что в коммит **не попали**: `.exe` (в `OUT\` — в `.gitignore`), `old\`, `test\`, `стартовый пакет на изучение\`, `.env`/токены; **попал** `GitHub/icon/icon.ico`. `git status` чистый.
5. **README.** Создай `README.md` (или дополни, если есть): краткое описание (3ds Max Script Manager — установка/удаление/скан/анализ скриптов и плагинов 3ds Max), возможности (6 вкладок кратко), установка/запуск (Python 3.15+, `py -3 main.pyw`, лаунчер `3DSM_Launcher.exe`), сборка (`build.bat`/`build_exe.py` → `OUT\`), структура (кратко), **«© 2026 NikiFils. All rights reserved.»** (без open-source лицензии). Не выводить токены/локальные пути. Закоммить README.
6. **Релиз.** `gh release create v1.0 OUT\3Ds_Max_Script_Manager.exe OUT\3DSM_Launcher.exe --title "3ds Max Script Manager 1.0" --notes "..."` (краткие notes: возможности, исправления; без токенов). Проверь `gh release view v1.0`. Если `gh` просит — используй авторизацию (keyring); токен не выводить.
7. **Скриншоты (по желанию/если есть).** Если Заказчик положил скриншоты в `screenshots\` — приложить/упомянуть в README; если нет — не выдумывать, зафиксировать.

### Память/git/отчёт
8. **Память и git.** `requirements-audit.md` — актуализировать (сборка/релиз/remote). `backlog.md`: B29 — **закрыть** (если оба `.exe` собраны/проверены), B30 — **закрыть** (если push/релиз/README сделаны; остаток зафиксировать), B28 не трогать. `changelog.md` — запись `§19+§17`. `project-map.md` — обновить (`OUT\*.exe`, remote/релиз, README). Коммит `§19+§17` (скрипты/README/память; **`.exe` не коммитить** — в `.gitignore`; `GitHub/icon/icon.ico` — в коммите). `old\`, `test\` не в коммите; `git status` чистый.
9. **Отчёт.** Перезапиши `_exchange\report.md` (≤ 1 стр., Return Block). В отчёте: пути/размеры `.exe`, `OUT\build.log` (итог), как проверялся запуск/JSON/иконка; remote/push (ветка, хэш), README, релиз `v1.0` (ссылка/тег), что не попало в git; статус B29/B30; git.

## Constraints
- `APP_VERSION` **не менять** (`1.0`).
- Сборка — `build_exe.py`/`build.bat` (кит-обвязка); правки минимальные.
- `.exe` **не коммитить** (`OUT\` в `.gitignore`); `OUT\` не чистить от `.exe` (результат).
- Токены/`.env` — не выводить, не коммитить; `gh` — через keyring/авторизацию.
- `old\` — только чтение; `test\` — файлы не изменять/не перемещать; тесты только в `test\` с уборкой.
- `_exchange\task.md` не перезаписывать.
- `стартовый пакет на изучение\` — не коммитить (в `.gitignore`).
- `3dsmaxbatch.exe` не использовать.
- Ничего не запускать на реальную установку в 3ds Max; `.exe` не запускать на реальные установки.
- Удали все временные и тестовые файлы, созданные для проверки (кроме `OUT\*.exe` — результат).
- Лимиты памяти: `backlog.md` ≤ 8 КБ, `changelog.md` ≤ 12 КБ; при превышении — перенос в `*_arch.md`.
- Отчёт — не больше одной страницы; если изменяемых/создаваемых файлов > 5 — «Scope Warning» в начале.

## Acceptance Criteria
- `OUT\3Ds_Max_Script_Manager.exe` и `OUT\3DSM_Launcher.exe` собраны (пути/размеры), `OUT\build.log` есть.
- Проверка: `.exe` запускается/`--version`/архив; `system_requirements.json` внутри и находится; `3DSM_Launcher.exe --check/--version`; иконка из `GitHub\icon\icon.ico` (или зафиксировано); если падает — причина/исправление.
- `git remote` = `https://github.com/NikiFils/3DsMaxScriptManager.git`; push выполнен (`master` или `main` — зафиксировано); `git status` чистый; `.exe`/`old\`/`test\`/`стартовый пакет`/`.env` не в git; `GitHub/icon/icon.ico` — в git.
- `README.md` создан/обновлён: описание, возможности, запуск/сборка, «© 2026 NikiFils. All rights reserved.», без токенов/локальных путей.
- Релиз `v1.0` создан (`gh release view v1.0`), `.exe` приложены; токены не выведены.
- B29/B30 закрыты (или остаток зафиксирован); память обновлена (`§19+§17`), лимиты соблюдены.
- Временные/тестовые файлы удалены (кроме `OUT\*.exe`).
- Return Block: STATUS / CHANGED_FILES / VALIDATION / NEXT_ACTION.