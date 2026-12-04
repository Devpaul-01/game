import pytest

from archive_of_small_alibis.mystery.cases.empty_case.investigation import (
    MARA_REVISION,
    OPENING_CLAIM,
    Lead,
    Topic,
    Unavailable,
    Witness,
    inspect_lead,
    interview,
    start_attempt,
)
from archive_of_small_alibis.mystery.cases.empty_case.release import Evidence


def test_opening_and_recoverable_prepared_challenge() -> None:
    attempt = start_attempt()
    assert attempt.leads == {Lead.ENTRANCE}
    assert attempt.witnesses == {Witness.MARA}
    assert attempt.statements[0].text == OPENING_CLAIM
    assert attempt.discovered == {Evidence.PUBLIC_DOOR_LOG}
    with pytest.raises(Unavailable):
        inspect_lead(attempt, Lead.COURIER_PAPERWORK)
    with pytest.raises(Unavailable):
        interview(attempt, Witness.MARA, topic=None, evidence=Evidence.BAY_CAMERA)

    revised = interview(
        attempt, Witness.MARA, topic=None, evidence=Evidence.PUBLIC_DOOR_LOG
    )
    assert [row.text for row in revised.statements] == [OPENING_CLAIM, MARA_REVISION]
    assert Lead.LOBBY_DESK in revised.leads
    assert revised.discovered == attempt.discovered
    entrance_first = inspect_lead(attempt, Lead.ENTRANCE)
    alternate = interview(
        entrance_first, Witness.MARA, topic=Topic.FIRSTHAND, evidence=None
    )
    assert alternate.statements[-1].text == MARA_REVISION


def test_prepared_paths_reach_each_independent_loading_record() -> None:
    for loading_lead, expected in (
        (Lead.LOADING_BAY, Evidence.BAY_CAMERA),
        (Lead.COURIER_PAPERWORK, Evidence.COURIER_RECORDING),
    ):
        attempt = start_attempt()
        for lead in (
            Lead.ENTRANCE,
            Lead.EXHIBIT,
            Lead.INCIDENT_PACKET,
            Lead.LOBBY_DESK,
            Lead.PASSAGE,
            Lead.PREP_ALCOVE,
            loading_lead,
        ):
            attempt = inspect_lead(attempt, lead)
        assert attempt.discovered == frozenset(Evidence) - (
            {Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING} - {expected}
        )
        assert attempt.witnesses == frozenset(Witness)
        assert inspect_lead(attempt, loading_lead) is attempt
        interviewed = interview(
            attempt, Witness.JO, topic=Topic.WHEREABOUTS, evidence=None
        )
        assert interviewed.discovered == attempt.discovered
        assert interviewed.statements[-1].witness is Witness.JO
