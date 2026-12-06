from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context
from threading import BoundedSemaphore, Lock
from time import monotonic

from .operations import record_operation


def _run[T](operation: Callable[..., T], args: tuple, deadline: float) -> T:
    return operation(*args, timeout_ms=max(0, int((deadline - monotonic()) * 1_000)))


def _prepare_worker(initialize: Callable[[], None], *operations: Callable) -> None:
    """Import the operations and exercise the solver before serving work."""
    initialize()


class SolverWorkers:
    """Bound hosted solver work while leaving request threads available to other routes."""

    def __init__(
        self, *, workers: int = 2, waiting: int = 8, timeout: float = 5
    ) -> None:
        self._workers = workers
        self._executor = self._create_executor()
        self._lock = Lock()
        self._closed = False
        self._capacity = BoundedSemaphore(workers + waiting)
        self._timeout = timeout

    def _create_executor(self) -> ProcessPoolExecutor:
        return ProcessPoolExecutor(
            max_workers=self._workers, mp_context=get_context("spawn")
        )

    def warm_up(
        self, initialize: Callable[[], None], *operations: Callable, timeout: float = 30
    ) -> None:
        deadline = monotonic() + timeout
        pending = [
            self._executor.submit(_prepare_worker, initialize, *operations)
            for _ in range(self._workers)
        ]
        for future in pending:
            future.result(timeout=max(0, deadline - monotonic()))

    def _recover(self, failed: ProcessPoolExecutor) -> None:
        with self._lock:
            if self._closed or self._executor is not failed:
                return
            failed.shutdown(wait=False, cancel_futures=True)
            self._executor = self._create_executor()

    def execute[T](self, operation: Callable[..., T], *args) -> T | None:
        started = monotonic()
        deadline = started + self._timeout
        if not self._capacity.acquire(blocking=False):
            record_operation("solver_worker", "queue_full", started)
            return None
        try:
            with self._lock:
                if self._closed:
                    self._capacity.release()
                    return None
                executor = self._executor
                future = executor.submit(_run, operation, args, deadline)
        except BrokenProcessPool:
            self._capacity.release()
            self._recover(executor)
            return None
        except BaseException:
            self._capacity.release()
            raise
        future.add_done_callback(lambda _: self._capacity.release())
        try:
            return future.result(timeout=max(0, deadline - monotonic()))
        except TimeoutError:
            future.cancel()
            record_operation("solver_worker", "timeout", started)
            return None
        except BrokenProcessPool:
            self._recover(executor)
            return None

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._executor.shutdown(wait=False, cancel_futures=True)
