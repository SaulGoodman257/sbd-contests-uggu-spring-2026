"""Тесты route guard и IPC-политик."""

from __future__ import annotations

import pytest

from src_solution.abu.tcb.sys.ipc import Event
from src_solution.abu.tcb.sys.route_guard import RouteGuard
from src_solution.abu.tcb.sys.route_guard import load_allows


@pytest.mark.security
def test_route_guard_allows_declared_policy() -> None:
    """Разрешенный маршрут проходит по белому списку policies."""
    guard = RouteGuard()
    event = Event("tcb_controller", "other_ai", "suggest_regime", {})
    assert guard.check(event) is True
    assert ("tcb_controller", "other_ai", "suggest_regime") in load_allows()


@pytest.mark.security
def test_route_guard_denies_unknown_policy() -> None:
    """Запрет по умолчанию блокирует неизвестный IPC-маршрут."""
    guard = RouteGuard()
    event = Event("other_ai", "tcb_controller", "overwrite_rpm", {})
    with pytest.raises(PermissionError):
        guard.require(event)


@pytest.mark.security
def test_route_guard_rejects_non_event() -> None:
    """Guard не принимает произвольный объект вместо Event."""
    assert RouteGuard().check({"source": "tcb_controller"}) is False
