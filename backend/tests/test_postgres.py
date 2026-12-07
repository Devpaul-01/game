from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from os import getenv
from pathlib import Path
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Cookies
from psycopg import connect, sql
from psycopg.conninfo import make_conninfo

from archive_of_small_alibis.postgres import PostgresStore
from archive_of_small_alibis.preview import COOKIE, create_preview_app
from archive_of_small_alibis.sessions import ProviderLimits

ORIGIN = "https://testserver"
MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


@pytest.fixture
def database_url():
    dsn = getenv("ALIBIS_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set ALIBIS_TEST_DATABASE_URL for PostgreSQL integration tests.")
    schema = f"alibis_test_{uuid4().hex}"
    with connect(dsn, autocommit=True) as db:
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            isolated = make_conninfo(dsn, options=f"-csearch_path={schema}")
            with connect(isolated, autocommit=True) as setup:
                for migration in sorted(MIGRATIONS.glob("*.sql")):
                    setup.execute(migration.read_text(encoding="utf-8"))
            yield isolated
        finally:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def client_for(
    dsn: str, cookies: Cookies | None = None, *, hosted: bool = False
) -> TestClient:
    return TestClient(
        create_preview_app(database_url=dsn, public_origin=ORIGIN if hosted else None),
        base_url=ORIGIN,
        cookies=cookies,
        headers={"Origin": ORIGIN},
    )


def test_resume_isolated_attempt_and_keep_archived_attempt(database_url: str) -> None:
    with client_for(database_url) as player:
        assert player.post("/api/session").status_code == 204
        original = player.post("/api/attempt/start").json()
        command = {
            "attempt_id": original["id"],
            "case_version": original["case_version"],
        }
        assert (
            player.post(
                "/api/attempt/inspections", json={**command, "lead": "entrance"}
            ).status_code
            == 200
        )
        assert (
            player.post(
                "/api/attempt/interviews/mara/turns",
                json={**command, "evidence": "E01"},
            ).status_code
            == 200
        )
        work = {
            **command,
            "kind": "accusation",
            "revision": 0,
            "draft": {
                "suspect": "elias",
                "claims": [
                    {"kind": "public_door_opening", "time": "6:", "sources": ["E01"]},
                ],
            },
            "prose": "Notes on the door log.",
        }
        saved_work = player.patch("/api/attempt/work", json=work).json()
        assert saved_work["revision"] == 1
        note = player.patch(
            "/api/attempt/work",
            json={
                **command,
                "kind": "notebook",
                "revision": 0,
                "note_id": str(uuid4()),
                "note_kind": "annotation",
                "text": "Compare the record and revision.",
                "links": ["E01", "statement-1"],
            },
        ).json()["notes"][0]
        submitted = player.post(
            "/api/attempt/accusations",
            json={
                **command,
                "submission_id": str(uuid4()),
                "draft": {
                    "suspect": "elias",
                    "claims": [
                        {
                            "kind": "public_door_opening",
                            "time": "6:12",
                            "sources": ["E01"],
                        },
                    ],
                },
            },
        ).json()
        assert submitted["status"] == "unsupported"
        cookies = Cookies(player.cookies)

    with (
        client_for(database_url, cookies) as resumed,
        client_for(database_url) as other,
    ):
        view = resumed.get("/api/attempt")
        assert view.status_code == 200
        assert view.json()["id"] == original["id"]
        assert view.json()["accusation_work"] == saved_work
        assert view.json()["notes"] == [note]
        assert view.json()["prior_verdicts"] == [submitted]
        assert len(view.json()["witnesses"][0]["statements"]) == 2
        assert resumed.get("/api/attempt/evidence/E02").status_code == 200
        assert resumed.cookies[COOKIE] == cookies[COOKIE]
        assert "Max-Age=31536000" in view.headers["set-cookie"]
        assert other.get("/api/attempt").status_code == 401
        assert other.post("/api/session").status_code == 204
        assert other.post("/api/attempt/start").json()["id"] != original["id"]
        assert other.get("/api/attempt/evidence/E02").status_code == 404
        fresh = resumed.post(
            "/api/attempt/restart", json={**command, "confirmed": True}
        ).json()
        assert fresh["id"] != original["id"]
        assert resumed.get("/api/attempt/evidence/E02").status_code == 404

    with client_for(database_url, cookies) as resumed, connect(database_url) as db:
        assert resumed.get("/api/attempt").json()["id"] == fresh["id"]
        old = db.execute(
            "SELECT state FROM case_attempt WHERE id = %s", (original["id"],)
        ).fetchone()
        assert old is not None and "E02" in old[0]["discovered"]
        assert db.execute("SELECT count(*) FROM case_attempt").fetchone() == (3,)


