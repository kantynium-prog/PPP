"""Невеликий benchmark framework: раунди, speedup, перевірка, CSV."""

import csv
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from time import perf_counter

from task_manager.profiling import peak_memory


@dataclass(frozen=True, slots=True)
class Result:
    experiment: str
    method: str
    size: int
    workers: int | None
    runs: tuple[float, ...]
    memory: float | None
    speedup: float

    @property
    def mean(self) -> float:
        return mean(self.runs)


@dataclass(frozen=True, slots=True)
class Case:
    method: str
    function: Callable[[], object]
    workers: int | None


class Benchmark:
    """Перший доданий метод є baseline для speedup і перевірки результатів."""

    def __init__(
        self,
        experiment: str,
        size: int,
        *,
        same: Callable[[object, object], bool],
        repeats: int = 5,
        memory: bool = True,
    ) -> None:
        self.experiment = experiment
        self.size = size
        self._same = same
        self._repeats = repeats
        self._memory = memory
        self._cases: list[Case] = []

    def add(
        self,
        method: str,
        function: Callable[[], object],
        *,
        workers: int | None = None,
    ) -> None:
        self._cases.append(Case(method, function, workers))

    def run(self) -> list[Result]:
        """Методи чергуються в кожному раунді.

        Так зміна частоти процесора чи фонове навантаження впливає на всі
        методи однаково, а не лише на той, що саме виконувався.
        """
        runs: list[list[float]] = [[] for _ in self._cases]
        expected: object = None
        for number in range(self._repeats):
            for index, case in enumerate(self._cases):
                start = perf_counter()
                value = case.function()
                runs[index].append(perf_counter() - start)
                if number == index == 0:
                    expected = value
                elif not self._same(expected, value):
                    raise AssertionError(
                        f"{case.method}: результат відрізняється від baseline"
                    )
        results = [
            Result(
                self.experiment,
                case.method,
                self.size,
                case.workers,
                tuple(times),
                peak_memory(case.function) if self._memory else None,
                mean(runs[0]) / mean(times),
            )
            for case, times in zip(self._cases, runs, strict=True)
        ]
        for result in results:
            print(format_row(result), flush=True)
        return results


def format_row(result: Result) -> str:
    runs = " ".join(f"{value:8.4f}" for value in result.runs)
    memory = f"{result.memory:7.2f}" if result.memory is not None else "      –"
    return (
        f"{result.size:>7} {result.method:<18}{result.workers or '–':>3} {runs} "
        f"{result.mean:9.4f} {memory} {result.speedup:9.2f}x"
    )


def print_header(title: str) -> None:
    runs = " ".join(f"{f'Run {i}':>8}" for i in range(1, 6))
    print(f"\n{title}")
    print(f"{'Size':>7} {'Method':<18}{'W':>3} {runs} {'Mean, s':>9} {'MB':>7}", end="")
    print(f" {'Speedup':>10}")


def save_csv(results: list[Result], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["experiment", "method", "size", "workers"]
            + [f"run_{i}" for i in range(1, 6)]
            + ["mean_s", "peak_mb", "speedup"]
        )
        for r in results:
            writer.writerow(
                [r.experiment, r.method, r.size, r.workers or ""]
                + [f"{value:.6f}" for value in r.runs]
                + [
                    f"{r.mean:.6f}",
                    "" if r.memory is None else f"{r.memory:.3f}",
                    f"{r.speedup:.3f}",
                ]
            )
