from pathlib import Path

import pytest

from frozen_paths.analysis import hamiltonian_path_feasible
from frozen_paths.level import level_labels, list_levels, load_level, parse_level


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


def test_icebergs_are_vertices_and_adjacent_ones_group():
    level = parse_level({"grid": ["S??", "?.?"]})
    assert level.icebergs == [frozenset({(0, 1), (0, 2), (1, 2)}), frozenset({(1, 0)})]
    assert level.iceberg_of[(1, 2)] == level.iceberg_of[(0, 1)]
    assert level.iceberg_of[(1, 0)] != level.iceberg_of[(0, 1)]
    assert (0, 1) in level.graph.vertices
    assert level.graph.has_edge((0, 0), (0, 1))


def test_tutorial_levels_are_numbered_separately():
    tut = parse_level({"grid": ["S.."], "tutorial": True})
    normal = parse_level({"grid": ["S.."]})
    assert tut.tutorial and not normal.tutorial
    assert level_labels([tut, tut, normal, normal]) == ["Tutorial 1", "Tutorial 2", "Nivel 1", "Nivel 2"]


def test_shipped_levels_have_two_tutorials_and_pass_feasibility_checks():
    levels_dir = Path(__file__).resolve().parents[1] / "levels"
    levels = [load_level(path) for path in list_levels(levels_dir)]

    assert len(levels) == 5
    assert [level.tutorial for level in levels] == [True, True, False, False, False]
    assert all(hamiltonian_path_feasible(level.graph, level.start)[0] for level in levels)


def test_water_blocks_cells_like_rock_but_is_remembered_for_drawing():
    level = parse_level({"grid": ["S.~", "#.."]})
    assert level.water == {(0, 2)}
    assert level.blocked == {(0, 2), (1, 0)}
    assert (0, 2) not in level.graph.vertices
