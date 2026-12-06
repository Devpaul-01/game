from uuid import uuid4

from fastapi.testclient import TestClient
from psycopg.errors import QueryCanceled

from archive_of_small_alibis.mystery.cases.empty_case.translation import (
    TranslationRequest,
)
from archive_of_small_alibis.preview import create_preview_app
from archive_of_small_alibis.sessions import PreviewStore

ORIGIN = "https://testserver"


def test_preview_checks_session_origin_and_discovery() -> None:
    app = create_preview_app()
    with (
        TestClient(app, base_url=ORIGIN) as client,
        TestClient(app, base_url=ORIGIN) as other,
    ):
        assert client.get("/api/case").json()["title"] == "The Empty Case"
        assert client.get("/api/attempt").status_code == 401
        assert client.post("/api/session").status_code == 403
        client.headers["Origin"] = ORIGIN
        cookie = client.post("/api/session")
        assert cookie.status_code == 204
        assert (
            "HttpOnly" in cookie.headers["set-cookie"]
            and "Secure" in cookie.headers["set-cookie"]
        )
        start = client.post("/api/attempt/start").json()
        assert [clue["id"] for clue in start["evidence"]] == ["E01"]
        assert [lead["id"] for lead in start["leads"]] == ["entrance"]
        assert client.get("/api/attempt/proof").status_code == 404
        reconstruction = client.get("/api/attempt/reconstruction")
        assert reconstruction.status_code == 404
        assert "drawer" not in reconstruction.text
        assert client.get("/api/attempt/evidence/E09").status_code == 404
        assert client.post("/api/attempt/start").json()["id"] == start["id"]

        other.headers["Origin"] = ORIGIN
        other.post("/api/session")
        other_start = other.post("/api/attempt/start").json()
        assert other_start["id"] != start["id"]
        path = "/api/attempt/inspections"
        command = {"attempt_id": start["id"], "case_version": 1, "lead": "entrance"}
        assert other.post(path, json=command).status_code == 409
        opened = client.post(path, json=command)
        assert (
            opened.status_code == 200 and opened.headers["Cache-Control"] == "no-store"
        )
        assert client.get("/api/attempt/evidence/E02").status_code == 200
        assert other.get("/api/attempt/evidence/E02").status_code == 404


def test_translation_needs_opt_in_and_never_accepts_a_proof() -> None:
    class Provider:
        def __init__(self) -> None:
            self.requests: list[TranslationRequest] = []

        def generate(self, request: TranslationRequest, *, timeout_ms: int) -> str:
            self.requests.append(request)
            assert timeout_ms > 0
            return (
                '{"suspect":"elias","suspect_quotation":"I accuse Elias.","claims":[]}'
            )

    provider = Provider()
    with TestClient(create_preview_app(translator=provider), base_url=ORIGIN) as client:
        client.headers["Origin"] = ORIGIN
        client.post("/api/session")
        attempt = client.post("/api/attempt/start").json()
        payload = {
            "attempt_id": attempt["id"],
            "case_version": 1,
            "prose": "I accuse Elias.",
        }
        path = "/api/attempt/accusations/translate"
        assert client.post(path, json={**payload, "consent": False}).status_code == 422
        assert not provider.requests

        for _ in range(5):
            result = client.post(path, json={**payload, "consent": True})
            assert result.json() == {
                "status": "needs_clarification",
                "draft": {"suspect": "elias", "claims": []},
            }
        throttled = client.post(path, json={**payload, "consent": True})
        assert throttled.json() == {"status": "unavailable", "draft": None}
        assert len(provider.requests) == 5 and not provider.requests[0].evidence
        assert client.get("/api/attempt/proof").status_code == 404


def test_editor_is_private_and_requires_an_accepted_accusation() -> None:
    with TestClient(create_preview_app(), base_url=ORIGIN) as client:
        path = "/api/attempt/editor"
        command = {"attempt_id": str(uuid4()), "case_version": 1}
        assert (
            client.post(path, headers={"Origin": ORIGIN}, json=command).status_code
            == 401
        )
        client.headers["Origin"] = ORIGIN
        client.post("/api/session")
        attempt = client.post("/api/attempt/start").json()
        assert client.post(path, json=command).status_code == 409
        command["attempt_id"] = attempt["id"]
        assert client.post(path, json=command).status_code == 404
        assert client.get(f"{path}/{uuid4()}/runs/1/comparison").status_code == 404


def test_restart_requires_confirmation_and_rejects_commands_for_retired_attempts() -> (
    None
):
    with TestClient(create_preview_app(), base_url=ORIGIN) as client:
        client.headers["Origin"] = ORIGIN
        client.post("/api/session")
        saved = client.post("/api/attempt/start").json()
        command = {"attempt_id": saved["id"], "case_version": saved["case_version"]}
        assert (
            client.post(
                "/api/attempt/inspections", json={**command, "lead": "entrance"}
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/api/attempt/restart", json={**command, "confirmed": False}
            ).status_code
            == 422
        )
        assert client.get("/api/attempt/evidence/E02").status_code == 200
        restart = client.post(
            "/api/attempt/restart", json={**command, "confirmed": True}
        )
        assert restart.status_code == 200
        fresh = restart.json()
        assert fresh["id"] != saved["id"]
        assert fresh["case_version"] == saved["case_version"]
        assert client.get("/api/attempt/evidence/E02").status_code == 404
        assert (
            client.post(
                "/api/attempt/inspections", json={**command, "lead": "entrance"}
            ).status_code
            == 409
        )
        assert client.post("/api/attempt/start").json() == fresh


def test_solver_overload_still_validates_accusation_claims() -> None:
    class BusyWorkers:
        def execute(self, *_):
            return None

    app = create_preview_app()
    app.state.solver_workers = BusyWorkers()
    with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        assert client.post("/api/session").status_code == 204
        attempt = client.post("/api/attempt/start").json()
        path = "/api/attempt/accusations"
        command = {"attempt_id": attempt["id"], "case_version": attempt["case_version"]}

        def submit(time, sources):
            return client.post(
                path,
                json={
                    **command,
                    "draft": {
                        "suspect": "elias",
                        "claims": [
                            {
                                "kind": "public_door_opening",
                                "time": time,
                                "sources": sources,
                            }
                        ],
                    },
                },
            )

        assert submit("7:00", ["E01"]).status_code == 422
        assert submit("6:12", ["E02"]).json()["gap"] == "unavailable_citations"
        assert submit("6:12", ["E01"]).json()["status"] == "inconclusive"
        assert client.get("/api/attempt/proof").status_code == 404


def test_save_failure_logs_only_the_database_error_code(monkeypatch, caplog) -> None:
    def unavailable(*_):
        raise QueryCanceled("private query details")

    with TestClient(
        create_preview_app(), base_url=ORIGIN, headers={"Origin": ORIGIN}
    ) as client:
        with monkeypatch.context() as patch:
            patch.setattr(PreviewStore, "issue", unavailable)
            response = client.post("/api/session")
        assert response.status_code == 503
        assert response.json() == {
            "detail": "The save is unavailable. Try again in a moment."
        }
        assert "QueryCanceled, SQLSTATE 57014" in caplog.text
        assert "private query details" not in caplog.text
        assert client.post("/api/session").status_code == 204
