"""Immutable snapshots returned by hardware telemetry providers."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GpuMetrics:
    name: str
    utilization_percent: float | None
    temperature_celsius: int | None
    clock_mhz: int | None
    memory_used_bytes: int | None
    memory_total_bytes: int | None
    power_watts: float | None


@dataclass(frozen=True, slots=True)
class HardwareSnapshot:
    timestamp: str
    cpu_percent: float
    cpu_temperature_celsius: float | None
    cpu_clock_mhz: float | None
    logical_cpu_count: int
    physical_cpu_count: int | None
    memory_used_bytes: int
    memory_available_bytes: int
    memory_total_bytes: int
    gpu: GpuMetrics | None
