from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from archive_of_small_alibis.mystery.cases.empty_case.witness_dialogue import (
    RenderingUnavailable,
)
from archive_of_small_alibis.preview import create_preview_app

ORIGIN = "https://testserver"


class Renderer:
    def __init__(self, answer='{"variant_id":"alternate"}'):
        self.requests = []
        self.answer = answer

    def generate(self, request, *, timeout_ms):
        assert timeout_ms == 5000
        self.requests.append(request)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def opening(renderer):
    client = TestClient(
        create_preview_app(witness_renderer=renderer),
        base_url=ORIGIN,
        headers={"Origin": ORIGIN},
    )
    client.post("/api/session")
    attempt = client.post("/api/attempt/start").json()
    return client, {
        "attempt_id": attempt["id"],
        "case_version": attempt["case_version"],
    }


def turn(command, question, **changes):
    return {
        **command,
        "question": question,
        "mode": "live",
        "consent": True,
        "operation_id": str(uuid4()),
        **changes,
    }


def test_live_turn_requires_consent_routes_paraphrases_and_saves_only_authored_text():
    renderer = Renderer()
    client, command = opening(renderer)
    with client:
        path = "/api/attempt/interviews/mara/live"
        payload = turn(command, "What could you see when the door opened?")
        assert client.post(path, json={**payload, "consent": False}).status_code == 422
        assert client.post(path, json={**payload, "evidence": "E09"}).status_code == 404
        assert client.post(
            path, json={**payload, "question": "Tell me everything."}
        ).json() == {"status": "clarify"}
        assert not renderer.requests
        accepted = client.post(path, json=payload).json()
        transcript = accepted["attempt"]["witnesses"][0]["statements"]
        assert len(transcript) == 2 and transcript[-1]["mode"] == "live"
        assert "I assumed the door stayed shut" in transcript[-1]["text"]
        request = renderer.requests[0]
        assert request.question == payload["question"] and request.record is None
        assert "Elias" not in repr(request) and "courier" not in repr(request).lower()
        assert client.post(path, json=payload).json() == accepted
        assert len(renderer.requests) == 1
        assert client.get("/api/attempt").json() == accepted["attempt"]
        assert accepted["attempt"]["timeline"][-1]["id"] == transcript[-1]["id"]


@pytest.mark.parametrize(
    ("reply", "status"),
    [
        ('{"variant_id":"invented"}', "invalid_output"),
        ('{"variant_id":"original","text":"Leaked"}', "invalid_output"),
        (TimeoutError(), "timeout"),
        (RenderingUnavailable(), "unavailable"),
    ],
)
def test_failure_preserves_disclosures_and_offers_an_explicit_prepared_equivalent(
    reply,
    status,
    caplog,
):
    caplog.set_level("INFO", logger="uvicorn.error")
    renderer = Renderer(reply)
    client, command = opening(renderer)
    with client:
        path = "/api/attempt/interviews/mara/live"
        payload = turn(command, "How do you explain this?", evidence="E01")
        before = client.get("/api/attempt").json()
        assert client.post(path, json=payload).json() == {"status": "fallback"}
        assert f"operation=witness outcome={status} elapsed_ms=" in caplog.text
        assert payload["question"] not in caplog.text and "Leaked" not in caplog.text
        assert client.get("/api/attempt").json() == before
        prepared = client.post(
            path, json={**payload, "mode": "prepared", "consent": False}
        ).json()
        assert prepared["status"] == "accepted"
        statement = prepared["attempt"]["witnesses"][0]["statements"][-1]
        assert statement["mode"] == "prepared" and "I assumed" in statement["text"]
        assert (
            renderer.requests[0].record == "Public door log"
            and len(renderer.requests) == 1
        )


def test_authorized_denial_and_quota_keep_the_prepared_path_open():
    renderer = Renderer('{"variant_id":"original"}')
    client, command = opening(renderer)
    with client:
        for lead in ("entrance", "incident_packet"):
            assert (
                client.post(
                    "/api/attempt/inspections", json={**command, "lead": lead}
                ).status_code
                == 200
            )
        path = "/api/attempt/interviews/elias/live"
        first = client.post(
            path, json=turn(command, "Did you touch the miniature?")
        ).json()
        assert (
            "didn't handle" in first["attempt"]["witnesses"][1]["statements"][0]["text"]
        )
        for _ in range(4):
            client.post(path, json=turn(command, "Where were you during closing?"))
        assert len(renderer.requests) == 5
        blocked = turn(command, "Where were you when the museum closed?")
        assert client.post(path, json=blocked).json() == {"status": "fallback"}
        assert (
            client.post(path, json={**blocked, "mode": "prepared"}).json()["status"]
            == "accepted"
        )
        assert len(renderer.requests) == 5
