from fastapi.testclient import TestClient

from archive_of_small_alibis.preview import create_preview_app


def test_hints_progress_only_on_request_and_with_discovered_records() -> None:
    origin = "https://testserver"
    with TestClient(
        create_preview_app(), base_url=origin, headers={"Origin": origin}
    ) as client:
        client.post("/api/session")
        attempt = client.post("/api/attempt/start").json()
        command = {"attempt_id": attempt["id"], "case_version": attempt["case_version"]}
        path = "/api/attempt/hints"
        assert attempt["hints"] == [] and attempt["can_request_hint"]
        first = client.post(path, json={**command, "received": 0}).json()
        assert (
            len(first["hints"]) == 1 and "public door log" in first["hints"][0]["text"]
        )
        assert not first["can_request_hint"]
        assert client.post(path, json={**command, "received": 1}).status_code == 409
        assert client.post(path, json={**command, "received": 0}).json() == first
        for lead in ("entrance", "exhibit", "incident_packet"):
            assert (
                client.post(
                    "/api/attempt/inspections", json={**command, "lead": lead}
                ).status_code
                == 200
            )
        before = client.get("/api/attempt").json()
        assert before["hints"] == first["hints"] and before["can_request_hint"]
        second = client.post(path, json={**command, "received": 1}).json()
        assert (
            "time order" in second["hints"][-1]["text"] and second["can_request_hint"]
        )
        third = client.post(path, json={**command, "received": 2}).json()
        assert "after 6:10 and by 6:14" in third["hints"][-1]["text"]
        assert not third["can_request_hint"]
        assert client.get("/api/attempt").json() == third
        assert client.post(path, json={**command, "received": 3}).status_code == 409
