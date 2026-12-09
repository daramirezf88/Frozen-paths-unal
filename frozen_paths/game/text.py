"""Texto nitido: se dibuja con una fuente real DESPUES de escalar el canvas.

El resto del juego se dibuja en baja resolucion y se amplia (look pixel art),
pero el texto en 3x5 pixeles se leia mal. Aqui cada texto se encola con sus
coordenadas en "pixeles de arte" y se pinta encima de la ventana ya escalada,
a resolucion completa y con suavizado, asi que acepta tildes y minusculas.
"""

import pygame

from frozen_paths.game.config import SCALE

FONT_NAMES = "segoeui,arial,helvetica,dejavusans,liberationsans,verdana"
FONT_PX = 5 * SCALE  # tamano de la fuente en pixeles de pantalla
BAND = 5  # alto (en pixeles de arte) de la franja donde se centra cada linea

_font: pygame.font.Font | None = None


def get_font() -> pygame.font.Font:
    global _font
    if _font is None:
        if not pygame.font.get_init():
            pygame.font.init()
        _font = pygame.font.SysFont(FONT_NAMES, FONT_PX, bold=True)
    return _font


def text_width(msg: str) -> int:
    """Ancho del texto en pixeles de arte, redondeado hacia arriba."""
    return -(-get_font().size(msg)[0] // SCALE)


def fit(msg: str, max_width: int) -> str:
    """Recorta `msg` hasta que quepa en `max_width` pixeles de arte."""
    while msg and text_width(msg) > max_width:
        msg = msg[:-1]
    return msg


def wrap(text: str, max_width: int) -> list[str]:
    """Parte `text` en lineas que quepan en `max_width` pixeles de arte."""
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
    """Cola de textos de un cuadro; se vacia en cada frame."""

    def __init__(self) -> None:
        self.items: list[tuple[str, tuple[int, int], tuple[int, int, int], bool]] = []

    def clear(self) -> None:
        self.items.clear()

    def add(self, msg: str, pos: tuple[int, int], color: tuple[int, int, int]) -> None:
        """`pos` es la esquina superior izquierda de la franja de texto."""
        self.items.append((msg, pos, color, False))

    def add_centered(self, msg: str, center: tuple[int, int], color: tuple[int, int, int]) -> None:
        self.items.append((msg, center, color, True))

    def draw(self, screen: pygame.Surface) -> None:
        font = get_font()
        for msg, (x, y), color, centered in self.items:
            surface = font.render(msg, True, color)
            if centered:
                pos = (x * SCALE - surface.get_width() // 2, y * SCALE - surface.get_height() // 2)
            else:
                pos = (x * SCALE, y * SCALE + (BAND * SCALE - surface.get_height()) // 2)
            screen.blit(surface, pos)
