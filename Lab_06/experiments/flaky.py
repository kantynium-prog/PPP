"""Експеримент 5: нестабільна та детермінована перевірки."""

import random


def pick_task(titles: list[str], rng: random.Random) -> str:
    return rng.choice(titles)


def count_failures(runs: int, *, seeded: bool) -> int:
    titles = ["Написати тести", "Оформити README"]
    failures = 0
    for _ in range(runs):
        rng = random.Random(0) if seeded else random.Random()
        failures += pick_task(titles, rng) != "Оформити README"
    return failures


if __name__ == "__main__":
    print(f"Без seed: {count_failures(1000, seeded=False)} збоїв із 1000")
    print(f"Із seed:  {count_failures(1000, seeded=True)} збоїв із 1000")
