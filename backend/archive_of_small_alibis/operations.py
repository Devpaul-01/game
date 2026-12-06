from logging import getLogger
from time import monotonic

logger = getLogger("uvicorn.error")


def record_operation(operation: str, outcome: str, started: float) -> None:
    logger.info(
        "operation=%s outcome=%s elapsed_ms=%.1f",
        operation,
        outcome,
        (monotonic() - started) * 1_000,
    )
