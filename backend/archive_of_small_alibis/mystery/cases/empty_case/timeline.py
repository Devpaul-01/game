from dataclasses import dataclass
from typing import Literal

from .evidence_cards import EVIDENCE_CARDS
from .investigation import (
    MARA_REVISION,
    OPENING_CLAIM,
    PREPARED,
    WITNESS_LABELS,
    Attempt,
    Topic,
    Witness,
    statement_id,
)
from .release import Evidence


@dataclass(frozen=True, slots=True)
class TimelineEntry:
    id: str
    kind: Literal["record", "witness claim"]
    time: str
    certainty: str
    source: str
    text: str
    evidence: Evidence | None = None


RECORD_TIMES = (
    (Evidence.DESK_CAMERA, "6:09–6:15 p.m.", "Recorded interval"),
    (Evidence.BAY_CAMERA, "6:09–6:15 p.m.", "Recorded interval"),
    (Evidence.COURIER_RECORDING, "6:09–6:15 p.m.", "Recorded interval"),
    (Evidence.VISITOR_PHOTO, "6:10 p.m.", "Timestamp"),
    (Evidence.PUBLIC_DOOR_LOG, "6:12 p.m.", "Timestamp"),
    (Evidence.INCIDENT_PHOTO, "6:14 p.m.", "Timestamp"),
)
CLAIM_TIMES = {
    (Witness.MARA, OPENING_CLAIM): "After six",
    (Witness.MARA, MARA_REVISION): "Before the closing round",
    (Witness.MARA, PREPARED[Witness.MARA, Topic.WHEREABOUTS]): "Before closing",
    (
        Witness.ELIAS,
        PREPARED[Witness.ELIAS, Topic.WHEREABOUTS],
    ): "During the closing check",
    (
        Witness.ELIAS,
        PREPARED[Witness.ELIAS, Topic.HANDLING],
    ): "During the closing round",
    (
        Witness.JO,
        PREPARED[Witness.JO, Topic.WHEREABOUTS],
    ): "During the delivery inventory",
}


def timeline(attempt: Attempt) -> tuple[TimelineEntry, ...]:
    records = (
        TimelineEntry(
            source.value,
            "record",
            time,
            certainty,
            EVIDENCE_CARDS[source].title,
            EVIDENCE_CARDS[source].establishes,
            source,
        )
        for source, time, certainty in RECORD_TIMES
        if source in attempt.discovered
    )
    claims = (
        TimelineEntry(
            statement_id(index),
            "witness claim",
            time,
            "Relative time, as reported",
            WITNESS_LABELS[statement.witness][0],
            statement.text,
        )
        for index, statement in enumerate(attempt.statements)
        if (
            time := CLAIM_TIMES.get(
                (statement.witness, statement.basis or statement.text)
            )
        )
        is not None
    )
    return (*records, *claims)
