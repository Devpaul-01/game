from dataclasses import replace
from uuid import uuid4

import pytest

from archive_of_small_alibis.editor.experiments import (
    Editor,
    EditorAttempt,
    EditorUnavailable,
    SelectionConflict,
    run_analysis,
)
from archive_of_small_alibis.mystery.cases.empty_case.ambiguity import (
    Ambiguity,
    Selection,
)
from archive_of_small_alibis.mystery.cases.empty_case.proof import (
    Verdict,
    VerdictStatus,
)
from archive_of_small_alibis.mystery.cases.empty_case.release import (
    EMPTY_CASE,
    Evidence,
)

FULL = EMPTY_CASE.evidence


@pytest.fixture
def attempt() -> EditorAttempt:
    return EditorAttempt(
        uuid4(),
        Verdict(VerdictStatus.SUPPORTED),
        FULL - {Evidence.COURIER_RECORDING},
        frozenset({Evidence.BAY_CAMERA}),
    )


def test_editor_requires_solved_and_owned_attempt(attempt: EditorAttempt) -> None:
    with pytest.raises(EditorUnavailable):
        Editor(replace(attempt, verdict=Verdict(VerdictStatus.UNSUPPORTED)))

    editor = Editor(attempt)
    experiment = editor.start()
    other = Editor(replace(attempt, id=uuid4()))
    with pytest.raises(EditorUnavailable):
        other.find_run(experiment)
    with pytest.raises(EditorUnavailable):
        other.open_source(experiment, Evidence.COURIER_RECORDING)
    with pytest.raises(EditorUnavailable):
        other.select(experiment, frozenset(), expected_revision=0)
    with pytest.raises(EditorUnavailable):
        other.begin_run(experiment)


def test_new_experiment_includes_missed_evidence_and_opening_is_editor_only(
    attempt: EditorAttempt,
) -> None:
    editor = Editor(attempt)
    first, second = editor.start(), editor.start()
    missed = Evidence.COURIER_RECORDING

    assert first.selection == Selection(FULL)
    assert first.id != second.id
    assert missed not in editor.visible_sources(first)
    assert editor.proof_sources == attempt.proof_sources

    opened = editor.open_source(first, missed)
    assert missed in editor.visible_sources(opened)
    assert missed not in attempt.discovered
    assert missed not in editor.visible_sources(second)
    assert opened.selection == first.selection and opened.revision == first.revision


def test_late_run_remains_historical_even_after_restoring_the_same_selection(
    attempt: EditorAttempt,
) -> None:
    editor = Editor(attempt)
    initial, request = editor.begin_run(editor.start())
    retained = FULL - {Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING}
    edited = editor.select(initial, retained, expected_revision=0)
    with pytest.raises(SelectionConflict):
        editor.select(edited, FULL, expected_revision=0)
    assert editor.select(edited, retained, expected_revision=1) is edited

    original_result = run_analysis(request)
    assert original_result.analysis.outcome is Ambiguity.SAME_REMOVER
    saved = editor.record_run(edited, original_result)
    assert editor.find_run(saved) is None
    assert editor.find_run(saved, request.number) is original_result
    assert editor.record_run(saved, original_result) is saved

    restored = editor.select(saved, FULL, expected_revision=1)
    assert restored.selection == initial.selection
    assert editor.find_run(restored) is None
    assert editor.find_run(restored, request.number) is original_result


def test_current_run_follows_request_order_and_timeout_preserves_selection(
    attempt: EditorAttempt,
) -> None:
    editor = Editor(attempt)
    initial = editor.start()
    retained = FULL - {Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING}
    edited = editor.select(initial, retained, expected_revision=0)
    running, old = editor.begin_run(edited)
    running, new = editor.begin_run(running)
    newest = run_analysis(new)
    assert newest.analysis.outcome is Ambiguity.DIFFERENT_REMOVER
    running = editor.record_run(running, newest)
    running = editor.record_run(running, run_analysis(old, timeout_ms=0))
    assert editor.find_run(running) is newest

    retried, retry = editor.begin_run(running)
    timed_out = run_analysis(retry, timeout_ms=0)
    with pytest.raises(EditorUnavailable):
        editor.record_run(editor.start(), timed_out)
    saved = editor.record_run(retried, timed_out)
    assert saved.selection.retained == retained
    assert editor.find_run(saved).analysis.outcome is Ambiguity.INCONCLUSIVE
    assert editor.find_run(saved, old.number).analysis.outcome is Ambiguity.INCONCLUSIVE
