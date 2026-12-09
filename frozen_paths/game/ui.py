"""Interface widgets drawn on the art canvas: key caps, panels, buttons and speech bubbles."""

import math

import pygame

from frozen_paths.game.config import PALETTE
from frozen_paths.game.pixel_font import TextLayer, text_height, text_width

KEY_H = 9  # key cap height in art pixels


def rounded_rect(canvas: pygame.Surface, rect: pygame.Rect, fill: tuple, border: tuple | None = None) -> None:
    """Rectangle with 1-pixel cut corners (pixel-art rounded look)."""
    x, y, w, h = rect
    pygame.draw.rect(canvas, fill, (x + 1, y, w - 2, h))
    pygame.draw.rect(canvas, fill, (x, y + 1, w, h - 2))
    if border is not None:
        pygame.draw.line(canvas, border, (x + 1, y), (x + w - 2, y))
        pygame.draw.line(canvas, border, (x + 1, y + h - 1), (x + w - 2, y + h - 1))
        pygame.draw.line(canvas, border, (x, y + 1), (x, y + h - 2))
        pygame.draw.line(canvas, border, (x + w - 1, y + 1), (x + w - 1, y + h - 2))


def keycap(canvas: pygame.Surface, layer: TextLayer, key: str, x: int, y: int) -> int:
    """Keyboard key with a light face and a darker lip. Returns its width."""
    width = max(math.ceil(text_width(key)) + 6, KEY_H)
    rounded_rect(canvas, pygame.Rect(x, y, width, KEY_H), PALETTE["key_side"], PALETTE["outline"])
    face = pygame.Rect(x + 1, y + 1, width - 2, KEY_H - 4)
    rounded_rect(canvas, face, PALETTE["key_face"])
    layer.add_centered(key, (face.x + face.width / 2, face.y + face.height / 2), PALETTE["ink"])
    return width


def control_hint(canvas: pygame.Surface, layer: TextLayer, key: str, label: str, x: int, y: int,
                 color: str = "text") -> int:
    """Key cap followed by its action. Returns the total width."""
    width = keycap(canvas, layer, key, x, y)
    layer.add(label, (x + width + 2, y + (KEY_H - 3 - text_height()) / 2), PALETTE[color])
    return width + 2 + math.ceil(text_width(label))


def hint_row_width(hints: list[tuple[str, str]], gap: int = 5) -> int:
    total = 0
    for key, label in hints:
        total += max(math.ceil(text_width(key)) + 6, KEY_H) + 2 + math.ceil(text_width(label)) + gap
    return total - gap


def hint_row(canvas: pygame.Surface, layer: TextLayer, hints: list[tuple[str, str]], x: int, y: int,
             gap: int = 5, color: str = "text") -> None:
    for key, label in hints:
        x += control_hint(canvas, layer, key, label, x, y, color) + gap


def panel(canvas: pygame.Surface, rect: pygame.Rect, fill: str = "panel", border: str = "panel_edge",
          shadow: bool = True) -> None:
    if shadow:
        rounded_rect(canvas, rect.move(0, 2), PALETTE["outline"])
    rounded_rect(canvas, rect, PALETTE[border])
    rounded_rect(canvas, rect.inflate(-2, -2), PALETTE[fill])
    pygame.draw.line(canvas, PALETTE["outline"], (rect.x + 1, rect.bottom), (rect.right - 2, rect.bottom))


def button(canvas: pygame.Surface, layer: TextLayer, rect: pygame.Rect, label: str, size: int = 4,
           face: str = "gold", lip: str = "gold_dark", ink: str = "ink", pressed: bool = False) -> None:
    """Chunky arcade button with a 3-pixel lip."""
    depth = 1 if pressed else 3
    rounded_rect(canvas, rect, PALETTE["outline"])
    body = pygame.Rect(rect.x + 1, rect.y + 1 + (3 - depth), rect.width - 2, rect.height - 2 - (3 - depth))
    rounded_rect(canvas, body, PALETTE[lip])
    top = pygame.Rect(body.x, body.y, body.width, body.height - depth)
    rounded_rect(canvas, top, PALETTE[face])
    pygame.draw.line(canvas, (255, 255, 255), (top.x + 2, top.y + 1), (top.right - 3, top.y + 1))
    layer.add_centered(label, (top.centerx, top.y + top.height / 2 + 0.5), PALETTE[ink], size)


def bubble(canvas: pygame.Surface, rect: pygame.Rect, tail: tuple[int, int]) -> None:
    """Speech bubble with a short tail pointing down at `tail`."""
    base = max(rect.x + 4, min(tail[0] - 2, rect.right - 13))
    rounded_rect(canvas, rect.move(0, 2), PALETTE["outline"])
    rounded_rect(canvas, rect, PALETTE["bubble"], PALETTE["outline"])
    pygame.draw.line(canvas, PALETTE["bubble_shade"], (rect.x + 2, rect.bottom - 2), (rect.right - 3, rect.bottom - 2))
    if tail[1] <= rect.bottom:
        return
    tip = tail
    pygame.draw.polygon(canvas, PALETTE["bubble"], [(base, rect.bottom - 2), (base + 8, rect.bottom - 2), tip])
    pygame.draw.line(canvas, PALETTE["outline"], (base - 1, rect.bottom - 1), tip)
    pygame.draw.line(canvas, PALETTE["outline"], (base + 9, rect.bottom - 1), tip)
    pygame.draw.line(canvas, PALETTE["outline"], (base + 9, rect.bottom), (base + 9, rect.bottom + 1))
