from os import getenv

import pytest

from archive_of_small_alibis.mystery.cases.empty_case.accusation_draft import DoorDraft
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
    prepare_turn,
    render_turn,
)


def _groq_key() -> str:
    key = getenv("GROQ_API_KEY", "").strip()
    if not key:
        pytest.fail("Set GROQ_API_KEY to run the live Groq smoke tests.", pytrace=False)
    return key


def test_groq_selects_an_authored_witness_reply() -> None:
    turn = prepare_turn(
        start_attempt(),
        Witness.MARA,
        "What could you see when the door opened?",
        Evidence.PUBLIC_DOOR_LOG,
    )
    assert turn is not None
    reply, status = render_turn(turn, GroqWitnessRenderer(_groq_key()))
    assert status == "rendered", f"Live witness rendering returned {status}."
    assert reply in turn.render.options.values()


def test_groq_returns_an_editable_cited_accusation_draft() -> None:
    result = translate_accusation(
        "I accuse Mara. The public door opened at 6:12, according to the Public door log (E01).",
        start_attempt().discovered,
        GroqTranslationProvider(_groq_key()),
    )
    assert result.status is TranslationStatus.READY, (
        f"Live accusation translation returned {result.status}."
    )
    assert result.draft is not None
    assert result.draft.suspect == "mara"
    assert result.draft.claims == (
        DoorDraft(kind="public_door_opening", time="6:12", sources=("E01",)),
    )
