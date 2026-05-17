"""Проверки журнала событий решения."""

from __future__ import annotations

from src_solution.abu.tcb.event_log import EventLevel, EventLog


def test_event_log_ring_keeps_recent_records(tmp_path) -> None:
    """Кольцо хранит только последнее окно."""
    log = EventLog(tmp_path, ring_size=3)
    for i in range(5):
        log.record(EventLevel.INFO, f"event-{i}")
    snapshot = log.ring_snapshot()
    assert len(snapshot) == 3
    assert "event-2" in snapshot[0]
    assert "event-4" in snapshot[-1]


def test_event_log_record_returns_formatted_line(tmp_path) -> None:
    """Строка записи содержит уровень и сообщение."""
    log = EventLog(tmp_path)
    line = log.record(EventLevel.WARNING, "pressure")
    assert "WARNING" in line
    assert "pressure" in line


def test_event_log_full_tail_reads_file(tmp_path) -> None:
    """Полный хвост читается с ограничением числа строк."""
    log = EventLog(tmp_path)
    log.record(EventLevel.ERROR, "first")
    log.record(EventLevel.CRITICAL, "second")
    assert "second" in log.read_full_tail(max_lines=1)
    assert "first" not in log.read_full_tail(max_lines=1)
