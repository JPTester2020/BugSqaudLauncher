"""Live, filterable tails of user-selected game log files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import ClassVar

from PySide6.QtCore import (
    Property,
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QPersistentModelIndex,
    QSettings,
    Qt,
    QUrl,
    Signal,
    Slot,
)

_INVALID_INDEX = QModelIndex()
_LOGURU_LINE = re.compile(
    r"^(?P<timestamp>.*?)\s+\|\s+(?P<level>[A-Z]+)\s+\|\s+"
    r"(?P<source>.*?)\s+-\s+(?P<message>.*)$"
)
_TIMESTAMP_PREFIX = re.compile(
    r"^\[?(?P<timestamp>\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d"
    r"(?:[.,]\d+)?(?:\s*[+-]\d\d:?\d\d)?)\]?\s*(?P<message>.*)$"
)
_LEVEL = re.compile(
    r"\b(CRITICAL|FATAL|ERROR|ERR|WARNING|WARN|INFO|DEBUG|TRACE)\b",
    re.IGNORECASE,
)
_LEVEL_NAMES = {"FATAL": "CRITICAL", "ERR": "ERROR", "WARN": "WARNING"}
_INITIAL_TAIL_BYTES = 384 * 1024
_MAX_ENTRIES = 3000


class DiagnosticsModel(QAbstractListModel):
    """Watch selected game logs by incrementally reading appended file data."""

    sources_changed = Signal()
    _role_fields: ClassVar[dict[int, str]] = {
        int(Qt.ItemDataRole.UserRole) + 1: "timestamp",
        int(Qt.ItemDataRole.UserRole) + 2: "level",
        int(Qt.ItemDataRole.UserRole) + 3: "source",
        int(Qt.ItemDataRole.UserRole) + 4: "message",
    }
    _roles: ClassVar[dict[int, QByteArray]] = {
        role: QByteArray(field.encode()) for role, field in _role_fields.items()
    }

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._settings = QSettings()
        saved_value = self._settings.value("diagnostics/gameLogFiles", [])
        saved = saved_value if isinstance(saved_value, list) else []
        self._paths = [str(item) for item in saved if str(item).strip()]
        self._offsets: dict[str, int] = {}
        self._mtimes: dict[str, int] = {}
        self._partials: dict[str, str] = {}
        self._entries: list[dict[str, str]] = []
        self._visible: list[dict[str, str]] = []
        self._search = ""
        self._level = "All levels"
        self.refresh()

    def roleNames(self) -> dict[int, QByteArray]:
        return self._roles

    def rowCount(
        self, parent: QModelIndex | QPersistentModelIndex = _INVALID_INDEX
    ) -> int:
        return 0 if parent.isValid() else len(self._visible)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object | None:
        if not index.isValid() or not 0 <= index.row() < len(self._visible):
            return None
        field = self._role_fields.get(role)
        return self._visible[index.row()].get(field, "") if field else None

    @Property(list, notify=sources_changed)
    def files(self) -> list[str]:
        return self._paths.copy()

    @Slot("QVariantList")
    def add_log_files(self, selected: list[str]) -> None:
        added = []
        for item in selected:
            value = str(item)
            url = QUrl(value)
            path = url.toLocalFile() if url.isLocalFile() else value
            clean_path = str(Path(path))
            if clean_path not in self._paths:
                self._paths.append(clean_path)
                added.append(clean_path)
        if not added:
            return
        self._settings.setValue("diagnostics/gameLogFiles", self._paths)
        self.sources_changed.emit()
        self.refresh()

    @Slot()
    def clear_log_files(self) -> None:
        if not self._paths:
            return
        self._paths.clear()
        self._offsets.clear()
        self._mtimes.clear()
        self._partials.clear()
        self._entries.clear()
        self._settings.setValue("diagnostics/gameLogFiles", [])
        self.sources_changed.emit()
        self._apply_filter()

    @Slot()
    def refresh(self) -> None:
        for value in self._paths:
            path = Path(value)
            key = str(path)
            try:
                file_info = path.stat()
                size = file_info.st_size
                offset = self._offsets.get(key, -1)
                modified = file_info.st_mtime_ns
                reset = (
                    offset < 0
                    or size < offset
                    or (size <= offset and self._mtimes.get(key) != modified)
                )
                if reset:
                    if offset >= 0:
                        self._entries = [
                            entry for entry in self._entries if entry["file"] != key
                        ]
                    offset = max(0, size - _INITIAL_TAIL_BYTES)
                    self._partials[key] = ""
                with path.open("rb") as stream:
                    stream.seek(offset)
                    chunk = stream.read()
                    self._offsets[key] = stream.tell()
                    self._mtimes[key] = modified
            except OSError:
                continue
            if not chunk:
                continue
            text = self._partials.get(key, "") + chunk.decode("utf-8", errors="replace")
            lines = text.splitlines()
            self._partials[key] = (
                "" if text.endswith(("\n", "\r")) else lines.pop() if lines else text
            )
            if reset and offset:
                lines = lines[1:] if lines else []
            for line in lines:
                self._entries.append(self._parse_line(path.name, line, key))
        if len(self._entries) > _MAX_ENTRIES:
            self._entries = self._entries[-_MAX_ENTRIES:]
        self._apply_filter()

    @staticmethod
    def _parse_line(filename: str, line: str, file_path: str) -> dict[str, str]:
        loguru = _LOGURU_LINE.match(line)
        if loguru:
            values = loguru.groupdict()
            level = _LEVEL_NAMES.get(values["level"], values["level"])
            source = f"{filename} · {values['source']}"
            timestamp = values["timestamp"]
            message = values["message"]
        else:
            match = _TIMESTAMP_PREFIX.match(line)
            timestamp = match["timestamp"] if match else ""
            message = match["message"] if match else line
            level_match = _LEVEL.search(line)
            level = (
                _LEVEL_NAMES.get(level_match[1].upper(), level_match[1].upper())
                if level_match
                else "LOG"
            )
            source = filename
        return {
            "timestamp": timestamp,
            "level": level,
            "source": source,
            "message": message[:8000],
            "file": file_path,
        }

    @Slot(str)
    def set_search(self, value: str) -> None:
        if self._search != value:
            self._search = value
            self._apply_filter()

    @Slot(str)
    def set_level(self, value: str) -> None:
        if self._level != value:
            self._level = value
            self._apply_filter()

    def _apply_filter(self) -> None:
        query = self._search.casefold().strip()
        visible = [
            entry
            for entry in reversed(self._entries)
            if (self._level == "All levels" or entry["level"] == self._level)
            and (not query or query in " ".join(entry.values()).casefold())
        ]
        self.beginResetModel()
        self._visible = visible
        self.endResetModel()
