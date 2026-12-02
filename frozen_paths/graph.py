"""Weighted undirected graph G = (V, E, w)."""

from dataclasses import dataclass, field

Cell = tuple[int, int]  # (row, col)


@dataclass
class WeightedGraph:
    vertices: set[Cell] = field(default_factory=set)
    # adjacency[u][v] = w(u, v)
    adjacency: dict[Cell, dict[Cell, int]] = field(default_factory=dict)

    def add_vertex(self, v: Cell) -> None:
        self.vertices.add(v)
        self.adjacency.setdefault(v, {})

    def add_edge(self, u: Cell, v: Cell, weight: int) -> None:
        self.adjacency[u][v] = weight
        self.adjacency[v][u] = weight

    def has_edge(self, u: Cell, v: Cell) -> bool:
        return v in self.adjacency.get(u, {})

    def weight(self, u: Cell, v: Cell) -> int:
        return self.adjacency[u][v]

    def neighbors(self, v: Cell) -> dict[Cell, int]:
        return self.adjacency[v]

    def edges(self) -> list[tuple[Cell, Cell, int]]:
        """Each undirected edge once."""
        result = []
        for u, nbrs in self.adjacency.items():
            for v, w in nbrs.items():
                if u < v:
                    result.append((u, v, w))
        return result

    def max_weight(self) -> int:
        weights = [w for _, _, w in self.edges()]
        return max(weights, default=0)
