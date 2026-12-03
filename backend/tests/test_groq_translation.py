import io
import json

import pytest

from archive_of_small_alibis.mystery.cases.empty_case import groq_translation
from archive_of_small_alibis.mystery.cases.empty_case.groq_translation import (
    GroqTranslationProvider,
)
from archive_of_small_alibis.mystery.cases.empty_case.release import Evidence
from archive_of_small_alibis.mystery.cases.empty_case.translation import (
    TranslationStatus,
    translate_accusation,
)


class Response(io.BytesIO):
    status: int


def stub_response(monkeypatch: pytest.MonkeyPatch, status: int, envelope: dict) -> dict:
    recorded = {}

    class Connection:
        def __init__(self, host, *, timeout):
            recorded.update(host=host, timeout=timeout)

        def request(self, method, path, *, body, headers):
            recorded.update(method=method, path=path, payload=json.loads(body))

        def getresponse(self):
            response = Response(json.dumps(envelope).encode())
            response.status = status
            return response

        def close(self):
            recorded["closed"] = True

    monkeypatch.setattr(groq_translation, "HTTPSConnection", Connection)
    return recorded


def test_groq_adapter_sends_the_scoped_schema_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prose = "I accuse Elias. The public door opened at 6:12, according to the door log."
    proposal = {
        "suspect": "elias",
        "suspect_quotation": "I accuse Elias.",
        "claims": [
            {
                "quotation": "The public door opened at 6:12, according to the door log.",
                "claim": {
                    "kind": "public_door_opening",
                    "time": "6:12",
                    "sources": ["E01"],
                },
            }
        ],
    }
    response = {
        "choices": [
            {"finish_reason": "stop", "message": {"content": json.dumps(proposal)}}
        ]
    }
    recorded = stub_response(monkeypatch, 200, response)
    provider = GroqTranslationProvider("unit-test-key")
    outcome = translate_accusation(
        prose,
        frozenset({Evidence.PUBLIC_DOOR_LOG, Evidence.BAY_CAMERA}),
        provider,
        timeout_ms=2_000,
    )

    assert outcome.status is TranslationStatus.READY
    assert outcome.draft.claims[0].sources == ("E01",)
    assert recorded["host"] == "api.groq.com"
    assert recorded["method"] == "POST"
    assert recorded["path"] == "/openai/v1/chat/completions"
    assert recorded["timeout"] == 2.0 and recorded["closed"]
    payload = recorded["payload"]
    user = json.loads(payload["messages"][1]["content"])
    assert user["prose"] == prose
    assert [item["source_id"] for item in user["evidence"]] == ["E01"]
    schema = payload["response_format"]["json_schema"]
    assert schema["strict"] and "discriminator" not in json.dumps(schema)
    assert "E08" not in json.dumps(payload)


@pytest.mark.parametrize(
    ("http_status", "reason", "expected"),
    [
        (429, "stop", TranslationStatus.UNAVAILABLE),
        (504, "stop", TranslationStatus.TIMEOUT),
        (200, "length", TranslationStatus.INVALID_OUTPUT),
    ],
)
def test_provider_failure_or_truncation_supplies_no_draft(
    monkeypatch: pytest.MonkeyPatch,
    http_status: int,
    reason: str,
    expected: TranslationStatus,
) -> None:
    stub_response(
        monkeypatch,
        http_status,
        {"choices": [{"finish_reason": reason, "message": {"content": "{}"}}]},
    )
    result = translate_accusation(
        "I accuse Elias.", frozenset(), GroqTranslationProvider("test-key")
    )
    assert result.status is expected and result.draft is None
