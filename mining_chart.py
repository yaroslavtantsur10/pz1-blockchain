
import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


INPUT_FILE = Path("data/mining_benchmark.csv")
OUTPUT_FILE = Path("data/mining_benchmark.png")


def create_chart():
    measurements = defaultdict(list)

    # Читаем результаты 40 измерений.
    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            difficulty = int(row["difficulty"])
            elapsed = float(row["time_seconds"])

            measurements[difficulty].append(elapsed)

    difficulties = sorted(measurements)

    averages = [
        statistics.mean(measurements[d])
        for d in difficulties
    ]

    minimums = [
        min(measurements[d])
        for d in difficulties
    ]

    maximums = [
        max(measurements[d])
        for d in difficulties
    ]

    # Создаём график.
    fig, ax = plt.subplots(figsize=(10, 6))

    # Показываем все отдельные измерения.
    for difficulty in difficulties:
        times = measurements[difficulty]

        ax.scatter(
            [difficulty] * len(times),
            times,
            alpha=0.55,
            s=35,
            label="Individual measurements"
            if difficulty == difficulties[0]
            else None
        )

    # Показываем среднее и диапазон min-max.
    lower_errors = [
        avg - minimum
        for avg, minimum in zip(averages, minimums)
    ]

    upper_errors = [
        maximum - avg
        for avg, maximum in zip(averages, maximums)
    ]

    ax.errorbar(
        difficulties,
        averages,
        yerr=[lower_errors, upper_errors],
        fmt="o-",
        linewidth=2,
        markersize=8,
        capsize=6,
        label="Mean and min-max range"
    )

    # Логарифмическая шкала времени.
    ax.set_yscale("log")

    ax.set_xticks(difficulties)

    ax.set_title(
        "Proof-of-Work Mining Benchmark",
        fontsize=15
    )

    ax.set_xlabel("Difficulty")
    ax.set_ylabel("Mining time (seconds, log scale)")

    ax.grid(
        True,
        which="both",
        linestyle="--",
        alpha=0.35
    )

    ax.legend()

    fig.tight_layout()

    # Сохраняем изображение.
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.savefig(
        OUTPUT_FILE,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Chart created successfully!")
    print(f"Saved to: {OUTPUT_FILE}")
    print(f"Difficulty levels: {len(difficulties)}")
    print(
        "Total measurements:",
        sum(len(v) for v in measurements.values())
    )


if __name__ == "__main__":
    create_chart()
