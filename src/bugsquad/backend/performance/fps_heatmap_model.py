"""Build a frame-time heatmap from genuine PresentMon CSV samples."""

from __future__ import annotations

import csv
import math
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

_WINDOW_SECONDS = 60
_FRAME_TIME_COLUMNS = (
    "MsBetweenDisplayChange",
    "MsBetweenPresents",
    "msBetweenPresents",
    "DisplayedTime",
    "FrameTime",
    "Frametime",
    "frame_time_ms",
)


class FpsHeatmapModel(QObject):
    """Load real frame times and group them into per-second FPS bands."""

    changed = Signal()
    error = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._filename = ""
        self._status = "Select a PresentMon CSV to view frame-time bands."
        self._average_fps = 0.0
        self._one_percent_low = 0.0
        self._sample_count = 0
        self._duration_seconds = 0.0
        self._heat: list[dict[str, object]] = []

    @Property(str, notify=changed)
    def status(self) -> str:
        return self._status

    @Property(str, notify=changed)
    def filename(self) -> str:
        return self._filename

    @Property(float, notify=changed)
    def average_fps(self) -> float:
        return self._average_fps

    @Property(float, notify=changed)
    def one_percent_low(self) -> float:
        return self._one_percent_low

    @Property(int, notify=changed)
    def sample_count(self) -> int:
        return self._sample_count

    @Property(float, notify=changed)
    def duration_seconds(self) -> float:
        return self._duration_seconds

    @Property(list, notify=changed)
    def heat(self) -> list[dict[str, object]]:
        return self._heat

    @Property(bool, notify=changed)
    def has_data(self) -> bool:
        return self._sample_count > 0

    @Slot(str, result=bool)
    def load_csv(self, file_url: str) -> bool:
        url = QUrl(file_url)
        filename = url.toLocalFile() if url.isLocalFile() else file_url
        path = Path(filename)
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                fields = [field.strip() for field in (reader.fieldnames or [])]
                columns = {field.casefold(): field for field in fields}
                candidates = [
                    columns[name.casefold()]
                    for name in _FRAME_TIME_COLUMNS
                    if name.casefold() in columns
                ]
                if not candidates:
                    raise ValueError(
                        "No frame-time column found. Choose a PresentMon CSV with "
                        "MsBetweenDisplayChange or MsBetweenPresents data."
                    )
                frame_times = []
                for row in reader:
                    for column in candidates:
                        try:
                            frame_time = float(row.get(column, ""))
                        except (TypeError, ValueError):
                            continue
                        if math.isfinite(frame_time) and 0.1 <= frame_time <= 5000:
                            frame_times.append(frame_time)
                            break
        except (OSError, UnicodeError, csv.Error, ValueError) as exc:
            self._status = (
                str(exc)
                if isinstance(exc, ValueError)
                else f"Could not read CSV: {exc}"
            )
            self._heat = []
            self._filename = ""
            self._average_fps = 0.0
            self._one_percent_low = 0.0
            self._duration_seconds = 0.0
            self._sample_count = 0
            self.changed.emit()
            self.error.emit(self._status)
            return False

        if not frame_times:
            self._status = "The selected CSV contains no valid frame-time samples."
            self._heat = []
            self._filename = ""
            self._average_fps = 0.0
            self._one_percent_low = 0.0
            self._duration_seconds = 0.0
            self._sample_count = 0
            self.changed.emit()
            self.error.emit(self._status)
            return False

        duration = sum(frame_times) / 1000
        self._sample_count = len(frame_times)
        self._duration_seconds = duration
        self._average_fps = len(frame_times) / duration
        slow_count = max(1, math.ceil(len(frame_times) * 0.01))
        slow_frames = sorted(frame_times, reverse=True)[:slow_count]
        self._one_percent_low = 1000 / (sum(slow_frames) / len(slow_frames))
        self._filename = path.name
        self._status = (
            f"{path.name} · {len(frame_times):,} frames · "
            f"{self._format_duration(duration)} captured"
        )
        self._heat = self._build_heatmap(frame_times, duration)
        self.changed.emit()
        return True

    @staticmethod
    def _format_duration(seconds: float) -> str:
        whole = int(seconds)
        return f"{whole // 60}:{whole % 60:02d}" if whole >= 60 else f"{seconds:.1f}s"

    @staticmethod
    def _build_heatmap(
        frame_times: list[float], duration: float
    ) -> list[dict[str, object]]:
        definitions = (
            ("< 30 FPS", "#E77D78"),
            ("30–60 FPS", "#F0A35A"),
            ("60–120 FPS", "#9AC0F9"),
            ("120+ FPS", "#DEFD17"),
        )
        columns = min(
            _WINDOW_SECONDS, max(1, math.ceil(min(duration, _WINDOW_SECONDS)))
        )
        counts = [[0] * columns for _ in definitions]
        elapsed = 0.0
        start = max(0.0, duration - _WINDOW_SECONDS)
        for frame_time in frame_times:
            elapsed += frame_time / 1000
            if elapsed < start:
                continue
            column = min(columns - 1, int(elapsed - start))
            band = (
                0
                if frame_time >= 33.333
                else 1
                if frame_time >= 16.667
                else 2
                if frame_time >= 8.333
                else 3
            )
            counts[band][column] += 1

        rows = []
        for (label, color), row_counts in zip(definitions, counts, strict=True):
            peak = max(row_counts, default=0)
            rows.append(
                {
                    "label": label,
                    "color": color,
                    "cells": [count / peak if peak else 0.0 for count in row_counts],
                }
            )
        return rows
