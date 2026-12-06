from dataclasses import dataclass
from time import monotonic_ns

import z3

from ...solver import Failure, Result, Status, check, make_deadline
from .release import (
    ALIBI_END,
    ALIBI_START,
    DOOR_LOG,
    EMPTY_CASE,
    FIRST_TICK,
    INCIDENT_PHOTO,
    LAST_TICK,
    REGISTERED_STAFF,
    TICKS,
    VISITOR_PHOTO,
    Access,
    Evidence,
    History,
    Location,
    Person,
)
from .vocabulary import (
    AnyHistory,
    AtLocation,
    ComparisonField,
    Counterexample,
    DifferentRemover,
    ExactHistory,
    IncidentPhotoBy,
    Proposition,
    PublicDoorOpening,
    Query,
    RemovalWindow,
    RemoverOnRoster,
    SameRemoverVariation,
    WithRemover,
)

NO_PERSON = len(Person)
NO_TIME = 0
LOCATION_BITS = 3
PERSON_BITS = 3
TIME_BITS = 7  # Signed comparisons need to represent the last tick, 32.

PUBLIC_ENTRY = (Location.LOBBY, Location.GALLERY)
LINKS = (
    PUBLIC_ENTRY,
    (Location.LOBBY, Location.LOBBY_DESK),
    (Location.GALLERY, Location.PREP_ALCOVE),
    (Location.GALLERY, Location.HANDLING_RECESS),
    (Location.PREP_ALCOVE, Location.LOADING_BAY),
)


def _includes(value: z3.BitVecRef, choices: tuple[int, ...]) -> z3.BoolRef:
    return z3.Or(*(value == choice for choice in choices))


def _crosses(
    before: z3.BitVecRef, after: z3.BitVecRef, a: Location, b: Location
) -> z3.BoolRef:
    return z3.Or(z3.And(before == a, after == b), z3.And(before == b, after == a))


@dataclass(frozen=True, slots=True)
class CaseSearch(Result[History]):
    evidence_support: frozenset[Evidence] = frozenset()