def test_expired_credential_loses_access_without_deleting_save(
    database_url: str,
) -> None:
    with client_for(database_url) as player:
        assert player.post("/api/session").status_code == 204
        original = player.post("/api/attempt/start").json()
        token = player.cookies[COOKIE]
        digest = sha256(token.encode()).digest()

        with connect(database_url) as db:
            db.execute(
                """UPDATE browser_session SET expires_at = now() - interval '1 second'
                   WHERE credential_digest = %s""",
                (digest,),
            )

        expired = player.get("/api/attempt")
        assert expired.status_code == 401
        assert "set-cookie" not in expired.headers
        assert player.post("/api/session").status_code == 204
        assert player.cookies[COOKIE] != token
        assert player.get("/api/attempt").status_code == 404
        assert player.post("/api/attempt/start").json()["id"] != original["id"]

    with connect(database_url) as db:
        assert db.execute(
            "SELECT id::text FROM case_attempt WHERE credential_digest = %s", (digest,)
        ).fetchone() == (original["id"],)


def test_restart_rejects_a_live_reply_already_in_flight(
    database_url: str, caplog
) -> None:
    rendering = Event()
    release = Event()

    class PausedRenderer:
        def generate(self, request, *, timeout_ms):
            rendering.set()
            if not release.wait(timeout=15):
                raise TimeoutError
            return '{"variant_id":"original"}'

    caplog.set_level("INFO", logger="uvicorn.error")
    app = create_preview_app(
        database_url=database_url, witness_renderer=PausedRenderer()
    )
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as player:
        assert player.post("/api/session").status_code == 204
        original = player.post("/api/attempt/start").json()
        command = {
            "attempt_id": original["id"],
            "case_version": original["case_version"],
        }
        turn = {
            **command,
            "question": "How do you explain this?",
            "evidence": "E01",
            "mode": "live",
            "consent": True,
            "operation_id": str(uuid4()),
        }
        with (
            client_for(database_url, Cookies(player.cookies)) as other_tab,
            ThreadPoolExecutor(max_workers=1) as executor,
        ):
            pending = executor.submit(
                player.post, "/api/attempt/interviews/mara/live", json=turn
            )
            try:
                assert rendering.wait(timeout=10)
                restarted = other_tab.post(
                    "/api/attempt/restart", json={**command, "confirmed": True}
                )
                assert restarted.status_code == 200
            finally:
                release.set()
            assert pending.result(timeout=10).status_code == 409
            assert "operation=witness outcome=rendered " in caplog.text
            assert other_tab.get("/api/attempt").json() == restarted.json()

    with connect(database_url) as db:
        archived = db.execute(
            "SELECT state FROM case_attempt WHERE id = %s", (original["id"],)
        ).fetchone()
        assert archived is not None and "E02" not in archived[0]["discovered"]


def test_resume_accepted_proof_and_verified_editor_result(database_url: str) -> None:
    with client_for(database_url, hosted=True) as player:
        player.post("/api/session")
        attempt = player.post("/api/attempt/start").json()
        command = {"attempt_id": attempt["id"], "case_version": attempt["case_version"]}
        for lead in (
            "entrance",
            "exhibit",
            "incident_packet",
            "lobby_desk",
            "passage",
            "prep_alcove",
            "loading_bay",
        ):
            assert (
                player.post(
                    "/api/attempt/inspections", json={**command, "lead": lead}
                ).status_code
                == 200
            )
        proof = {
            "suspect": "elias",
            "claims": [
                {
                    "kind": "removal_window",
                    "after": "6:10",
                    "by": "6:14",
                    "sources": ["E03", "E04"],
                },
                {"kind": "remover_on_roster", "sources": ["E05", "E06"]},
                {
                    "kind": "at_location",
                    "person": "mara",
                    "location": "lobby desk",
                    "start": "6:09",
                    "end": "6:15",
                    "sources": ["E07"],
                },
                {
                    "kind": "at_location",
                    "person": "jo",
                    "location": "loading bay",
                    "start": "6:09",
                    "end": "6:15",
                    "sources": ["E08"],
                },
            ],
        }
        assert (
            player.post(
                "/api/attempt/accusations", json={**command, "draft": proof}
            ).json()["status"]
            == "supported"
        )
        editor = "/api/attempt/editor"
        opened = player.post(editor, json=command).json()
        experiment = {**command, "experiment_id": opened["experiment_id"]}
        selected = player.post(
            f"{editor}/selection",
            json={
                **experiment,
                "revision": 0,
                "retained": [f"E0{i}" for i in range(1, 8)],
            },
        ).json()
        run = player.post(
            f"{editor}/runs", json={**experiment, "revision": selected["revision"]}
        ).json()
        assert run["result"]["outcome"] == "different_remover_possible"
        assert player.post(f"{editor}/sources/E09", json=experiment).status_code == 200
        cookies = Cookies(player.cookies)

    with client_for(database_url, cookies) as resumed:
        assert resumed.get("/api/attempt/proof").json() == proof
        workspace = resumed.post(editor, json=command).json()
        assert workspace["result"] == run["result"]
        assert workspace["sources"][-1] == {
            "source": {
                "id": "E09",
                "title": "Courier inventory recording",
                "opened": True,
            },
            "retained": False,
            "used_in_proof": False,
        }
        comparison = resumed.get(
            f"{editor}/{workspace['experiment_id']}/runs/1/comparison"
        ).json()
        assert comparison["possible_remover"] == "Jo Bell"
        assert resumed.get("/api/attempt/evidence/E09").status_code == 404


