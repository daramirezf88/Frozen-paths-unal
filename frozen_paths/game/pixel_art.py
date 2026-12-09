"""Procedural pixel-art sprites (no external assets)."""

import pygame

from frozen_paths.game.config import PALETTE, TILE

# Character map: one letter per pixel, '.' is transparent
SKATER = [
    "................",
    ".....OOOOO......",
    "....OHHHHHO.....",
    "...OHHHHHHHO....",
    "....OSSSSSO.....",
    "....OSOSOSO.....",
    "....OSSSSSO.....",
    ".....OJJJO......",
    "...OOJJJJJOO....",
    "..OSOJJJJJOSO...",
    "...OOJJJJJOO....",
    ".....OPPPO......",
    ".....OPOPO......",
    ".....OPOPO......",
    "....OOO.OOO.....",
    "...BBBB.BBBB....",
]

ROCK = [
    "................",
    "................",
    "......OOOO......",
    "....OOLLRROO....",
    "...OLLLRRRRRO...",
    "..OLLRRRRRRRRO..",
    "..ORRRRRRRDRRO..",
    ".ORRRRRRRRDDRRO.",
    ".ORRRRRRRRRRRDO.",
    ".ORRDRRRRRRRRDO.",
    ".ORRDDRRRRRRDDO.",
    "..ORRRRRRRRDDO..",
    "..OODDRRRDDDOO..",
    "....OOOOOOOO....",
    "................",
    "................",
]

ICEBERG = [
    "................",
    ".......OO.......",
    "......OWWO......",
    ".....OWWWMO.....",
    "...OOWWWWMMO....",
    "..OWWWWWMMMMO...",
    "..OWWWWWMMMMMO..",
    ".OWWWWWMMMMMNNO.",
    ".OWWWWMMMMMMNNO.",
    ".OWWWMMMMMMNNNO.",
    ".OWWMMMMMMMNNNO.",
    "..OMMMMMMMNNNO..",
    "..OOMMMMMNNNOO..",
    "....OOOOOOOO....",
    "................",
    "................",
]

PENGUIN = [
    "......OOOO......",
    ".....OWWWO......",
    "....OWWWWWO.....",
    "...OWWWWWWWO....",
    "..OWWWOWWWWO....",
    "..OWWWOWWWWO....",
    "...OWWWWWWWO....",
    "..OWWWWWWWWWO...",
    "..OWWWWWWWWWO...",
    "...OWWWGGGWWO...",
    "....OWWWWWO.....",
    "....OWWWWWO.....",
    "....OWWWWWO.....",
    "...OOOW..WOOO...",
    ".OOO........OOO.",
    "................",
]

COLOR_KEYS = {
    "O": "outline",
    "H": "hat",
    "S": "skin",
    "J": "jacket",
    "P": "pants",
    "B": "blade",
    "L": "rock_light",
    "R": "rock",
    "D": "rock_dark",
    "W": "berg_light",
    "M": "berg_mid",
    "N": "berg_dark",
    "G": "gold",
}


def sprite_from_map(rows: list[str]) -> pygame.Surface:
    surface = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    for y, line in enumerate(rows):
        assert len(line) == TILE, f"sprite row {y} has {len(line)} px"
        for x, ch in enumerate(line):
            if ch != ".":
                surface.set_at((x, y), PALETTE[COLOR_KEYS[ch]])
    return surface


def ice_tile(visited: bool) -> pygame.Surface:
    base = "visited" if visited else "ice"
    edge = "visited_dark" if visited else "ice_dark"
    tile = pygame.Surface((TILE, TILE))
    tile.fill(PALETTE[base])

    # Bottom/right shade gives each tile a bevel
    pygame.draw.line(tile, PALETTE[edge], (0, TILE - 1), (TILE - 1, TILE - 1))
    pygame.draw.line(tile, PALETTE[edge], (TILE - 1, 0), (TILE - 1, TILE - 1))

    if visited:
        # Small crack
        for x, y in [(4, 6), (5, 7), (6, 7), (7, 8), (8, 8), (9, 9), (7, 9), (6, 10)]:
            tile.set_at((x, y), PALETTE["visited_dark"])
    else:
        # Diagonal shine
        for i in range(4):
            tile.set_at((3 + i, 6 - i), PALETTE["ice_light"])
        tile.set_at((10, 11), PALETTE["ice_light"])
        tile.set_at((11, 10), PALETTE["ice_light"])
    return tile


class SpriteSheet:
    """Builds all sprites once (needs pygame initialised)."""

    def __init__(self) -> None:
        self.ice = ice_tile(visited=False)
        self.ice_visited = ice_tile(visited=True)
        self.rock = sprite_from_map(ROCK)
        self.skater = sprite_from_map(SKATER)
        self.iceberg = sprite_from_map(ICEBERG)
        self.penguin = sprite_from_map(PENGUIN)
        # variante espejada para que un grupo de icebergs no se vea repetido
        self.iceberg_flip = pygame.transform.flip(self.iceberg, True, False)
