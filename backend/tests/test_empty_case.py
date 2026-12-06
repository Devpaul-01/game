from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from archive_of_small_alibis.mystery.cases.empty_case.proof import (
    CitedClaim,
    Gap,
    VerdictStatus,
    verify_accusation,
)
from archive_of_small_alibis.mystery.cases.empty_case.release import (
    ALIBI_END,
    ALIBI_START,
    DOOR_LOG,
    EMPTY_CASE,
    FIRST_TICK,
    INCIDENT_PHOTO,
    LAST_TICK,
    VISITOR_PHOTO,
    Access,
    Evidence,
    Location,
    Person,
)
from archive_of_small_alibis.mystery.cases.empty_case.vocabulary import (
    AtLocation,
    Counterexample,
    DifferentRemover,
    ExactHistory,
    IncidentPhotoBy,
    PublicDoorOpening,
    RemovalWindow,
    RemoverOnRoster,
    WithRemover,
)
from archive_of_small_alibis.mystery.cases.empty_case.world import EmptyCaseSolver
from archive_of_small_alibis.mystery.solver import Failure, Status

FULL = EMPTY_CASE.evidence
NO_LOADING_RECORDS = FULL - {Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING}


@pytest.fixture
def solver() -> EmptyCaseSolver:
    return EmptyCaseSolver()


def test_full_case_admits_canonical_history_and_excludes_any_other_remover(
    solver: EmptyCaseSolver,
) -> None:
    canon = EMPTY_CASE.canonical
    assert solver.search(FULL, ExactHistory(canon)).status is Status.SAT
    assert solver.search(FULL, DifferentRemover(canon.remover)).status is Status.UNSAT
    outside_domain = replace(canon, removal_tick=canon.removal_tick + 128)
    assert solver.search(FULL, ExactHistory(outside_domain)).status is Status.UNSAT
    assert (
        solver.search(FULL, ExactHistory(replace(canon, drawer_tick=24))).status
        is Status.UNSAT
    )

    later = solver.search(
        FULL,
        WithRemover(Person.ELIAS),
        premises=(RemovalWindow(26, 27),),
        include_history=True,
    )
    assert later.status is Status.SAT
    assert later.history is not None and later.history.removal_tick == 27
    assert solver.search(FULL, ExactHistory(later.history)).status is Status.SAT


def test_independent_verifications_can_run_in_parallel() -> None:
    def check_history(sources: frozenset[Evidence]) -> Status:
        return (
            EmptyCaseSolver().search(sources, ExactHistory(EMPTY_CASE.canonical)).status
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(check_history, (FULL, NO_LOADING_RECORDS))) == [
            Status.SAT,
            Status.SAT,
        ]


@pytest.mark.parametrize(
    "omitted",
    [Evidence.PUBLIC_DOOR_LOG, Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING],
)
def test_removing_an_individual_redundant_source_preserves_uniqueness(
    solver: EmptyCaseSolver, omitted: Evidence
) -> None:
    retained = FULL - {omitted}
    assert solver.search(retained, WithRemover(Person.ELIAS)).status is Status.SAT
    assert (
        solver.search(retained, DifferentRemover(Person.ELIAS)).status is Status.UNSAT
    )


def test_loading_bay_records_independently_rule_out_a_complete_alternative(
    solver: EmptyCaseSolver,
) -> None:
    canonical = EMPTY_CASE.canonical
    tracks = list(canonical.positions)
    tracks[Person.JO] = tracks[Person.ELIAS]
    tracks[Person.ELIAS] = (Location.GALLERY,) * len(tracks[Person.ELIAS])
    authored_alternative = ExactHistory(
        replace(canonical, remover=Person.JO, positions=tuple(tracks))
    )
    assert solver.search(NO_LOADING_RECORDS, authored_alternative).status is Status.SAT

    result = solver.search(
        NO_LOADING_RECORDS, DifferentRemover(Person.ELIAS), include_history=True
    )
    assert result.status is Status.SAT
    alternative = result.history
    assert alternative is not None and alternative.remover is Person.JO
    assert (
        solver.search(NO_LOADING_RECORDS, ExactHistory(alternative)).status
        is Status.SAT
    )
    assert (
        solver.search(NO_LOADING_RECORDS, WithRemover(Person.MARA)).status
        is Status.UNSAT
    )
    assert (
        solver.search(NO_LOADING_RECORDS, WithRemover(Person.ELIAS)).status
        is Status.SAT
    )

    for restored in (Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING):
        retained = NO_LOADING_RECORDS | {restored}
        assert solver.search(retained, authored_alternative).status is Status.UNSAT
        assert solver.search(retained, ExactHistory(alternative)).status is Status.UNSAT
        assert solver.search(retained, WithRemover(Person.JO)).status is Status.UNSAT
        assert (
            solver.search(retained, DifferentRemover(Person.ELIAS)).status
            is Status.UNSAT
        )


@pytest.mark.parametrize(
    ("omitted", "access"),
    [
        (Evidence.DISPLAY_INSPECTION, Access.BYPASS),
        (Evidence.ACCESS_SHEET, Access.HATCH),
    ],
)
def test_omitting_either_access_record_allows_an_outsider(
    solver: EmptyCaseSolver, omitted: Evidence, access: Access
) -> None:
    retained = FULL - {omitted}
    result = solver.search(retained, WithRemover(Person.OUTSIDER), include_history=True)
    assert result.status is Status.SAT
    assert result.history is not None and result.history.access is access
    assert solver.search(retained, ExactHistory(result.history)).status is Status.SAT


