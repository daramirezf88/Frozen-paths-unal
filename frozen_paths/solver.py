"""Maximum-weight Hamiltonian path by backtracking."""

from dataclasses import dataclass
from typing import Callable

from frozen_paths.graph import Cell, WeightedGraph

# Called on every explored node; hook for the future step-by-step visualiser
StepCallback = Callable[[list[Cell], int], None]


@dataclass
class Solution:
    path: list[Cell]
    score: int
    explored: int  # nodes visited in the search tree


def solve(graph: WeightedGraph, start: Cell, on_step: StepCallback | None = None) -> Solution | None:
    total = len(graph.vertices)
    max_w = graph.max_weight()

    best_path: list[Cell] = []
    best_score = -1
    explored = 0

    path = [start]
    visited = {start}

    def backtrack(current: Cell, score: int) -> None:
        nonlocal best_path, best_score, explored
        explored += 1
        if on_step:
            on_step(path, score)

        if len(path) == total:
            if score > best_score:
                best_score = score
                best_path = list(path)
            return

        # Bound: even taking max weight on every remaining move we cannot win
        remaining = total - len(path)
        if score + remaining * max_w <= best_score:
            return

        for nxt, w in graph.neighbors(current).items():
            if nxt in visited:
                continue
            path.append(nxt)
            visited.add(nxt)
            backtrack(nxt, score + w)
            path.pop()
            visited.remove(nxt)

    backtrack(start, 0)

    if best_score < 0:
        return None
    return Solution(best_path, best_score, explored)
