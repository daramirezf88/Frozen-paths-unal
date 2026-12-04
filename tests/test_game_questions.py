import pygame

from frozen_paths.game.app import Game
from frozen_paths.game.config import SCALE
from frozen_paths.level import parse_level


def make_game():
    game = Game.__new__(Game)
    game.level = parse_level({
        "grid": ["S.."],
        "questions": [{"cell": [0, 1], "question": "Example?", "bonus": 5}],
    })
    game.path = [game.level.start]
    game.score = 0
    game.answered_questions = set()
    game.active_question = None
    game.best_scores = {}
    game.index = 0
    game.mode = "play"
    return game


def test_question_pauses_moves_and_correct_answer_adds_bonus_once():
    game = make_game()
    game.try_move(0, 1)

    assert game.active_question == (0, 1)
    assert game.score == 1
    game.try_move(0, 1)
    game.handle_key(pygame.K_RIGHT)
    assert game.path == [(0, 0), (0, 1)]
    assert game.score == 1

    game.handle_key(pygame.K_1)
    game.answer_question(True)
    assert game.active_question is None
    assert game.score == 6
    game._activate_question((0, 1))
    assert game.active_question is None
    game.try_move(0, 1)
    assert game.score == 7


def test_correct_popup_button_click_adds_bonus():
    game = make_game()
    game.active_question = (0, 1)
    game.canvas = pygame.Surface((176, 100))
    game.draw_question_popup()
    button = game.question_buttons[0][0]

    game.handle_mouse((button.centerx * SCALE, button.centery * SCALE))

    assert game.active_question is None
    assert game.score == 5


def test_incorrect_answer_does_not_change_score():
    game = make_game()
    game.try_move(0, 1)
    game.answer_question(False)
    assert game.score == 1
    assert game.active_question is None


def test_level_four_is_six_by_six_with_three_questions():
    from pathlib import Path

    from frozen_paths.level import load_level

    level_path = Path(__file__).resolve().parents[1] / "levels" / "level_04.json"
    level = load_level(level_path)
    assert (level.rows, level.cols) == (6, 6)
    assert len(level.questions) == 3
