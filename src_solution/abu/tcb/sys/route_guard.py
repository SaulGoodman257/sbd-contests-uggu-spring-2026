"""Маршрутный guard с запретом по умолчанию."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src_solution.abu.tcb.sys.ipc import Event

DEFAULT_POLICY_PATH = Path(__file__).with_name("policies.json")


def load_allows(
    path: Path = DEFAULT_POLICY_PATH,
) -> frozenset[tuple[str, str, str]]:
    """Загрузить белый список маршрутов из JSON-политики."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return frozenset(
        (str(item["from"]), str(item["to"]), str(item["func"]))
        for item in raw.get("allows", [])
    )


class RouteGuard:
    """Проверяет только явно разрешенные IPC-маршруты."""

    def __init__(
        self,
        allows: frozenset[tuple[str, str, str]] | None = None,
    ) -> None:
        self._allows = allows if allows is not None else load_allows()

    def check(self, event: Any) -> bool:
        """Вернуть True только для корректного и разрешенного Event."""
        if not isinstance(event, Event):
            return False
        triple = (event.source, event.destination, event.operation)
        return triple in self._allows

    def require(self, event: Event) -> None:
        """Выбросить PermissionError для запрещенного маршрута."""
        if not self.check(event):
            raise PermissionError(f"IPC route denied: {event}")
