"""Журнал событий ДВБ: кольцевой буфер и файловый хвост."""

from __future__ import annotations

import threading
from collections import deque
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path


class EventLevel(str, Enum):
    """Уровень критичности события."""

    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class EventLog:
    """Потокобезопасный журнал с кольцом последних событий."""

    def __init__(
        self,
        log_dir: Path | None = None,
        ring_size: int = 10,
    ) -> None:
        self._dir = log_dir or Path.cwd() / "var" / "abu_solution_logs"
        self._full_path = self._dir / "abu_events_full.log"
        self._ring_path = self._dir / "abu_events_ring.txt"
        self._ring: deque[str] = deque(maxlen=ring_size)
        self._lock = threading.Lock()
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    def record(self, level: EventLevel, message: str) -> str:
        """Записать событие и вернуть строку журнала."""
        ts = datetime.now(timezone.utc).isoformat()
        line = f"{ts}\t{level.value}\t{message}"
        with self._lock:
            self._ring.append(line)
            self._flush()
        return line

    def ring_snapshot(self) -> list[str]:
        """Вернуть последние события от старых к новым."""
        with self._lock:
            return list(self._ring)

    def read_full_tail(self, max_lines: int = 500) -> str:
        """Прочитать хвост полного журнала."""
        if not self._full_path.is_file():
            return ""
        lines = self._full_path.read_text(encoding="utf-8").splitlines()
        return "\n".join(lines[-max_lines:])

    def _flush(self) -> None:
        try:
            with self._full_path.open("a", encoding="utf-8") as fh:
                fh.write(self._ring[-1] + "\n")
            body = "\n".join(self._ring) + ("\n" if self._ring else "")
            self._ring_path.write_text(body, encoding="utf-8")
        except OSError:
            pass


default_log = EventLog()