def test_public_door_record_establishes_neither_opener_nor_removal_tick(
    solver: EmptyCaseSolver,
) -> None:
    retained = frozenset({Evidence.PUBLIC_DOOR_LOG})
    assert (
        solver.search(retained, Counterexample(PublicDoorOpening(DOOR_LOG))).status
        is Status.UNSAT
    )
    other = solver.search(
        retained,
        Counterexample(RemovalWindow(DOOR_LOG - 1, DOOR_LOG)),
        include_history=True,
    )
    assert other.status is Status.SAT
    assert other.history is not None and other.history.removal_tick != DOOR_LOG
    assert (
        solver.search(
            retained,
            ExactHistory(
                replace(
                    EMPTY_CASE.canonical,
                    door_openers=tuple(
                        Person.OUTSIDER if person is Person.VISITOR else person
                        for person in EMPTY_CASE.canonical.door_openers
                    ),
                )
            ),
        ).status
        is Status.SAT
    )


@pytest.mark.parametrize(
    ("omitted", "window"),
    [
        (Evidence.VISITOR_PHOTO, RemovalWindow(FIRST_TICK - 1, VISITOR_PHOTO)),
        (Evidence.INCIDENT_PHOTO, RemovalWindow(INCIDENT_PHOTO, LAST_TICK)),
    ],
)
def test_each_photo_bounds_one_side_of_the_window(
    solver: EmptyCaseSolver, omitted: Evidence, window: RemovalWindow
) -> None:
    assert solver.search(FULL, premises=(window,)).status is Status.UNSAT
    assert solver.search(FULL - {omitted}, premises=(window,)).status is Status.SAT


def proof(loading_record: Evidence) -> tuple[CitedClaim, ...]:
    return (
        CitedClaim(
            RemovalWindow(VISITOR_PHOTO, INCIDENT_PHOTO),
            frozenset({Evidence.VISITOR_PHOTO, Evidence.INCIDENT_PHOTO}),
        ),
        CitedClaim(
            RemoverOnRoster(),
            frozenset({Evidence.DISPLAY_INSPECTION, Evidence.ACCESS_SHEET}),
        ),
        CitedClaim(
            AtLocation(Person.MARA, Location.LOBBY_DESK, ALIBI_START, ALIBI_END),
            frozenset({Evidence.DESK_CAMERA}),
        ),
        CitedClaim(
            AtLocation(Person.JO, Location.LOADING_BAY, ALIBI_START, ALIBI_END),
            frozenset({loading_record}),
        ),
    )


@pytest.mark.parametrize("record", [Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING])
def test_each_complete_proof_works_with_only_its_own_discovered_citations(
    record: Evidence,
) -> None:
    claims = proof(record)
    discovered = frozenset().union(*(claim.sources for claim in claims))
    assert (
        verify_accusation(Person.ELIAS, claims, discovered).status
        is VerdictStatus.SUPPORTED
    )


def test_no_unused_discoveries_or_correct_guess_can_rescue_a_submission() -> None:
    window, roster, mara, jo = proof(Evidence.BAY_CAMERA)
    assert verify_accusation(Person.ELIAS, (), FULL).gap is Gap.NO_CLAIMS
    assert (
        verify_accusation(Person.ELIAS, (window, mara, jo), FULL).gap
        is Gap.CLAIMS_DO_NOT_IDENTIFY
    )
    assert (
        verify_accusation(Person.ELIAS, (replace(window, sources=FULL),), FULL).gap
        is Gap.CLAIMS_DO_NOT_IDENTIFY
    )
    assert (
        verify_accusation(
            Person.ELIAS, (window, roster, mara, jo), FULL - {Evidence.BAY_CAMERA}
        ).gap
        is Gap.UNAVAILABLE_CITATIONS
    )
    assert (
        verify_accusation(Person.MARA, (window, roster, mara, jo), FULL).gap
        is Gap.CLAIMS_DO_NOT_IDENTIFY
    )


@pytest.mark.parametrize(
    "claim",
    [
        CitedClaim(PublicDoorOpening(DOOR_LOG), frozenset({Evidence.PUBLIC_DOOR_LOG})),
        CitedClaim(IncidentPhotoBy(Person.ELIAS), frozenset({Evidence.INCIDENT_PHOTO})),
    ],
)
def test_true_but_irrelevant_claim_cannot_support_an_accusation(
    claim: CitedClaim,
) -> None:
    verdict = verify_accusation(Person.ELIAS, (claim,), FULL)
    assert verdict.status is VerdictStatus.UNSUPPORTED
    assert verdict.gap is Gap.IRRELEVANT_CLAIM and verdict.claim_index == 0


def test_citing_unrelated_evidence_does_not_turn_an_account_into_an_alibi() -> None:
    jo = proof(Evidence.BAY_CAMERA)[-1]
    claim = replace(jo, sources=frozenset({Evidence.ROUTE_DIAGRAM}))
    verdict = verify_accusation(Person.ELIAS, (claim,), FULL)
    assert verdict.status is VerdictStatus.UNSUPPORTED
    assert verdict.gap is Gap.CLAIM_NOT_ESTABLISHED


def test_timeout_is_inconclusive_for_search_and_verdict(
    solver: EmptyCaseSolver,
) -> None:
    result = solver.search(FULL, timeout_ms=0)
    assert result.status is Status.INCONCLUSIVE and result.failure is Failure.TIMEOUT
    verdict = verify_accusation(
        Person.ELIAS, proof(Evidence.BAY_CAMERA), FULL, timeout_ms=0
    )
    assert (
        verdict.status is VerdictStatus.INCONCLUSIVE
        and verdict.failure is Failure.TIMEOUT
    )
