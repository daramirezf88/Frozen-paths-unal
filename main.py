"""Entry point: python main.py [--level N] [--skip-intro]

Without options it plays the DALIDI GAMES intro, then the title screen; START opens the first tutorial.
"""

import argparse
import asyncio
import sys
from pathlib import Path

import pygame  # Expose the web runtime dependency to Pygbag's entry-point scanner.

from frozen_paths.game.app import Game
from frozen_paths.level import list_levels

LEVELS_DIR = Path(__file__).parent / "levels"


def main() -> None:
    parser = argparse.ArgumentParser(description="Frozen Paths")
    parser.add_argument("--level", type=int, help="skip the intro and start at level N (1-based)")
    parser.add_argument("--skip-intro", action="store_true", help="open the title screen directly")
    args = parser.parse_args()

    start = None if args.level is None else args.level - 1
    game = Game(
        list_levels(LEVELS_DIR),
        start,
        skip_intro=args.skip_intro,
        web_mode=sys.platform == "emscripten",
    )
    if sys.platform == "emscripten":
        asyncio.run(game.run_web())
    else:
        game.run()


if __name__ == "__main__":
    main()
