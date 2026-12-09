"""Arcade bitmap font (5x7 caps) drawn at screen resolution.

The game art is drawn on a small canvas and scaled by SCALE, but text is drawn
afterwards directly on the window. Each font pixel is `size` screen pixels, so
text keeps the arcade look while being sharper than the art pixels.

Positions and widths are expressed in art pixels (floats are allowed).
"""

import math

import pygame

from frozen_paths.game.config import SCALE

CAP_H = 7  # glyph height in font pixels
ACCENT_ROWS = 3  # space above the caps for accents (Á, É, Ñ...)
DESCENT_ROWS = 2  # space below for commas and the Q tail
SPACE_W = 3
DEFAULT_SIZE = 2  # screen pixels per font pixel
LINE_H = 5.5  # art pixels between baselines for the default size

GLYPHS: dict[str, tuple[str, ...]] = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"),
    "J": ("..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": (".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ".": (".", ".", ".", ".", ".", ".", "#"),
    ",": ("..", "..", "..", "..", "..", ".#", ".#", "#."),
    ":": (".", ".", "#", ".", ".", "#", "."),
    ";": ("..", "..", ".#", "..", "..", ".#", ".#", "#."),
    "!": ("#", "#", "#", "#", "#", ".", "#"),
    "¡": ("#", ".", "#", "#", "#", "#", "#"),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "¿": ("..#..", ".....", "..#..", ".#...", "#....", "#...#", ".###."),
    "'": ("#", "#", ".", ".", ".", ".", "."),
    '"': ("#.#", "#.#", "...", "...", "...", "...", "..."),
    "-": ("...", "...", "...", "###", "...", "...", "..."),
    "·": (".", ".", ".", "#", ".", ".", "."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": ("....", "....", "####", "....", "####", "....", "...."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("..#", ".#.", "#..", "#..", "#..", ".#.", "..#"),
    ")": ("#..", ".#.", "..#", "..#", "..#", ".#.", "#.."),
    ">": ("#...", ".#..", "..#.", "...#", "..#.", ".#..", "#..."),
    "<": ("...#", "..#.", ".#..", "#...", ".#..", "..#.", "...#"),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "%": ("##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "©": (".#####.", "#.....#", "#.###.#", "#.#...#", "#.###.#", "#.....#", ".#####."),
    # Logic connectives (Appendix A notation)
    "∧": (".....", "..#..", "..#..", ".#.#.", ".#.#.", "#...#", "#...#"),
    "∨": (".....", "#...#", "#...#", ".#.#.", ".#.#.", "..#..", "..#.."),
    "¬": (".....", ".....", "#####", "....#", "....#", ".....", "....."),
    "→": (".......", "....#..", ".....#.", "#######", ".....#.", "....#..", "......."),
    "←": (".......", "..#....", ".#.....", "#######", ".#.....", "..#....", "......."),
    "↔": (".........", "..#...#..", ".#.....#.", "#########", ".#.....#.", "..#...#..", "........."),
    "↑": ("..#..", ".###.", "#.#.#", "..#..", "..#..", "..#..", "..#.."),
    "↓": ("..#..", "..#..", "..#..", "..#..", "#.#.#", ".###.", "..#.."),
    "★": ("...#...", "..###..", "#######", ".#####.", "..###..", ".##.##.", "##...##"),
    "♥": (".##.##.", "#######", "#######", ".#####.", "..###..", "...#...", "......."),
    "✓": (".......", "......#", ".....##", "#...##.", "##.##..", ".###...", "..#...."),
    "✗": ("#....#", "##..##", ".####.", "..##..", ".####.", "##..##", "#....#"),
}

# Accent marks drawn in the rows above the caps (bottom row is a gap)
ACCENTS = {
    "acute": ("...##", "..##.", "....."),
    "tilde": (".##.#", "#.##.", "....."),
    "diaeresis": ("#...#", "#...#", "....."),
}
ACCENTED = {
    "Á": ("A", "acute"), "É": ("E", "acute"), "Í": ("I", "acute"), "Ó": ("O", "acute"),
    "Ú": ("U", "acute"), "Ñ": ("N", "tilde"), "Ü": ("U", "diaeresis"),
}


def _glyph_width(char: str) -> int:
    if char == " ":
        return SPACE_W
    base = ACCENTED.get(char, (char, None))[0]
    glyph = GLYPHS.get(base)
    if glyph is None:
        glyph = GLYPHS["?"]
    return len(glyph[0])


def font_width(text: str) -> int:
    """Width of `text` in font pixels."""
    text = text.upper()
    if not text:
        return 0
    total = 0
    for char in text:
        total += _glyph_width(char) + 1
    return total - 1


def text_width(text: str, size: int = DEFAULT_SIZE) -> float:
    """Width of `text` in art pixels."""
    return font_width(text) * size / SCALE


def text_height(size: int = DEFAULT_SIZE) -> float:
    """Cap height in art pixels."""
    return CAP_H * size / SCALE


def render_text(text: str, color: tuple[int, int, int]) -> pygame.Surface:
    """Render at 1 screen pixel per font pixel. Row ACCENT_ROWS is the cap top."""
    text = text.upper()
    height = ACCENT_ROWS + CAP_H + DESCENT_ROWS
    surface = pygame.Surface((max(font_width(text), 1), height), pygame.SRCALPHA)
    x0 = 0
    for char in text:
        width = _glyph_width(char)
        if char != " ":
            base, accent = ACCENTED.get(char, (char, None))
            glyph = GLYPHS.get(base, GLYPHS["?"])
            for y, row in enumerate(glyph):
                for x, pixel in enumerate(row):
                    if pixel == "#":
                        surface.set_at((x0 + x, ACCENT_ROWS + y), color)
            if accent is not None:
                mark = ACCENTS[accent]
                offset = (width - len(mark[0])) // 2
                for y, row in enumerate(mark):
                    for x, pixel in enumerate(row):
                        if pixel == "#" and 0 <= offset + x < width:
                            surface.set_at((x0 + offset + x, y), color)
        x0 += width + 1
    return surface


def fit(text: str, max_width: float, size: int = DEFAULT_SIZE) -> str:
    original = text
    while text and text_width(text, size) > max_width:
        text = text[:-1]
    if text != original:
        while text and text_width(text + "...", size) > max_width:
            text = text[:-1]
        return text.rstrip() + "..."
    return text


def wrap(text: str, max_width: float, size: int = DEFAULT_SIZE) -> list[str]:
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and text_width(candidate, size) > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines or [""]


class TextLayer:
    """Queue text during a frame, draw it on the window after the canvas is scaled."""

    def __init__(self) -> None:
        self.items: list[tuple] = []
        self.cache: dict[tuple, pygame.Surface] = {}

    def clear(self) -> None:
        self.items.clear()

    def add(self, text: str, pos: tuple[float, float], color: tuple[int, int, int],
            size: int = DEFAULT_SIZE, shadow: tuple[int, int, int] | None = None,
            outline: tuple[int, int, int] | None = None) -> None:
        """`pos` is the top-left corner of the caps, in art pixels."""
        self.items.append((text, pos, color, size, shadow, outline, "left"))

    def add_centered(self, text: str, center: tuple[float, float], color: tuple[int, int, int],
                     size: int = DEFAULT_SIZE, shadow: tuple[int, int, int] | None = None,
                     outline: tuple[int, int, int] | None = None) -> None:
        """`center` is the middle of the caps, in art pixels."""
        self.items.append((text, center, color, size, shadow, outline, "center"))

    def dim(self, factor: float, hide: pygame.Rect | None = None) -> None:
        """Darken everything queued so far and drop text under `hide` (modal popups)."""
        dimmed = []
        for text, pos, color, size, shadow, outline, align in self.items:
            if hide is not None and hide.collidepoint(pos):
                continue
            color = tuple(int(channel * factor) for channel in color)
            dimmed.append((text, pos, color, size, shadow, outline, align))
        self.items = dimmed

    def _surface(self, text: str, color: tuple[int, int, int], size: int) -> pygame.Surface:
        key = (text, color, size)
        surface = self.cache.get(key)
        if surface is None:
            bitmap = render_text(text, color)
            surface = pygame.transform.scale(bitmap, (bitmap.get_width() * size, bitmap.get_height() * size))
            if len(self.cache) >= 768:
                self.cache.clear()
            self.cache[key] = surface
        return surface

    def draw(self, screen: pygame.Surface) -> None:
        for text, (x, y), color, size, shadow, outline, align in self.items:
            surface = self._surface(text, color, size)
            sx = x * SCALE
            sy = y * SCALE
            if align == "center":
                sx -= font_width(text) * size / 2
                sy -= CAP_H * size / 2
            sx = math.floor(sx)
            sy = math.floor(sy) - ACCENT_ROWS * size
            if outline is not None:
                # 1-font-pixel outline around the text and its drop shadow
                edge = self._surface(text, outline, size)
                for dx in (-size, 0, size):
                    for dy in (-size, 0, size, 2 * size):
                        screen.blit(edge, (sx + dx, sy + dy))
            if shadow is not None:
                screen.blit(self._surface(text, shadow, size), (sx, sy + size) if outline else (sx + size, sy + size))
            screen.blit(surface, (sx, sy))
