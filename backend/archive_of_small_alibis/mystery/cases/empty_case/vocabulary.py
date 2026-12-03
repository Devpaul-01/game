from dataclasses import dataclass
from enum import StrEnum

from .release import History, Location, Person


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
