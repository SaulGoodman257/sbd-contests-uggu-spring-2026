"""Вспомогательная диагностика состояния ДВБ."""

from __future__ import annotations


LIMITS = {
    "rpm_warn": 260.0,
    "rpm_stop": 320.0,
    "pressure_warn": 175.0,
    "pressure_stop": 220.0,
    "vibration_warn": 0.7,
    "vibration_stop": 0.9,
}


def classify_rpm(rpm: float) -> str:
    if rpm >= LIMITS["rpm_stop"]:
        return "stop"
    if rpm >= LIMITS["rpm_warn"]:
        return "warn"
    return "ok"


def classify_pressure(pressure: float) -> str:
    if pressure >= LIMITS["pressure_stop"]:
        return "stop"
    if pressure >= LIMITS["pressure_warn"]:
        return "warn"
    return "ok"


def classify_vibration(score: float) -> str:
    if score >= LIMITS["vibration_stop"]:
        return "stop"
    if score >= LIMITS["vibration_warn"]:
        return "warn"
    return "ok"


def diagnostic_score(rpm: float, pressure: float, vibration: float) -> int:
    total = 0
    for state in (
        classify_rpm(rpm),
        classify_pressure(pressure),
        classify_vibration(vibration),
    ):
        if state == "warn":
            total += 1
        elif state == "stop":
            total += 3
    return total


def diagnostic_label(rpm: float, pressure: float, vibration: float) -> str:
    score = diagnostic_score(rpm, pressure, vibration)
    if score >= 6:
        return "critical"
    if score >= 3:
        return "degraded"
    if score >= 1:
        return "watch"
    return "normal"


def make_diagnostic_row(rpm: float, pressure: float, vibration: float) -> dict:
    return {
        "rpm": rpm,
        "pressure": pressure,
        "vibration": vibration,
        "rpm_state": classify_rpm(rpm),
        "pressure_state": classify_pressure(pressure),
        "vibration_state": classify_vibration(vibration),
        "score": diagnostic_score(rpm, pressure, vibration),
        "label": diagnostic_label(rpm, pressure, vibration),
    }
