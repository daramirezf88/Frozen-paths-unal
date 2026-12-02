import pytest

from frozen_paths.level import parse_level


def test_parse_builds_grid_graph():
    level = parse_level({"grid": ["S.", "#."]})
    assert level.start == (0, 0)
    assert level.blocked == {(1, 0)}
    assert level.graph.vertices == {(0, 0), (0, 1), (1, 1)}
    assert not level.graph.has_edge((0, 0), (1, 0))


def test_custom_weight_applied_both_ways():
    level = parse_level({"grid": ["S."], "weights": [{"a": [0, 0], "b": [0, 1], "w": 7}]})
    assert level.graph.weight((0, 1), (0, 0)) == 7


def test_weight_on_missing_edge_fails():
    with pytest.raises(ValueError):
        parse_level({"grid": ["S#."], "weights": [{"a": [0, 0], "b": [0, 2], "w": 2}]})
