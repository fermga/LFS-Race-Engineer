"""Short-lived pit permissions bound to a verified driver and one operator."""

from __future__ import annotations

import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from http import HTTPStatus

from .observer_pit_client import send_plan
from .observer_pit_plan import accepted_values, plan_lines

# A visible page alone must never grant the ability to change a driver's car.
LOCAL_OPERATOR = object()
PIT_BODY_LIMIT = 1024
_FRESH_S = 2.0


@dataclass(frozen=True)
class PitTarget:
    port: int
    plid: int
    track: str
    mode: str
    generation: int
    car: str | None


class PitAccess:
    """No worker queue. Validate again just before the local InSim write."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._target: PitTarget | None = None
        self._until = 0.0
        self._operator: object | None = None
        self._grant = ""
        self._busy = False
        self._next = 0.0

    def _clear(self) -> None:
        self._operator = None
        self._grant = ""

    def update(self, target: PitTarget | None) -> None:
        with self._lock:
            now = time.monotonic()
            if target is None or self._target != target or now >= self._until:
                self._clear()
            self._target = target
            self._until = now + _FRESH_S if target is not None else 0.0

    def allow(self, operator: object) -> str:
        with self._lock:
            if self._target is None or time.monotonic() >= self._until or operator is None:
                return ""
            self._operator = operator
            self._grant = secrets.token_urlsafe(32)
            return self._grant

    def revoke(self, operator: object) -> None:
        with self._lock:
            if self._operator is operator:
                self._clear()

    def grant(self, operator: object) -> str:
        with self._lock:
            if self._operator is not operator or time.monotonic() >= self._until:
                return ""
            return self._grant

    def _matches_locked(self, operator: object, auth: str, now: float) -> bool:
        return (
            self._operator is operator
            and now < self._until
            and bool(self._grant)
            and auth.isascii()
            and secrets.compare_digest(auth, "Bearer " + self._grant)
        )

    def matches(self, operator: object, auth: str) -> bool:
        with self._lock:
            return self._matches_locked(operator, auth, time.monotonic())

    def submit(
        self,
        operator: object,
        auth: str,
        data: dict[str, object],
        connected: Callable[[], bool],
    ) -> tuple[HTTPStatus, dict[str, dict[str, str]]]:
        def current() -> bool:
            return connected() and self.matches(operator, auth)

        if not current():
            return HTTPStatus.FORBIDDEN, {}
        lines = plan_lines(data)
        if not lines:
            return HTTPStatus.BAD_REQUEST, {}
        with self._lock:
            now = time.monotonic()
            target = self._target
            # The same operator may have received a new grant while parsing
            # the plan. Never let the old request occupy the new driver's slot.
            if target is None or not self._matches_locked(operator, auth, now):
                return HTTPStatus.FORBIDDEN, {}
            if self._busy or now < self._next:
                return HTTPStatus.TOO_MANY_REQUESTS, {}
            self._busy = True
            self._next = now + 1.0

        values: dict[str, str] = {}

        def receive(replies: tuple[str, ...]) -> None:
            values.update(accepted_values(lines, replies))

        try:
            sent = send_plan(
                lines,
                port=target.port,
                plid=target.plid,
                track=target.track,
                mode=target.mode,
                car=target.car,
                is_current=current,
                on_reply=receive,
            )
            if not current():
                return HTTPStatus.FORBIDDEN, {}
            if not sent:
                return HTTPStatus.CONFLICT, {}
            return HTTPStatus.OK, {"values": values}
        finally:
            with self._lock:
                self._busy = False
