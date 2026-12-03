from dataclasses import dataclass, replace
from uuid import UUID, uuid4

from ..mystery.cases.empty_case.ambiguity import Analysis, Selection, analyze
from ..mystery.cases.empty_case.proof import Verdict, VerdictStatus
from ..mystery.cases.empty_case.release import (
    EMPTY_CASE,
    Evidence,
)


class EditorUnavailable(LookupError):
    pass


class SelectionConflict(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class EditorAttempt:
    """Accepted proof and discoveries loaded for the caller's owned attempt."""

    id: UUID
    verdict: Verdict
    discovered: frozenset[Evidence]
    proof_sources: frozenset[Evidence]


@dataclass(frozen=True, slots=True)
class RunRequest:
    experiment_id: UUID
    number: int
    revision: int
    selection: Selection


@dataclass(frozen=True, slots=True)
class Run:
    request: RunRequest
    analysis: Analysis


@dataclass(frozen=True, slots=True)
class Experiment:
    id: UUID
    attempt_id: UUID
    selection: Selection
    revision: int = 0
    opened_in_editor: frozenset[Evidence] = frozenset()
    run_number: int = 0
    pending: tuple[RunRequest, ...] = ()
    runs: tuple[Run, ...] = ()

    def has_current_selection(self, run: Run) -> bool:
        return (
            run.request.experiment_id == self.id
            and run.request.revision == self.revision
            and run.request.selection == self.selection
        )

    def current_run(self) -> Run | None:
        return max(
            (run for run in self.runs if self.has_current_selection(run)),
            key=lambda run: run.request.number,
            default=None,
        )


class Editor:
    def __init__(self, attempt: EditorAttempt) -> None:
        if attempt.verdict.status is not VerdictStatus.SUPPORTED:
            raise EditorUnavailable("The experiment is unavailable.")
        if (
            not attempt.proof_sources
            or not attempt.proof_sources <= attempt.discovered <= EMPTY_CASE.evidence
        ):
            raise ValueError("The accepted proof and discoveries are inconsistent.")
        self._attempt = attempt

    @property
    def proof_sources(self) -> frozenset[Evidence]:
        return self._attempt.proof_sources

    def start(self) -> Experiment:
        return Experiment(uuid4(), self._attempt.id, Selection(EMPTY_CASE.evidence))

    def select(
        self,
        experiment: Experiment,
        retained: frozenset[Evidence],
        *,
        expected_revision: int,
    ) -> Experiment:
        self._require_owned(experiment)
        if experiment.revision != expected_revision:
            raise SelectionConflict("The evidence selection has changed.")
        selection = replace(experiment.selection, retained=retained)
        if selection == experiment.selection:
            return experiment
        return replace(
            experiment, selection=selection, revision=experiment.revision + 1
        )

    def visible_sources(self, experiment: Experiment) -> frozenset[Evidence]:
        self._require_owned(experiment)
        return self._attempt.discovered | experiment.opened_in_editor

    def open_source(self, experiment: Experiment, source: Evidence) -> Experiment:
        visible = self.visible_sources(experiment)
        if not isinstance(source, Evidence) or source not in EMPTY_CASE.evidence:
            raise EditorUnavailable("The source is unavailable.")
        if source in visible:
            return experiment
        return replace(
            experiment, opened_in_editor=experiment.opened_in_editor | {source}
        )

    def begin_run(self, experiment: Experiment) -> tuple[Experiment, RunRequest]:
        self._require_owned(experiment)
        number = experiment.run_number + 1
        request = RunRequest(
            experiment.id, number, experiment.revision, experiment.selection
        )
        return replace(
            experiment, run_number=number, pending=(*experiment.pending, request)
        ), request

    def record_run(self, experiment: Experiment, run: Run) -> Experiment:
        self._require_owned(experiment)
        if (
            run.request.experiment_id != experiment.id
            or run.analysis.selection != run.request.selection
        ):
            raise EditorUnavailable("The analysis is unavailable.")
        if any(saved.request == run.request for saved in experiment.runs):
            return experiment
        if run.request not in experiment.pending:
            raise EditorUnavailable("The analysis is unavailable.")
        return replace(
            experiment,
            pending=tuple(
                request for request in experiment.pending if request != run.request
            ),
            runs=(*experiment.runs, run),
        )

    def find_run(self, experiment: Experiment, number: int | None = None) -> Run | None:
        self._require_owned(experiment)
        if number is None:
            return experiment.current_run()
        for run in experiment.runs:
            if run.request.number == number:
                return run
        raise EditorUnavailable("The analysis is unavailable.")

    def _require_owned(self, experiment: Experiment) -> None:
        if experiment.attempt_id != self._attempt.id:
            raise EditorUnavailable("The experiment is unavailable.")


def run_analysis(request: RunRequest, *, timeout_ms: int = 5_000) -> Run:
    return Run(request, analyze(request.selection, timeout_ms=timeout_ms))
