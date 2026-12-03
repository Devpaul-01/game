from dataclasses import replace

import pytest

from archive_of_small_alibis.mystery.cases.empty_case import ambiguity
from archive_of_small_alibis.mystery.cases.empty_case.ambiguity import (
    Ambiguity,
    Selection,
    analyze,
    check_restoration,
)
from archive_of_small_alibis.mystery.cases.empty_case.release import (
    ALIBI_END,
    ALIBI_START,
    DOOR_LOG,
    EMPTY_CASE,
    FIRST_TICK,
    Evidence,
    Location,
    Person,
)
from archive_of_small_alibis.mystery.cases.empty_case.vocabulary import (
    AtLocation,
    ExactHistory,
    WithRemover,
)
from archive_of_small_alibis.mystery.cases.empty_case.world import EmptyCaseSolver
from archive_of_small_alibis.mystery.solver import Failure, Status

FULL = EMPTY_CASE.evidence
WITHOUT_LOADING_RECORDS = FULL - {Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING}


@pytest.mark.parametrize(
    "removed",
    [None, Evidence.PUBLIC_DOOR_LOG, Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING],
)
def test_editor_finds_time_variation_without_a_different_remover(
    removed: Evidence | None,
) -> None:
    retained = FULL - {removed}
    result = analyze(Selection(retained))

    assert result.outcome is Ambiguity.SAME_REMOVER
    assert result.comparison is not None
    assert result.comparison.remover is EMPTY_CASE.canonical.remover
    assert result.comparison.removal_tick != EMPTY_CASE.canonical.removal_tick
    assert result.same_remover_variation and result.timing_can_vary
    assert result.uniqueness_support <= retained
    if removed is Evidence.BAY_CAMERA:
        assert Evidence.COURIER_RECORDING in result.uniqueness_support
    if removed is Evidence.COURIER_RECORDING:
        assert Evidence.BAY_CAMERA in result.uniqueness_support


def test_restoring_each_loading_record_has_three_verified_effects() -> None:
    canonical = EMPTY_CASE.canonical
    selection = Selection(WITHOUT_LOADING_RECORDS)
    result = analyze(selection)

    assert result.outcome is Ambiguity.DIFFERENT_REMOVER
    assert result.comparison is not None and result.comparison.remover is Person.JO
    assert result.same_remover_variation and result.timing_can_vary

    solver = EmptyCaseSolver()
    assert (
        solver.search(selection.retained, ExactHistory(result.comparison)).status
        is Status.SAT
    )
    for source in (Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING):
        restored = check_restoration(result, source)
        assert restored.selection.retained == selection.retained | {source}
        assert restored.assignment_ruled_out is True
        assert restored.compared_remover_ruled_out is True
        assert restored.original_remover_unique is True
    assert EMPTY_CASE.canonical is canonical


def test_restoring_a_source_can_reject_the_displayed_history_only() -> None:
    selection = Selection(WITHOUT_LOADING_RECORDS - {Evidence.PUBLIC_DOOR_LOG})
    result = analyze(selection)
    assert result.comparison is not None
    # Keep the visitor in the gallery to construct a history with no 6:12 opening.
    positions = list(EMPTY_CASE.canonical.positions)
    positions[Person.JO] = EMPTY_CASE.canonical.positions[Person.ELIAS]
    positions[Person.ELIAS] = (Location.GALLERY,) * len(positions[Person.ELIAS])
    positions[Person.VISITOR] = (Location.GALLERY,) * len(positions[Person.VISITOR])
    openings = list(EMPTY_CASE.canonical.door_openers)
    openings[DOOR_LOG - FIRST_TICK] = None
    comparison = replace(
        EMPTY_CASE.canonical,
        remover=Person.JO,
        positions=tuple(positions),
        door_openers=tuple(openings),
    )
    solver = EmptyCaseSolver()
    assert (
        solver.search(selection.retained, ExactHistory(comparison)).status is Status.SAT
    )
    restored = check_restoration(
        replace(result, comparison=comparison), Evidence.PUBLIC_DOOR_LOG
    )
    assert restored.assignment_ruled_out is True
    assert restored.compared_remover_ruled_out is False
    assert restored.original_remover_unique is False


def test_analysis_distinguishes_unique_history_invalid_baseline_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FixedWorld(EmptyCaseSolver):
        def _world_rules(self):
            return [*super()._world_rules(), *self._exact_history(EMPTY_CASE.canonical)]

    monkeypatch.setattr(ambiguity, "EmptyCaseSolver", FixedWorld)
    selection = Selection(FULL)
    unique = analyze(selection)
    assert unique.outcome is Ambiguity.ONE_HISTORY
    assert unique.comparison is None and not unique.same_remover_variation

    timed_out = analyze(selection, timeout_ms=0)
    assert timed_out.outcome is Ambiguity.INCONCLUSIVE
    assert timed_out.failure is Failure.TIMEOUT and timed_out.comparison is None

    class InvalidWorld(FixedWorld):
        def _world_rules(self):
            return [*super()._world_rules(), self.remover == Person.JO]

    monkeypatch.setattr(ambiguity, "EmptyCaseSolver", InvalidWorld)
    invalid = analyze(selection)
    assert invalid.outcome is Ambiguity.INCONCLUSIVE
    assert invalid.failure is Failure.INVALID_HISTORY


def test_a_formal_testimony_fixture_constrains_only_while_its_source_is_retained() -> (
    None
):
    class TestimonyFixture(EmptyCaseSolver):
        def _source_rules(self):
            sources = super()._source_rules()
            # In this fixture E02 represents a formally admissible witness statement.
            sources[Evidence.ROUTE_DIAGRAM] = self._proposition(
                AtLocation(Person.JO, Location.LOADING_BAY, ALIBI_START, ALIBI_END)
            )
            return sources

    solver = TestimonyFixture()
    assert (
        solver.search(WITHOUT_LOADING_RECORDS, WithRemover(Person.JO)).status
        is Status.UNSAT
    )
    retained = WITHOUT_LOADING_RECORDS - {Evidence.ROUTE_DIAGRAM}
    assert solver.search(retained, WithRemover(Person.JO)).status is Status.SAT
    with_record = retained | {Evidence.BAY_CAMERA}
    assert solver.search(with_record, WithRemover(Person.JO)).status is Status.UNSAT
