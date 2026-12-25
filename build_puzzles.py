
import csv
import io
import json
import random
import heapq
import os
import zstandard

SOURCE = "lichess_db_puzzle.csv.zst"
OUTPUT = "puzzles"

LEVELS = {
    "beginner": (600, 999),
    "easy": (1000, 1399),
    "intermediate": (1400, 1799),
    "advanced": (1800, 2199),
    "expert": (2200, 4000),
}

TARGET = 300
pools = {name: [] for name in LEVELS}

print("Reading Lichess puzzle database...")

with open(SOURCE, "rb") as compressed:
    reader = zstandard.ZstdDecompressor().stream_reader(compressed)

    with io.TextIOWrapper(reader, encoding="utf-8", newline="") as text_file:
        rows = csv.DictReader(text_file)

        for row in rows:
            rating = int(row["Rating"])

            for name, (low, high) in LEVELS.items():
                if not low <= rating <= high:
                    continue

                if int(row["Popularity"]) < 70:
                    break

                moves = row["Moves"].split()

                if len(moves) < 2:
                    break

                score = (
                    int(row["Popularity"]) * 100000
                    + min(int(row["NbPlays"]), 99999)
                )

                puzzle = {
                    "id": row["PuzzleId"],
                    "fen": row["FEN"],
                    "moves": moves,
                    "rating": rating,
                    "themes": row["Themes"].split(),
                    "gameUrl": row["GameUrl"]
                }

                item = (score, row["PuzzleId"], puzzle)

                if len(pools[name]) < TARGET:
                    heapq.heappush(pools[name], item)
                elif score > pools[name][0][0]:
                    heapq.heapreplace(pools[name], item)

                break

os.makedirs(OUTPUT, exist_ok=True)

for name, pool in pools.items():
    if len(pool) < TARGET:
        raise RuntimeError(
            f"{name} only has {len(pool)} qualifying puzzles. "
            "Check the database or adjust the popularity filter."
        )

    puzzles = [item[2] for item in pool]

    random.Random(251975 + len(name)).shuffle(puzzles)

    path = os.path.join(OUTPUT, name + ".json")

    with open(path, "w", encoding="utf-8") as output:
        json.dump(puzzles, output, separators=(",", ":"))

    print(f"Created {path}: {len(puzzles)} puzzles")

print("Finished! 1,500 puzzles generated.")
