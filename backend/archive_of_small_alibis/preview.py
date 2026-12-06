"""Same-origin workflow preview with optional PostgreSQL saves."""

from asyncio import to_thread
from contextlib import asynccontextmanager
from dataclasses import asdict, replace
from logging import getLogger
from os import getenv
from time import monotonic
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from psycopg import Error as DatabaseError
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, PlainTextResponse

from .editor.experiments import (
    Editor,
    EditorAttempt,
    EditorUnavailable,
    Experiment,
    SelectionConflict,
    run_analysis,
)
from .editor.views import compare, explain, inspect_source, workspace
from .main import FRONTEND_DIST, create_app
from .mystery.cases.empty_case.accusation_draft import (
    AccusationDraft,
    AccusationForm,
    AccusationWork,
    Submission,
    submit_accusation,
)
from .mystery.cases.empty_case.evidence_cards import EVIDENCE_CARDS
from .mystery.cases.empty_case.groq_translation import GroqTranslationProvider
from .mystery.cases.empty_case.groq_witness import GroqWitnessRenderer
from .mystery.cases.empty_case.hints import next_hint
from .mystery.cases.empty_case.investigation import (
    CASE_TITLE,
    INCIDENT,
    SCENES,
    TOPIC_LABELS,
    TOPICS,
    WITNESS_LABELS,
    Attempt,
    Lead,
    Note,
    NoteKind,
    Topic,
    Unavailable,
    Witness,
    inspect_lead,
    interview,
    start_attempt,
    statement_id,
)
from .mystery.cases.empty_case.proof import Verdict, VerdictStatus
from .mystery.cases.empty_case.reconstruction import RECONSTRUCTION
from .mystery.cases.empty_case.release import EMPTY_CASE, Evidence
from .mystery.cases.empty_case.timeline import timeline
from .mystery.cases.empty_case.translation import (
    MAX_PROSE,
    Translation,
    TranslationProvider,
    TranslationStatus,
    translate_accusation,
)
from .mystery.cases.empty_case.witness_dialogue import (
    MAX_QUESTION,
    WitnessRenderer,
    accept_turn,
    prepare_turn,
    render_turn,
)
from .mystery.cases.empty_case.world import warm_solver
from .operations import record_operation
from .postgres import PostgresStore
from .sessions import SESSION_AGE, PreviewStore, ProviderLimits, Session
from .solver_workers import SolverWorkers

logger = getLogger("uvicorn.error")

COOKIE = "__Host-small-alibis"
RAILWAY_PROBE_HOST = "healthcheck.railway.app"


class AttemptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attempt_id: UUID
    case_version: int


class RestartRequest(AttemptRequest):
    confirmed: Literal[True]


class HintRequest(AttemptRequest):
    received: int = Field(ge=0)


class NotebookRequest(AttemptRequest):
    kind: Literal["notebook"]
    revision: int = Field(ge=0)
    note_id: UUID
    note_kind: NoteKind
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]
    links: tuple[Annotated[str, Field(max_length=40)], ...] = Field(max_length=20)


class AccusationWorkRequest(AttemptRequest):
    kind: Literal["accusation"]
    revision: int = Field(ge=0)
    draft: AccusationForm
    prose: str = Field(max_length=MAX_PROSE)


WorkRequest = Annotated[
    NotebookRequest | AccusationWorkRequest, Field(discriminator="kind")
]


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


class LiveInterviewRequest(AttemptRequest):
    operation_id: UUID
    mode: Literal["live", "prepared"]
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=MAX_QUESTION)
    ]
    evidence: Evidence | None = None
    consent: bool = False

    @model_validator(mode="after")
    def valid_turn(self):
        if not self.question and self.evidence is None:
            raise ValueError("Enter a question or choose evidence to present.")
        if self.mode == "live" and not self.consent:
            raise ValueError("Confirm the live interview notice before sending.")
        return self


