# 64-Maze Blitz: Fastest Python Solver Wins

Entry for the make.fun competition of the same name.

`main.py` (Python 3.13, standard library only) reads the maze batch from
the single `/input/<id>.in` file and writes shortest-path answers (one per
line, `-1` if unreachable) to `/output/<id>.out`. With no `/input` file it
reads stdin and writes stdout, for the listing's sample check.

Speed approach, chosen per maze:

- Large mazes use bit-parallel BFS: open cells are one big-int bitmask and
  a whole frontier expands with four shifts and an AND, all in C. If the
  frontier stays tiny (a snake corridor) or the distance grows too long,
  it bails early to plain BFS.
- Small mazes use level-by-level BFS over a wall-padded grid with a
  `bytearray` visited set (walls pre-marked via `bytes.translate`),
  unrolled neighbour checks and early exit on reaching `E`.
- Parsing is a single `bytes.split()`; grid rows are joined once.

`tests/test_solver.py` fuzzes the solver against a plain reference BFS
(314 mazes including 120x120 open/random/snake) and benchmarks worst-case
batches (~250,000 cells solve in roughly 15-20 ms locally).
