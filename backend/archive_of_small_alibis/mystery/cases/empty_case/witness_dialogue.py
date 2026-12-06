from dataclasses import dataclass, replace
from re import search
from time import monotonic
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, ValidationError

from .evidence_cards import EVIDENCE_CARDS
from .investigation import (
    MARA_REVISION,
    PREPARED,
    TOPICS,
    Attempt,
    Statement,
    Topic,
    Unavailable,
    Witness,
    interview,
)
from .release import Evidence

MAX_QUESTION = 300
RESPONSE_TIMEOUT_MS = 5_000
NO_ADDITIONAL_OBSERVATION = "I can't add anything about that record."

TOPIC_PATTERNS = {
    Topic.WHEREABOUTS: r"\b(where (?:were|was|did|had|can i find) you|your whereabouts|your location|what were you doing)\b",
    Topic.FIRSTHAND: r"\b(what (?:did|could) you (?:see|notice|observe)|did you (?:see|watch|observe)|firsthand|first.hand)\b",
    Topic.CORROBORATION: r"\b(record(?:ing)?s?|cameras?|corroborat\w*|verify|who can confirm)\b",
    Topic.ACCESS: r"\b(access|handling hatch|display hatch|hatch work|open the hatch)\b",
    Topic.HANDLING: r"\b(did you (?:ever )?(?:handle|touch|move|take|remove)|have you handled)\b",
}

VARIANT_TEXT = {
    MARA_REVISION: "I had already left the gallery before closing. I assumed the door stayed shut. You can check where I was on the lobby desk camera.",
    PREPARED[
        Witness.MARA, Topic.WHEREABOUTS
    ]: "Before closing, I left the gallery area and went to the lobby desk.",
    PREPARED[Witness.MARA, Topic.CORROBORATION]: "I'd check the lobby desk camera.",
    PREPARED[
        Witness.ELIAS, Topic.WHEREABOUTS
    ]: "I was doing prep work. During the closing check I filed the incident photo.",
    PREPARED[
        Witness.ELIAS, Topic.ACCESS
    ]: "The hatch checks the person in the recess. You'll find the handling instructions in the prep alcove.",
    PREPARED[
        Witness.ELIAS, Topic.HANDLING
    ]: "No. I didn't handle it during the closing round.",
    PREPARED[
        Witness.JO, Topic.WHEREABOUTS
    ]: "I stayed at the loading bay doing the delivery inventory.",
    PREPARED[
        Witness.JO, Topic.CORROBORATION
    ]: "Check the fixed bay camera and the courier's separate inventory recording.",
    NO_ADDITIONAL_OBSERVATION: "I've got nothing to add about that record.",
}


class RenderingUnavailable(Exception):
    pass


@dataclass(frozen=True, slots=True)
class RenderRequest:
    question: str
    record: str | None
    meaning: str
    options: dict[str, str]


class WitnessRenderer(Protocol):
    def generate(self, request: RenderRequest, *, timeout_ms: int) -> str: ...


class VariantSelection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    variant_id: str


@dataclass(frozen=True, slots=True)
class Turn:
    prepared: Attempt
    render: RenderRequest


def prepare_turn(
    attempt: Attempt, witness: Witness, question: str, evidence: Evidence | None
) -> Turn | None:
    if witness not in attempt.witnesses:
        raise Unavailable("This interview is unavailable.")
    topic = None
    if evidence is None:
        matches = [
            topic
            for topic in TOPICS[witness]
            if search(TOPIC_PATTERNS[topic], question.casefold())
        ]
        if len(matches) != 1:
            return None
        topic = matches[0]
    prepared = interview(attempt, witness, topic=topic, evidence=evidence)
    meaning = prepared.statements[-1].text
    options = {"original": meaning, "alternate": VARIANT_TEXT[meaning]}
    recent = {item.text for item in attempt.statements if item.witness is witness}
    fresh = {key: text for key, text in options.items() if text not in recent}
    return Turn(
        prepared,
        RenderRequest(
            question,
            EVIDENCE_CARDS[evidence].title if evidence else None,
            meaning,
            fresh or options,
        ),
    )


def render_turn(
    turn: Turn, renderer: WitnessRenderer
) -> tuple[str | None, Literal["rendered", "unavailable", "timeout", "invalid_output"]]:
    started = monotonic()
    try:
        raw = renderer.generate(turn.render, timeout_ms=RESPONSE_TIMEOUT_MS)
    except RenderingUnavailable:
        return None, "unavailable"
    except TimeoutError:
        return None, "timeout"
    if monotonic() - started >= RESPONSE_TIMEOUT_MS / 1_000:
        return None, "timeout"
    if not isinstance(raw, str) or len(raw) > 256:
        return None, "invalid_output"
    try:
        selected = VariantSelection.model_validate_json(raw)
    except ValidationError:
        return None, "invalid_output"
    text = turn.render.options.get(selected.variant_id)
    return text, "rendered" if text is not None else "invalid_output"


def accept_turn(
    turn: Turn,
    text: str,
    *,
    mode: Literal["live", "prepared"],
    operation_id: UUID,
    evidence: Evidence | None,
) -> Attempt:
    prepared = turn.prepared
    last = prepared.statements[-1]
    statement = Statement(
        last.witness,
        text,
        turn.render.question or last.question,
        mode,
        turn.render.meaning,
        operation_id,
        evidence,
        turn.render.question,
    )
    return replace(prepared, statements=(*prepared.statements[:-1], statement))
