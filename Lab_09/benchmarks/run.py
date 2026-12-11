"""Повний набір експериментів: python -m benchmarks.run"""

import os
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from benchmarks.framework import Benchmark, Result, print_header, save_csv
from task_manager.analytics import (
    Workload,
    hour_statistics,
    open_workloads,
    risks_bisect,
    risks_sequential,
)
from task_manager.cache import Dashboard, DashboardCache
from task_manager.data import (
    TODAY,
    generate_tasks,
    read_sequential,
    read_threads,
    write_parts,
)
from task_manager.models import TaskStore
from task_manager.parallel import risks_processes, risks_threads
from task_manager.vectorized import hour_statistics_numpy, risks_numpy, to_array

RESULTS = Path(__file__).parent / "results"
RISK_SIZES = (1_000, 10_000, 20_000)
STATISTICS_SIZES = (10_000, 100_000, 300_000)
WORKERS = (1, 2, 4, 8)


def same_values(first: Any, second: Any) -> bool:
    return bool(np.allclose(first, second, rtol=1e-9))


def same_statistics(first: Any, second: Any) -> bool:
    fields = ("count", "average", "minimum", "maximum", "std")
    return all(
        abs(getattr(first, name) - getattr(second, name)) < 1e-6 for name in fields
    )


def risks(workloads: list[Workload]) -> list[Result]:
    print_header("1. CPU-bound: оцінка ризику запізнення")
    results = []
    for size in RISK_SIZES:
        part = workloads[:size]
        bench = Benchmark("risks", size, same=same_values, memory=False)
        bench.add("Sequential", partial(risks_sequential, part), workers=1)
        bench.add("Threads", partial(risks_threads, part, 4), workers=4)
        bench.add("Processes", partial(risks_processes, part, 4), workers=4)
        bench.add("Python bisect", partial(risks_bisect, part))
        bench.add("NumPy + convert", partial(risks_numpy, part))
        bench.add("NumPy array", partial(risks_numpy, to_array(part)))
        results += bench.run()
    return results


def scaling(workloads: list[Workload]) -> list[Result]:
    size = RISK_SIZES[-1]
    part = workloads[:size]
    print_header("2. Кількість workers")
    bench = Benchmark("workers", size, same=same_values, memory=False)
    bench.add("Sequential", partial(risks_sequential, part), workers=1)
    for workers in WORKERS:
        bench.add("Threads", partial(risks_threads, part, workers), workers=workers)
    for workers in WORKERS:
        bench.add("Processes", partial(risks_processes, part, workers), workers=workers)
    return bench.run()


def chunks(workloads: list[Workload]) -> list[Result]:
    size = RISK_SIZES[1]
    part = workloads[:size]
    print_header("3. Вплив chunksize (4 процеси)")
    bench = Benchmark("chunksize", size, same=same_values, memory=False)
    for chunksize in (1, 10, 100, 625, 2_500):
        bench.add(
            f"chunksize={chunksize}",
            partial(risks_processes, part, 4, chunksize),
            workers=4,
        )
    return bench.run()


def statistics(hours: list[int]) -> list[Result]:
    print_header("4. Статистика оцінок у годинах")
    results = []
    for size in STATISTICS_SIZES:
        part = hours[:size]
        bench = Benchmark("statistics", size, same=same_statistics)
        bench.add("Python", partial(hour_statistics, part))
        bench.add("NumPy + convert", partial(hour_statistics_numpy, part))
        bench.add("NumPy array", partial(hour_statistics_numpy, to_array(part)))
        results += bench.run()
    return results


def files(size: int = 100_000) -> list[Result]:
    results = []
    with TemporaryDirectory() as directory:
        paths = write_parts(generate_tasks(size), Path(directory), 8)
        for latency in (0.0, 0.1):
            print_header(
                f"5. I/O-bound: 8 CSV-файлів, затримка {latency * 1000:.0f} мс"
            )
            name = f"files_{latency * 1000:.0f}ms"
            bench = Benchmark(name, size, same=lambda a, b: a == b, memory=False)
            bench.add("Sequential", partial(read_sequential, paths, latency), workers=1)
            bench.add("Threads", partial(read_threads, paths, latency, 8), workers=8)
            results += bench.run()
    return results


def caching(size: int = 300_000) -> list[Result]:
    print_header("6. Caching статистики dashboard")
    cache = DashboardCache(TaskStore(generate_tasks(size)))

    def cold() -> Dashboard:
        cache.clear()
        return cache.get(TODAY)

    bench = Benchmark("cache", size, same=lambda a, b: a == b, memory=False)
    bench.add("Cold", cold)  # залишає результат у кеші для наступного методу
    bench.add("Warm", lambda: cache.get(TODAY))
    return bench.run()


def plot(results: list[Result]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    size = RISK_SIZES[-1]
    bars = [r for r in results if r.experiment == "risks" and r.size == size]
    figure, axis = plt.subplots(figsize=(7, 3.2))
    axis.barh([r.method for r in bars], [r.mean for r in bars], color="#2a78d6")
    axis.set_xscale("log")
    axis.set_xlabel("Середній час, с (логарифмічна шкала)")
    axis.set_title(f"Оцінка ризику запізнення, {size} завдань")
    axis.invert_yaxis()
    for index, r in enumerate(bars):
        axis.text(r.mean * 1.1, index, f"{r.mean:.4f}", va="center", fontsize=9)
    axis.margins(x=0.25)
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(RESULTS / "execution_time.png", dpi=150)

    figure, axis = plt.subplots(figsize=(7, 3.4))
    for method, color in (("Processes", "#2a78d6"), ("Threads", "#eb6834")):
        rows = [r for r in results if r.experiment == "workers" and r.method == method]
        axis.plot(
            [str(r.workers) for r in rows],
            [r.speedup for r in rows],
            marker="o",
            linewidth=2,
            color=color,
            label=method,
        )
    axis.axhline(1, color="#888888", linewidth=1, linestyle="--")
    axis.set_xlabel("Workers")
    axis.set_ylabel("Speedup")
    axis.set_title(f"Прискорення залежно від кількості workers, {size} завдань")
    axis.set_ylim(bottom=0)
    axis.legend(frameon=False)
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(RESULTS / "speedup.png", dpi=150)


def main() -> None:
    print(f"CPU count: {os.cpu_count()}")
    tasks = generate_tasks(STATISTICS_SIZES[-1])
    workloads = open_workloads(tasks, TODAY)
    results = (
        risks(workloads)
        + scaling(workloads)
        + chunks(workloads)
        + statistics([task.hours for task in tasks])
        + files()
        + caching()
    )
    save_csv(results, RESULTS / "benchmark_results.csv")
    plot(results)
    print(f"\nУсі результати збіглися з baseline. Збережено: {RESULTS.name}/")


if __name__ == "__main__":
    main()
