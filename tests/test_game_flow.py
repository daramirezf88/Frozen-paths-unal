import asyncio
from pathlib import Path

import pygame
import pytest

from frozen_paths.game.config import SCALE
from frozen_paths.game import audio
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


def test_intro_can_be_skipped_to_the_title_screen(game):
    game.open_intro()

    game.handle_key(pygame.K_SPACE)

    assert game.mode == "splash"


def test_start_button_goes_straight_to_the_first_tutorial(game):
    game.open_splash()
    center = game.splash_button.center

    game.handle_mouse((center[0] * SCALE, center[1] * SCALE))

    assert game.mode == "play"
    assert game.index == 0
    assert game.tutorial_page == 0


def test_every_screen_draws_without_errors(game):
    game.open_intro()
    game.draw()
    game.open_splash()
    game.draw()
    game.load(1)
    game.draw()
    game.tutorial_page = None
    game.path = [(0, 0), (1, 0), (1, 1)]
    game.try_move(0, 1)
    game.draw()
    game.open_menu()
    game.draw()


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
    game.load(len(game.levels) - 1)
    vertices = list(game.level.graph.vertices)
    target = next(
        cell for cell in vertices
        if any(neighbor != cell for neighbor in game.level.graph.neighbors(cell))
    )
    previous = next(iter(game.level.graph.neighbors(target)))
    game.path = [cell for cell in vertices if cell not in (target, previous)] + [previous]

    game._advance(target)

    assert game.won and game.mode == "play"  # the result popup comes first
    assert game.handle_key(pygame.K_RETURN)
    assert game.mode == "ending"
    assert game.handle_key(pygame.K_RETURN)
    assert game.mode == "menu"


def test_winning_a_level_waits_for_enter_before_the_next_one(game):
    game.tutorial_page = None
    game.solver_threads[0].join()
    for cell in game.optimal[0].path[1:]:
        game._advance(cell)

    assert game.won and game.index == 0
    game.handle_key(pygame.K_RIGHT)
    assert game.index == 0
    game.handle_key(pygame.K_RETURN)
    assert game.index == 1 and game.tutorial_page == 0


def test_web_mode_solves_without_starting_a_worker_thread(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pygame.init()
    try:
        game = Game(list_levels(LEVELS_DIR), start_index=0, web_mode=True)

        assert game.optimal[0] is not None
        assert game.solver_threads == {}
    finally:
        pygame.quit()


def test_web_loop_draws_and_exits_on_quit(game, monkeypatch):
    events = [pygame.event.Event(pygame.QUIT)]
    drawn = []
    monkeypatch.setattr(pygame.event, "get", lambda: events)
    monkeypatch.setattr(game, "draw", lambda: drawn.append(True))

    asyncio.run(game.run_web())

    assert drawn


def test_audio_effects_are_optional_when_platform_has_no_mixer(monkeypatch):
    monkeypatch.delattr(pygame, "mixer")
    monkeypatch.setattr(audio, "_disabled", False)

    with pytest.warns(RuntimeWarning, match="pygame.mixer is not available"):
        audio.preload()

    audio.play("move")
    audio.play_intro(0.5, 1.0, 0.1, 4)
