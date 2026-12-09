"""Crisp bitmap text for the game's pixel-art interface."""

import pygame

from frozen_paths.game.config import PALETTE, SCALE

GLYPH_W, GLYPH_H = 3, 6
SPACING = 1

GLYPHS = {
    "A": (".#.", "#.#", "###", "#.#", "#.#"),
    "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": (".##", "#..", "#..", "#..", ".##"),
    "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"),
    "F": ("###", "#..", "##.", "#..", "#.."),
    "G": (".##", "#..", "#.#", "#.#", ".##"),
    "H": ("#.#", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"),
    "J": ("..#", "..#", "..#", "#.#", ".#."),
    "K": ("#.#", "#.#", "##.", "#.#", "#.#"),
    "L": ("#..", "#..", "#..", "#..", "###"),
    "M": ("#.#", "###", "###", "#.#", "#.#"),
    "N": ("#.#", "###", "###", "###", "#.#"),
    "Ñ": ("##.", "#.#", "###", "###", "#.#"),
    "O": (".#.", "#.#", "#.#", "#.#", ".#."),
    "P": ("##.", "#.#", "##.", "#..", "#.."),
    "Q": (".#.", "#.#", "#.#", "##.", ".##"),
    "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "S": (".##", "#..", ".#.", "..#", "##."),
    "T": ("###", ".#.", ".#.", ".#.", ".#."),
    "U": ("#.#", "#.#", "#.#", "#.#", "###"),
    "V": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "W": ("#.#", "#.#", "###", "###", "#.#"),
    "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
    "Y": ("#.#", "#.#", ".#.", ".#.", ".#."),
    "Z": ("###", "..#", ".#.", "#..", "###"),
    "0": ("###", "#.#", "#.#", "#.#", "###"),
    "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("##.", "..#", ".#.", "#..", "###"),
    "3": ("##.", "..#", ".#.", "..#", "##."),
    "4": ("#.#", "#.#", "###", "..#", "..#"),
    "5": ("###", "#..", "##.", "..#", "##."),
    "6": (".##", "#..", "###", "#.#", "###"),
    "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": ("###", "#.#", "###", "#.#", "###"),
    "9": ("###", "#.#", "###", "..#", "##."),
    ":": ("...", ".#.", "...", ".#.", "..."),
    "/": ("..#", "..#", ".#.", "#..", "#.."),
    "!": (".#.", ".#.", ".#.", "...", ".#."),
    ".": ("...", "...", "...", "...", ".#."),
    ",": ("...", "...", "...", ".#.", "#.."),
    "-": ("...", "...", "###", "...", "..."),
    ">": ("#..", ".#.", "..#", ".#.", "#.."),
    "?": (".#.", "..#", ".#.", "...", ".#."),
    "¿": (".#.", "...", ".#.", "..#", ".#."),
    "¡": (".#.", "...", ".#.", ".#.", ".#."),
    "(": (".#.", "#..", "#..", "#..", ".#."),
    ")": (".#.", "..#", "..#", "..#", ".#."),
    "=": ("...", "###", "...", "###", "..."),
    "∧": ("#.#", "#.#", ".#.", ".#.", "..."),
    "∨": (".#.", ".#.", "#.#", "#.#", "..."),
    "¬": ("...", "...", "###", "#..", "#.."),
    "→": ("..#", "..#", "###", "..#", "..#"),
    "↔": ("...", "#.#", "###", "#.#", "..."),
}

ACCENTED = {
    "Á": ("..#", ".#.", "#.#", "###", "#.#", "#.#"),
    "É": ("..#", "###", "#..", "##.", "#..", "###"),
    "Í": ("..#", "###", ".#.", ".#.", ".#.", "###"),
    "Ñ": ("#.#", "#.#", "###", "###", "###", "#.#"),
    "Ó": ("..#", ".#.", "#.#", "#.#", "#.#", ".#."),
    "Ú": ("..#", "#.#", "#.#", "#.#", "#.#", "###"),
    "Ü": ("#.#", "#.#", "#.#", "#.#", "#.#", "###"),
}
BASE_GLYPH = {"Á": "A", "É": "E", "Í": "I", "Ñ": "N", "Ó": "O", "Ú": "U", "Ü": "U"}


def text_width(text: str) -> int:
    return max(len(text) * (GLYPH_W + SPACING) - SPACING, 0)


def render_text(text: str, color: tuple[int, int, int]) -> pygame.Surface:
    surface = pygame.Surface((max(text_width(text), 1), GLYPH_H), pygame.SRCALPHA)
    for i, char in enumerate(text.upper()):
        glyph = GLYPHS.get(BASE_GLYPH.get(char, char))
        if glyph is None:
            continue
        x0 = i * (GLYPH_W + SPACING)
        rendered = ACCENTED.get(char, glyph)
        for y, row in enumerate(rendered):
            for x, pixel in enumerate(row):
                if pixel == "#":
                    surface.set_at((x0 + x, y), color)
    return surface


def fit(text: str, max_width: int) -> str:
    original = text
    while text and text_width(text) > max_width:
        text = text[:-1]
    if text != original and text_width(text + "...") <= max_width:
        return text + "..."
    return text


def wrap(text: str, max_width: int) -> list[str]:
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and text_width(candidate) > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines or [""]


class TextLayer:
    """Draw queued bitmap text after scaling the game canvas."""

    def __init__(self) -> None:
        self.items: list[tuple[str, tuple[int, int], tuple[int, int, int], bool]] = []
        self.cache: dict[tuple[str, tuple[int, int, int]], pygame.Surface] = {}

    def clear(self) -> None:
        self.items.clear()

    def add(self, text: str, pos: tuple[int, int], color: tuple[int, int, int]) -> None:
        self.items.append((text, pos, color, False))

    def add_centered(self, text: str, center: tuple[int, int], color: tuple[int, int, int]) -> None:
        self.items.append((text, center, color, True))

    def draw(self, screen: pygame.Surface) -> None:
        for text, (x, y), color, centered in self.items:
            key = (text, color)
            surface = self.cache.get(key)
            if surface is None:
                bitmap = render_text(text, color)
                surface = pygame.transform.scale(bitmap, (bitmap.get_width() * SCALE, GLYPH_H * SCALE))
                if len(self.cache) >= 512:
                    self.cache.clear()
                self.cache[key] = surface
            if centered:
                pos = (x * SCALE - surface.get_width() // 2, y * SCALE - surface.get_height() // 2)
            else:
                pos = (x * SCALE, y * SCALE)
            screen.blit(surface, pos)

    def control_hint(self, canvas: pygame.Surface, key: str, label: str, x: int, y: int) -> int:
        key_width = text_width(key) + 6
        label_width = text_width(label) + 4
        height = 8
        pygame.draw.rect(canvas, PALETTE["hud"], (x, y, key_width + label_width + 2, height))
        pygame.draw.rect(canvas, PALETTE["berg_dark"], (x, y, key_width + label_width + 2, height), 1)
        self.add(key, (x + 3, y + 1), PALETTE["gold"])
        self.add(label, (x + key_width + 2, y + 1), PALETTE["text"])
        return key_width + label_width + 4
