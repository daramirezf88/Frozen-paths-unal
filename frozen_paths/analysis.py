"""Structural checks: connectivity and bipartite parity (necessary conditions)."""

from collections import deque

from frozen_paths.graph import Cell, WeightedGraph


def is_connected(graph: WeightedGraph, start: Cell) -> bool:
    seen = {start}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in graph.neighbors(u):
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return len(seen) == len(graph.vertices)


def bipartition(graph: WeightedGraph) -> tuple[set[Cell], set[Cell]] | None:
    """2-colouring by BFS. Returns (A, B) or None if the graph is not bipartite."""
    color: dict[Cell, int] = {}
    for source in graph.vertices:
        if source in color:
            continue
        color[source] = 0
        queue = deque([source])
        while queue:
            u = queue.popleft()
            for v in graph.neighbors(u):
                if v not in color:
                    color[v] = 1 - color[u]
                    queue.append(v)
                elif color[v] == color[u]:
                    return None

    part_a = {v for v, k in color.items() if k == 0}
    part_b = {v for v, k in color.items() if k == 1}
    return part_a, part_b


def hamiltonian_path_feasible(graph: WeightedGraph, start: Cell) -> tuple[bool, str]:
    """Necessary (not sufficient) conditions for a Hamiltonian path from `start`.

    In a bipartite graph the path alternates sides, so starting in side P
    requires |P| == |Q| or |P| == |Q| + 1.
    """
    if not is_connected(graph, start):
        return False, "Graph is not connected"

    parts = bipartition(graph)
    if parts is None:
        return True, "Not bipartite: parity check does not apply"

    part_a, part_b = parts
    own, other = (part_a, part_b) if start in part_a else (part_b, part_a)
    if len(own) == len(other) or len(own) == len(other) + 1:
        return True, f"Parity OK ({len(own)} vs {len(other)})"
    return False, f"Parity fails ({len(own)} vs {len(other)})"
