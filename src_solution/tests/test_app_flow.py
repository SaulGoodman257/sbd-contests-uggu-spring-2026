"""Функциональные проверки HTTP API решения."""

from __future__ import annotations

import asyncio
import os

import httpx

from src_solution.abu.app import app


def test_solution_health() -> None:
    """Health endpoint отвечает статусом ok."""
    response = _request("GET", "/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_solution_mission_flow_completes() -> None:
    """Миссия принимается и доходит до завершения."""
    started = _request(
        "POST",
        "/api/v1/missions",
        json={"target_depth_m": 0.5, "max_rpm": 200.0},
    )
    assert started.status_code == 200
    for _ in range(5):
        tick = _request("POST", "/api/v1/missions/tick")
        assert tick.status_code == 200
        if tick.json().get("mission", {}).get("status") == "completed":
            break
    status = _request("GET", "/api/v1/status").json()
    assert status["mission_status"] == "completed"


def test_solution_tick_without_mission_fails() -> None:
    """Тик без активной миссии возвращает ошибку."""
    from src_solution.abu import app as app_mod

    app_mod._mission = None
    assert _request("POST", "/api/v1/missions/tick").status_code == 400


def test_solution_rpm_cap_from_environment() -> None:
    """Ограничение оборотов применяется после недоверенной рекомендации."""
    os.environ["ABU_MAX_RPM"] = "100"
    try:
        _request("POST", "/api/v1/missions", json={"target_depth_m": 1.0})
        body = _request("POST", "/api/v1/missions/tick").json()
        assert body["mission"]["rpm"] <= 100
    finally:
        del os.environ["ABU_MAX_RPM"]


def _request(method: str, path: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://abu.test",
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(run())
