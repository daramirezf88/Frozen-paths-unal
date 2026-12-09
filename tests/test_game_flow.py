from pathlib import Path

import pygame
import pytest

from frozen_paths.game.config import SCALE
from frozen_paths.game.app import Game
from frozen_paths.level import list_levels

LEVELS_DIR = Path(__file__).resolve().parents[1] / "levels"


@pytest.fixture
def game(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame.init()
    instance = Game(list_levels(LEVELS_DIR), start_index=0)
    yield instance
    pygame.quit()


def test_tutorial_popups_pause_movement_until_dismissed(game):
    original_path = list(game.path)

    game.handle_key(pygame.K_RIGHT)
    assert game.path == original_path

    for _ in game.tutorial_pages:
        game.handle_key(pygame.K_RETURN)
    assert game.tutorial_page is None


def test_splash_start_button_opens_the_level_menu(game):
    game.open_splash()
    center = game.splash_button.center

    game.handle_mouse((center[0] * SCALE, center[1] * SCALE))

    assert game.mode == "menu"


def test_correct_iceberg_answer_breaks_the_group_and_advances(game):
    game.load(1)
    game.tutorial_page = None
    game.path = [(0, 0), (1, 0), (1, 1)]
    game.try_move(0, 1)

    target, group, question = game.pending
    game.answer_iceberg(pygame.K_v if question.answer else pygame.K_f)

    assert group <= game.broken
    assert game.path[-1] == target


def test_final_level_completion_displays_congratulations_and_returns_to_menu(game):
    game.load(2)
    vertices = list(game.level.graph.vertices)
    target = next(
        cell for cell in vertices
        if any(neighbor != cell for neighbor in game.level.graph.neighbors(cell))
    )
    previous = next(iter(game.level.graph.neighbors(target)))
    game.path = [cell for cell in vertices if cell not in (target, previous)] + [previous]

    game._advance(target)

    assert game.mode == "ending"
    assert game.handle_key(pygame.K_RETURN)
    assert game.mode == "menu"
