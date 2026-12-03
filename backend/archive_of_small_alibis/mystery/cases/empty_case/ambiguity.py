from dataclasses import dataclass, replace
from enum import StrEnum

from ...solver import Failure, Status, make_deadline
from .release import (
    EMPTY_CASE,
    Evidence,
    History,
)
from .vocabulary import (
    ComparisonField,
    DifferentRemover,
    ExactHistory,
    SameRemoverVariation,
    WithRemover,
)
from .world import CaseSearch, EmptyCaseSolver


@dataclass(frozen=True, slots=True)
class Selection:
    retained: frozenset[Evidence]
    case_id: str = EMPTY_CASE.case_id
    case_version: int = EMPTY_CASE.version
    evaluator_version: int = EMPTY_CASE.evaluator_version

    def __post_init__(self) -> None:
        if (self.case_id, self.case_version, self.evaluator_version) != (
            EMPTY_CASE.case_id,
            EMPTY_CASE.version,
            EMPTY_CASE.evaluator_version,
        ):
            raise ValueError("Unsupported case release or evaluator.")
        if not isinstance(self.retained, frozenset) or any(
            not isinstance(source, Evidence) for source in self.retained
        ):
            raise ValueError("The selection must contain original evidence IDs.")


class Ambiguity(StrEnum):
    ONE_HISTORY = "one_history"
    SAME_REMOVER = "same_remover_multiple_histories"
    DIFFERENT_REMOVER = "different_remover_possible"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True, slots=True)
class Analysis:
    selection: Selection
    outcome: Ambiguity
    comparison: History | None = None
    same_remover_variation: bool = False
    timing_can_vary: bool = False
    uniqueness_support: frozenset[Evidence] = frozenset()
    failure: Failure | None = None


def analyze(selection: Selection, *, timeout_ms: int = 5_000) -> Analysis:
    def inconclusive(reason: Failure | None) -> Analysis:
        return Analysis(selection, Ambiguity.INCONCLUSIVE, failure=reason)

    if timeout_ms <= 0:
        return inconclusive(Failure.TIMEOUT)
    deadline = make_deadline(timeout_ms)
    solver = EmptyCaseSolver()
    canonical = EMPTY_CASE.canonical
    retained = selection.retained

    baseline = solver.search(retained, ExactHistory(canonical), deadline=deadline)
    if baseline.status is not Status.SAT:
        return inconclusive(baseline.failure or Failure.INVALID_HISTORY)

    other = solver.search(
        retained,
        DifferentRemover(canonical.remover),
        include_history=True,
        include_support=True,
        deadline=deadline,
    )
    if other.status is Status.INCONCLUSIVE:
        return inconclusive(other.failure)

    # Prefer a comparison that illustrates a change in timing or how the
    # display was accessed, then check the rest of the modeled assignment.
    for field in (ComparisonField.REMOVAL_TIME, ComparisonField.HANDLING_ACCESS, None):
        same = solver.search(
            retained,
            SameRemoverVariation(canonical, field),
            include_history=True,
            deadline=deadline,
        )
        if same.status is Status.INCONCLUSIVE:
            return inconclusive(same.failure)
        if same.status is Status.SAT:
            break

    for result in (other, same):
        if result.status is not Status.SAT:
            continue
        if result.history is None:
            return inconclusive(Failure.INVALID_HISTORY)
        verified = solver.search(
            retained, ExactHistory(result.history), deadline=deadline
        )
        if verified.status is not Status.SAT:
            return inconclusive(verified.failure or Failure.INVALID_HISTORY)

    if other.status is Status.SAT:
        outcome = Ambiguity.DIFFERENT_REMOVER
    elif same.status is Status.SAT:
        outcome = Ambiguity.SAME_REMOVER
    else:
        outcome = Ambiguity.ONE_HISTORY
    return Analysis(
        selection=selection,
        outcome=outcome,
        comparison=other.history or same.history,
        same_remover_variation=same.status is Status.SAT,
        timing_can_vary=field is ComparisonField.REMOVAL_TIME
        and same.status is Status.SAT,
        uniqueness_support=other.evidence_support,
    )


@dataclass(frozen=True, slots=True)
class Restoration:
    selection: Selection
    assignment_ruled_out: bool | None = None
    compared_remover_ruled_out: bool | None = None
    original_remover_unique: bool | None = None
    failure: Failure | None = None


def check_restoration(
    previous: Analysis, source: Evidence, *, timeout_ms: int = 5_000
) -> Restoration:
    comparison = previous.comparison
    canonical = EMPTY_CASE.canonical
    if (
        previous.outcome is not Ambiguity.DIFFERENT_REMOVER
        or comparison is None
        or comparison.remover is canonical.remover
    ):
        raise ValueError(
            "Restoration checks require a verified different-remover comparison."
        )
    if source in previous.selection.retained:
        raise ValueError("The selected source is already retained.")

    selection = replace(
        previous.selection, retained=previous.selection.retained | {source}
    )
    if timeout_ms <= 0:
        return Restoration(selection, failure=Failure.TIMEOUT)
    deadline = make_deadline(timeout_ms)
    solver = EmptyCaseSolver()
    probes = (
        ExactHistory(canonical),
        ExactHistory(comparison),
        WithRemover(comparison.remover),
        DifferentRemover(canonical.remover),
    )
    checks: list[CaseSearch] = []
    for query in probes:
        result = solver.search(selection.retained, query, deadline=deadline)
        if result.status is Status.INCONCLUSIVE:
            return Restoration(selection, failure=result.failure)
        checks.append(result)

    baseline, assignment, remover, alternatives = checks
    if baseline.status is not Status.SAT:
        return Restoration(selection, failure=Failure.INVALID_HISTORY)
    return Restoration(
        selection,
        assignment_ruled_out=assignment.status is Status.UNSAT,
        compared_remover_ruled_out=remover.status is Status.UNSAT,
        original_remover_unique=alternatives.status is Status.UNSAT,
    )
