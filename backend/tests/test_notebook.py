from uuid import uuid4

from fastapi.testclient import TestClient

from archive_of_small_alibis.preview import create_preview_app


def test_notes_require_owned_sources_and_protect_separate_revisions() -> None:
    origin = "https://testserver"
    with TestClient(
        create_preview_app(), base_url=origin, headers={"Origin": origin}
    ) as client:
        client.post("/api/session")
        attempt = client.post("/api/attempt/start").json()
        command = {"attempt_id": attempt["id"], "case_version": attempt["case_version"]}
        path = "/api/attempt/work"
        note = {
            **command,
            "kind": "notebook",
            "revision": 0,
            "note_id": str(uuid4()),
            "note_kind": "theory",
            "text": "The door entry is a separate event.",
        }
        for link in ("E09", "statement-1"):
            assert client.patch(path, json={**note, "links": [link]}).status_code == 422
        links = ["E01", "statement-0"]
        saved = client.patch(path, json={**note, "links": links}).json()
        assert saved["notebook_revision"] == 1 and saved["notes"][0]["links"] == links
        assert client.patch(path, json={**note, "links": links}).json() == saved
        assert (
            client.patch(
                path, json={**note, "links": links, "text": "Changed"}
            ).status_code
            == 409
        )
        response = client.post(
            "/api/attempt/interviews/mara/turns", json={**command, "evidence": "E01"}
        ).json()
        assert [item["id"] for item in response["witnesses"][0]["statements"]] == [
            "statement-0",
            "statement-1",
        ]
        updated = client.patch(
            path, json={**note, "revision": 1, "links": [*links, "statement-1"]}
        ).json()
        assert updated["notebook_revision"] == 2 and len(updated["notes"]) == 1
        fresh = client.post(
            "/api/attempt/restart", json={**command, "confirmed": True}
        ).json()
        assert fresh["notes"] == [] and fresh["notebook_revision"] == 0
        assert client.patch(path, json={**note, "links": links}).status_code == 409
