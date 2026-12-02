"""Entry point: python main.py [--level N]"""

import argparse
from pathlib import Path

from frozen_paths.game.app import Game
from frozen_paths.level import list_levels

LEVELS_DIR = Path(__file__).parent / "levels"


def main() -> None:
    parser = argparse.ArgumentParser(description="Frozen Paths POC")
    parser.add_argument("--level", type=int, default=1, help="level number (1-based)")
    args = parser.parse_args()

    Game(list_levels(LEVELS_DIR), args.level - 1).run()


if __name__ == "__main__":
    main()
