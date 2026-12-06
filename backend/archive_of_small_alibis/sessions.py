from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
from secrets import token_urlsafe
from threading import RLock
from time import time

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


class TranslationLimits:
    def __init__(self) -> None:
        self._lock = RLock()
        self._translation_dispatches: list[float] = []
        self._translations_running = 0

    def reserve(self, session: Session) -> bool:
        with self._lock:
            now = time()
            session.translation_dispatches[:] = [
                sent for sent in session.translation_dispatches if now - sent < 86_400
            ]
            self._translation_dispatches[:] = [
                sent for sent in self._translation_dispatches if now - sent < 86_400
            ]
            if (
                len(session.translation_dispatches) >= 24
                or len(self._translation_dispatches) >= 120
                or sum(now - sent < 60 for sent in self._translation_dispatches) >= 5
                or self._translations_running >= 2
            ):
                return False
            session.translation_dispatches.append(now)
            self._translation_dispatches.append(now)
            self._translations_running += 1
            return True

    def finish(self) -> None:
        with self._lock:
            self._translations_running -= 1
