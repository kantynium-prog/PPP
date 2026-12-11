"""Потоки, процеси та синхронізація."""

import time
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from threading import Lock, Thread

from task_manager.analytics import Workload, delay_risk


def risks_threads(workloads: Sequence[Workload], workers: int = 4) -> list[float]:
    # частини, а не окремі завдання: інакше накладні витрати черги зростають
    size = max(1, len(workloads) // (workers * 4))
    parts = [workloads[i : i + size] for i in range(0, len(workloads), size)]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = executor.map(lambda part: [delay_risk(w) for w in part], parts)
        return [value for part in results for value in part]


def risks_processes(
    workloads: Sequence[Workload], workers: int = 4, chunksize: int | None = None
) -> list[float]:
    chunksize = chunksize or max(1, len(workloads) // (workers * 4))
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(delay_risk, workloads, chunksize=chunksize))


class CompletedCounter:
    """Лічильник виконаних завдань: спільний змінюваний стан."""

    def __init__(self) -> None:
        self.value = 0
        self._lock = Lock()

    def unsafe_increment(self) -> None:
        current = self.value
        time.sleep(0)  # перемикання потоку між читанням і записом
        self.value = current + 1

    def safe_increment(self) -> None:
        with self._lock:
            self.unsafe_increment()


def run_counter(*, safe: bool, threads: int = 8, tasks: int = 2_000) -> int:
    """Кожен потік завершує вказану кількість завдань."""
    counter = CompletedCounter()
    action: Callable[[], None] = (
        counter.safe_increment if safe else counter.unsafe_increment
    )

    def work() -> None:
        for _ in range(tasks):
            action()

    pool = [Thread(target=work) for _ in range(threads)]
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    return counter.value
