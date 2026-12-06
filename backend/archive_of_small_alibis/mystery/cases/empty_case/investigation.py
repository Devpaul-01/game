from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Literal
from uuid import UUID, uuid4

from .accusation_draft import AccusationDraft, AccusationWork, Submission
from .hints import Hint
from .release import Evidence

CASE_TITLE = "The Empty Case"
INCIDENT = (
    "A loaned painted miniature is missing from its mount during the closing round. "
    "Three museum staff had handling duties. Find out who removed it from the display."
)


class Lead(StrEnum):
    ENTRANCE = "entrance"
    PASSAGE = "passage"
    EXHIBIT = "exhibit"
    INCIDENT_PACKET = "incident_packet"
    LOBBY_DESK = "lobby_desk"
    PREP_ALCOVE = "prep_alcove"
    LOADING_BAY = "loading_bay"
    COURIER_PAPERWORK = "courier_paperwork"


class Witness(StrEnum):
    MARA = "mara"
    ELIAS = "elias"
    JO = "jo"


class Topic(StrEnum):
    WHEREABOUTS = "whereabouts"
    FIRSTHAND = "firsthand"
    ACCESS = "access"
    CORROBORATION = "corroboration"
    HANDLING = "handling"


WITNESS_LABELS = {
    Witness.MARA: ("Mara Vale", "Gallery attendant"),
    Witness.ELIAS: ("Elias Reed", "Collections technician"),
    Witness.JO: ("Jo Bell", "Porter"),
}
TOPIC_LABELS = {
    Topic.WHEREABOUTS: "Where were you during closing?",
    Topic.FIRSTHAND: "What did you see firsthand?",
    Topic.ACCESS: "How does exhibit access work?",
    Topic.CORROBORATION: "Is there a record I can check?",
    Topic.HANDLING: "Did you handle the miniature during closing?",
}

TOPICS = {
    Witness.MARA: (Topic.WHEREABOUTS, Topic.FIRSTHAND, Topic.CORROBORATION),
    Witness.ELIAS: (Topic.WHEREABOUTS, Topic.ACCESS, Topic.HANDLING),
    Witness.JO: (Topic.WHEREABOUTS, Topic.CORROBORATION),
}


@dataclass(frozen=True, slots=True)
class Scene:
    label: str
    description: str
    sources: tuple[Evidence, ...] = ()
    leads: tuple[Lead, ...] = ()
    witnesses: tuple[Witness, ...] = ()


SCENES = {
    Lead.ENTRANCE: Scene(
        "Gallery entrance",
        "Compare the public entrance with the doorway used by museum staff.",
        (Evidence.ROUTE_DIAGRAM,),
        (Lead.PASSAGE, Lead.EXHIBIT, Lead.INCIDENT_PACKET, Lead.LOBBY_DESK),
    ),
    Lead.PASSAGE: Scene(
        "Staff passage",
        "Follow the passage behind the partition.",
        leads=(Lead.PREP_ALCOVE,),
    ),
    Lead.EXHIBIT: Scene(
        "Display housing",
        "Inspect the gallery display and its access seals.",
        (Evidence.DISPLAY_INSPECTION,),
    ),
    Lead.INCIDENT_PACKET: Scene(
        "Gallery incident packet",
        "Review the two photographs in the incident packet.",
        (Evidence.VISITOR_PHOTO, Evidence.INCIDENT_PHOTO),
        witnesses=(Witness.ELIAS,),
    ),
    Lead.LOBBY_DESK: Scene(
        "Lobby desk",
        "Check the camera covering the attendant's desk.",
        (Evidence.DESK_CAMERA,),
    ),
    Lead.PREP_ALCOVE: Scene(
        "Prep alcove",
        "Read the handling instructions and follow the delivery paperwork.",
        (Evidence.ACCESS_SHEET,),
        (Lead.LOADING_BAY, Lead.COURIER_PAPERWORK),
        (Witness.ELIAS, Witness.JO),
    ),
    Lead.LOADING_BAY: Scene(
        "Loading bay",
        "Review the fixed camera recording.",
        (Evidence.BAY_CAMERA,),
    ),
    Lead.COURIER_PAPERWORK: Scene(
        "Delivery paperwork",
        "Check the material filed by the courier.",
        (Evidence.COURIER_RECORDING,),
    ),
}

