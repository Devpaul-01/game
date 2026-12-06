from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
from secrets import token_urlsafe
from threading import RLock
from time import time
from uuid import UUID, uuid4

from fastapi import HTTPException

from .editor.experiments import Experiment
from .mystery.cases.empty_case.investigation import Attempt

SESSION_AGE = 60 * 60 * 24 * 365


@dataclass
class Session:
    attempt: Attempt | None = None
    experiment: Experiment | None = None
    retired_attempts: list[Attempt] = field(default_factory=list)
    translation_dispatches: list[float] = field(default_factory=list)
    reserve_dispatch: Callable[[], UUID | None] | None = field(default=None, repr=False)


class PreviewStore:
    def __init__(self) -> None:
        self._sessions: dict[bytes, Session] = {}
        self._lock = RLock()

    def issue(self, token: str | None) -> str:
        with self._lock:
            if token and sha256(token.encode()).digest() in self._sessions:
                return token
            token = token_urlsafe(32)
            self._sessions[sha256(token.encode()).digest()] = Session()
            return token

    @contextmanager
    def session(self, token: str | None) -> Iterator[Session]:
        with self._lock:
            session = (
                self._sessions.get(sha256(token.encode()).digest()) if token else None
            )
            if session is None:
                raise HTTPException(401, "Start a browser session first.")
            yield session


class ProviderLimits:
    def __init__(self) -> None:
        self._lock = RLock()
        self._dispatches: list[float] = []
        self._running = 0

    def reserve(self, session: Session) -> UUID | None:
        now = time()
        session.translation_dispatches[:] = [
            sent for sent in session.translation_dispatches if now - sent < 86_400
        ]
        if len(session.translation_dispatches) >= 24:
            return None
        reservation = (
            session.reserve_dispatch()
            if session.reserve_dispatch
            else self._reserve_local(now)
        )
        if reservation is not None:
            session.translation_dispatches.append(now)
        return reservation

    def _reserve_local(self, now: float) -> UUID | None:
        with self._lock:
            self._dispatches[:] = [
                sent for sent in self._dispatches if now - sent < 86_400
            ]
            if (
                len(self._dispatches) >= 120
                or sum(now - sent < 60 for sent in self._dispatches) >= 5
                or self._running >= 2
            ):
                return None
            self._dispatches.append(now)
            self._running += 1
            return uuid4()

    def finish(self) -> None:
        with self._lock:
            self._running -= 1
