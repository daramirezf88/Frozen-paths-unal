"""Level loading: JSON grid -> WeightedGraph.

Grid symbols:  '.' ice   '#' rock (blocked)   '~' water (blocked, shapes the board)   'S' start (ice)
               '?' iceberg piece (ice blocked until a logic question is answered;
               adjacent '?' cells form ONE iceberg)
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from frozen_paths.graph import Cell, WeightedGraph

ICE = "."
ROCK = "#"
WATER = "~"  # agua: como la roca no es vertice, pero se dibuja distinto para dar forma al tablero
START = "S"
ICEBERG = "?"  # pedazo de iceberg: bloquea la celda hasta responder una pregunta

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
    # Cada iceberg es un grupo de celdas '?' adyacentes; una respuesta correcta lo rompe entero
    icebergs: list[frozenset[Cell]] = field(default_factory=list)
    iceberg_of: dict[Cell, frozenset[Cell]] = field(default_factory=dict)
    tutorial: bool = False  # niveles de practica: se numeran aparte (Tutorial 1, 2...)
    water: set[Cell] = field(default_factory=set)  # subconjunto de `blocked` que se dibuja como agua


def _group_icebergs(cells: set[Cell]) -> list[frozenset[Cell]]:
    """Agrupa las celdas '?' en componentes conexas (vecindad de 4)."""
    groups: list[frozenset[Cell]] = []
    seen: set[Cell] = set()
    for origin in sorted(cells):
        if origin in seen:
            continue
        group, stack = set(), [origin]
        while stack:
            r, c = stack.pop()
            if (r, c) in group:
                continue
            group.add((r, c))
            stack.extend(nb for dr, dc in DIRECTIONS if (nb := (r + dr, c + dc)) in cells)
        seen |= group
        groups.append(frozenset(group))
    return groups


def parse_level(data: dict) -> Level:
    grid = data["grid"]
    rows, cols = len(grid), len(grid[0])
    default_weight = data.get("default_weight", 1)

    graph = WeightedGraph()
    blocked: set[Cell] = set()
    water: set[Cell] = set()
    berg_cells: set[Cell] = set()
    start = None

    for r, line in enumerate(grid):
        if len(line) != cols:
            raise ValueError(f"Row {r} has length {len(line)}, expected {cols}")
        for c, symbol in enumerate(line):
            if symbol in (ROCK, WATER):
                blocked.add((r, c))
                if symbol == WATER:
                    water.add((r, c))
                continue
            if symbol == START:
                start = (r, c)
            elif symbol == ICEBERG:
                berg_cells.add((r, c))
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

    icebergs = _group_icebergs(berg_cells)
    iceberg_of = {cell: group for group in icebergs for cell in group}
    return Level(data.get("name", "Unnamed"), rows, cols, start, blocked, graph, icebergs, iceberg_of,
                 bool(data.get("tutorial", False)), water)


def load_level(path: str | Path) -> Level:
    with open(path, encoding="utf-8") as f:
        return parse_level(json.load(f))


def level_labels(levels: list[Level]) -> list[str]:
    """Etiquetas del menu: 'Tutorial 1', 'Tutorial 2', 'Nivel 1', ... (cada tipo cuenta aparte)."""
    labels, tutorials, regular = [], 0, 0
    for level in levels:
        if level.tutorial:
            tutorials += 1
            labels.append(f"Tutorial {tutorials}")
        else:
            regular += 1
            labels.append(f"Nivel {regular}")
    return labels


def list_levels(directory: str | Path) -> list[Path]:
    return sorted(Path(directory).glob("level_*.json"))