class EmptyCaseSolver:
    """Compile the v1 release. Each instance belongs to one verification operation."""

    def __init__(self) -> None:
        self._context = z3.Context()
        self.remover = z3.BitVec("remover", PERSON_BITS, ctx=self._context)
        self.removal_tick = z3.BitVec("removal_tick", TIME_BITS, ctx=self._context)
        self.access = z3.BitVec("access", 1, ctx=self._context)
        self.drawer_tick = z3.BitVec("drawer_tick", TIME_BITS, ctx=self._context)
        self.incident_photographer = z3.BitVec(
            "incident_photographer", PERSON_BITS, ctx=self._context
        )
        self.positions = {
            person: {
                tick: z3.BitVec(
                    f"position_{person.value}_{tick}", LOCATION_BITS, ctx=self._context
                )
                for tick in TICKS
            }
            for person in Person
        }
        self.door_openers = {
            tick: z3.BitVec(f"door_opener_{tick}", PERSON_BITS, ctx=self._context)
            for tick in TICKS
        }
        self._solver = z3.SolverFor("QF_BV", ctx=self._context)
        self._solver.add(*self._world_rules())
        self._sources = self._source_rules()

    def search(
        self,
        sources: frozenset[Evidence],
        query: Query = AnyHistory(),
        *,
        premises: tuple[Proposition, ...] = (),
        include_history: bool = False,
        include_support: bool = False,
        timeout_ms: int = 5_000,
        deadline: int | None = None,
    ) -> CaseSearch:
        if not sources <= EMPTY_CASE.evidence:
            raise ValueError("Unknown evidence source.")
        limit = make_deadline(timeout_ms) if deadline is None else deadline
        if monotonic_ns() >= limit:
            return CaseSearch(Status.INCONCLUSIVE, failure=Failure.TIMEOUT)

        self._solver.push()
        try:
            ordered_sources = sorted(sources)
            labels = {}
            if include_support:
                for source in ordered_sources:
                    label = z3.Bool(f"evidence_{source}", ctx=self._context)
                    labels[label] = source
                    self._solver.assert_and_track(self._sources[source], label)
            else:
                self._solver.add(*(self._sources[source] for source in ordered_sources))
            self._solver.add(
                *(self._proposition(premise) for premise in premises),
                *self._query(query),
            )
            result = check(self._solver, limit)
            history = None
            support = frozenset()
            if result.status is Status.SAT and include_history:
                try:
                    history = self._read_history(self._solver.model())
                except AttributeError, ValueError:
                    return CaseSearch(
                        Status.INCONCLUSIVE, failure=Failure.INVALID_HISTORY
                    )
            if result.status is Status.UNSAT and include_support:
                support = frozenset(
                    labels[label] for label in self._solver.unsat_core()
                )
            if monotonic_ns() >= limit:
                return CaseSearch(Status.INCONCLUSIVE, failure=Failure.TIMEOUT)
            return CaseSearch(result.status, history, result.failure, support)
        except z3.Z3Exception:
            return CaseSearch(Status.INCONCLUSIVE, failure=Failure.EXECUTION_ERROR)
        finally:
            self._solver.pop()

    def _world_rules(self) -> list[z3.BoolRef]:
        people = tuple(Person)
        rules = [
            _includes(self.remover, people),
            self.removal_tick >= FIRST_TICK,
            self.removal_tick <= LAST_TICK,
            _includes(self.access, tuple(Access)),
            z3.Or(
                self.drawer_tick == NO_TIME,
                z3.And(
                    self.drawer_tick > self.removal_tick, self.drawer_tick <= LAST_TICK
                ),
            ),
            _includes(self.incident_photographer, (*people, NO_PERSON)),
        ]
        origin, destination = z3.BitVecs(
            "origin destination", LOCATION_BITS, ctx=self._context
        )
        valid_movement = z3.Or(
            origin == destination,
            *(_crosses(origin, destination, *link) for link in LINKS),
        )
        uses_public_door = _crosses(origin, destination, *PUBLIC_ENTRY)
        removal_site = z3.If(
            self.access == Access.HATCH,
            z3.BitVecVal(Location.HANDLING_RECESS, LOCATION_BITS, ctx=self._context),
            z3.BitVecVal(Location.GALLERY, LOCATION_BITS, ctx=self._context),
        )
        for tick in TICKS:
            opener = self.door_openers[tick]
            rules.append(_includes(opener, (*people, NO_PERSON)))
            in_recess = []
            for person, track in self.positions.items():
                current = track[tick]
                in_recess.append(current == Location.HANDLING_RECESS)
                rules.extend(
                    (
                        _includes(current, tuple(Location)),
                        z3.Implies(opener == person, _includes(current, PUBLIC_ENTRY)),
                        z3.Implies(
                            z3.And(self.remover == person, self.removal_tick == tick),
                            current == removal_site,
                        ),
                        z3.Implies(
                            z3.And(self.remover == person, self.drawer_tick == tick),
                            current == Location.PREP_ALCOVE,
                        ),
                    )
                )
                if tick > FIRST_TICK:
                    previous = track[tick - 1]
                    steps = (origin, previous), (destination, current)
                    rules.extend(
                        (
                            z3.substitute(valid_movement, *steps),
                            z3.Implies(
                                z3.substitute(uses_public_door, *steps),
                                opener != NO_PERSON,
                            ),
                        )
                    )
            rules.append(z3.AtMost(*in_recess, 1))
        for person, track in self.positions.items():
            rules.append(
                z3.Implies(
                    self.incident_photographer == person,
                    track[INCIDENT_PHOTO] == Location.GALLERY,
                )
            )
        return rules

    def _source_rules(self) -> dict[Evidence, z3.BoolRef]:
        return {
            Evidence.PUBLIC_DOOR_LOG: self._proposition(PublicDoorOpening(DOOR_LOG)),
            # The diagram describes fixed geography and supplies no timed observation.
            Evidence.ROUTE_DIAGRAM: z3.BoolVal(True, ctx=self._context),
            Evidence.VISITOR_PHOTO: z3.And(
                self.removal_tick > VISITOR_PHOTO,
                self.positions[Person.VISITOR][VISITOR_PHOTO] == Location.GALLERY,
            ),
            Evidence.INCIDENT_PHOTO: z3.And(
                self.removal_tick <= INCIDENT_PHOTO,
                self._proposition(IncidentPhotoBy(Person.ELIAS)),
            ),
            Evidence.DISPLAY_INSPECTION: self.access == Access.HATCH,
            Evidence.ACCESS_SHEET: z3.Implies(
                self.access == Access.HATCH, self._proposition(RemoverOnRoster())
            ),
            Evidence.DESK_CAMERA: self._proposition(
                AtLocation(Person.MARA, Location.LOBBY_DESK, ALIBI_START, ALIBI_END)
            ),
            Evidence.BAY_CAMERA: self._proposition(
                AtLocation(Person.JO, Location.LOADING_BAY, ALIBI_START, ALIBI_END)
            ),
            Evidence.COURIER_RECORDING: self._proposition(
                AtLocation(Person.JO, Location.LOADING_BAY, ALIBI_START, ALIBI_END)
            ),
        }

    def _proposition(self, proposition: Proposition) -> z3.BoolRef:
        match proposition:
            case RemovalWindow(after, by):
                if not FIRST_TICK - 1 <= after < by <= LAST_TICK:
                    raise ValueError("Invalid removal window.")
                return z3.And(self.removal_tick > after, self.removal_tick <= by)
            case RemoverOnRoster():
                return _includes(self.remover, REGISTERED_STAFF)
            case AtLocation(person, location, start, end):
                if (
                    not isinstance(person, Person)
                    or not isinstance(location, Location)
                    or not FIRST_TICK <= start <= end <= LAST_TICK
                ):
                    raise ValueError("Invalid location claim.")
                return z3.And(
                    *(
                        self.positions[person][tick] == location
                        for tick in range(start, end + 1)
                    )
                )
            case PublicDoorOpening(tick):
                if tick not in TICKS:
                    raise ValueError("Door opening is outside the case horizon.")
                return self.door_openers[tick] != NO_PERSON
            case IncidentPhotoBy(person):
                if not isinstance(person, Person):
                    raise ValueError("Invalid incident photographer.")
                return self.incident_photographer == person
        raise ValueError("Unknown proposition.")

    def _query(self, query: Query) -> list[z3.BoolRef]:
        match query:
            case AnyHistory():
                return []
            case WithRemover(person) if isinstance(person, Person):
                return [self.remover == person]
            case DifferentRemover(person) if isinstance(person, Person):
                return [self.remover != person]
            case Counterexample(proposition):
                return [z3.Not(self._proposition(proposition))]
            case ExactHistory(history):
                return self._exact_history(history)
            case SameRemoverVariation(reference, field):
                match field:
                    case ComparisonField.REMOVAL_TIME:
                        difference = self.removal_tick != reference.removal_tick
                    case ComparisonField.HANDLING_ACCESS:
                        difference = self.access != reference.access
                    case None:
                        difference = z3.Not(z3.And(*self._exact_history(reference)))
                    case _:
                        raise ValueError("Unknown comparison field.")
                return [self.remover == reference.remover, difference]
        raise ValueError("Invalid history query.")

    def _exact_history(self, history: History) -> list[z3.BoolRef]:
        if (
            len(history.positions) != len(Person)
            or any(len(track) != len(TICKS) for track in history.positions)
            or len(history.door_openers) != len(TICKS)
        ):
            raise ValueError("History has an invalid shape.")
        if (
            not isinstance(history.remover, Person)
            or not isinstance(history.access, Access)
            or type(history.removal_tick) is not int
            or history.removal_tick not in TICKS
            or (
                history.drawer_tick is not None
                and (
                    type(history.drawer_tick) is not int
                    or history.drawer_tick not in TICKS
                )
            )
            or (
                history.incident_photographer is not None
                and not isinstance(history.incident_photographer, Person)
            )
            or any(
                opener is not None and not isinstance(opener, Person)
                for opener in history.door_openers
            )
            or any(
                not isinstance(place, Location)
                for track in history.positions
                for place in track
            )
        ):
            return [z3.BoolVal(False, ctx=self._context)]
        return [
            self.remover == history.remover,
            self.removal_tick == history.removal_tick,
            self.access == history.access,
            self.drawer_tick
            == (NO_TIME if history.drawer_tick is None else history.drawer_tick),
            self.incident_photographer
            == (
                NO_PERSON
                if history.incident_photographer is None
                else history.incident_photographer
            ),
            *(
                self.door_openers[tick] == (NO_PERSON if opener is None else opener)
                for tick, opener in zip(TICKS, history.door_openers, strict=True)
            ),
            *(
                self.positions[person][tick] == location
                for person in Person
                for tick, location in zip(TICKS, history.positions[person], strict=True)
            ),
        ]

    def _read_history(self, model: z3.ModelRef) -> History:
        def value(variable: z3.BitVecRef) -> int:
            return model.eval(variable).as_long()

        def optional_person(variable: z3.BitVecRef) -> Person | None:
            person = value(variable)
            return None if person == NO_PERSON else Person(person)

        drawer_tick = value(self.drawer_tick)
        return History(
            remover=Person(value(self.remover)),
            removal_tick=value(self.removal_tick),
            access=Access(value(self.access)),
            positions=tuple(
                tuple(Location(value(self.positions[person][tick])) for tick in TICKS)
                for person in Person
            ),
            door_openers=tuple(
                optional_person(self.door_openers[tick]) for tick in TICKS
            ),
            incident_photographer=optional_person(self.incident_photographer),
            drawer_tick=None if drawer_tick == NO_TIME else drawer_tick,
        )


def warm_solver() -> None:
    result = EmptyCaseSolver().search(
        frozenset({Evidence.PUBLIC_DOOR_LOG}), timeout_ms=10_000
    )
    if result.status is not Status.SAT:
        raise RuntimeError("The solver worker could not verify the opening evidence.")
