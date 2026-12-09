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

# Guide penguin (32x32). Only the left half is written; it is mirrored.
PENGUIN_HALF = [
    "................",
    "..........OOOOOO",
    "........OONNNNNN",
    ".......ONNNNNNNN",
    "......ONNNNNNNNN",
    ".....ONNNNNNNNNN",
    "....ONNNNNNNNNNN",
    "....ONNNNNNNNNNN",
    "...ONNNNNNNNNNNN",
    "...ONNNWWWWNNNNN",
    "..ONNNWWWWWWNNNN",
    "..ONNWWWEEEEWNNN",
    "..ONNWWEEHHEWWNN",
    "..ONNWWEEHEEWWNN",
    "..ONNWWEEEEEWWWY",
    "..ONNWWWEEEWWWYY",
    "..ONNNWWWWWWWYYY",
    "...ONNWWWWWWWyyy",
    "...ONNNWWWWWWWyy",
    "....ONNNWWWWWWWW",
    ".....OONNNNNNNNN",
    "....ONNNNNNNNNNN",
    "...ONBNNNNNNNNLL",
    "..ONBBNNNNNNNLLL",
    ".ONBBNONNNNNLLLL",
    ".ONBNNONNNNLLLLL",
    "..OOOO.ONNLLWWLL",
    ".......ONNLLWWLL",
    "........ONLLLLLL",
    "........OLLLLLLL",
    ".......OOFFOOOOO",
    "......OFFFFO....",
]

# Eye pixels of the left eye (x, y); the right eye is mirrored
LEFT_EYE = [(x, y) for y, row in enumerate(PENGUIN_HALF) for x, ch in enumerate(row) if ch in "EH"]
EYE_CLOSED = [(7, 13), (8, 14), (9, 14), (10, 14), (11, 13)]  # relaxed blink
EYE_HAPPY = [(7, 14), (8, 13), (9, 12), (10, 13), (11, 14)]   # ^ ^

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

PENGUIN_KEYS = {
    "O": "p_outline", "N": "p_navy", "B": "p_blue", "L": "p_light", "W": "p_white",
    "E": "p_eye", "H": "p_white", "Y": "p_beak", "y": "p_beak_dark", "F": "p_feet",
}

QUESTION_MARK = ["OOOO.", "O..OO", "...OO", "..OO.", ".....", "..OO."]


def sprite_from_map(rows: list[str]) -> pygame.Surface:
    surface = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    for y, line in enumerate(rows):
        assert len(line) == TILE, f"sprite row {y} has {len(line)} px"
        for x, ch in enumerate(line):
            if ch != ".":
                surface.set_at((x, y), PALETTE[COLOR_KEYS[ch]])
    return surface


def penguin_frame(eyes: str = "open") -> pygame.Surface:
    """32x32 guide penguin. `eyes` is 'open', 'closed' or 'happy'."""
    surface = pygame.Surface((32, 32), pygame.SRCALPHA)
    for y, half in enumerate(PENGUIN_HALF):
        row = half + half[::-1]
        for x, ch in enumerate(row):
            if ch != ".":
                surface.set_at((x, y), PALETTE[PENGUIN_KEYS[ch]])
    # Shine on the head gives it volume (left side only)
    for x, y in ((8, 4), (7, 5), (6, 6), (6, 7)):
        surface.set_at((x, y), PALETTE["p_blue"])
    if eyes != "open":
        lid = EYE_CLOSED if eyes == "closed" else EYE_HAPPY
        for x, y in LEFT_EYE:
            surface.set_at((x, y), PALETTE["p_white"])
            surface.set_at((31 - x, y), PALETTE["p_white"])
        for x, y in lid:
            surface.set_at((x, y), PALETTE["p_eye"])
            surface.set_at((31 - x, y), PALETTE["p_eye"])
    return surface


def iceberg_sprite(flip: bool) -> pygame.Surface:
    """Iceberg piece with a '?' so it reads as 'question to answer'."""
    surface = sprite_from_map(ICEBERG)
    if flip:
        surface = pygame.transform.flip(surface, True, False)
    for y, row in enumerate(QUESTION_MARK):
        for x, ch in enumerate(row):
            if ch == "O":
                surface.set_at((6 + x, 5 + y), PALETTE["ink_blue"])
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
        self.iceberg = iceberg_sprite(flip=False)
        # variante espejada para que un grupo de icebergs no se vea repetido
        self.iceberg_flip = iceberg_sprite(flip=True)
        self.penguin = penguin_frame("open")
        self.penguin_blink = penguin_frame("closed")
        self.penguin_happy = penguin_frame("happy")
