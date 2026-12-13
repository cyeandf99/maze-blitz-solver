#!/usr/bin/env python3
"""Correctness fuzz vs a plain reference BFS + timing benchmarks."""
import random
import subprocess
import sys
import time
from collections import deque

sys.path.insert(0, "..")
from main import solve


def reference(mazes):
    out = []
    for rows in mazes:
        R, C = len(rows), len(rows[0])
        s = e = None
        for r in range(R):
            for c in range(C):
                if rows[r][c] == "S":
                    s = (r, c)
                elif rows[r][c] == "E":
                    e = (r, c)
        dist = {s: 0}
        q = deque([s])
        while q:
            r, c = q.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < R and 0 <= nc < C and rows[nr][nc] != "#" \
                        and (nr, nc) not in dist:
                    dist[nr, nc] = dist[r, c] + 1
                    q.append((nr, nc))
        out.append(str(dist.get(e, -1)))
    return out


def encode(mazes):
    parts = [str(len(mazes))]
    for rows in mazes:
        parts.append(f"{len(rows)} {len(rows[0])}")
        parts.extend(rows)
    return ("\n".join(parts) + "\n").encode()


def random_maze(rng, R, C, wall_p):
    while True:
        grid = [["#" if rng.random() < wall_p else "." for _ in range(C)]
                for _ in range(R)]
        cells = [(r, c) for r in range(R) for c in range(C)]
        (sr, sc), (er, ec) = rng.sample(cells, 2)
        grid[sr][sc] = "S"
        grid[er][ec] = "E"
        return ["".join(row) for row in grid]


def snake(R, C):
    grid = [["#"] * C for _ in range(R)]
    for r in range(0, R, 2):
        grid[r] = ["."] * C
    for r in range(1, R - 1, 2):
        grid[r][C - 1 if (r // 2) % 2 == 0 else 0] = "."
    grid[0][0] = "S"
    grid[R - 2 if R % 2 == 0 else R - 1][0 if (R // 2) % 2 else C - 1] = "E"
    return ["".join(row) for row in grid]


def main():
    rng = random.Random(20261213)
    # fuzz: many small + several large (bit-parallel path + fallback path)
    mazes = []
    for _ in range(300):
        mazes.append(random_maze(rng, rng.randint(2, 30), rng.randint(2, 30),
                                 rng.choice([0.0, 0.2, 0.35, 0.5])))
    for _ in range(12):
        mazes.append(random_maze(rng, 120, 120, rng.choice([0.0, 0.25, 0.4])))
    mazes.append(snake(120, 120))
    mazes.append(snake(119, 120))
    for chunk_start in range(0, len(mazes), 64):
        chunk = mazes[chunk_start:chunk_start + 64]
        got = solve(encode(chunk)).decode().split()
        want = reference(chunk)
        assert got == want, (chunk_start, got, want)
    print(f"fuzz OK: {len(mazes)} mazes match reference")

    def bench(name, mazes, reps=5):
        data = encode(mazes)
        best = min(_time(data) for _ in range(reps))
        print(f"{name}: {best * 1000:.1f} ms (best of {reps}, "
              f"{sum(len(m) * len(m[0]) for m in mazes)} cells)")

    def _time(data):
        t0 = time.perf_counter()
        solve(data)
        return time.perf_counter() - t0

    bench("open 120x120", [random_maze(rng, 120, 120, 0.0)])
    bench("random 120x120 p=.3", [random_maze(rng, 120, 120, 0.3)])
    bench("snake 120x120", [snake(120, 120)])
    bench("17x open 120x120 (~250k cells)",
          [random_maze(rng, 120, 120, 0.0) for _ in range(17)])
    bench("64x random 62x62 (~250k cells)",
          [random_maze(rng, 62, 62, 0.3) for _ in range(64)])

    # end-to-end subprocess timing incl. interpreter start, worst-ish batch
    data = encode([random_maze(rng, 120, 120, 0.3) for _ in range(17)])
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-P", "-s", "../main.py"],
                       input=data, capture_output=True, check=True)
        times.append(time.perf_counter() - t0)
    print(f"subprocess 17x120x120 random: {min(times) * 1000:.1f} ms best")


if __name__ == "__main__":
    main()
