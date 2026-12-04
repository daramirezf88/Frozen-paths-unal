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


def test_question_is_attached_to_an_open_cell():
    level = parse_level({
        "grid": ["S."],
        "questions": [{"cell": [0, 1], "question": "Example?", "bonus": 5}],
    })
    assert level.questions[(0, 1)].prompt == "Example?"
    assert level.questions[(0, 1)].bonus == 5


@pytest.mark.parametrize("question", [
    {"cell": [0, 1], "question": "", "bonus": 5},
    {"cell": [0, 1], "question": "Example?", "bonus": -1},
    {"cell": [0, 2], "question": "Example?", "bonus": 5},
])
def test_invalid_question_data_fails(question):
    with pytest.raises(ValueError):
        parse_level({"grid": ["S."], "questions": [question]})
