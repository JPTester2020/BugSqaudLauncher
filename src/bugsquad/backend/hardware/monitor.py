"""Non-blocking periodic sampler for system and optional GPU metrics."""

from __future__ import annotations

import threading

from PySide6.QtCore import QThread, Signal

from bugsquad.backend.hardware.models import HardwareSnapshot
from bugsquad.backend.hardware.providers import (
    NvidiaMetricsProvider,
    SystemMetricsProvider,
)


class HardwareSampler(QThread):
    """Collect metrics off the GUI thread and emit immutable snapshots."""

    snapshot_ready = Signal(object)
    provider_message = Signal(str)

    def __init__(self, interval_seconds: float = 1.0) -> None:
        super().__init__()
        self._interval_seconds = max(0.25, interval_seconds)
        self._stop_event = threading.Event()

    def stop(self) -> None:
        """Ask the worker to stop and wait for its current sample to finish."""
        self._stop_event.set()
        if self.isRunning():
            self.wait(3000)

    def run(self) -> None:
        self._stop_event.clear()
        system_provider = SystemMetricsProvider()
        gpu_provider: NvidiaMetricsProvider | None
        try:
            gpu_provider = NvidiaMetricsProvider()
        except (ImportError, OSError) as error:
            gpu_provider = None
            self.provider_message.emit(f"NVIDIA metrics unavailable: {error}")

        if gpu_provider is not None and not gpu_provider.available:
            self.provider_message.emit(
                "NVIDIA GPU telemetry is unavailable; other GPU providers are not connected yet."
            )
        elif gpu_provider is not None:
            self.provider_message.emit(
                "System monitoring active · NVIDIA telemetry available."
            )
        else:
            self.provider_message.emit("System CPU and memory monitoring active.")

        try:
            while not self._stop_event.is_set():
                gpu = gpu_provider.sample() if gpu_provider is not None else None
                snapshot: HardwareSnapshot = system_provider.sample(gpu)
                self.snapshot_ready.emit(snapshot)
                self._stop_event.wait(self._interval_seconds)
        finally:
            if gpu_provider is not None:
                gpu_provider.close()
