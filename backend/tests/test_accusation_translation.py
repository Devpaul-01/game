import json
from dataclasses import dataclass

import pytest

from archive_of_small_alibis.mystery.cases.empty_case.accusation_draft import (
    AccusationDraft,
    IncompleteAccusation,
    submit_accusation,
)
from archive_of_small_alibis.mystery.cases.empty_case.proof import Gap, VerdictStatus
from archive_of_small_alibis.mystery.cases.empty_case.release import (
    EMPTY_CASE,
    Evidence,
)
from archive_of_small_alibis.mystery.cases.empty_case.translation import (
    ProviderUnavailable,
    TranslationRequest,
    TranslationStatus,
    translate_accusation,
)

FULL = EMPTY_CASE.evidence
DISCOVERED = FULL - {Evidence.COURIER_RECORDING}
ACCUSATION = "I accuse Elias."
WINDOW = "The miniature was removed after 6:10 and by 6:14, as shown in both photos."
ROSTER = "Only registered staff could remove it, according to E05 and E06."
MARA = "Mara was at the lobby desk from 6:09 to 6:15, per the desk camera."
JO = "Jo was at the loading bay from 6:09 to 6:15, per the loading-bay camera."
PROSE = " ".join((ACCUSATION, WINDOW, ROSTER, MARA, JO))

MANUAL = {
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


@dataclass
class FakeProvider:
    response: str | Exception
    request: TranslationRequest | None = None

    def generate(self, request: TranslationRequest, *, timeout_ms: int) -> str:
        assert timeout_ms > 0
        self.request = request
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def proposal(*items: tuple[str, dict], suspect="elias", accusation=ACCUSATION) -> str:
    return json.dumps(
        {
            "suspect": suspect,
            "suspect_quotation": accusation,
            "claims": [
                {"quotation": quotation, "claim": claim} for quotation, claim in items
            ],
        }
    )


def test_faithful_translation_and_manual_submission_have_the_same_verdict() -> None:
    provider = FakeProvider(
        proposal(*zip((WINDOW, ROSTER, MARA, JO), MANUAL["claims"], strict=True))
    )
    translated = translate_accusation(PROSE, DISCOVERED, provider)
    manual = AccusationDraft.model_validate_json(json.dumps(MANUAL))
    assert translated.status is TranslationStatus.READY
    assert translated.draft == manual

    request = provider.request
    assert request is not None and request.prose == PROSE
    assert {source.source_id for source in request.evidence} == {
        "E03",
        "E04",
        "E05",
        "E06",
        "E07",
        "E08",
    }
    sent = json.dumps(request.response_schema) + repr(request.evidence)
    assert "E09" not in sent and "Courier inventory recording" not in sent
    assert "canonical" not in sent and "removal_tick" not in sent
    assert submit_accusation(manual, DISCOVERED).status is VerdictStatus.SUPPORTED
    assert submit_accusation(translated.draft, DISCOVERED) == submit_accusation(
        manual, DISCOVERED
    )

    edited_json = translated.draft.model_dump_json().replace(
        '"suspect":"elias"', '"suspect":"mara"'
    )
    edited = AccusationDraft.model_validate_json(edited_json)
    assert submit_accusation(edited, DISCOVERED).status is VerdictStatus.UNSUPPORTED
    no_camera = DISCOVERED - {Evidence.BAY_CAMERA}
    assert (
        submit_accusation(translated.draft, no_camera).gap is Gap.UNAVAILABLE_CITATIONS
    )


def test_missing_time_and_source_remain_unfilled_even_when_records_are_discovered() -> (
    None
):
    partial = "Jo was at the loading bay."
    provider = FakeProvider(
        proposal((partial, {**MANUAL["claims"][-1], "sources": []}))
    )
    translated = translate_accusation(" ".join((ACCUSATION, partial)), FULL, provider)
    assert translated.status is TranslationStatus.NEEDS_CLARIFICATION
    claim = translated.draft.claims[0]
    assert (claim.person, claim.location) == ("jo", "loading bay")
    assert (claim.start, claim.end, claim.sources) == (None, None, ())
    assert provider.request.evidence == ()
    with pytest.raises(IncompleteAccusation):
        submit_accusation(translated.draft, FULL)


def test_same_record_mentioned_elsewhere_does_not_supply_a_citation() -> None:
    partial = "Jo was at the loading bay from 6:09 to 6:15."
    provider = FakeProvider(proposal((partial, MANUAL["claims"][-1])))
    translated = translate_accusation(
        " ".join((ACCUSATION, partial, "I still need to review E08.")), FULL, provider
    )
    assert translated.status is TranslationStatus.NEEDS_CLARIFICATION
    assert translated.draft.claims[0].sources == ()


@pytest.mark.parametrize("prefix", ["Jo said ", "I do not believe "])
def test_attributed_or_negated_claim_cannot_be_laundered_by_a_short_quote(
    prefix: str,
) -> None:
    fragment = "Jo was at the loading bay from 6:09 to 6:15."
    provider = FakeProvider(
        proposal((fragment, {**MANUAL["claims"][-1], "sources": []}))
    )
    translated = translate_accusation(
        " ".join((ACCUSATION, prefix + fragment)), FULL, provider
    )
    assert translated.status is TranslationStatus.NEEDS_CLARIFICATION
    assert translated.draft.claims == ()


def test_an_undiscovered_record_mentioned_by_the_player_stays_out_of_scope() -> None:
    quote = "Jo was at the loading bay from 6:09 to 6:15, according to E09."
    provider = FakeProvider(
        proposal((quote, {**MANUAL["claims"][-1], "sources": ["E09"]}))
    )
    result = translate_accusation(" ".join((ACCUSATION, quote)), DISCOVERED, provider)
    assert result.status is TranslationStatus.INVALID_OUTPUT and result.draft is None
    assert provider.request.evidence == ()


@pytest.mark.parametrize(
    "response",
    [
        "broken JSON",
        '{"suspect":"elias","suspect_quotation":"I accuse Elias.","claims":[],"verdict":"supported"}',
        proposal(("An invented claim.", MANUAL["claims"][1])),
        proposal((JO, {**MANUAL["claims"][-1], "start": 18})),
        proposal((JO, {**MANUAL["claims"][-1], "sources": ["E99"]})),
    ],
)
def test_invalid_output_produces_no_replacement_draft(response: str) -> None:
    result = translate_accusation(PROSE, DISCOVERED, FakeProvider(response))
    assert result.status is TranslationStatus.INVALID_OUTPUT and result.draft is None


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (ProviderUnavailable("offline"), TranslationStatus.UNAVAILABLE),
        (TimeoutError("expired"), TranslationStatus.TIMEOUT),
    ],
)
def test_failure_leaves_manual_draft_and_prose_available(
    error: Exception, status: TranslationStatus
) -> None:
    manual = AccusationDraft.model_validate_json(json.dumps(MANUAL))
    before = manual.model_dump_json()
    provider = FakeProvider(error)
    translated = translate_accusation(PROSE, DISCOVERED, provider)
    assert translated.status is status and translated.draft is None
    assert provider.request.prose == PROSE
    assert manual.model_dump_json() == before
