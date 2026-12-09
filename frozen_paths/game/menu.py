"""Level selection screen."""

import pygame

from frozen_paths.game.config import FOOTER_HEIGHT, MIN_WIDTH, PALETTE
from frozen_paths.game.pixel_font import TextLayer, fit, text_width
from frozen_paths.level import Level

ROW_HEIGHT = 14
LIST_TOP = 32
MINI_CELL = 7  # preview cell size in art pixels
PREVIEW_MAX_ROWS = 6  # reserve space for the tallest bundled board


class LevelMenu:
    def __init__(self, levels: list[Level], feasibility: list[bool], best_scores: dict[int, int],
                 labels: list[str]) -> None:
        self.levels = levels
        self.labels = labels  # 'Tutorial 1', 'Nivel 1', ...
        self.feasibility = feasibility
        self.best_scores = best_scores  # shared with Game, filled when a level is completed
        self.selected = 0

    def size(self) -> tuple[int, int]:
        list_h = len(self.levels) * ROW_HEIGHT
        preview_h = PREVIEW_MAX_ROWS * MINI_CELL + 18
        return MIN_WIDTH, LIST_TOP + list_h + 8 + preview_h + FOOTER_HEIGHT

    def handle_key(self, key: int) -> str | None:
        """Returns 'play', 'quit' or None."""
        if key == pygame.K_UP:
            self.selected = (self.selected - 1) % len(self.levels)
        elif key == pygame.K_DOWN:
            self.selected = (self.selected + 1) % len(self.levels)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            return "play"
        elif key == pygame.K_ESCAPE:
            return "quit"
        return None

    # ---------- drawing ----------

    def draw(self, canvas: pygame.Surface, guide: pygame.Surface, layer: TextLayer) -> None:
        width, height = canvas.get_size()
        canvas.fill(PALETTE["bg"])

        # Title bar
        pygame.draw.rect(canvas, PALETTE["hud"], (0, 0, width, 27))
        layer.add("FROZEN PATHS", (6, 3), PALETTE["text"])
        layer.add("SELECCIONA UN NIVEL", (6, 14), PALETTE["muted"])

        self._draw_list(canvas, layer)
        preview_top = LIST_TOP + len(self.levels) * ROW_HEIGHT + 8
        self._draw_preview(canvas, preview_top, guide, layer)

        footer_y = height - 10
        x = 4
        for key, label in (("FLECHAS", "MOVER"), ("ENTER", "JUGAR"), ("ESC", "SALIR")):
            x += layer.control_hint(canvas, key, label, x, footer_y) + 3

    def _draw_list(self, canvas: pygame.Surface, layer: TextLayer) -> None:
        width = canvas.get_width()
        for i, level in enumerate(self.levels):
            y = LIST_TOP + i * ROW_HEIGHT
            selected = i == self.selected
            if selected:
                pygame.draw.rect(canvas, PALETTE["hud"], (2, y - 3, width - 4, ROW_HEIGHT - 1))
                layer.add(">", (5, y), PALETTE["gold"])

            color = PALETTE["gold"] if selected else PALETTE["text"]
            title = fit(f"{self.labels[i]}: {level.name}", width - 52)
            layer.add(title, (15, y), color)

            # Check mark for completed levels, board size on the right
            size = f"{level.rows}x{level.cols}"
            if i in self.best_scores:
                size = "ok " + size
            layer.add(size, (width - text_width(size) - 4, y), PALETTE["muted"])

    def _draw_preview(self, canvas: pygame.Surface, top: int, guide: pygame.Surface, layer: TextLayer) -> None:
        width = canvas.get_width()
        level = self.levels[self.selected]

        # Miniature board centred on the left half
        board_w = level.cols * MINI_CELL
        x0 = (width // 2 - board_w) // 2
        for r in range(level.rows):
            for c in range(level.cols):
                cell = (r, c)
                if cell in level.blocked:
                    color = PALETTE["rock"]
                elif cell == level.start:
                    color = PALETTE["start"]
                elif cell in level.iceberg_of:
                    color = PALETTE["berg_mid"]
                else:
                    color = PALETTE["ice"]
                rect = (x0 + c * MINI_CELL, top + r * MINI_CELL, MINI_CELL - 1, MINI_CELL - 1)
                pygame.draw.rect(canvas, color, rect)

        # Level info on the right half
        info_x = width // 2 + 4
        tag, tag_color = ("POSIBLE", "win") if self.feasibility[self.selected] else ("IMPOSIBLE", "lose")
        layer.add(tag, (info_x, top), PALETTE[tag_color])

        cells = len(level.graph.vertices)
        layer.add(f"Celdas {cells}", (info_x, top + 9), PALETTE["muted"])

        best = self.best_scores.get(self.selected)
        best_text = "Mejor -" if best is None else f"Mejor {best}"
        layer.add(best_text, (info_x, top + 18), PALETTE["gold"])

        canvas.blit(guide, (width - guide.get_width() - 4, top + 14))
