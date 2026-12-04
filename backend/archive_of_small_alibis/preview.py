"""Local workflow preview with process-local session and attempt storage."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from secrets import token_urlsafe
from threading import RLock
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, model_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .main import FRONTEND_DIST, create_app
from .mystery.cases.empty_case.accusation_draft import (
    AccusationDraft,
    submit_accusation,
)
from .mystery.cases.empty_case.evidence_cards import EVIDENCE_CARDS
from .mystery.cases.empty_case.investigation import (
    CASE_TITLE,
    INCIDENT,
    SCENES,
    TOPIC_LABELS,
    TOPICS,
    WITNESS_LABELS,
    Attempt,
    Lead,
    Topic,
    Unavailable,
    Witness,
    inspect_lead,
    interview,
    start_attempt,
)
from .mystery.cases.empty_case.proof import VerdictStatus
from .mystery.cases.empty_case.release import EMPTY_CASE, Evidence

COOKIE = "__Host-small-alibis"
SESSION_AGE = 60 * 60 * 24 * 365


@dataclass
class Session:
    attempt: Attempt | None = None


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


class AttemptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attempt_id: UUID
    case_version: int


class InspectionRequest(AttemptRequest):
    lead: Lead


class InterviewRequest(AttemptRequest):
    topic: Topic | None = None
    evidence: Evidence | None = None

    @model_validator(mode="after")
    def exactly_one_input(self):
        if (self.topic is None) == (self.evidence is None):
            raise ValueError("Choose one prepared question or one piece of evidence.")
        return self


class AccusationRequest(AttemptRequest):
    draft: AccusationDraft


def _require_origin(request: Request) -> None:
    if request.method not in {"GET", "HEAD"} and request.headers.get("origin") != str(
        request.base_url
    ).rstrip("/"):
        raise HTTPException(403, "This request must come from the case file.")


def _active(session: Session, command: AttemptRequest | None = None) -> Attempt:
    attempt = session.attempt
    if attempt is None:
        raise HTTPException(404, "Start an investigation first.")
    if command and (
        attempt.id != command.attempt_id or command.case_version != EMPTY_CASE.version
    ):
        raise HTTPException(
            409, "This investigation has changed. Reload its case file."
        )
    return attempt


def _attempt_view(attempt: Attempt) -> dict:
    return {
        "id": attempt.id,
        "case_version": EMPTY_CASE.version,
        "solved": attempt.accepted_proof is not None,
        "leads": [
            {
                "id": lead,
                "title": SCENES[lead].label,
                "description": SCENES[lead].description,
                "visited": lead in attempt.visited,
            }
            for lead in SCENES
            if lead in attempt.leads
        ],
        "evidence": [
            {"id": source, "title": EVIDENCE_CARDS[source].title}
            for source in sorted(attempt.discovered)
        ],
        "witnesses": [
            {
                "id": witness,
                "name": WITNESS_LABELS[witness][0],
                "role": WITNESS_LABELS[witness][1],
                "topics": [
                    {"id": topic, "label": TOPIC_LABELS[topic]}
                    for topic in TOPICS[witness]
                ],
                "statements": [
                    {"text": statement.text, "question": statement.question}
                    for statement in attempt.statements
                    if statement.witness is witness
                ],
            }
            for witness in WITNESS_LABELS
            if witness in attempt.witnesses
        ],
    }


def create_preview_app(frontend_dist=FRONTEND_DIST):
    app = create_app(frontend_dist)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )
    store = PreviewStore()
    api = APIRouter(prefix="/api", dependencies=[Depends(_require_origin)])

    @app.middleware("http")
    async def protect_api_cache(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @api.get("/case")
    def case_file():
        return {
            "title": CASE_TITLE,
            "incident": INCIDENT,
            "resume_notice": "This local preview keeps your progress while the server is running.",
        }

    @api.post("/session", status_code=204)
    def establish_session(request: Request):
        token = store.issue(request.cookies.get(COOKIE))
        response = Response(status_code=204)
        response.set_cookie(
            COOKIE,
            token,
            max_age=SESSION_AGE,
            secure=True,
            httponly=True,
            samesite="lax",
        )
        return response

    @api.get("/attempt")
    def get_attempt(request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            return _attempt_view(_active(session))

    @api.post("/attempt/start")
    def begin(request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            if session.attempt is None:
                session.attempt = start_attempt()
            return _attempt_view(session.attempt)

    @api.post("/attempt/inspections")
    def inspect(command: InspectionRequest, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            attempt = _active(session, command)
            try:
                session.attempt = inspect_lead(attempt, command.lead)
            except Unavailable as error:
                raise HTTPException(404, str(error)) from None
            return _attempt_view(session.attempt)

    @api.get("/attempt/evidence/{source}")
    def read_evidence(source: Evidence, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            if source not in _active(session).discovered:
                raise HTTPException(404, "This evidence is unavailable.")
            return asdict(EVIDENCE_CARDS[source])

    @api.post("/attempt/interviews/{witness}/turns")
    def ask(witness: Witness, command: InterviewRequest, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            attempt = _active(session, command)
            try:
                session.attempt = interview(
                    attempt, witness, topic=command.topic, evidence=command.evidence
                )
            except Unavailable as error:
                raise HTTPException(404, str(error)) from None
            return _attempt_view(session.attempt)

    @api.post("/attempt/accusations")
    def accuse(command: AccusationRequest, request: Request):
        token = request.cookies.get(COOKIE)
        with store.session(token) as session:
            snapshot = _active(session, command)
            if snapshot.accepted_proof is not None:
                raise HTTPException(409, "This case is already solved.")
        try:
            verdict = submit_accusation(command.draft, snapshot.discovered)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        with store.session(token) as session:
            current = _active(session, command)
            if current.accepted_proof is not None:
                raise HTTPException(409, "This case is already solved.")
            if verdict.status is VerdictStatus.SUPPORTED:
                session.attempt = replace(current, accepted_proof=command.draft)
        return {
            "status": verdict.status,
            "gap": verdict.gap,
            "claim_index": verdict.claim_index,
        }

    @api.get("/attempt/proof")
    def proof(request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            accepted = _active(session).accepted_proof
            if accepted is None:
                raise HTTPException(
                    404, "There is no accepted proof for this investigation."
                )
            return accepted

    app.include_router(api)
    return app


app = create_preview_app()