def test_public_origin_and_readiness_check_the_pinned_release(database_url, tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("Case file", encoding="utf-8")
    app = create_preview_app(
        tmp_path,
        database_url=database_url,
        public_origin="https://Playtest.example:443/",
        playtest_contact="privacy@example.test",
    )
    with TestClient(app, base_url="http://playtest.example") as client:
        assert client.get("/health/ready").json() == {"status": "ok"}
        assert client.get("/api/case").json()["save_policy"] == {
            "deletion_contact": "privacy@example.test"
        }
        probe_headers = {"Host": "healthcheck.railway.app"}
        assert client.get("/health/ready", headers=probe_headers).status_code == 200
        assert client.get("/", headers=probe_headers).status_code == 400
        assert client.get("/api/case", headers=probe_headers).status_code == 400
        assert client.post("/health/ready", headers=probe_headers).status_code == 400
        assert (
            client.post(
                "/api/session", headers={"Origin": "http://playtest.example"}
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/session", headers={"Origin": "https://playtest.example"}
            ).status_code
            == 204
        )
        assert (
            client.get("/health/live", headers={"Host": "example.org"}).status_code
            == 400
        )
        with connect(database_url) as db:
            db.execute("ALTER TABLE case_attempt DISABLE ROW LEVEL SECURITY")
        assert client.get("/health/ready", headers=probe_headers).status_code == 503
        with connect(database_url) as db:
            db.execute("ALTER TABLE case_attempt ENABLE ROW LEVEL SECURITY")
        assert client.get("/health/ready", headers=probe_headers).status_code == 200
        with connect(database_url) as db:
            db.execute("UPDATE case_release SET definition = '{}'::jsonb")
        assert client.get("/health/ready", headers=probe_headers).status_code == 503
        assert client.get("/health/live").status_code == 200


def test_postgres_dispatch_limits_are_shared_and_leases_expire(database_url):
    first = PostgresStore(database_url)
    second = PostgresStore(database_url)
    token_a = first.issue(None)
    token_b = second.issue(None)

    def reserve(store, token):
        with store.session(token) as session:
            return ProviderLimits().reserve(session)

    active_a = reserve(first, token_a)
    active_b = reserve(second, token_b)
    assert active_a is not None and active_b is not None
    assert reserve(second, token_b) is None
    first.finish_dispatch(active_a)
    third = reserve(second, token_b)
    assert third is not None
    with connect(database_url) as db:
        db.execute(
            "UPDATE provider_dispatch SET lease_until = now() - interval '1 second' WHERE id = %s",
            (active_b,),
        )
    fourth = reserve(first, token_a)
    assert fourth is not None
    first.finish_dispatch(fourth)
    fifth = reserve(first, token_a)
    assert fifth is not None
    second.finish_dispatch(third)
    assert reserve(PostgresStore(database_url), token_b) is None


def test_postgres_pool_reuses_connections_and_rolls_back_failed_writes(database_url):
    store = PostgresStore(database_url)
    store.open()
    try:
        connections = set()
        for _ in range(4):
            with store._connect() as db:
                connections.add(db.info.backend_pid)
        assert len(connections) <= 2
        with (
            pytest.raises(RuntimeError, match="interrupted write"),
            store._connect() as db,
        ):
            db.execute("UPDATE case_release SET definition = '{}'::jsonb")
            raise RuntimeError("interrupted write")
        assert store.ready()
    finally:
        store.close()
