import io
import json

import pytest

from archive_of_small_alibis import groq
from archive_of_small_alibis.mystery.cases.empty_case.groq_translation import (
    GroqTranslationProvider,
)
from archive_of_small_alibis.mystery.cases.empty_case.groq_witness import (
    GroqWitnessRenderer,
)
from archive_of_small_alibis.mystery.cases.empty_case.investigation import (
    Witness,
    start_attempt,
)
from archive_of_small_alibis.mystery.cases.empty_case.release import Evidence
from archive_of_small_alibis.mystery.cases.empty_case.translation import (
    TranslationStatus,
    translate_accusation,
)
from archive_of_small_alibis.mystery.cases.empty_case.witness_dialogue import (
    RenderingUnavailable,
    RenderRequest,
    prepare_turn,
    render_turn,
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

    monkeypatch.setattr(groq, "HTTPSConnection", Connection)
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
    proposal_schema = schema["schema"]
    staff = proposal_schema["properties"]["suspect"]
    assert staff == {
        "type": ["string", "null"],
        "enum": ["mara", "elias", "jo", None],
    }
    claim_schemas = proposal_schema["$defs"]
    assert claim_schemas["LocationDraft"]["properties"]["person"] == staff
    assert claim_schemas["DoorDraft"]["properties"]["time"] == {
        "type": ["string", "null"],
    }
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


def test_witness_request_has_only_allowed_variant_ids_and_bounded_output(monkeypatch):
    recorded = stub_response(
        monkeypatch,
        200,
        {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": '{"variant_id":"original"}'},
                }
            ]
        },
    )
    request = RenderRequest(
        "Where were you?",
        None,
        "I was at the desk.",
        {"original": "I was at the desk."},
    )
    provider = GroqWitnessRenderer("test-key")
    assert provider.generate(request, timeout_ms=5000) == '{"variant_id":"original"}'
    payload = recorded["payload"]
    schema = payload["response_format"]["json_schema"]
    assert payload["max_completion_tokens"] == 256 and schema["strict"]
    assert schema["schema"]["properties"]["variant_id"]["enum"] == ["original"]
    assert not schema["schema"]["additionalProperties"]
    with pytest.raises(RenderingUnavailable):
        provider.generate(
            RenderRequest("x" * 1000, None, request.meaning, request.options),
            timeout_ms=5000,
        )


def test_authored_witness_revision_fits_the_groq_request_budget(monkeypatch):
    recorded = stub_response(
        monkeypatch,
        200,
        {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": '{"variant_id":"alternate"}'},
                }
            ]
        },
    )
    turn = prepare_turn(
        start_attempt(),
        Witness.MARA,
        "What could you see when the door opened?",
        Evidence.PUBLIC_DOOR_LOG,
    )
    assert turn is not None
    reply, status = render_turn(turn, GroqWitnessRenderer("test-key"))
    assert status == "rendered" and reply == turn.render.options["alternate"]
    payload = recorded["payload"]
    assert json.loads(payload["messages"][1]["content"]) == {
        "question": turn.render.question,
        "record": "Public door log",
        "options": turn.render.options,
    }
    assert (
        len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode())
        <= 960
    )
