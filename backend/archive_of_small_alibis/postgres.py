from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
from json import dumps
from secrets import token_urlsafe
from uuid import UUID, uuid4

from fastapi import HTTPException
from psycopg import Error, connect
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool
from pydantic import TypeAdapter

from .editor.experiments import Experiment
from .mystery.cases.empty_case.investigation import Attempt
from .mystery.cases.empty_case.release import EMPTY_CASE, CaseRelease
from .sessions import SESSION_AGE, Session

ATTEMPT = TypeAdapter(Attempt)
EXPERIMENT = TypeAdapter(Experiment)


class PostgresStore:
    """Use short row-locked transactions around updates to the owned attempt."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._pool: ConnectionPool | None = None
        definition = TypeAdapter(CaseRelease).dump_python(EMPTY_CASE, mode="json")
        definition["evidence"] = sorted(definition["evidence"])
        with self._connect() as db:
            db.execute(
                """INSERT INTO case_release (case_id, version, definition)
                   VALUES (%s, %s, %s) ON CONFLICT DO NOTHING""",
                (EMPTY_CASE.case_id, EMPTY_CASE.version, Jsonb(definition)),
            )
            self._definition = definition
            if not self._release_matches(db):
                raise RuntimeError(
                    "The database case release does not match the installed evaluator."
                )

    def open(self) -> None:
        pool = ConnectionPool(
            self._dsn,
            kwargs={
                "row_factory": dict_row,
                "connect_timeout": 5,
                "prepare_threshold": None,
            },
            min_size=2,
            max_size=10,
            timeout=5,
            open=False,
        )
        try:
            pool.open(wait=True, timeout=15)
        except BaseException:
            pool.close()
            raise
        self._pool = pool

    def close(self) -> None:
        if self._pool is not None:
            self._pool.close()
            self._pool = None

    def _connect(self):
        if self._pool is not None:
            return self._pool.connection()
        return connect(self._dsn, row_factory=dict_row, connect_timeout=5)

    def _release_matches(self, db) -> bool:
        pinned = db.execute(
            "SELECT definition FROM case_release WHERE case_id = %s AND version = %s",
            (EMPTY_CASE.case_id, EMPTY_CASE.version),
        ).fetchone()
        return pinned is not None and pinned["definition"] == self._definition

    def ready(self) -> bool:
        try:
            with self._connect() as db:
                schema = db.execute("""
                    SELECT count(*) = 4 AND bool_and(relrowsecurity) AS migrated
                    FROM pg_class WHERE oid IN (
                        to_regclass('case_release'), to_regclass('browser_session'),
                        to_regclass('case_attempt'), to_regclass('provider_dispatch')
                    )
                """).fetchone()
                return bool(schema and schema["migrated"] and self._release_matches(db))
        except Error:
            return False

    @staticmethod
    def _reserve_dispatch(db) -> UUID | None:
        # Every app instance uses the same allowance. This lock lasts only for
        # the transaction that records the reservation and the caller's usage.
        db.execute("SELECT pg_advisory_xact_lock(1228131393, 1)")
        db.execute(
            "DELETE FROM provider_dispatch WHERE dispatched_at <= now() - interval '24 hours'"
        )
        usage = db.execute("""
            SELECT count(*) AS daily,
                   count(*) FILTER (WHERE dispatched_at > now() - interval '1 minute') AS minute,
                   count(*) FILTER (WHERE lease_until > now()) AS running
            FROM provider_dispatch
        """).fetchone()
        assert usage is not None
        if usage["daily"] >= 120 or usage["minute"] >= 5 or usage["running"] >= 2:
            return None
        reservation = uuid4()
        db.execute(
            "INSERT INTO provider_dispatch (id, lease_until) VALUES (%s, now() + interval '15 seconds')",
            (reservation,),
        )
        return reservation

    def finish_dispatch(self, reservation: UUID) -> None:
        try:
            with self._connect() as db:
                db.execute(
                    "UPDATE provider_dispatch SET lease_until = NULL WHERE id = %s",
                    (reservation,),
                )
        except Error:
            # An unavailable database leaves a short lease that expires by itself.
            return

    def issue(self, token: str | None) -> str:
        with self._connect() as db:
            if (
                token
                and db.execute(
                    """UPDATE browser_session SET expires_at = now() + make_interval(secs => %s)
                   WHERE credential_digest = %s AND expires_at > now()
                   RETURNING credential_digest""",
                    (SESSION_AGE, sha256(token.encode()).digest()),
                ).fetchone()
            ):
                return token
            token = token_urlsafe(32)
            db.execute(
                """INSERT INTO browser_session (credential_digest, expires_at)
                   VALUES (%s, now() + make_interval(secs => %s))""",
                (sha256(token.encode()).digest(), SESSION_AGE),
            )
            return token

    @contextmanager
    def session(self, token: str | None) -> Iterator[Session]:
        if not token:
            raise HTTPException(401, "Start a browser session first.")
        digest = sha256(token.encode()).digest()
        with self._connect() as db:
            owner = db.execute(
                """SELECT current_attempt_id, translation_dispatches FROM browser_session
                   WHERE credential_digest = %s AND expires_at > now() FOR UPDATE""",
                (digest,),
            ).fetchone()
            if owner is None:
                raise HTTPException(401, "Start a browser session first.")
            stored = (
                db.execute(
                    """SELECT case_id, case_version, state, experiment, experiment_lease_until > now() AS leased
                   FROM case_attempt WHERE credential_digest = %s AND id = %s""",
                    (digest, owner["current_attempt_id"]),
                ).fetchone()
                if owner["current_attempt_id"]
                else None
            )

            original = None
            original_experiment = None
            experiment = None
            if stored is not None:
                if (stored["case_id"], stored["case_version"]) != (
                    EMPTY_CASE.case_id,
                    EMPTY_CASE.version,
                ):
                    raise HTTPException(503, "The saved case version is unavailable.")
                original = ATTEMPT.validate_json(dumps(stored["state"]))
                if stored["experiment"] is not None:
                    original_experiment = EXPERIMENT.validate_json(
                        dumps(stored["experiment"])
                    )
                    experiment = original_experiment
                    if experiment.pending and not stored["leased"]:
                        experiment = replace(experiment, pending=())

            session = Session(
                attempt=original,
                experiment=experiment,
                translation_dispatches=owner["translation_dispatches"],
                reserve_dispatch=lambda: self._reserve_dispatch(db),
            )
            yield session
            current = session.attempt
            if current is not None and (original is None or original.id != current.id):
                db.execute(
                    """INSERT INTO case_attempt (id, credential_digest, case_id, case_version, state)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (
                        current.id,
                        digest,
                        EMPTY_CASE.case_id,
                        EMPTY_CASE.version,
                        Jsonb(ATTEMPT.dump_python(current, mode="json")),
                    ),
                )
            elif current is not None:
                if current != original:
                    db.execute(
                        "UPDATE case_attempt SET state = %s WHERE id = %s",
                        (Jsonb(ATTEMPT.dump_python(current, mode="json")), current.id),
                    )
                if session.experiment != original_experiment:
                    updated = session.experiment
                    db.execute(
                        """UPDATE case_attempt SET experiment = %s, experiment_lease_until =
                           CASE WHEN %s THEN now() + interval '30 seconds'
                                WHEN %s THEN experiment_lease_until ELSE NULL END
                           WHERE id = %s""",
                        (
                            Jsonb(EXPERIMENT.dump_python(updated, mode="json"))
                            if updated
                            else None,
                            bool(
                                updated
                                and updated.pending
                                and updated.pending
                                != getattr(original_experiment, "pending", ())
                            ),
                            bool(updated and updated.pending),
                            current.id,
                        ),
                    )
            db.execute(
                """UPDATE browser_session SET current_attempt_id = %s, translation_dispatches = %s,
                   expires_at = now() + make_interval(secs => %s) WHERE credential_digest = %s""",
                (
                    current.id if current else None,
                    session.translation_dispatches,
                    SESSION_AGE,
                    digest,
                ),
            )
