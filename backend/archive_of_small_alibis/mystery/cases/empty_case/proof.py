from dataclasses import dataclass
from enum import StrEnum

from ...solver import Failure, Status, make_deadline
from .release import (
    INCIDENT_PHOTO,
    REGISTERED_STAFF,
    VISITOR_PHOTO,
    Evidence,
    Location,
    Person,
)
from .vocabulary import (
    AtLocation,
    Counterexample,
    DifferentRemover,
    Proposition,
    RemovalWindow,
    RemoverOnRoster,
    WithRemover,
)
from .world import EmptyCaseSolver


@dataclass(frozen=True, slots=True)
class CitedClaim:
    proposition: Proposition
    sources: frozenset[Evidence]


class VerdictStatus(StrEnum):
    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    INCONCLUSIVE = "inconclusive"


class Gap(StrEnum):
    NO_CLAIMS = "no_claims"
    MISSING_CITATIONS = "missing_citations"
    UNAVAILABLE_CITATIONS = "unavailable_citations"
    INCONSISTENT_CITATIONS = "inconsistent_citations"
    CLAIM_NOT_ESTABLISHED = "claim_not_established"
    IRRELEVANT_CLAIM = "irrelevant_claim"
    CLAIMS_DO_NOT_IDENTIFY = "claims_do_not_identify"
    EVIDENCE_DOES_NOT_IDENTIFY = "evidence_does_not_identify"


@dataclass(frozen=True, slots=True)
class Verdict:
    status: VerdictStatus
    gap: Gap | None = None
    claim_index: int | None = None
    failure: Failure | None = None


def _relevant(proposition: Proposition) -> bool:
    match proposition:
        case RemovalWindow() | RemoverOnRoster():
            return True
        case AtLocation(person, location, start, end):
            return (
                person in REGISTERED_STAFF
                and location not in (Location.GALLERY, Location.HANDLING_RECESS)
                and end > VISITOR_PHOTO
                and start <= INCIDENT_PHOTO
            )
        case _:
            return False


def verify_accusation(
    suspect: Person,
    claims: tuple[CitedClaim, ...],
    discovered: frozenset[Evidence],
    *,
    timeout_ms: int = 5_000,
) -> Verdict:
    if not isinstance(suspect, Person) or suspect not in REGISTERED_STAFF:
        raise ValueError("Invalid accused suspect.")
    if not claims:
        return Verdict(VerdictStatus.UNSUPPORTED, Gap.NO_CLAIMS)
    for index, claim in enumerate(claims):
        if not claim.sources:
            return Verdict(VerdictStatus.UNSUPPORTED, Gap.MISSING_CITATIONS, index)
        if not claim.sources <= discovered:
            return Verdict(VerdictStatus.UNSUPPORTED, Gap.UNAVAILABLE_CITATIONS, index)

    if timeout_ms <= 0:
        return Verdict(VerdictStatus.INCONCLUSIVE, failure=Failure.TIMEOUT)
    deadline = make_deadline(timeout_ms)
    solver = EmptyCaseSolver()
    for index, claim in enumerate(claims):
        consistency = solver.search(claim.sources, deadline=deadline)
        if consistency.status is Status.INCONCLUSIVE:
            return Verdict(VerdictStatus.INCONCLUSIVE, failure=consistency.failure)
        if consistency.status is Status.UNSAT:
            return Verdict(VerdictStatus.UNSUPPORTED, Gap.INCONSISTENT_CITATIONS, index)

        counterexample = solver.search(
            claim.sources, Counterexample(claim.proposition), deadline=deadline
        )
        if counterexample.status is Status.INCONCLUSIVE:
            return Verdict(VerdictStatus.INCONCLUSIVE, failure=counterexample.failure)
        if counterexample.status is Status.SAT:
            return Verdict(VerdictStatus.UNSUPPORTED, Gap.CLAIM_NOT_ESTABLISHED, index)
        if not _relevant(claim.proposition):
            return Verdict(VerdictStatus.UNSUPPORTED, Gap.IRRELEVANT_CLAIM, index)

    claim_premises = tuple(claim.proposition for claim in claims)
    all_citations = frozenset().union(*(claim.sources for claim in claims))
    for sources, premises, gap in (
        (frozenset(), claim_premises, Gap.CLAIMS_DO_NOT_IDENTIFY),
        (all_citations, (), Gap.EVIDENCE_DOES_NOT_IDENTIFY),
    ):
        admitted = solver.search(
            sources, WithRemover(suspect), premises=premises, deadline=deadline
        )
        if admitted.status is Status.INCONCLUSIVE:
            return Verdict(VerdictStatus.INCONCLUSIVE, failure=admitted.failure)
        if admitted.status is Status.UNSAT:
            return Verdict(VerdictStatus.UNSUPPORTED, gap)
        alternative = solver.search(
            sources, DifferentRemover(suspect), premises=premises, deadline=deadline
        )
        if alternative.status is Status.INCONCLUSIVE:
            return Verdict(VerdictStatus.INCONCLUSIVE, failure=alternative.failure)
        if alternative.status is Status.SAT:
            return Verdict(VerdictStatus.UNSUPPORTED, gap)

    return Verdict(VerdictStatus.SUPPORTED)
