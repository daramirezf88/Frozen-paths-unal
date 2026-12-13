"""Maximum-weight Hamiltonian path by backtracking."""

from dataclasses import dataclass
from typing import Callable, Generator

from frozen_paths.graph import Cell, WeightedGraph

# Called on every explored node; hook for the future step-by-step visualiser
StepCallback = Callable[[list[Cell], int], None]


def _can_finish(graph: WeightedGraph, current: Cell, visited: set[Cell]) -> bool:
    """Poda: descarta ramas donde ya es imposible visitar todas las celdas.

    1. Todas las celdas libres deben ser alcanzables desde `current`.
    2. Una celda libre con un solo vecino libre solo puede ser el FINAL del
       camino, asi que no puede haber dos de esas.
    """
    free = [v for v in graph.vertices if v not in visited]
    seen = {current}
    stack = [current]
    while stack:
        u = stack.pop()
        for v in graph.adjacency[u]:
            if v not in visited and v not in seen:
                seen.add(v)
                stack.append(v)
    if len(seen) - 1 != len(free):
        return False
    dead_ends = 0
    for v in free:
        degree = sum(1 for u in graph.adjacency[v] if u not in visited or u == current)
        if degree <= 1:
            dead_ends += 1
            if dead_ends > 1:
                return False
    return True


@dataclass
class Solution:
    path: list[Cell]
    score: int
    explored: int  # nodes visited in the search tree


def solve_steps(
    graph: WeightedGraph,
    start: Cell,
    on_step: StepCallback | None = None,
) -> Generator[None, None, Solution | None]:
    """Yield after each explored node so browser callers can keep the UI responsive."""
    total = len(graph.vertices)
    # Cota: cada paso usa una arista distinta, asi que `k` pasos nunca suman mas que
    # las `k` aristas mas pesadas. Es mucho mas ajustada que `k * max_w` cuando
    # solo unas pocas aristas pesan mas que el resto.
    ordered = sorted((w for _, _, w in graph.edges()), reverse=True)
    top_sum = [0]
    for w in ordered:
        top_sum.append(top_sum[-1] + w)

    best_path: list[Cell] = []
    best_score = -1
    explored = 0

    path = [start]
    visited = {start}

    def backtrack(current: Cell, score: int) -> Generator[None, None, None]:
        nonlocal best_path, best_score, explored
        explored += 1
        if on_step:
            on_step(path, score)
        yield None

        if len(path) == total:
            if score > best_score:
                best_score = score
                best_path = list(path)
            return

        remaining = total - len(path)
        if not _can_finish(graph, current, visited):
            return

        # Bound: even taking the heaviest remaining edges we cannot win
        if score + top_sum[min(remaining, len(ordered))] <= best_score:
            return

        for nxt, w in graph.neighbors(current).items():
            if nxt in visited:
                continue
            path.append(nxt)
            visited.add(nxt)
            yield from backtrack(nxt, score + w)
            path.pop()
            visited.remove(nxt)

    yield from backtrack(start, 0)

    if best_score < 0:
        return None
    return Solution(best_path, best_score, explored)


def solve(graph: WeightedGraph, start: Cell, on_step: StepCallback | None = None) -> Solution | None:
    steps = solve_steps(graph, start, on_step)
    while True:
        try:
            next(steps)
        except StopIteration as result:
            return result.value
