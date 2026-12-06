from concurrent.futures import Future, ThreadPoolExecutor
from os import getpid
from threading import Event

from archive_of_small_alibis.mystery.cases.empty_case.accusation_draft import (
    AccusationDraft,
    submit_accusation,
)
from archive_of_small_alibis.mystery.cases.empty_case.proof import Gap
from archive_of_small_alibis.mystery.cases.empty_case.release import Evidence
from archive_of_small_alibis.solver_workers import SolverWorkers


def probe(*, timeout_ms: int) -> tuple[int, int]:
    return getpid(), timeout_ms


def test_worker_process_receives_remaining_wall_time():
    workers = SolverWorkers(workers=1, waiting=0, timeout=15)
    try:
        result = workers.execute(probe)
        assert result is not None
        pid, budget = result
        assert pid != getpid() and 0 < budget < 15_000
        draft = AccusationDraft.model_validate_json(
            '{"suspect":"elias","claims":[{"kind":"public_door_opening","time":"6:12","sources":["E01"]}]}'
        )
        verdict = workers.execute(
            submit_accusation, draft, frozenset({Evidence.PUBLIC_DOOR_LOG})
        )
        assert verdict is not None and verdict.gap is Gap.IRRELEVANT_CLAIM
    finally:
        workers.close()


def test_excess_work_is_inconclusive_until_a_slot_opens(monkeypatch):
    dispatched = Event()
    work = Future()

    class Executor:
        def submit(self, *_):
            dispatched.set()
            return work

        def shutdown(self, **_):
            pass

    monkeypatch.setattr(SolverWorkers, "_create_executor", lambda self: Executor())
    workers = SolverWorkers(workers=1, waiting=0, timeout=10)
    try:
        with ThreadPoolExecutor(max_workers=1) as caller:
            accepted = caller.submit(workers.execute, probe)
            assert dispatched.wait(3)
            assert workers.execute(probe) is None
            work.set_result((12, 1000))
            assert accepted.result() == (12, 1000)
        assert workers.execute(probe) == (12, 1000)
    finally:
        workers.close()
