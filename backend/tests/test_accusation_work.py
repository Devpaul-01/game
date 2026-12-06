from uuid import uuid4

from fastapi.testclient import TestClient

from archive_of_small_alibis import preview
from archive_of_small_alibis.mystery.cases.empty_case.proof import (
    Gap,
    Verdict,
    VerdictStatus,
)


def test_autosave_preserves_partial_input_and_submissions_are_idempotent(
    monkeypatch,
) -> None:
    origin = "https://testserver"
    calls = []

    def check(draft, discovered):
        calls.append((draft, discovered))
        return Verdict(VerdictStatus.UNSUPPORTED, Gap.IRRELEVANT_CLAIM, 0)

    monkeypatch.setattr(preview, "submit_accusation", check)
    with TestClient(
        preview.create_preview_app(), base_url=origin, headers={"Origin": origin}
    ) as client:
        client.post("/api/session")
        attempt = client.post("/api/attempt/start").json()
        command = {"attempt_id": attempt["id"], "case_version": attempt["case_version"]}
        claim = {"kind": "public_door_opening", "time": "6:", "sources": ["E01"]}
        draft = {"suspect": "elias", "claims": [claim]}
        work = {
            **command,
            "kind": "accusation",
            "revision": 0,
            "draft": draft,
            "prose": "A rough theory.",
        }
        path = "/api/attempt/work"
        assert (
            client.patch(
                path,
                json={
                    **work,
                    "draft": {**draft, "claims": [{**claim, "sources": ["E09"]}]},
                },
            ).status_code
            == 422
        )
        saved = client.patch(path, json=work).json()
        assert saved == {"revision": 1, "draft": draft, "prose": work["prose"]}
        assert client.patch(path, json=work).json() == saved
        assert (
            client.patch(path, json={**work, "prose": "Stale edit."}).status_code == 409
        )
        assert (
            client.post(
                "/api/attempt/accusations", json={**command, "draft": draft}
            ).status_code
            == 422
        )
        submission = {
            **command,
            "submission_id": str(uuid4()),
            "draft": {**draft, "claims": [{**claim, "time": "6:12"}]},
        }
        verdict = client.post("/api/attempt/accusations", json=submission).json()
        assert verdict["status"] == "unsupported" and len(calls) == 1
        assert (
            client.post("/api/attempt/accusations", json=submission).json() == verdict
        )
        assert len(calls) == 1
        changed = {**submission, "draft": {**submission["draft"], "suspect": "jo"}}
        assert client.post("/api/attempt/accusations", json=changed).status_code == 409
        resumed = client.get("/api/attempt").json()
        assert resumed["prior_verdicts"] == [verdict]
        assert resumed["accusation_work"] == saved
