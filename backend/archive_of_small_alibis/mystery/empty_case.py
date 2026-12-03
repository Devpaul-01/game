from dataclasses import dataclass
from enum import IntEnum, StrEnum

# Ticks are half-minutes after 6:00 p.m. Earlier and later ticks allow
# histories outside the photo window when the corresponding record is absent.
FIRST_TICK = 16
LAST_TICK = 32
TICKS = range(FIRST_TICK, LAST_TICK + 1)
ALIBI_START = 18
VISITOR_PHOTO = 20
DOOR_LOG = 24
INCIDENT_PHOTO = 28
ALIBI_END = 30


class Person(IntEnum):
    MARA = 0
    ELIAS = 1
    JO = 2
    VISITOR = 3
    OUTSIDER = 4


REGISTERED_STAFF = (Person.MARA, Person.ELIAS, Person.JO)


class Location(IntEnum):
    LOBBY = 0
    GALLERY = 1
    LOBBY_DESK = 2
    PREP_ALCOVE = 3
    LOADING_BAY = 4
    HANDLING_RECESS = 5


class Access(IntEnum):
    HATCH = 0
    BYPASS = 1


class Evidence(StrEnum):
    PUBLIC_DOOR_LOG = "E01"
    ROUTE_DIAGRAM = "E02"
    VISITOR_PHOTO = "E03"
    INCIDENT_PHOTO = "E04"
    DISPLAY_INSPECTION = "E05"
    ACCESS_SHEET = "E06"
    DESK_CAMERA = "E07"
    BAY_CAMERA = "E08"
    COURIER_RECORDING = "E09"


@dataclass(frozen=True, slots=True)
class History:
    remover: Person
    removal_tick: int
    access: Access
    positions: tuple[tuple[Location, ...], ...]
    door_openers: tuple[Person | None, ...]
    incident_photographer: Person | None
    drawer_tick: int | None

    def position(self, person: Person, tick: int) -> Location:
        if tick not in TICKS:
            raise ValueError("Time is outside the case horizon.")
        return self.positions[person][tick - FIRST_TICK]


@dataclass(frozen=True, slots=True)
class RemovalWindow:
    after: int
    by: int


@dataclass(frozen=True, slots=True)
class RemoverOnRoster:
    pass


@dataclass(frozen=True, slots=True)
class AtLocation:
    person: Person
    location: Location
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class PublicDoorOpening:
    tick: int


@dataclass(frozen=True, slots=True)
class IncidentPhotoBy:
    person: Person


type Proposition = (
    RemovalWindow | RemoverOnRoster | AtLocation | PublicDoorOpening | IncidentPhotoBy
)


@dataclass(frozen=True, slots=True)
class AnyHistory:
    pass


@dataclass(frozen=True, slots=True)
class WithRemover:
    person: Person


@dataclass(frozen=True, slots=True)
class DifferentRemover:
    person: Person


@dataclass(frozen=True, slots=True)
class Counterexample:
    proposition: Proposition


@dataclass(frozen=True, slots=True)
class ExactHistory:
    history: History


class ComparisonField(StrEnum):
    REMOVAL_TIME = "removal_time"
    HANDLING_ACCESS = "handling_access"


@dataclass(frozen=True, slots=True)
class SameRemoverVariation:
    reference: History
    field: ComparisonField | None = None


type Query = (
    AnyHistory
    | WithRemover
    | DifferentRemover
    | Counterexample
    | ExactHistory
    | SameRemoverVariation
)


@dataclass(frozen=True, slots=True)
class CaseRelease:
    case_id: str
    version: int
    schema_version: int
    evaluator_version: int
    evidence: frozenset[Evidence]
    canonical: History


def _track(initial: Location, changes: dict[int, Location]) -> tuple[Location, ...]:
    positions = []
    location = initial
    for tick in TICKS:
        location = changes.get(tick, location)
        positions.append(location)
    return tuple(positions)


EMPTY_CASE = CaseRelease(
    case_id="the-empty-case",
    version=1,
    schema_version=1,
    evaluator_version=1,
    evidence=frozenset(Evidence),
    canonical=History(
        remover=Person.ELIAS,
        removal_tick=23,
        access=Access.HATCH,
        positions=(
            _track(Location.LOBBY, {17: Location.LOBBY_DESK}),
            _track(
                Location.PREP_ALCOVE,
                {
                    22: Location.GALLERY,
                    23: Location.HANDLING_RECESS,
                    24: Location.GALLERY,
                    25: Location.PREP_ALCOVE,
                    26: Location.GALLERY,
                },
            ),
            _track(Location.PREP_ALCOVE, {17: Location.LOADING_BAY}),
            _track(Location.GALLERY, {DOOR_LOG: Location.LOBBY}),
            _track(Location.LOBBY, {}),
        ),
        door_openers=tuple(Person.VISITOR if t == DOOR_LOG else None for t in TICKS),
        incident_photographer=Person.ELIAS,
        drawer_tick=25,
    ),
)
