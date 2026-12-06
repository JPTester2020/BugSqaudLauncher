"""Vendor-neutral system metrics plus an optional NVIDIA NVML provider."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import TypeVar

import psutil

from bugsquad.backend.hardware.models import GpuMetrics, HardwareSnapshot

_Value = TypeVar("_Value")


class SystemMetricsProvider:
    """Collect CPU and memory data using psutil's cross-platform interfaces."""

    def sample(self, gpu: GpuMetrics | None = None) -> HardwareSnapshot:
        memory = psutil.virtual_memory()
        try:
            frequency = psutil.cpu_freq()
            clock_mhz = frequency.current if frequency else None
        except (NotImplementedError, OSError):
            clock_mhz = None

        return HardwareSnapshot(
            timestamp=datetime.now(UTC).isoformat(timespec="seconds"),
            cpu_percent=psutil.cpu_percent(interval=None),
            cpu_temperature_celsius=self._cpu_temperature(),
            cpu_clock_mhz=clock_mhz,
            logical_cpu_count=psutil.cpu_count(logical=True) or 0,
            physical_cpu_count=psutil.cpu_count(logical=False),
            memory_used_bytes=memory.used,
            memory_available_bytes=memory.available,
            memory_total_bytes=memory.total,
            gpu=gpu,
        )

    @staticmethod
    def _cpu_temperature() -> float | None:
        sensor_reader = getattr(psutil, "sensors_temperatures", None)
        if sensor_reader is None:
            return None
        try:
            temperatures = sensor_reader(fahrenheit=False)
        except (NotImplementedError, OSError):
            return None
        readings = [
            sensor.current
            for name, sensors in temperatures.items()
            if any(
                term in name.casefold()
                for term in ("cpu", "coretemp", "k10temp", "acpitz")
            )
            for sensor in sensors
            if sensor.current is not None
        ]
        return max(readings) if readings else None


class NvidiaMetricsProvider:
    """Read optional NVIDIA metrics through NVML when a compatible driver exists."""

    def __init__(self) -> None:
        import pynvml

        self._nvml = pynvml
        self._handle = None
        self._initialized = False
        try:
            self._nvml.nvmlInit()
            self._initialized = True
            if self._nvml.nvmlDeviceGetCount() > 0:
                self._handle = self._nvml.nvmlDeviceGetHandleByIndex(0)
        except self._nvml.NVMLError:
            self._handle = None

    @property
    def available(self) -> bool:
        return self._handle is not None

    def sample(self) -> GpuMetrics | None:
        if self._handle is None:
            return None

        name = self._read(
            lambda: self._nvml.nvmlDeviceGetName(self._handle), "NVIDIA GPU"
        )
        if isinstance(name, bytes):
            name = name.decode("utf-8", errors="replace")
        utilization = self._read(
            lambda: self._nvml.nvmlDeviceGetUtilizationRates(self._handle).gpu
        )
        temperature = self._read(
            lambda: self._nvml.nvmlDeviceGetTemperature(
                self._handle, self._nvml.NVML_TEMPERATURE_GPU
            )
        )
        clock = self._read(
            lambda: self._nvml.nvmlDeviceGetClockInfo(
                self._handle, self._nvml.NVML_CLOCK_GRAPHICS
            )
        )
        memory = self._read(lambda: self._nvml.nvmlDeviceGetMemoryInfo(self._handle))
        power_milliwatts = self._read(
            lambda: self._nvml.nvmlDeviceGetPowerUsage(self._handle)
        )
        return GpuMetrics(
            name=str(name),
            utilization_percent=float(utilization) if utilization is not None else None,
            temperature_celsius=int(temperature) if temperature is not None else None,
            clock_mhz=int(clock) if clock is not None else None,
            memory_used_bytes=int(memory.used) if memory is not None else None,
            memory_total_bytes=int(memory.total) if memory is not None else None,
            power_watts=(
                float(power_milliwatts) / 1000 if power_milliwatts is not None else None
            ),
        )

    def close(self) -> None:
        if self._initialized:
            try:
                self._nvml.nvmlShutdown()
            except self._nvml.NVMLError:
                pass
            self._handle = None
            self._initialized = False

    def _read(
        self, read_value: Callable[[], _Value], fallback: _Value | None = None
    ) -> _Value | None:
        try:
            return read_value()
        except self._nvml.NVMLError:
            return fallback
