"""QML-facing live hardware metrics and short rolling history."""

from __future__ import annotations

from collections import deque

from PySide6.QtCore import Property, QObject, Signal, Slot

from bugsquad.backend.hardware.models import HardwareSnapshot
from bugsquad.backend.hardware.monitor import HardwareSampler


class HardwareController(QObject):
    """Expose current telemetry and recent history without polling in QML."""

    metrics_changed = Signal()
    status_changed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._snapshot: HardwareSnapshot | None = None
        self._history: deque[dict[str, float]] = deque(maxlen=90)
        self._status = "Starting hardware sensors…"
        self._sampler = HardwareSampler()
        self._sampler.snapshot_ready.connect(self._snapshot_ready)
        self._sampler.provider_message.connect(self._set_status)
        self._sampler.start()

    @Property(float, notify=metrics_changed)
    def cpu_percent(self) -> float:
        return self._snapshot.cpu_percent if self._snapshot else 0.0

    @Property(float, notify=metrics_changed)
    def cpu_temperature(self) -> float:
        value = self._snapshot.cpu_temperature_celsius if self._snapshot else None
        return float(value) if value is not None else -1.0

    @Property(float, notify=metrics_changed)
    def cpu_clock_mhz(self) -> float:
        value = self._snapshot.cpu_clock_mhz if self._snapshot else None
        return float(value) if value is not None else -1.0

    @Property(int, notify=metrics_changed)
    def cpu_logical_count(self) -> int:
        return self._snapshot.logical_cpu_count if self._snapshot else 0

    @Property(int, notify=metrics_changed)
    def cpu_physical_count(self) -> int:
        return (
            self._snapshot.physical_cpu_count
            if self._snapshot and self._snapshot.physical_cpu_count
            else 0
        )

    @Property(float, notify=metrics_changed)
    def memory_percent(self) -> float:
        if not self._snapshot or not self._snapshot.memory_total_bytes:
            return 0.0
        return (
            self._snapshot.memory_used_bytes / self._snapshot.memory_total_bytes * 100
        )

    @Property(float, notify=metrics_changed)
    def memory_used_gb(self) -> float:
        return self._snapshot.memory_used_bytes / 1024**3 if self._snapshot else 0.0

    @Property(float, notify=metrics_changed)
    def memory_available_gb(self) -> float:
        return (
            self._snapshot.memory_available_bytes / 1024**3 if self._snapshot else 0.0
        )

    @Property(float, notify=metrics_changed)
    def memory_total_gb(self) -> float:
        return self._snapshot.memory_total_bytes / 1024**3 if self._snapshot else 0.0

    @Property(bool, notify=metrics_changed)
    def gpu_available(self) -> bool:
        return bool(self._snapshot and self._snapshot.gpu)

    @Property(str, notify=metrics_changed)
    def gpu_name(self) -> str:
        return self._snapshot.gpu.name if self._snapshot and self._snapshot.gpu else ""

    @Property(float, notify=metrics_changed)
    def gpu_percent(self) -> float:
        value = (
            self._snapshot.gpu.utilization_percent
            if self._snapshot and self._snapshot.gpu
            else None
        )
        return float(value) if value is not None else -1.0

    @Property(int, notify=metrics_changed)
    def gpu_temperature(self) -> int:
        value = (
            self._snapshot.gpu.temperature_celsius
            if self._snapshot and self._snapshot.gpu
            else None
        )
        return value if value is not None else -1

    @Property(int, notify=metrics_changed)
    def gpu_clock_mhz(self) -> int:
        value = (
            self._snapshot.gpu.clock_mhz
            if self._snapshot and self._snapshot.gpu
            else None
        )
        return value if value is not None else -1

    @Property(float, notify=metrics_changed)
    def gpu_memory_used_gb(self) -> float:
        gpu = self._snapshot.gpu if self._snapshot else None
        return (
            float(gpu.memory_used_bytes / 1024**3)
            if gpu and gpu.memory_used_bytes is not None
            else -1.0
        )

    @Property(float, notify=metrics_changed)
    def gpu_memory_total_gb(self) -> float:
        gpu = self._snapshot.gpu if self._snapshot else None
        return (
            float(gpu.memory_total_bytes / 1024**3)
            if gpu and gpu.memory_total_bytes is not None
            else -1.0
        )

    @Property(float, notify=metrics_changed)
    def gpu_power_watts(self) -> float:
        value = (
            self._snapshot.gpu.power_watts
            if self._snapshot and self._snapshot.gpu
            else None
        )
        return float(value) if value is not None else -1.0

    @Property(list, notify=metrics_changed)
    def history(self) -> list[dict[str, float]]:
        return list(self._history)

    @Property(str, notify=status_changed)
    def status(self) -> str:
        return self._status

    @Property(str, constant=True)
    def fps_status(self) -> str:
        return "Import a PresentMon CSV on Dashboard to inspect FPS and frametimes."

    @Slot(object)
    def _snapshot_ready(self, snapshot: HardwareSnapshot) -> None:
        self._snapshot = snapshot
        gpu_percent = (
            snapshot.gpu.utilization_percent
            if snapshot.gpu and snapshot.gpu.utilization_percent is not None
            else -1.0
        )
        self._history.append(
            {
                "cpu": snapshot.cpu_percent,
                "memory": snapshot.memory_used_bytes
                / snapshot.memory_total_bytes
                * 100,
                "gpu": float(gpu_percent),
            }
        )
        self.metrics_changed.emit()

    @Slot(str)
    def _set_status(self, status: str) -> None:
        self._status = status
        self.status_changed.emit(status)

    @Slot()
    def shutdown(self) -> None:
        """Stop the sampler before the application exits."""
        self._sampler.stop()
