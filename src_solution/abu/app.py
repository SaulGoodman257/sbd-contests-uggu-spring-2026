"""HTTP API АБУ для конкурсного решения."""

from __future__ import annotations

import os
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src_solution.abu.other.numpy_workflow import smooth_vibration_window
from src_solution.abu.other.pseudo_ai import anomaly_vibration, regime_suggest
from src_solution.abu.other.pseudo_ai import risk_flag
from src_solution.abu.tcb.event_log import EventLevel, default_log
from src_solution.abu.tcb.safety import enforce_depth_cap, enforce_rpm_cap
from src_solution.abu.tcb.safety import should_emergency_stop
from src_solution.abu.tcb.sys.ipc import Event
from src_solution.abu.tcb.sys.route_guard import RouteGuard

app = FastAPI(title="АБУ (solution)", version="0.1.0")
route_guard = RouteGuard()


class MissionIn(BaseModel):
    """Входное задание на бурение."""

    target_depth_m: float = Field(gt=0, le=200)
    max_rpm: float = Field(default=300.0, gt=0)


class MissionState(BaseModel):
    """Состояние активной миссии."""

    mission_id: str
    target_depth_m: float
    depth_m: float = 0.0
    rpm: float = 0.0
    torque_nm: float = 2000.0
    pressure: float = 120.0
    vibration_samples: list[float] = Field(default_factory=list)
    status: str = "running"


class AISuggestIn(BaseModel):
    """Вход для недоверенной рекомендации режима."""

    depth_m: float = Field(ge=0)
    torque_nm: float = Field(ge=0)


_mission: MissionState | None = None


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    """Проверка работоспособности сервиса."""
    default_log.record(EventLevel.INFO, "health_check")
    return {"status": "ok", "service": "abu"}


@app.get("/api/v1/events/ring")
async def events_ring() -> dict[str, list[str]]:
    """Снимок кольцевого буфера."""
    return {"lines": default_log.ring_snapshot()}


@app.get("/api/v1/events/full")
async def events_full_tail() -> dict[str, str]:
    """Хвост полного журнала."""
    return {"log": default_log.read_full_tail()}


@app.get("/api/v1/status")
async def status() -> dict[str, Any]:
    """Текущий статус АБУ и телеметрия."""
    if _mission is None:
        return {"idle": True}
    m = _mission
    vibration = (
        anomaly_vibration(m.vibration_samples)
        if m.vibration_samples
        else 0.0
    )
    return {
        "idle": False,
        "mission_id": m.mission_id,
        "depth_m": m.depth_m,
        "rpm": m.rpm,
        "torque_nm": m.torque_nm,
        "pressure": m.pressure,
        "vibration_score": vibration,
        "risk": risk_flag(vibration, m.pressure, m.depth_m),
        "mission_status": m.status,
    }


@app.post("/api/v1/missions")
async def start_mission(body: MissionIn) -> dict[str, Any]:
    """Принять новое задание."""
    global _mission
    mid = str(uuid.uuid4())
    _mission = MissionState(
        mission_id=mid,
        target_depth_m=body.target_depth_m,
        rpm=min(150.0, body.max_rpm),
    )
    default_log.record(
        EventLevel.INFO,
        f"mission_started mission_id={mid} "
        f"target_depth_m={body.target_depth_m}",
    )
    return {"accepted": True, "mission_id": mid}


@app.get("/api/v1/missions/current")
async def current_mission() -> dict[str, Any]:
    """Вернуть текущую миссию или 404."""
    if _mission is None:
        raise HTTPException(status_code=404, detail="нет активной миссии")
    return _mission.model_dump()


@app.post("/api/v1/missions/tick")
async def tick_step() -> dict[str, Any]:
    """Выполнить один шаг симуляции бурения."""
    if _mission is None:
        raise HTTPException(status_code=400, detail="нет миссии")
    m = _mission
    if m.status != "running":
        return {"done": True, "status": m.status}

    m.depth_m = round(min(m.depth_m + 0.5, m.target_depth_m), 2)
    m.vibration_samples.append(0.1 + 0.05 * (m.depth_m % 3))
    smooth = smooth_vibration_window(m.vibration_samples)
    m.torque_nm = 2000 + m.depth_m * 30
    m.pressure = 120 + m.depth_m * 0.4
    m.rpm = min(
        _safe_ai_rpm(m.depth_m, m.torque_nm),
        _env_float("ABU_MAX_RPM", 300),
    )

    vibration = anomaly_vibration(m.vibration_samples)
    risk = risk_flag(vibration, m.pressure, m.depth_m)
    default_log.record(
        EventLevel.INFO,
        f"tick depth={m.depth_m} smooth={smooth:.4f}",
    )
    if risk == "high":
        default_log.record(
            EventLevel.WARNING,
            f"risk_high depth_m={m.depth_m:.2f}",
        )
    if not enforce_depth_cap(m.depth_m, m.target_depth_m + 1e-6):
        m.status = "stopped_depth"
        default_log.record(EventLevel.WARNING, "mission_stopped_depth_cap")
    if not enforce_rpm_cap(m.rpm, _env_float("ABU_MAX_RPM", 400)):
        m.status = "stopped_rpm"
        default_log.record(EventLevel.ERROR, "mission_stopped_rpm_cap")
    if should_emergency_stop(risk, vibration):
        m.status = "emergency"
        default_log.record(EventLevel.CRITICAL, "emergency_stop_triggered")
    if m.depth_m >= m.target_depth_m and m.status == "running":
        m.status = "completed"
        default_log.record(EventLevel.INFO, "mission_completed_target_depth")
    return {"mission": m.model_dump(), "risk": risk}


@app.post("/api/v1/ai/suggest")
async def ai_suggest(body: AISuggestIn) -> dict[str, float]:
    """Рекомендация режима через контролируемый IPC-маршрут."""
    route_guard.require(
        Event(
            "tcb_controller",
            "other_ai",
            "suggest_regime",
            body.model_dump(),
        ),
    )
    rpm, feed = regime_suggest(body.depth_m, body.torque_nm)
    return {"suggested_rpm": rpm, "suggested_feed_mm_rev": feed}


def _safe_ai_rpm(depth_m: float, torque_nm: float) -> float:
    route_guard.require(
        Event(
            "tcb_controller",
            "other_ai",
            "suggest_regime",
            {"depth_m": depth_m, "torque_nm": torque_nm},
        ),
    )
    rpm, _feed = regime_suggest(depth_m, torque_nm)
    return rpm


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)))
    except ValueError:
        return default