class AccusationRequest(AttemptRequest):
    draft: AccusationDraft
    submission_id: UUID | None = None


class TranslationRequest(AttemptRequest):
    prose: str = Field(max_length=MAX_PROSE)
    consent: Literal[True]


class ExperimentRequest(AttemptRequest):
    experiment_id: UUID


class RunExperimentRequest(ExperimentRequest):
    revision: int = Field(ge=0)


class SelectEvidenceRequest(RunExperimentRequest):
    retained: list[Evidence] = Field(max_length=len(EMPTY_CASE.evidence))


def _editor(attempt: Attempt) -> Editor:
    if attempt.accepted_proof is None:
        raise HTTPException(404, "Solve the case to open the editor.")
    return Editor(
        EditorAttempt(
            attempt.id,
            Verdict(VerdictStatus.SUPPORTED),
            attempt.discovered,
            frozenset(
                Evidence(source)
                for claim in attempt.accepted_proof.claims
                for source in claim.sources
            ),
        )
    )


def _experiment(session: Session, experiment_id: UUID) -> Experiment:
    experiment = session.experiment
    if experiment is None or experiment.id != experiment_id:
        raise HTTPException(404, "The experiment is unavailable.")
    return experiment


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE, token, max_age=SESSION_AGE, secure=True, httponly=True, samesite="lax"
    )


def _require_origin(request: Request) -> None:
    expected = request.app.state.public_origin or str(request.base_url).rstrip("/")
    if (
        request.method not in {"GET", "HEAD"}
        and request.headers.get("origin") != expected
    ):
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


def _turn_replayed(
    attempt: Attempt, witness: Witness, command: LiveInterviewRequest
) -> bool:
    for statement in attempt.statements:
        if statement.operation_id == command.operation_id:
            if (
                statement.witness,
                statement.mode,
                statement.player_question,
                statement.presented,
            ) != (
                witness,
                command.mode,
                command.question,
                command.evidence,
            ):
                raise HTTPException(
                    409, "This turn ID already belongs to another question."
                )
            return True
    return False


def _verdict_view(verdict: Verdict) -> dict:
    return {
        "status": verdict.status,
        "gap": verdict.gap,
        "claim_index": verdict.claim_index,
    }


def _saved_verdict(attempt: Attempt, command: AccusationRequest) -> Verdict | None:
    if command.submission_id is None:
        return None
    saved = next(
        (item for item in attempt.submissions if item.id == command.submission_id), None
    )
    if saved is None:
        return None
    if saved.draft != command.draft:
        raise HTTPException(409, "This submission ID already belongs to another draft.")
    return saved.verdict


def _attempt_view(attempt: Attempt) -> dict:
    return {
        "id": attempt.id,
        "case_version": EMPTY_CASE.version,
        "solved": attempt.accepted_proof is not None,
        "hints": attempt.hints,
        "timeline": timeline(attempt),
        "notes": attempt.notes,
        "accusation_work": attempt.accusation_work,
        "prior_verdicts": [_verdict_view(item.verdict) for item in attempt.submissions],
        "notebook_revision": attempt.notebook_revision,
        "can_request_hint": attempt.accepted_proof is None
        and next_hint(attempt.discovered, len(attempt.hints)) is not None,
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
                    {
                        "id": statement_id(index),
                        "text": statement.text,
                        "question": statement.question,
                        "mode": statement.mode,
                    }
                    for index, statement in enumerate(attempt.statements)
                    if statement.witness is witness
                ],
            }
            for witness in WITNESS_LABELS
            if witness in attempt.witnesses
        ],
    }


