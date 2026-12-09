"""Entry point: python main.py [--level N]  (without --level shows the splash screen)"""

import argparse
from pathlib import Path

from frozen_paths.game.app import Game
from frozen_paths.level import list_levels

LEVELS_DIR = Path(__file__).parent / "levels"


def main() -> None:
    parser = argparse.ArgumentParser(description="Frozen Paths POC")
    parser.add_argument("--level", type=int, help="skip the menu and start at level N (1-based)")
    args = parser.parse_args()

    start = None if args.level is None else args.level - 1
    Game(list_levels(LEVELS_DIR), start).run()


if __name__ == "__main__":
    main()
