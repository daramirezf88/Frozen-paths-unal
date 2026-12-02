from frozen_paths.analysis import bipartition, hamiltonian_path_feasible
from frozen_paths.level import parse_level


def test_grid_is_bipartite():
    level = parse_level({"grid": ["S..", "..."]})
    part_a, part_b = bipartition(level.graph)
    assert len(part_a) == len(part_b) == 3


def test_parity_rejects_wrong_start():
    # 3x3: corners/centre side has 5 cells, the other 4. Starting on the 4-side is impossible.
    level = parse_level({"grid": [".S.", "...", "..."]})
    feasible, _ = hamiltonian_path_feasible(level.graph, level.start)
    assert not feasible


def test_disconnected_is_rejected():
    level = parse_level({"grid": ["S#."]})
    feasible, _ = hamiltonian_path_feasible(level.graph, level.start)
    assert not feasible
