"""Level loading: JSON grid -> WeightedGraph.

Grid symbols:  '.' ice   '#' rock (blocked)   'S' start (ice)
"""

import json
from dataclasses import dataclass, field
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
    questions: dict[Cell, "InteractiveQuestion"] = field(default_factory=dict)


@dataclass(frozen=True)
class InteractiveQuestion:
    prompt: str
    bonus: int


def parse_level(data: dict) -> Level:
    grid = data["grid"]
    rows, cols = len(grid), len(grid[0])
    default_weight = data.get("default_weight", 1)

    graph = WeightedGraph()
    blocked: set[Cell] = set()
    start = None
    questions: dict[Cell, InteractiveQuestion] = {}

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

    for item in data.get("questions", []):
        cell = tuple(item["cell"])
        if cell not in graph.vertices:
            raise ValueError(f"Question defined on non-existent ice cell {cell}")
        if cell in questions:
            raise ValueError(f"Multiple questions defined for cell {cell}")
        prompt = item.get("question", "")
        bonus = item.get("bonus", 0)
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"Question at {cell} must have non-empty text")
        if not isinstance(bonus, int) or isinstance(bonus, bool) or bonus < 0:
            raise ValueError(f"Question bonus at {cell} must be a non-negative integer")
        questions[cell] = InteractiveQuestion(prompt.strip(), bonus)

    return Level(data.get("name", "Unnamed"), rows, cols, start, blocked, graph, questions)


def load_level(path: str | Path) -> Level:
    with open(path, encoding="utf-8") as f:
        return parse_level(json.load(f))


def list_levels(directory: str | Path) -> list[Path]:
    return sorted(Path(directory).glob("level_*.json"))
