"""Level selection screen."""

import pygame

from frozen_paths.game.config import FOOTER_HEIGHT, HUD_HEIGHT, PALETTE
from frozen_paths.game.pixel_font import TextLayer, fit, text_width
from frozen_paths.game.ui import hint_row, hint_row_width, panel, rounded_rect
from frozen_paths.level import Level

ROW_HEIGHT = 15
LIST_TOP = HUD_HEIGHT + 8
MINI_CELL = 7  # preview cell size in art pixels


def stars_for(score: int, optimum: int | None) -> int:
    """1 to 3 stars comparing the player's score with the optimal route."""
    if optimum is None or optimum <= 0:
        return 0
    if score >= optimum:
        return 3
    if score >= 0.8 * optimum:
        return 2
    return 1


class LevelMenu:
    def __init__(self, levels: list[Level], feasibility: list[bool], best_scores: dict[int, int],
                 labels: list[str]) -> None:
        self.levels = levels
        self.labels = labels  # 'Tutorial 1', 'Nivel 1', ...
        self.feasibility = feasibility
        self.best_scores = best_scores  # shared with Game, filled when a level is completed
        self.selected = 0

    def handle_key(self, key: int) -> str | None:
        """Returns 'play', 'quit', 'move' or None."""
        if key == pygame.K_UP:
            self.selected = (self.selected - 1) % len(self.levels)
            return "move"
        if key == pygame.K_DOWN:
            self.selected = (self.selected + 1) % len(self.levels)
            return "move"
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            return "play"
        if key == pygame.K_ESCAPE:
            return "quit"
        return None

    # ---------- drawing ----------

    def draw(self, canvas: pygame.Surface, guide: pygame.Surface, layer: TextLayer) -> list:
        """Draws the menu and returns clickable rows as (rect, index)."""
        width, height = canvas.get_size()
        canvas.fill(PALETTE["bg"])

        pygame.draw.rect(canvas, PALETTE["hud"], (0, 0, width, HUD_HEIGHT))
        pygame.draw.line(canvas, PALETTE["panel_edge"], (0, HUD_HEIGHT), (width, HUD_HEIGHT))
        layer.add("FROZEN PATHS", (6, 4), PALETTE["text"])
        layer.add("ELIGE UN NIVEL", (6, 12), PALETTE["muted"])

        list_w = width * 3 // 5 - 6
        targets = self._draw_list(canvas, layer, list_w)
        self._draw_preview(canvas, pygame.Rect(list_w + 10, LIST_TOP - 3, width - list_w - 16,
                                               height - LIST_TOP - FOOTER_HEIGHT - 4), guide, layer)

        hints = [("↑↓", "ELEGIR"), ("ENTER", "JUGAR"), ("ESC", "SALIR")]
        hint_row(canvas, layer, hints, (width - hint_row_width(hints)) // 2, height - 12)
        return targets

    def _draw_list(self, canvas: pygame.Surface, layer: TextLayer, list_w: int) -> list:
        targets = []
        for i, level in enumerate(self.levels):
            y = LIST_TOP + i * ROW_HEIGHT
            row = pygame.Rect(5, y - 3, list_w, ROW_HEIGHT - 2)
            selected = i == self.selected
            if selected:
                panel(canvas, row, fill="panel", border="gold", shadow=False)
                layer.add(">", (row.x + 3, y + 1.5), PALETTE["gold"])
            else:
                rounded_rect(canvas, row, PALETTE["bg_dark"])
            targets.append((row, i))

            color = PALETTE["gold"] if selected else PALETTE["text"]
            layer.add(self.labels[i].upper(), (row.x + 9, y - 0.5), color)
            layer.add(fit(level.name, list_w - 40), (row.x + 9, y + 4.5), PALETTE["muted"])
            if i in self.best_scores:
                layer.add("✓", (row.right - 7, y + 1.5), PALETTE["win"])
        return targets

    def _draw_preview(self, canvas: pygame.Surface, area: pygame.Rect, guide: pygame.Surface,
                      layer: TextLayer) -> None:
        panel(canvas, area)
        level = self.levels[self.selected]

        board_w = level.cols * MINI_CELL
        x0 = area.centerx - board_w // 2
        top = area.y + 6
        for r in range(level.rows):
            for c in range(level.cols):
                cell = (r, c)
                if cell in level.water:
                    color = PALETTE["water"]
                elif cell in level.blocked:
                    color = PALETTE["rock"]
                elif cell == level.start:
                    color = PALETTE["start"]
                elif cell in level.iceberg_of:
                    color = PALETTE["berg_light"]
                else:
                    color = PALETTE["ice"]
                pygame.draw.rect(canvas, color, (x0 + c * MINI_CELL, top + r * MINI_CELL, MINI_CELL - 1, MINI_CELL - 1))

        y = top + level.rows * MINI_CELL + 5
        x = area.x + 6
        tag, tag_color = ("POSIBLE", "win") if self.feasibility[self.selected] else ("IMPOSIBLE", "lose")
        layer.add(tag, (x, y), PALETTE[tag_color])
        layer.add(f"{level.rows}X{level.cols}", (area.right - 6 - text_width(f"{level.rows}X{level.cols}"), y),
                  PALETTE["muted"])
        best = self.best_scores.get(self.selected)
        layer.add("MEJOR: -" if best is None else f"MEJOR: {best}", (x, y + 7), PALETTE["gold"])
        if level.icebergs:
            layer.add(f"ICEBERGS: {len(level.icebergs)}", (x, y + 14), PALETTE["muted"])
        canvas.blit(guide, (area.right - guide.get_width() - 2, area.bottom - guide.get_height() - 3))
