from fastapi.testclient import TestClient

from archive_of_small_alibis.preview import create_preview_app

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
