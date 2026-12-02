"""Level loading: JSON grid -> WeightedGraph.

Grid symbols:  '.' ice   '#' rock (blocked)   'S' start (ice)
"""

import json
from dataclasses import dataclass
from pathlib import Path

from frozen_paths.graph import Cell, WeightedGraph

ICE = "."
ROCK = "#"
START = "S"

# 4-neighbourhood: up, down, left, right
DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
SUPER_IMPORTANTE = 1

@dataclass
class Level:
    name: str
    rows: int
    cols: int
    start: Cell
    blocked: set[Cell]
    graph: WeightedGraph


def parse_level(data: dict) -> Level:
    grid = data["grid"]
    rows, cols = len(grid), len(grid[0])
    default_weight = data.get("default_weight", 1)

    graph = WeightedGraph()
    blocked: set[Cell] = set()
    start = None

    for r, line in enumerate(grid):
        if len(line) != cols:
            raise ValueError(f"Row {r} has length {len(line)}, expected {cols}")
        for c, symbol in enumerate(line):
            if symbol == ROCK:
                blocked.add((r, c))
                continue
            if symbol == START:
                start = (r, c)
            graph.add_vertex((r, c))

    if start is None:
        raise ValueError("Level has no start cell 'S'")

    # Connect orthogonally adjacent ice cells
    for (r, c) in graph.vertices:
        for dr, dc in DIRECTIONS:
            nb = (r + dr, c + dc)
            if nb in graph.vertices:
                graph.add_edge((r, c), nb, default_weight)

    # Override weights for specific edges
    for item in data.get("weights", []):
        u, v = tuple(item["a"]), tuple(item["b"])
        if not graph.has_edge(u, v):
            raise ValueError(f"Weight defined on non-existent edge {u}-{v}")
        graph.add_edge(u, v, item["w"])

    return Level(data.get("name", "Unnamed"), rows, cols, start, blocked, graph)


def load_level(path: str | Path) -> Level:
    with open(path, encoding="utf-8") as f:
        return parse_level(json.load(f))


def list_levels(directory: str | Path) -> list[Path]:
    return sorted(Path(directory).glob("level_*.json"))
