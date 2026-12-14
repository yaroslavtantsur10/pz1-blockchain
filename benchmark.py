
import csv
import statistics
import time
from pathlib import Path

from blockchain.block import Block


# Четыре уровня сложности.
DIFFICULTIES = [1, 2, 3, 4]

# Количество измерений для каждого уровня.
REPEATS = 10

# Файл для сохранения результатов.
OUTPUT_FILE = Path("data/mining_benchmark.csv")


def benchmark():
    # Создаём папку data, если её ещё нет.
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    results = []

    print("Mining benchmark started")
    print("-" * 45)

    # Проверяем четыре уровня сложности.
    for difficulty in DIFFICULTIES:
        times = []

        print(f"\nDifficulty: {difficulty}")

        # Десять независимых попыток.
        for attempt in range(1, REPEATS + 1):

            # Уникальный previous_hash для каждой попытки.
            # Это делает данные каждого блока различными.
            unique_previous_hash = (
                f"{difficulty:02x}{attempt:062x}"
            )

            # Создаём новый блок.
            block = Block(
                index=1,
                previous_hash=unique_previous_hash,
                transactions=[],
                difficulty=difficulty,
                miner_address="a" * 64,
                reward="50"
            )

            # Засекаем время начала майнинга.
            start = time.perf_counter()

            # Выполняем Proof-of-Work.
            block.mine()

            # Вычисляем затраченное время.
            elapsed = time.perf_counter() - start

            times.append(elapsed)

            # Сохраняем результат попытки.
            results.append({
                "difficulty": difficulty,
                "attempt": attempt,
                "time_seconds": elapsed,
                "nonce": block.nonce,
                "hash": block.calculate_hash()
            })

            print(
                f"  Attempt {attempt:2d}: "
                f"{elapsed:.6f} seconds"
            )

        # Статистика по текущей сложности.
        average_time = statistics.mean(times)
        median_time = statistics.median(times)
        min_time = min(times)
        max_time = max(times)
        std_dev = statistics.stdev(times)

        print(f"Average: {average_time:.6f} s")
        print(f"Median:  {median_time:.6f} s")
        print(f"Minimum: {min_time:.6f} s")
        print(f"Maximum: {max_time:.6f} s")
        print(f"Std dev: {std_dev:.6f} s")

    # Сохраняем все 40 измерений в CSV.
    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "difficulty",
                "attempt",
                "time_seconds",
                "nonce",
                "hash"
            ]
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n" + "-" * 45)
    print(f"Measurements saved to: {OUTPUT_FILE}")
    print(f"Total measurements: {len(results)}")
    print("Benchmark completed successfully!")


if __name__ == "__main__":
    benchmark()
