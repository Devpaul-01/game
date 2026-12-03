from dataclasses import dataclass
from enum import StrEnum
from time import monotonic_ns

import z3


class Status(StrEnum):
    SAT = "sat"
    UNSAT = "unsat"
    INCONCLUSIVE = "inconclusive"


class Failure(StrEnum):
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"
    EXECUTION_ERROR = "execution_error"
    INVALID_HISTORY = "invalid_history"


@dataclass(frozen=True, slots=True)
class Result[HistoryT]:
    status: Status
    history: HistoryT | None = None
    failure: Failure | None = None


def make_deadline(timeout_ms: int) -> int:
    return monotonic_ns() + max(0, timeout_ms) * 1_000_000


def check(solver: z3.Solver, deadline: int) -> Result[None]:
    remaining_ms = (deadline - monotonic_ns()) // 1_000_000
    if remaining_ms <= 0:
        return Result(Status.INCONCLUSIVE, failure=Failure.TIMEOUT)

    solver.set(timeout=remaining_ms)
    status = solver.check()
    if monotonic_ns() >= deadline:
        return Result(Status.INCONCLUSIVE, failure=Failure.TIMEOUT)
    if status == z3.sat:
        return Result(Status.SAT)
    if status == z3.unsat:
        return Result(Status.UNSAT)
    failure = (
        Failure.TIMEOUT if solver.reason_unknown() == "timeout" else Failure.UNKNOWN
    )
    return Result(Status.INCONCLUSIVE, failure=failure)