def create_preview_app(
    frontend_dist=FRONTEND_DIST,
    *,
    translator: TranslationProvider | None = None,
    witness_renderer: WitnessRenderer | None = None,
    database_url: str | None = None,
    public_origin: str | None = None,
    playtest_contact: str | None = None,
):
    hosts = ["127.0.0.1", "localhost", "testserver"]
    if public_origin:
        origin = urlsplit(public_origin)
        if (
            origin.scheme != "https"
            or not origin.hostname
            or "*" in origin.hostname
            or origin.username is not None
            or origin.path not in ("", "/")
            or origin.query
            or origin.fragment
        ):
            raise ValueError("ALIBIS_PUBLIC_ORIGIN must be a single HTTPS origin.")
        if not database_url:
            raise ValueError("A public origin requires PostgreSQL saves.")
        port = origin.port
        public_origin = f"https://{origin.hostname}"
        if port not in (None, 443):
            public_origin += f":{port}"
        hosts = [origin.hostname, RAILWAY_PROBE_HOST]
    store = PostgresStore(database_url) if database_url else PreviewStore()

    @asynccontextmanager
    async def lifespan(app):
        workers = SolverWorkers() if public_origin else None
        try:
            if isinstance(store, PostgresStore):
                await to_thread(store.open)
            if workers is not None:
                await to_thread(
                    workers.warm_up, warm_solver, submit_accusation, run_analysis
                )
                app.state.solver_workers = workers
            yield
        finally:
            if workers is not None:
                workers.close()
            if isinstance(store, PostgresStore):
                await to_thread(store.close)

    app = create_app(
        frontend_dist,
        check_store=store.ready if isinstance(store, PostgresStore) else None,
        lifespan=lifespan if database_url else None,
    )
    app.state.public_origin = public_origin
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    provider_limits = ProviderLimits()

    def finish_dispatch(reservation: UUID) -> None:
        if isinstance(store, PostgresStore):
            store.finish_dispatch(reservation)
        else:
            provider_limits.finish()

    api = APIRouter(prefix="/api", dependencies=[Depends(_require_origin)])

    @app.exception_handler(DatabaseError)
    async def save_unavailable(request: Request, error: DatabaseError):
        logger.warning(
            "PostgreSQL request failed (%s, SQLSTATE %s)",
            type(error).__name__,
            error.sqlstate or "unavailable",
        )
        return JSONResponse(
            status_code=503,
            content={"detail": "The save is unavailable. Try again in a moment."},
        )

    @app.middleware("http")
    async def protect_requests(request: Request, call_next):
        if (
            public_origin
            and request.headers.get("host", "").partition(":")[0] == RAILWAY_PROBE_HOST
            and (
                request.method != "GET"
                or request.url.path not in {"/health/live", "/health/ready"}
            )
        ):
            return PlainTextResponse("Invalid host header", status_code=400)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        token = request.cookies.get(COOKIE)
        if (
            token
            and 200 <= response.status_code < 300
            and request.url.path.startswith("/api/attempt")
        ):
            _set_session_cookie(response, token)
        return response

    @api.get("/case")
    def case_file():
        return {
            "title": CASE_TITLE,
            "incident": INCIDENT,
            "resume_notice": (
                (
                    "Your progress is linked to this browser profile. "
                    if database_url
                    else "Your progress is available in this browser while the preview server is running. "
                )
                + "Clearing browser data removes access to your save."
            ),
            "save_policy": {"deletion_contact": playtest_contact}
            if public_origin
            else None,
        }

    @api.post("/session", status_code=204)
    def establish_session(request: Request):
        token = store.issue(request.cookies.get(COOKIE))
        response = Response(status_code=204)
        _set_session_cookie(response, token)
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

    @api.post("/attempt/restart")
    def restart(command: RestartRequest, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            current = _active(session, command)
            if current.accepted_proof is not None:
                raise HTTPException(409, "This case is already solved.")
            fresh = start_attempt()
            session.retired_attempts.append(current)
            session.attempt = fresh
            return _attempt_view(fresh)

    @api.post("/attempt/hints")
    def request_hint(command: HintRequest, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            attempt = _active(session, command)
            if command.received < len(attempt.hints):
                return _attempt_view(attempt)
            hint = next_hint(attempt.discovered, len(attempt.hints))
            if (
                attempt.accepted_proof
                or command.received != len(attempt.hints)
                or hint is None
            ):
                raise HTTPException(
                    409, "No further hint is available for this investigation."
                )
            session.attempt = replace(attempt, hints=(*attempt.hints, hint))
            return _attempt_view(session.attempt)

    @api.patch("/attempt/work")
    def save_work(command: WorkRequest, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            attempt = _active(session, command)
            if isinstance(command, AccusationWorkRequest):
                work = attempt.accusation_work
                if work.draft == command.draft and work.prose == command.prose:
                    return work
                if work.revision != command.revision:
                    logger.info("operation=draft_save outcome=stale_revision")
                    raise HTTPException(
                        409,
                        "The accusation draft changed in another view. Review your edits and save again.",
                    )
                if any(
                    source not in attempt.discovered
                    for claim in command.draft.claims
                    for source in claim.sources
                ):
                    raise HTTPException(
                        422, "A cited source is unavailable in this investigation."
                    )
                updated = AccusationWork(
                    work.revision + 1, command.draft, command.prose
                )
                session.attempt = replace(attempt, accusation_work=updated)
                return updated
            known = {source.value for source in attempt.discovered} | {
                statement_id(index) for index in range(len(attempt.statements))
            }
            if not set(command.links) <= known:
                raise HTTPException(
                    422, "A linked source is unavailable in this investigation."
                )
            note = Note(
                command.note_id,
                command.note_kind,
                command.text,
                tuple(dict.fromkeys(command.links)),
            )
            existing = next(
                (item for item in attempt.notes if item.id == note.id), None
            )
            if existing == note:
                return _attempt_view(attempt)
            if command.revision != attempt.notebook_revision:
                logger.info("operation=notebook_save outcome=stale_revision")
                raise HTTPException(
                    409,
                    "The notebook changed in another view. Review your note and save again.",
                )
            if existing is None and len(attempt.notes) >= 100:
                raise HTTPException(422, "The notebook has room for 100 notes.")
            notes = (
                (*attempt.notes, note)
                if existing is None
                else tuple(
                    note if item.id == note.id else item for item in attempt.notes
                )
            )
            session.attempt = replace(
                attempt, notes=notes, notebook_revision=attempt.notebook_revision + 1
            )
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

    @api.post("/attempt/interviews/{witness}/live")
    def live_turn(witness: Witness, command: LiveInterviewRequest, request: Request):
        token = request.cookies.get(COOKIE)

        started = monotonic()

        def prepare(attempt: Attempt):
            try:
                return prepare_turn(
                    attempt, witness, command.question, command.evidence
                )
            except Unavailable as error:
                raise HTTPException(404, str(error)) from None

        reservation = None
        try:
            with store.session(token) as session:
                snapshot = _active(session, command)
                if _turn_replayed(snapshot, witness, command):
                    return {"status": "accepted", "attempt": _attempt_view(snapshot)}
                turn = prepare(snapshot)
                if turn is None:
                    return {"status": "clarify"}
                if command.mode == "prepared":
                    session.attempt = accept_turn(
                        turn,
                        turn.render.meaning,
                        mode="prepared",
                        operation_id=command.operation_id,
                        evidence=command.evidence,
                    )
                    return {
                        "status": "accepted",
                        "attempt": _attempt_view(session.attempt),
                    }
                reservation = (
                    provider_limits.reserve(session)
                    if witness_renderer is not None
                    else None
                )
                if reservation is None:
                    record_operation(
                        "witness",
                        "quota_exhausted"
                        if witness_renderer is not None
                        else "disabled",
                        started,
                    )
                    return {"status": "fallback"}
            assert witness_renderer is not None
            text, status = render_turn(turn, witness_renderer)
            record_operation("witness", status, started)
        finally:
            if reservation is not None:
                finish_dispatch(reservation)
        with store.session(token) as session:
            current = _active(session, command)
            if _turn_replayed(current, witness, command):
                return {"status": "accepted", "attempt": _attempt_view(current)}
            if text is None:
                return {"status": "fallback"}
            before = tuple(
                item for item in snapshot.statements if item.witness is witness
            )
            latest = tuple(
                item for item in current.statements if item.witness is witness
            )
            if before != latest:
                raise HTTPException(
                    409, "This interview changed. Send the question again."
                )
            authorized = prepare(current)
            assert authorized is not None
            session.attempt = accept_turn(
                authorized,
                text,
                mode="live",
                operation_id=command.operation_id,
                evidence=command.evidence,
            )
            return {"status": "accepted", "attempt": _attempt_view(session.attempt)}

    @api.post("/attempt/accusations")
    def accuse(command: AccusationRequest, request: Request):
        token = request.cookies.get(COOKIE)
        with store.session(token) as session:
            snapshot = _active(session, command)
            if (saved := _saved_verdict(snapshot, command)) is not None:
                return _verdict_view(saved)
            if snapshot.accepted_proof is not None:
                raise HTTPException(409, "This case is already solved.")
        started = monotonic()
        try:
            workers = getattr(request.app.state, "solver_workers", None)
            verdict = (
                workers.execute(submit_accusation, command.draft, snapshot.discovered)
                if workers
                else submit_accusation(command.draft, snapshot.discovered)
            )
            if verdict is None:
                verdict = submit_accusation(
                    command.draft, snapshot.discovered, timeout_ms=0
                )
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        record_operation("proof", verdict.failure or verdict.status, started)
        with store.session(token) as session:
            current = _active(session, command)
            if (saved := _saved_verdict(current, command)) is not None:
                return _verdict_view(saved)
            if current.accepted_proof is not None:
                raise HTTPException(409, "This case is already solved.")
            submission = Submission(
                command.submission_id or uuid4(), command.draft, verdict
            )
            session.attempt = replace(
                current,
                submissions=(*current.submissions, submission),
                accepted_proof=command.draft
                if verdict.status is VerdictStatus.SUPPORTED
                else None,
            )
        return _verdict_view(verdict)

    @api.post("/attempt/accusations/translate")
    def translate(command: TranslationRequest, request: Request):
        token = request.cookies.get(COOKIE)
        if not command.prose.strip():
            raise HTTPException(422, "Enter the accusation you want to translate.")
        reservation = None
        started = monotonic()
        try:
            with store.session(token) as session:
                attempt = _active(session, command)
                if attempt.accepted_proof is not None:
                    raise HTTPException(409, "This case is already solved.")
                reservation = (
                    provider_limits.reserve(session) if translator is not None else None
                )
                if reservation is None:
                    record_operation(
                        "translation",
                        "quota_exhausted" if translator is not None else "disabled",
                        started,
                    )
                    return Translation(TranslationStatus.UNAVAILABLE)
            assert translator is not None
            outcome = translate_accusation(
                command.prose, attempt.discovered, translator
            )
            record_operation("translation", outcome.status, started)
        finally:
            if reservation is not None:
                finish_dispatch(reservation)
        with store.session(token) as session:
            if _active(session, command).accepted_proof is not None:
                raise HTTPException(409, "This case is already solved.")
        return outcome

    @api.get("/attempt/proof")
    def proof(request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            accepted = _active(session).accepted_proof
            if accepted is None:
                raise HTTPException(
                    404, "There is no accepted proof for this investigation."
                )
            return accepted

    @api.get("/attempt/reconstruction")
    def reconstruction(request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            if _active(session).accepted_proof is None:
                raise HTTPException(404, "Solve the case to open the reconstruction.")
            return RECONSTRUCTION

    @api.post("/attempt/editor")
    def open_editor(command: AttemptRequest, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            editor = _editor(_active(session, command))
            if session.experiment is None:
                session.experiment = editor.start()
            return workspace(editor, session.experiment)

    @api.post("/attempt/editor/selection")
    def select_evidence(command: SelectEvidenceRequest, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            editor = _editor(_active(session, command))
            experiment = _experiment(session, command.experiment_id)
            try:
                session.experiment = editor.select(
                    experiment,
                    frozenset(command.retained),
                    expected_revision=command.revision,
                )
            except SelectionConflict as error:
                raise HTTPException(409, str(error)) from None
            return workspace(editor, session.experiment)

    @api.post("/attempt/editor/runs")
    def analyze_selection(command: RunExperimentRequest, request: Request):
        token = request.cookies.get(COOKIE)
        with store.session(token) as session:
            editor = _editor(_active(session, command))
            experiment = _experiment(session, command.experiment_id)
            if experiment.revision != command.revision:
                raise HTTPException(409, "The evidence selection has changed.")
            if experiment.pending:
                raise HTTPException(409, "An experiment is already running.")
            session.experiment, analysis_request = editor.begin_run(experiment)
        started = monotonic()
        try:
            workers = getattr(request.app.state, "solver_workers", None)
            result = (
                workers.execute(run_analysis, analysis_request)
                if workers
                else run_analysis(analysis_request)
            )
            if result is None:
                result = run_analysis(analysis_request, timeout_ms=0)
            record_operation(
                "editor", result.analysis.failure or result.analysis.outcome, started
            )
        except Exception:
            with store.session(token) as session:
                experiment = _experiment(session, command.experiment_id)
                session.experiment = replace(
                    experiment,
                    pending=tuple(
                        pending
                        for pending in experiment.pending
                        if pending != analysis_request
                    ),
                )
            raise
        with store.session(token) as session:
            editor = _editor(_active(session, command))
            experiment = _experiment(session, command.experiment_id)
            try:
                session.experiment = editor.record_run(experiment, result)
            except EditorUnavailable as error:
                raise HTTPException(409, str(error)) from None
            return workspace(editor, session.experiment)

    @api.get("/attempt/editor/{experiment_id}/runs/{number}/explanation")
    def explain_run(experiment_id: UUID, number: int, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            editor = _editor(_active(session))
            experiment = _experiment(session, experiment_id)
            try:
                return explain(editor, experiment, number)
            except EditorUnavailable as error:
                raise HTTPException(404, str(error)) from None

    @api.get("/attempt/editor/{experiment_id}/runs/{number}/comparison")
    def compare_run(experiment_id: UUID, number: int, request: Request):
        with store.session(request.cookies.get(COOKIE)) as session:
            editor = _editor(_active(session))
            experiment = _experiment(session, experiment_id)
            try:
                return compare(editor, experiment, number)
            except EditorUnavailable as error:
                raise HTTPException(404, str(error)) from None

    @api.post("/attempt/editor/sources/{source}")
    def open_editor_source(
        source: Evidence, command: ExperimentRequest, request: Request
    ):
        with store.session(request.cookies.get(COOKIE)) as session:
            editor = _editor(_active(session, command))
            experiment = _experiment(session, command.experiment_id)
            session.experiment, card = inspect_source(editor, experiment, source)
            return {"workspace": workspace(editor, session.experiment), "card": card}

    app.include_router(api)
    return app


groq_api_key = getenv("GROQ_API_KEY", "").strip()
app = create_preview_app(
    translator=GroqTranslationProvider(groq_api_key) if groq_api_key else None,
    database_url=getenv("ALIBIS_DATABASE_URL"),
    public_origin=getenv("ALIBIS_PUBLIC_ORIGIN"),
    playtest_contact=getenv("ALIBIS_PLAYTEST_CONTACT", "").strip() or None,
    witness_renderer=GroqWitnessRenderer(groq_api_key) if groq_api_key else None,
)
