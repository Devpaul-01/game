from archive_of_small_alibis.mystery.cases.empty_case.investigation import (
    Lead,
    Topic,
    Witness,
    inspect_lead,
    interview,
    start_attempt,
)
from archive_of_small_alibis.mystery.cases.empty_case.timeline import timeline


def test_timeline_uses_discovered_records_and_keeps_revisions_as_claims() -> None:
    attempt = start_attempt()
    initial = timeline(attempt)
    assert [entry.id for entry in initial] == ["E01", "statement-0"]
    assert initial[0].time == "6:12 p.m."
    assert initial[1].time == "After six"
    assert initial[1].kind == "witness claim"

    attempt = interview(attempt, Witness.MARA, topic=Topic.FIRSTHAND, evidence=None)
    for lead in (Lead.ENTRANCE, Lead.EXHIBIT, Lead.INCIDENT_PACKET):
        attempt = inspect_lead(attempt, lead)
    entries = timeline(attempt)
    assert [entry.id for entry in entries] == [
        "E03",
        "E01",
        "E04",
        "statement-0",
        "statement-1",
    ]
    revision = entries[-1]
    assert revision.time == "Before the closing round"
    assert revision.source == "Mara Vale" and revision.kind == "witness claim"
    assert revision.evidence is None
    assert "assumed" in revision.text
