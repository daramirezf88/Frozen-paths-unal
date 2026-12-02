from frozen_paths.level import list_levels, load_level, parse_level
from frozen_paths.solver import solve


def is_valid_path(graph, path):
    if len(path) != len(graph.vertices) or len(set(path)) != len(path):
        return False
    for u, v in zip(path, path[1:]):
        if not graph.has_edge(u, v):
            return False
    return True


def test_picks_heavier_route():
    # From S, going right first uses the weight-5 edge
    level = parse_level({
        "grid": ["S.", ".."],
        "weights": [{"a": [0, 0], "b": [0, 1], "w": 5}],
    })
    solution = solve(level.graph, level.start)
    assert solution.path[1] == (0, 1)
    assert solution.score == 7


def test_no_solution_returns_none():
    level = parse_level({"grid": [".S.", "...", "..."]})
    assert solve(level.graph, level.start) is None


def test_bundled_levels_are_solvable():
    for path in list_levels("levels"):
        level = load_level(path)
        solution = solve(level.graph, level.start)
        assert solution is not None, path.name
        assert is_valid_path(level.graph, solution.path)
