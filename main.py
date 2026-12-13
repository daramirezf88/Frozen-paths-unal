"""Entry point: python main.py [--level N] [--show-intro]

Without options it opens the title screen; press I or use --show-intro to play the studio intro.
"""

import argparse
import asyncio
import sys
from pathlib import Path

import pygame  # Expose the web runtime dependency to Pygbag's entry-point scanner.

from frozen_paths.game.app import Game
from frozen_paths.level import list_levels

LEVELS_DIR = Path(__file__).parent / "levels"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Frozen Paths")
    parser.add_argument("--level", type=int, help="skip the intro and start at level N (1-based)")
    parser.add_argument("--show-intro", action="store_true", help="play the studio intro before the title")
    parser.add_argument("--skip-intro", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    start = None if args.level is None else args.level - 1
    game = Game(
        list_levels(LEVELS_DIR),
        start,
        skip_intro=args.skip_intro or not args.show_intro,
        web_mode=sys.platform == "emscripten",
    )
    if sys.platform == "emscripten":
        asyncio.run(game.run_web())
    else:
        game.run()


if __name__ == "__main__":
    main()
