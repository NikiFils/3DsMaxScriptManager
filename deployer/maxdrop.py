"""Минимальный drag-and-drop в окно 3ds Max (§9, B15). Ядро без Qt.

**Что реально автоматизируемо (аудит — `requirements-audit.md` §5.10, факты 16.12.2026):**

1. *Эмуляция OLE drop-target окна Max* (`RegisterDragDrop` / `IDropTarget::Drop` в чужом
   процессе): недокументированный вызов чужого COM-объекта, нужен маршалинг и живой Max;
   ошибка в вызове роняет или подвешивает Max. Не автоматизируем.
2. *Синтетическое перетаскивание курсором* (`SendInput`/`keybd_event` из Проводника):
   зависит от DPI, раскладки окон, таймингов, забирает мышь у пользователя и ломается
   при любом изменении UI. Не автоматизируем.
3. *Ассоциации Windows*: на машине `.ms`/`.mcr` имеют только команду `Edit` (notepad.exe),
   у `.mzp` класс `3dsmzp` без команды, `.mse` — `NoOpen`, COM-объект `Max.Application`
   не зарегистрирован → `ShellExecute`/`os.startfile` в Max ничего не запускает.
   Не автоматизируем.
4. *Подготовить и подсказать* (выбранный минимум): скопировать файлы очереди в папку
   `%LOCALAPPDATA%\\AutoDeploy\\DropToMax` и открыть её в Проводнике — дальше пользователь
   перетаскивает файл в окно Max сам, Max выполняет установку/запуск штатно.

Модуль делает только шаг 4 — копирование в папку-витрину; окон и запусков здесь нет.
"""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional

# Что 3ds Max принимает перетаскиванием на своё окно (B15)
DROP_EXTS = (".ms", ".mcr", ".mzp")


def default_drop_folder() -> Path:
    """Папка-витрина для перетаскивания: `%LOCALAPPDATA%\\AutoDeploy\\DropToMax`."""
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("TEMP") or "."
    return Path(base) / "AutoDeploy" / "DropToMax"


@dataclass
class DropPrep:
    """Итог подготовки папки для перетаскивания."""
    folder: Optional[Path] = None
    copied: List[Path] = field(default_factory=list)
    skipped: List[Path] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return bool(self.copied)


def prepare_drop_folder(files: Iterable[Path], folder: Optional[Path] = None) -> DropPrep:
    """Скопировать файлы очереди в папку-витрину; лишние расширения — пропуск с записью в лог.

    Перетаскивание не эмулируется: Max сам обработает файл, который пользователь бросит
    в его окно. Возвращает `DropPrep` (`folder`, `copied`, `skipped`, `logs`).
    """
    target = Path(folder) if folder else default_drop_folder()
    result = DropPrep(folder=target)
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        result.folder = None
        result.logs.append(f"❌ Не удалось создать папку для перетаскивания {target}: {e}")
        return result
    for raw in files:
        file = Path(raw)
        if not file.is_file():
            result.skipped.append(file)
            result.logs.append(f"⏭️ Пропущен (не файл): {file}")
            continue
        if file.suffix.lower() not in DROP_EXTS:
            result.skipped.append(file)
            result.logs.append(f"⚠️ Пропущен (Max не принимает перетаскиванием "
                               f"{file.suffix or 'файл без расширения'}): {file.name}")
            continue
        dest = target / file.name
        try:
            shutil.copy2(file, dest)
        except shutil.SameFileError:
            pass
        except OSError as e:
            result.skipped.append(file)
            result.logs.append(f"❌ Не удалось скопировать {file.name}: {e}")
            continue
        result.copied.append(dest)
        result.logs.append(f"📄 Подготовлен для перетаскивания: {dest}")
    if result.copied:
        result.logs.append(f"ℹ️ Файлов готово к перетаскиванию: {len(result.copied)}. "
                           f"Программа не эмулирует перетаскивание: перетащите файл "
                           f"из {target} в окно 3ds Max вручную")
    return result
