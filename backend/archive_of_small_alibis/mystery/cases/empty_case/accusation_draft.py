from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from .proof import CitedClaim, Verdict, verify_accusation
from .release import FIRST_TICK, LAST_TICK, Evidence, Location, Person
from .vocabulary import (
    AtLocation,
    IncidentPhotoBy,
    PublicDoorOpening,
    RemovalWindow,
    RemoverOnRoster,
)

type Staff = Literal["mara", "elias", "jo"]

STAFF: dict[Staff, Person] = {
    "mara": Person.MARA,
    "elias": Person.ELIAS,
    "jo": Person.JO,
}
PLACES = {
    "lobby": Location.LOBBY,
    "gallery": Location.GALLERY,
    "lobby desk": Location.LOBBY_DESK,
    "prep alcove": Location.PREP_ALCOVE,
    "loading bay": Location.LOADING_BAY,
    "handling recess": Location.HANDLING_RECESS,
}

ClockTime = Annotated[str, Field(pattern=r"^6:[0-5][0-9](?::(?:00|30))?$")]
SourceId = Annotated[str, Field(pattern=r"^E[0-9]{2}$")]


def clock_tick(time: str) -> int:
    parts = time.split(":")
    return int(parts[1]) * 2 + int(parts[-1] == "30" and len(parts) == 3)


class DraftFields(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    sources: Annotated[tuple[SourceId, ...], Field(max_length=9, strict=False)]


class WindowDraft(DraftFields):
    kind: Literal["removal_window"]
    after: ClockTime | None
    by: ClockTime | None


class RosterDraft(DraftFields):
    kind: Literal["remover_on_roster"]


class LocationDraft(DraftFields):
    kind: Literal["at_location"]
    person: Staff | None
    location: Annotated[str, Field(max_length=40)] | None
    start: ClockTime | None
    end: ClockTime | None


class DoorDraft(DraftFields):
    kind: Literal["public_door_opening"]
    time: ClockTime | None


class PhotoDraft(DraftFields):
    kind: Literal["incident_photo_by"]
    person: Staff | None


ClaimDraft = Annotated[
    WindowDraft | RosterDraft | LocationDraft | DoorDraft | PhotoDraft,
    Field(discriminator="kind"),
]


class AccusationDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    suspect: Staff | None
    claims: Annotated[tuple[ClaimDraft, ...], Field(max_length=12, strict=False)]


class IncompleteAccusation(ValueError):
    pass


def _claim(claim: ClaimDraft) -> CitedClaim:
    match claim:
        case WindowDraft(after=after, by=by) if after is not None and by is not None:
            start, end = clock_tick(after), clock_tick(by)
            if not FIRST_TICK - 1 <= start < end <= LAST_TICK:
                raise ValueError("Invalid removal window.")
            proposition = RemovalWindow(start, end)
        case RosterDraft():
            proposition = RemoverOnRoster()
        case LocationDraft(person=person, location=location, start=start, end=end) if (
            person is not None
            and location is not None
            and start is not None
            and end is not None
        ):
            start_tick, end_tick = clock_tick(start), clock_tick(end)
            if (
                location not in PLACES
                or not FIRST_TICK <= start_tick <= end_tick <= LAST_TICK
            ):
                raise ValueError("Invalid location claim.")
            proposition = AtLocation(
                STAFF[person], PLACES[location], start_tick, end_tick
            )
        case DoorDraft(time=time) if time is not None:
            tick = clock_tick(time)
            if not FIRST_TICK <= tick <= LAST_TICK:
                raise ValueError("Invalid door-opening time.")
            proposition = PublicDoorOpening(tick)
        case PhotoDraft(person=person) if person is not None:
            proposition = IncidentPhotoBy(STAFF[person])
        case _:
            raise IncompleteAccusation(
                "Complete the claim fields before submitting the draft."
            )
    if not claim.sources:
        raise IncompleteAccusation(
            "Cite a discovered source for each claim before submitting."
        )
    return CitedClaim(
        proposition, frozenset(Evidence(source) for source in claim.sources)
    )


def submit_accusation(
    draft: AccusationDraft, discovered: frozenset[Evidence], *, timeout_ms: int = 5_000
) -> Verdict:
    """Evaluate a confirmed builder submission against the current attempt's discoveries."""
    if draft.suspect is None or not draft.claims:
        raise IncompleteAccusation(
            "Choose a suspect and complete an accusation before submitting."
        )
    return verify_accusation(
        STAFF[draft.suspect],
        tuple(_claim(claim) for claim in draft.claims),
        discovered,
        timeout_ms=timeout_ms,
    )
