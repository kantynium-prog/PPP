"""Векторизовані реалізації на NumPy."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from task_manager.analytics import FACTORS, SCENARIOS, HourStatistics, Workload

IntArray = NDArray[np.int32]


def to_array(values: Sequence[int] | Sequence[Workload]) -> IntArray:
    return np.asarray(values, dtype=np.int32)


def hour_statistics_numpy(hours: Sequence[int] | IntArray) -> HourStatistics:
    array = np.asarray(hours, dtype=np.int32)
    if array.size == 0:
        raise ValueError("Завдань немає")
    return HourStatistics(
        count=int(array.size),
        average=float(np.mean(array)),
        minimum=int(np.min(array)),
        maximum=int(np.max(array)),
        std=float(np.std(array)),
    )


def risks_numpy(workloads: Sequence[Workload] | IntArray) -> NDArray[np.float64]:
    """Двійковий пошук одразу для всього масиву завдань."""
    array = np.asarray(workloads, dtype=np.int32)
    limits = array[:, 1] / array[:, 0]
    positions = np.searchsorted(np.sort(FACTORS), limits, side="right")
    result: NDArray[np.float64] = (SCENARIOS - positions) / SCENARIOS
    return result