OPENING_CLAIM = "The public gallery door stayed shut after six."
MARA_REVISION = (
    "I stepped away before the closing round. I assumed the public door stayed shut. "
    "The lobby desk camera can tell you where I was."
)
PREPARED = {
    (
        Witness.MARA,
        Topic.WHEREABOUTS,
    ): "I left the gallery area for the lobby desk before closing.",
    (Witness.MARA, Topic.CORROBORATION): "The lobby desk camera is worth checking.",
    (
        Witness.ELIAS,
        Topic.WHEREABOUTS,
    ): "I was doing prep work. I filed the incident photo during the closing check.",
    (
        Witness.ELIAS,
        Topic.ACCESS,
    ): "The handling hatch checks the person inside the recess. The instructions are in the prep alcove.",
    (
        Witness.ELIAS,
        Topic.HANDLING,
    ): "I didn't handle the miniature during the closing round.",
    (
        Witness.JO,
        Topic.WHEREABOUTS,
    ): "The delivery inventory kept me at the loading bay.",
    (
        Witness.JO,
        Topic.CORROBORATION,
    ): "There's the fixed bay camera and the courier's own inventory recording.",
}


@dataclass(frozen=True, slots=True)
class Statement:
    witness: Witness
    text: str
    question: str | None = None
    mode: Literal["live", "prepared"] = "prepared"
    basis: str | None = None
    operation_id: UUID | None = None
    presented: Evidence | None = None
    player_question: str | None = None


type NoteKind = Literal["note", "theory", "question", "annotation"]


def statement_id(index: int) -> str:
    return f"statement-{index}"


@dataclass(frozen=True, slots=True)
class Note:
    id: UUID
    kind: NoteKind
    text: str
    links: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Attempt:
    id: UUID
    leads: frozenset[Lead]
    visited: frozenset[Lead]
    discovered: frozenset[Evidence]
    witnesses: frozenset[Witness]
    statements: tuple[Statement, ...]
    mara_revised: bool = False
    accepted_proof: AccusationDraft | None = None
    hints: tuple[Hint, ...] = ()
    notes: tuple[Note, ...] = ()
    notebook_revision: int = 0
    accusation_work: AccusationWork = AccusationWork()
    submissions: tuple[Submission, ...] = ()


def start_attempt() -> Attempt:
    return Attempt(
        uuid4(),
        frozenset({Lead.ENTRANCE}),
        frozenset(),
        frozenset({Evidence.PUBLIC_DOOR_LOG}),
        frozenset({Witness.MARA}),
        (Statement(Witness.MARA, OPENING_CLAIM),),
    )


class Unavailable(LookupError):
    pass


def inspect_lead(attempt: Attempt, lead: Lead) -> Attempt:
    if lead not in attempt.leads:
        raise Unavailable("This lead is unavailable.")
    if lead in attempt.visited:
        return attempt
    scene = SCENES[lead]
    return replace(
        attempt,
        visited=attempt.visited | {lead},
        leads=attempt.leads | set(scene.leads),
        discovered=attempt.discovered | set(scene.sources),
        witnesses=attempt.witnesses | set(scene.witnesses),
    )


def interview(
    attempt: Attempt,
    witness: Witness,
    *,
    topic: Topic | None,
    evidence: Evidence | None,
) -> Attempt:
    if witness not in attempt.witnesses:
        raise Unavailable("This interview is unavailable.")
    if evidence is not None:
        if evidence not in attempt.discovered:
            raise Unavailable("This evidence is unavailable.")
        question = "Evidence presented"
    elif topic is not None and topic in TOPICS[witness]:
        question = TOPIC_LABELS[topic]
    else:
        raise Unavailable("This question is unavailable.")

    revise = witness is Witness.MARA and (
        topic is Topic.FIRSTHAND or evidence is Evidence.PUBLIC_DOOR_LOG
    )
    leads = attempt.leads
    if revise:
        text = MARA_REVISION
        leads = leads | {Lead.LOBBY_DESK}
    elif evidence is not None:
        text = "I can't add anything about that record."
    else:
        text = PREPARED[witness, topic]
        if witness is Witness.MARA and topic is Topic.CORROBORATION:
            leads = leads | {Lead.LOBBY_DESK}
    return replace(
        attempt,
        leads=leads,
        mara_revised=attempt.mara_revised or revise,
        statements=(*attempt.statements, Statement(witness, text, question)),
    )
