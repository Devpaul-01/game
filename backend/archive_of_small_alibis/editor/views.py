from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from ..mystery.cases.empty_case.ambiguity import Ambiguity
from ..mystery.cases.empty_case.evidence_cards import EVIDENCE_CARDS, EvidenceCard
from ..mystery.cases.empty_case.release import (
    EMPTY_CASE,
    Access,
    Evidence,
    History,
    Person,
)
from ..mystery.cases.empty_case.vocabulary import ComparisonField
from .experiments import Editor, EditorUnavailable, Experiment, Run

PHOTO_SOURCES = frozenset({Evidence.VISITOR_PHOTO, Evidence.INCIDENT_PHOTO})
HANDLING_SOURCES = frozenset({Evidence.DISPLAY_INSPECTION, Evidence.ACCESS_SHEET})


@dataclass(frozen=True, slots=True)
class SourceLabel:
    id: Evidence
    title: str
    opened: bool


@dataclass(frozen=True, slots=True)
class SourceSelection:
    source: SourceLabel
    retained: bool
    used_in_proof: bool


@dataclass(frozen=True, slots=True)
class ResultView:
    run_number: int
    revision: int
    current: bool
    outcome: Ambiguity
    same_remover_variation: bool
    timing_can_vary: bool
    can_compare: bool


@dataclass(frozen=True, slots=True)
class WorkspaceView:
    experiment_id: UUID
    revision: int
    sources: tuple[SourceSelection, ...]
    result: ResultView | None
    previous_results: tuple[ResultView, ...]


@dataclass(frozen=True, slots=True)
class ExplainedSource:
    source: SourceLabel
    retained: bool
    supports_unique_remover: bool
    supporting_observation: str | None


@dataclass(frozen=True, slots=True)
class ExplanationView:
    result: ResultView
    explanation: str
    sources: tuple[ExplainedSource, ...]


@dataclass(frozen=True, slots=True)
class ComparisonRow:
    field: ComparisonField | Literal["possible_remover_at_removal"]
    happened: str
    could_have_happened: str


@dataclass(frozen=True, slots=True)
class SourceCheck:
    source: SourceLabel
    status: str = "consistent"


@dataclass(frozen=True, slots=True)
class ComparisonView:
    result: ResultView
    original_remover: str
    possible_remover: str
    rows: tuple[ComparisonRow, ...]
    retained_source_checks: tuple[SourceCheck, ...]


EXPLANATIONS = {
    Ambiguity.ONE_HISTORY: "The retained evidence allows one modeled history.",
    Ambiguity.SAME_REMOVER: "The marked retained sources rule out every other remover when combined. "
    "Some details can still vary.",
    Ambiguity.DIFFERENT_REMOVER: "A complete history with a different remover fits the retained evidence.",
    Ambiguity.INCONCLUSIVE: "The analysis could not finish. You can run the experiment again.",
}
PERSON_LABELS = {
    Person.MARA: "Mara Vale",
    Person.ELIAS: "Elias Reed",
    Person.JO: "Jo Bell",
}
ACCESS_LABELS = {
    Access.HATCH: "Through the normal handling hatch",
    Access.BYPASS: "Through an access point outside the handling hatch",
}
ORIGINAL_WHEREABOUTS = {
    Person.MARA: ("At the lobby desk", frozenset({Evidence.DESK_CAMERA})),
    Person.JO: (
        "At the loading bay",
        frozenset({Evidence.BAY_CAMERA, Evidence.COURIER_RECORDING}),
    ),
}


def _source_label(source: Evidence, visible: frozenset[Evidence]) -> SourceLabel:
    if source in visible:
        return SourceLabel(source, EVIDENCE_CARDS[source].title, True)
    return SourceLabel(source, f"Unopened source {int(source.value[1:])}", False)


def _result_view(
    experiment: Experiment, run: Run, visible: frozenset[Evidence]
) -> ResultView:
    return ResultView(
        run.request.number,
        run.request.revision,
        experiment.has_current_selection(run),
        run.analysis.outcome,
        run.analysis.same_remover_variation,
        run.analysis.timing_can_vary and PHOTO_SOURCES <= visible,
        run.analysis.comparison is not None,
    )


def workspace(editor: Editor, experiment: Experiment) -> WorkspaceView:
    visible = editor.visible_sources(experiment)
    current = experiment.current_run()
    return WorkspaceView(
        experiment.id,
        experiment.revision,
        tuple(
            SourceSelection(
                _source_label(source, visible),
                source in experiment.selection.retained,
                source in editor.proof_sources,
            )
            for source in sorted(EMPTY_CASE.evidence)
        ),
        _result_view(experiment, current, visible) if current is not None else None,
        tuple(
            _result_view(experiment, run, visible)
            for run in sorted(
                experiment.runs, key=lambda run: run.request.number, reverse=True
            )
            if run != current
        ),
    )


def explain(editor: Editor, experiment: Experiment, number: int) -> ExplanationView:
    run = editor.find_run(experiment, number)
    if run is None:
        raise EditorUnavailable("The analysis is unavailable.")
    visible = editor.visible_sources(experiment)
    return ExplanationView(
        _result_view(experiment, run, visible),
        EXPLANATIONS[run.analysis.outcome],
        tuple(
            ExplainedSource(
                _source_label(source, visible),
                source in run.analysis.selection.retained,
                source in run.analysis.uniqueness_support,
                EVIDENCE_CARDS[source].establishes
                if source in run.analysis.uniqueness_support & visible
                else None,
            )
            for source in sorted(EMPTY_CASE.evidence)
        ),
    )


def _time_label(history: History) -> str:
    minute, half = divmod(history.removal_tick, 2)
    return f"6:{minute:02d}{':30' if half else ''} p.m."


def compare(editor: Editor, experiment: Experiment, number: int) -> ComparisonView:
    run = editor.find_run(experiment, number)
    if run is None or run.analysis.comparison is None:
        raise EditorUnavailable("A comparison is unavailable.")
    canonical = EMPTY_CASE.canonical
    alternative = run.analysis.comparison
    visible = editor.visible_sources(experiment)
    rows = []
    if PHOTO_SOURCES <= visible:
        rows.append(
            ComparisonRow(
                ComparisonField.REMOVAL_TIME,
                _time_label(canonical),
                _time_label(alternative),
            )
        )
    if HANDLING_SOURCES <= visible:
        rows.append(
            ComparisonRow(
                ComparisonField.HANDLING_ACCESS,
                ACCESS_LABELS[canonical.access],
                ACCESS_LABELS[alternative.access],
            )
        )

    if original_whereabouts := ORIGINAL_WHEREABOUTS.get(alternative.remover):
        label, location_sources = original_whereabouts
        if location_sources & visible:
            rows.append(
                ComparisonRow("possible_remover_at_removal", label, "At the display")
            )

    return ComparisonView(
        _result_view(experiment, run, visible),
        PERSON_LABELS[canonical.remover],
        PERSON_LABELS.get(
            alternative.remover, "An unnamed person outside the registered staff"
        ),
        tuple(rows),
        tuple(
            SourceCheck(_source_label(source, visible))
            for source in sorted(run.analysis.selection.retained)
        ),
    )


def inspect_source(
    editor: Editor, experiment: Experiment, source: Evidence
) -> tuple[Experiment, EvidenceCard]:
    updated = editor.open_source(experiment, source)
    return updated, EVIDENCE_CARDS[source]
