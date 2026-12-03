import json
from dataclasses import asdict, replace
from uuid import uuid4

import pytest

from archive_of_small_alibis.editor.experiments import (
    Editor,
    EditorAttempt,
    EditorUnavailable,
    run_analysis,
)
from archive_of_small_alibis.editor.views import (
    compare,
    explain,
    inspect_source,
    workspace,
)
from archive_of_small_alibis.mystery.cases.empty_case.ambiguity import Ambiguity
from archive_of_small_alibis.mystery.cases.empty_case.evidence_cards import (
    EVIDENCE_CARDS,
)
from archive_of_small_alibis.mystery.cases.empty_case.proof import (
    Verdict,
    VerdictStatus,
)
from archive_of_small_alibis.mystery.cases.empty_case.release import (
    EMPTY_CASE,
    Evidence,
)
from archive_of_small_alibis.mystery.cases.empty_case.vocabulary import ComparisonField

MISSED = Evidence.COURIER_RECORDING
BAY = Evidence.BAY_CAMERA
FULL = EMPTY_CASE.evidence
PROOF_SOURCES = FULL - {MISSED, Evidence.PUBLIC_DOOR_LOG, Evidence.ROUTE_DIAGRAM}


def solved_editor(discovered: frozenset[Evidence] = FULL - {MISSED}) -> Editor:
    return Editor(
        EditorAttempt(
            uuid4(), Verdict(VerdictStatus.SUPPORTED), discovered, PROOF_SOURCES
        )
    )


def payload(view) -> str:
    return json.dumps(asdict(view), default=str)


def test_evidence_cards_cover_the_release_with_accessible_text() -> None:
    assert frozenset(EVIDENCE_CARDS) == FULL
    for source, card in EVIDENCE_CARDS.items():
        assert card.source_id is source
        assert all(
            (
                card.title,
                card.provenance,
                card.establishes,
                card.limits,
                card.text_equivalent,
            )
        )


def test_unopened_record_can_support_the_outcome_without_exposing_its_content() -> None:
    editor = solved_editor()
    initial = editor.start()
    opening = workspace(editor, initial)
    assert opening.result is None
    assert len(opening.sources) == len(FULL) and all(
        entry.retained for entry in opening.sources
    )
    assert {
        entry.source.id for entry in opening.sources if entry.used_in_proof
    } == PROOF_SOURCES
    assert "Courier inventory recording" not in payload(opening)

    edited = editor.select(initial, FULL - {BAY}, expected_revision=0)
    running, request = editor.begin_run(edited)
    saved = editor.record_run(running, run_analysis(request))
    outcome = workspace(editor, saved).result
    assert outcome.outcome is Ambiguity.SAME_REMOVER
    assert outcome.timing_can_vary and outcome.can_compare
    why = explain(editor, saved, request.number)
    missed = next(entry for entry in why.sources if entry.source.id is MISSED)
    assert missed.retained and missed.supports_unique_remover
    assert missed.source.title == "Unopened source 9" and not missed.source.opened
    assert missed.supporting_observation is None
    before = compare(editor, saved, request.number)
    assert len(before.retained_source_checks) == len(FULL) - 1
    assert {check.source.id for check in before.retained_source_checks} == FULL - {BAY}
    hidden_card = EVIDENCE_CARDS[MISSED]
    for view in (why, before):
        serialized = payload(view)
        assert hidden_card.title not in serialized
        assert hidden_card.provenance not in serialized
        assert hidden_card.establishes not in serialized
        assert hidden_card.text_equivalent not in serialized
    assert "Jo Bell" not in payload(before)
    opened, card = inspect_source(editor, saved, MISSED)
    assert card.title == "Courier inventory recording"
    assert "6:09" in card.text_equivalent
    assert "Courier inventory recording" in payload(
        compare(editor, opened, request.number)
    )
    visible_why = explain(editor, opened, request.number)
    revealed = next(entry for entry in visible_why.sources if entry.source.id is MISSED)
    assert revealed.supporting_observation == card.establishes
    assert MISSED not in editor.visible_sources(editor.start())
    assert saved.selection == opened.selection and saved.runs == opened.runs


def test_only_the_requested_comparison_shows_the_alternative_identity() -> None:
    editor = solved_editor()
    edited = editor.select(editor.start(), FULL - {BAY, MISSED}, expected_revision=0)
    running, request = editor.begin_run(edited)
    saved = editor.record_run(running, run_analysis(request))
    outcome = workspace(editor, saved).result
    assert outcome.outcome is Ambiguity.DIFFERENT_REMOVER and outcome.can_compare
    why = explain(editor, saved, request.number)
    for view in (outcome, why):
        assert "Jo Bell" not in payload(view)
        assert "removal_tick" not in payload(view)
        assert "positions" not in payload(view)
        assert "Courier inventory recording" not in payload(view)
    comparison = compare(editor, saved, request.number)
    assert comparison.original_remover == "Elias Reed"
    assert comparison.possible_remover == "Jo Bell"
    assert {row.field for row in comparison.rows} == {
        ComparisonField.REMOVAL_TIME,
        ComparisonField.HANDLING_ACCESS,
        "possible_remover_at_removal",
    }
    whereabouts = next(
        row for row in comparison.rows if row.field == "possible_remover_at_removal"
    )
    assert (whereabouts.happened, whereabouts.could_have_happened) == (
        "At the loading bay",
        "At the display",
    )
    assert "positions" not in payload(comparison)
    restored = editor.select(saved, FULL - {MISSED}, expected_revision=1)
    assert workspace(editor, restored).result is None
    historical = compare(editor, restored, request.number)
    assert not historical.result.current
    assert {check.source.id for check in historical.retained_source_checks} == FULL - {
        BAY,
        MISSED,
    }


def test_timing_and_comparison_require_sources_and_owned_runs() -> None:
    # The projection has to enforce its prerequisites independently of how the
    # caller reached a solved state. This fixture omits one normally cited photo.
    discovered = FULL - {MISSED, Evidence.VISITOR_PHOTO}
    attempt = EditorAttempt(
        uuid4(),
        Verdict(VerdictStatus.SUPPORTED),
        discovered,
        PROOF_SOURCES & discovered,
    )
    editor = Editor(attempt)
    running, request = editor.begin_run(editor.start())
    saved = editor.record_run(running, run_analysis(request))

    outcome = workspace(editor, saved).result
    assert outcome is not None and not outcome.timing_can_vary
    assert outcome.same_remover_variation
    comparison = compare(editor, saved, request.number)
    assert {row.field for row in comparison.rows} == {ComparisonField.HANDLING_ACCESS}
    assert "Visitor photo" not in payload(comparison)
    opened, _ = inspect_source(editor, saved, Evidence.VISITOR_PHOTO)
    assert workspace(editor, opened).result.timing_can_vary

    outsider = Editor(replace(attempt, id=uuid4()))
    with pytest.raises(EditorUnavailable):
        compare(outsider, saved, request.number)

    retrying, retry = editor.begin_run(opened)
    timeout = editor.record_run(retrying, run_analysis(retry, timeout_ms=0))
    assert workspace(editor, timeout).result.outcome is Ambiguity.INCONCLUSIVE
    assert not workspace(editor, timeout).result.can_compare
    with pytest.raises(EditorUnavailable):
        compare(editor, timeout, retry.number)
