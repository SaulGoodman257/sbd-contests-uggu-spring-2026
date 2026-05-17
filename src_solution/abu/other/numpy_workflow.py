"""Вычисления на numpy, вынесенные из ДВБ."""

from __future__ import annotations

import numpy as np


def smooth_vibration_window(samples: list[float], window: int = 5) -> float:
    """Вернуть среднее по последнему окну вибраций."""
    if not samples:
        return 0.0
    return float(np.mean(np.array(samples[-window:], dtype=np.float64)))
