"""Тесты доверенных safety-проверок."""

from __future__ import annotations

from src_solution.abu.tcb.safety import enforce_depth_cap, enforce_rpm_cap
from src_solution.abu.tcb.safety import should_emergency_stop


def test_depth_cap_allows_equal_limit() -> None:
    """Граница глубины включительная."""
    assert enforce_depth_cap(10.0, 10.0) is True
    assert enforce_depth_cap(10.1, 10.0) is False


def test_rpm_cap_blocks_excess() -> None:
    """ДВБ блокирует превышение оборотов."""
    assert enforce_rpm_cap(299.0, 300.0) is True
    assert enforce_rpm_cap(301.0, 300.0) is False


def test_emergency_stop_uses_risk_and_vibration() -> None:
    """Высокий риск или вибрация требуют остановки."""
    assert should_emergency_stop("high", 0.1) is True
    assert should_emergency_stop("low", 0.95) is True
    assert should_emergency_stop("medium", 0.2) is False
