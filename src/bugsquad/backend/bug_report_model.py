"""Locally persisted, editable structured bug reports."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar

from PySide6.QtCore import (
    Property,
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QPersistentModelIndex,
    Qt,
    Signal,
    Slot,
)

_INVALID_INDEX = QModelIndex()


class BugReportModel(QAbstractListModel):
    """Store reports in the user data directory and expose them to QML."""

    report_count_changed = Signal()
    error = Signal(str)
    _fields = (
        "id",
        "title",
        "game",
        "severity",
        "status",
        "updated",
        "description",
        "steps",
        "expected",
        "actual",
    )
    _role_fields: ClassVar[dict[int, str]] = {
        int(Qt.ItemDataRole.UserRole) + 1: "id",
        **{
            int(Qt.ItemDataRole.UserRole) + i + 2: field
            for i, field in enumerate(_fields)
            if field != "id"
        },
    }
    _roles: ClassVar[dict[int, QByteArray]] = {
        role: QByteArray(("reportId" if field == "id" else field).encode())
        for role, field in _role_fields.items()
    }

    def __init__(self, path: Path, parent=None) -> None:
        super().__init__(parent)
        self._path = path
        self._reports: list[dict[str, str]] = []
        self._load()

    def roleNames(self) -> dict[int, QByteArray]:
        return self._roles

    def rowCount(
        self, parent: QModelIndex | QPersistentModelIndex = _INVALID_INDEX
    ) -> int:
        return 0 if parent.isValid() else len(self._reports)

    @Property(int, notify=report_count_changed)
    def count(self) -> int:
        return len(self._reports)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> object | None:
        if not index.isValid() or not 0 <= index.row() < len(self._reports):
            return None
        field = self._role_fields.get(role)
        if field is None:
            return None
        return self._reports[index.row()].get(field, "")

    def _load(self) -> None:
        try:
            value = json.loads(self._path.read_text(encoding="utf-8"))
            self._reports = value if isinstance(value, list) else []
        except (OSError, json.JSONDecodeError):
            self._reports = []
        self._sort()

    def _save(self) -> bool:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temp = self._path.with_suffix(".tmp")
            temp.write_text(json.dumps(self._reports, indent=2), encoding="utf-8")
            temp.replace(self._path)
        except OSError as exc:
            self.error.emit(f"Could not save report: {exc}")
            return False
        self.report_count_changed.emit()
        return True

    def _sort(self) -> None:
        self._reports.sort(key=lambda item: item.get("updated", ""), reverse=True)

    @Slot(str, str, str, str, str, str, str, str, result=str)
    def create_report(
        self,
        title: str,
        game: str,
        severity: str,
        description: str,
        steps: str,
        expected: str,
        actual: str,
        status: str = "Open",
    ) -> str:
        if not title.strip():
            self.error.emit("Enter a report title.")
            return ""
        report_id = str(uuid.uuid4())
        self._reports.append(
            {
                "id": report_id,
                "title": title.strip(),
                "game": game.strip(),
                "severity": severity,
                "status": status,
                "updated": datetime.now(UTC).isoformat(timespec="seconds"),
                "description": description.strip(),
                "steps": steps.strip(),
                "expected": expected.strip(),
                "actual": actual.strip(),
            }
        )
        self._sort()
        self.beginResetModel()
        self.endResetModel()
        return report_id if self._save() else ""

    @Slot(str, result="QVariantMap")
    def report(self, report_id: str) -> dict[str, str]:
        return next(
            (dict(item) for item in self._reports if item["id"] == report_id), {}
        )

    @Slot(result=str)
    def first_report_id(self) -> str:
        return self._reports[0]["id"] if self._reports else ""

    @Slot(str, result=str)
    def markdown(self, report_id: str) -> str:
        item = next(
            (entry for entry in self._reports if entry["id"] == report_id), None
        )
        if not item:
            return ""
        return (
            f"# {item['title']}\n\n"
            f"- **Game:** {item['game'] or 'Unspecified'}\n"
            f"- **Severity:** {item['severity']}\n"
            f"- **Status:** {item['status']}\n\n"
            f"## Description\n{item['description'] or 'None provided'}\n\n"
            f"## Steps to reproduce\n{item['steps'] or 'None provided'}\n\n"
            f"## Expected result\n{item['expected'] or 'None provided'}\n\n"
            f"## Actual result\n{item['actual'] or 'None provided'}\n"
        )

    @Slot(str, str)
    def set_status(self, report_id: str, status: str) -> None:
        item = next(
            (entry for entry in self._reports if entry["id"] == report_id), None
        )
        if item and status in ("Open", "In Progress", "Resolved", "Won't Fix"):
            item["status"] = status
            item["updated"] = datetime.now(UTC).isoformat(timespec="seconds")
            self._sort()
            self.beginResetModel()
            self.endResetModel()
            self._save()

    @Slot(str)
    def remove_report(self, report_id: str) -> None:
        updated = [item for item in self._reports if item["id"] != report_id]
        if len(updated) != len(self._reports):
            self._reports = updated
            self.beginResetModel()
            self.endResetModel()
            self._save()

    @Slot(str, str, result=bool)
    def export_markdown(self, report_id: str, filename: str) -> bool:
        item = next(
            (entry for entry in self._reports if entry["id"] == report_id), None
        )
        if not item or not filename:
            return False
        text = self.markdown(report_id)
        try:
            Path(filename).write_text(text, encoding="utf-8")
        except OSError as exc:
            self.error.emit(f"Could not export report: {exc}")
            return False
        return True
