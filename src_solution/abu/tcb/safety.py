"""Критичные проверки безопасности режима бурения."""

from __future__ import annotations

from typing import Literal

RiskLevel = Literal["low", "medium", "high"]


def enforce_depth_cap(depth_m: float, max_depth_m: float) -> bool:
    """Вернуть True, если глубина не превышает допустимый предел."""
    return depth_m <= max_depth_m


def enforce_rpm_cap(rpm: float, max_rpm: float) -> bool:
    """Вернуть True, если обороты не превышают допустимый предел."""
    return rpm <= max_rpm


def should_emergency_stop(
    risk: RiskLevel,
    vibration_score: float,
    vib_threshold: float = 0.9,
) -> bool:
    """Решение ДВБ об аварийной остановке."""
    return risk == "high" or vibration_score >= vib_threshold
