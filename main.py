#!/usr/bin/env python3
"""64-Maze Blitz: fastest Python solver.

Reads the batch from the single file in /input and writes answers to
/output/<id>.out; with no /input file, reads stdin and writes stdout
(the listing's sample check).

Algorithm, chosen per maze by size:
  * Large mazes: bit-parallel BFS. The open cells are one big-int bitmask
    and a whole BFS frontier expands with four shifts and an AND, all in C.
    If the distance turns out huge (a snake corridor, where frontiers stay
    tiny and bit-parallel steps stop paying), it bails to plain BFS after a
    bounded number of steps.
  * Small mazes: level-by-level BFS over a wall-padded grid with a
    bytearray visited set (walls pre-marked via bytes.translate), frontier
    lists, unrolled neighbour checks and early exit on reaching E.

Parsing is one bytes.split(): numbers and grid rows are all tokens.
"""
import os
import sys

# translate table: '#' -> 1 (blocked/visited), everything else -> 0
_BLOCKED = bytes(1 if i == 35 else 0 for i in range(256))
# translate table: '#' -> '0', everything else -> '1' (for int(..., 2))
_BITS = bytes(48 if i == 35 else 49 for i in range(256))


def _bfs(grid, width, start, goal):
    """Level BFS on a wall-padded grid. Returns distance or -1."""
    vis = bytearray(grid.translate(_BLOCKED))
    vis[start] = 1
    frontier = [start]
    dist = 0
    append = None
    while frontier:
        dist += 1
        nxt = []
        append = nxt.append
        for node in frontier:
            nb = node - 1
            if not vis[nb]:
                if nb == goal:
                    return dist
                vis[nb] = 1
                append(nb)
            nb = node + 1
            if not vis[nb]:
                if nb == goal:
                    return dist
                vis[nb] = 1
                append(nb)
            nb = node - width
            if not vis[nb]:
                if nb == goal:
                    return dist
                vis[nb] = 1
                append(nb)
            nb = node + width
            if not vis[nb]:
                if nb == goal:
                    return dist
                vis[nb] = 1
                append(nb)
        frontier = nxt
    return -1


def _bit_bfs(grid, width, start, goal, open_cells):
    """Bit-parallel BFS. Returns distance, -1, or None to fall back."""
    n = len(grid)
    remaining = int(grid.translate(_BITS), 2)
    frontier = 1 << (n - 1 - start)
    goal_bit = 1 << (n - 1 - goal)
    remaining ^= frontier
    # Bail out if this is a long snake: plain BFS visits each cell once,
    # so cap bit-parallel steps well below the cell count.
    cap = open_cells // 32 + 48
    # A bit-parallel step costs O(cells) word ops; it only beats plain BFS
    # while the frontier carries enough cells per step.
    min_frontier = max(8, n // 1000)
    dist = 0
    w = width
    while frontier:
        dist += 1
        if dist > cap:
            return None
        if dist == 16 and frontier.bit_count() < min_frontier:
            return None
        frontier = ((frontier << 1) | (frontier >> 1) |
                    (frontier << w) | (frontier >> w)) & remaining
        if frontier & goal_bit:
            return dist
        remaining ^= frontier
    return -1


def solve(data):
    tokens = data.split()
    if not tokens:
        return b""
    t = int(tokens[0])
    answers = []
    i = 1
    for _ in range(t):
        rows = int(tokens[i])
        cols = int(tokens[i + 1])
        i += 2
        width = cols + 2
        wall_row = b"#" * width
        parts = [wall_row]
        append = parts.append
        for r in range(rows):
            append(b"#" + tokens[i + r] + b"#")
        append(wall_row)
        i += rows
        grid = b"".join(parts)
        start = grid.find(b"S")
        goal = grid.find(b"E")
        if rows * cols >= 2500:
            open_cells = len(grid) - grid.count(35)
            ans = _bit_bfs(grid, width, start, goal, open_cells)
            if ans is None:
                ans = _bfs(grid, width, start, goal)
        else:
            ans = _bfs(grid, width, start, goal)
        answers.append(str(ans))
    return ("\n".join(answers) + "\n").encode()


def main():
    in_dir = "/input"
    name = None
    try:
        for entry in os.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        out = solve(data)
        os.makedirs("/output", exist_ok=True)
        with open(os.path.join("/output", name[:-3] + ".out"), "wb") as fh:
            fh.write(out)
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
