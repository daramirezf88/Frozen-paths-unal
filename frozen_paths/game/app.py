"""Game loop: level menu, manual play and optimal solution overlay."""

from pathlib import Path

import pygame

from frozen_paths.analysis import hamiltonian_path_feasible
from frozen_paths.game.config import (
    FOOTER_HEIGHT, FPS, HUD_HEIGHT, MARGIN, MIN_WIDTH, PALETTE, SCALE, TILE,
)
from frozen_paths.game.menu import LevelMenu
from frozen_paths.game.pixel_art import SpriteSheet
from frozen_paths.game.pixel_font import render_text, text_width
from frozen_paths.graph import Cell
from frozen_paths.level import InteractiveQuestion, load_level
from frozen_paths.solver import Solution, solve

KEY_TO_DIR = {
    pygame.K_UP: (-1, 0),
    pygame.K_DOWN: (1, 0),
    pygame.K_LEFT: (0, -1),
    pygame.K_RIGHT: (0, 1),
}

CONTROLS = "Flechas Z:deshacer R:reset S:sol Esc:menu"


class Game:
    def __init__(self, level_paths: list[Path], start_index: int | None = None) -> None:
        pygame.init()
        pygame.display.set_caption("Frozen Paths")
        self.sprites = SpriteSheet()
        self.clock = pygame.time.Clock()

        # All levels are parsed up front: the menu needs their size and feasibility
        self.levels = []
        self.feasibility = []
        for path in level_paths:
            level = load_level(path)
            feasible, _ = hamiltonian_path_feasible(level.graph, level.start)
            self.levels.append(level)
            self.feasibility.append(feasible)

        self.best_scores: dict[int, int] = {}  # level index -> best completed score
        self.menu = LevelMenu(self.levels, self.feasibility, self.best_scores)

        if start_index is None:
            self.open_menu()
        else:
            self.load(start_index)

    # ---------- state ----------

    def open_menu(self) -> None:
        self.mode = "menu"
        self._set_canvas(*self.menu.size())

    def load(self, index: int) -> None:
        self.mode = "play"
        self.index = index % len(self.levels)
        self.menu.selected = self.index
        self.level = self.levels[self.index]
        self.feasible = self.feasibility[self.index]
        self.solution: Solution | None = None
        self.solved = False  # solver already ran (solution may still be None)
        self.show_solution = False
        self._resize()
        self.reset()

    def reset(self) -> None:
        self.path: list[Cell] = [self.level.start]
        self.score = 0
        self.answered_questions: set[Cell] = set()
        self.active_question: Cell | None = None
        self.question_buttons: list[tuple[pygame.Rect, bool]] = []
        self._activate_question(self.level.start)

    def _resize(self) -> None:
        board_w = self.level.cols * TILE
        board_h = self.level.rows * TILE
        width = max(board_w + 2 * MARGIN, MIN_WIDTH)
        height = HUD_HEIGHT + board_h + 2 * MARGIN + FOOTER_HEIGHT
        self.board_origin = ((width - board_w) // 2, HUD_HEIGHT + MARGIN)
        self._set_canvas(width, height)

    def _set_canvas(self, width: int, height: int) -> None:
        """Low-res canvas where everything is drawn, and the scaled window."""
        self.canvas = pygame.Surface((width, height))
        self.screen = pygame.display.set_mode((width * SCALE, height * SCALE))

    @property
    def total_cells(self) -> int:
        return len(self.level.graph.vertices)

    @property
    def won(self) -> bool:
        return len(self.path) == self.total_cells

    @property
    def stuck(self) -> bool:
        if self.won:
            return False
        visited = set(self.path)
        for nb in self.level.graph.neighbors(self.path[-1]):
            if nb not in visited:
                return False
        return True

    def try_move(self, dr: int, dc: int) -> None:
        if self.active_question is not None:
            return
        r, c = self.path[-1]
        target = (r + dr, c + dc)
        graph = self.level.graph
        if not graph.has_edge(self.path[-1], target) or target in self.path:
            return
        self.score += graph.weight(self.path[-1], target)
        self.path.append(target)
        self._activate_question(target)
        if self.won:
            previous = self.best_scores.get(self.index, -1)
            self.best_scores[self.index] = max(previous, self.score)

    def _activate_question(self, cell: Cell) -> None:
        if cell in self.level.questions and cell not in self.answered_questions:
            self.active_question = cell

    def answer_question(self, correct: bool) -> None:
        if self.active_question is None:
            return
        cell = self.active_question
        question = self.level.questions[cell]
        self.answered_questions.add(cell)
        if correct:
            self.score += question.bonus
        self.active_question = None
        if self.won:
            previous = self.best_scores.get(self.index, -1)
            self.best_scores[self.index] = max(previous, self.score)

    def handle_mouse(self, position: tuple[int, int]) -> None:
        if self.active_question is None:
            return
        # Mouse coordinates are in the upscaled window; buttons use canvas pixels.
        point = (position[0] // SCALE, position[1] // SCALE)
        for rect, correct in self.question_buttons:
            if rect.collidepoint(point):
                self.answer_question(correct)
                return

    def undo(self) -> None:
        if self.active_question is not None:
            return
        if len(self.path) > 1:
            last = self.path.pop()
            self.score -= self.level.graph.weight(self.path[-1], last)

    def toggle_solution(self) -> None:
        if not self.solved:
            self.solution = solve(self.level.graph, self.level.start)
            self.solved = True
        self.show_solution = not self.show_solution

    # ---------- input ----------

    def handle_key(self, key: int) -> bool:
        """Returns False when the game should quit."""
        if self.mode == "menu":
            action = self.menu.handle_key(key)
            if action == "play":
                self.load(self.menu.selected)
            return action != "quit"

        if self.active_question is not None:
            if key == pygame.K_1:
                self.answer_question(True)
            elif key == pygame.K_2:
                self.answer_question(False)
            return True

        if key == pygame.K_ESCAPE:
            self.open_menu()
        if key in KEY_TO_DIR:
            self.try_move(*KEY_TO_DIR[key])
        elif key in (pygame.K_z, pygame.K_BACKSPACE):
            self.undo()
        elif key == pygame.K_r:
            self.reset()
        elif key == pygame.K_s:
            self.toggle_solution()
        elif key == pygame.K_n:
            self.load(self.index + 1)
        elif key == pygame.K_p:
            self.load(self.index - 1)
        return True

    # ---------- drawing ----------

    def cell_pos(self, cell: Cell) -> tuple[int, int]:
        ox, oy = self.board_origin
        return ox + cell[1] * TILE, oy + cell[0] * TILE

    def cell_center(self, cell: Cell) -> tuple[int, int]:
        x, y = self.cell_pos(cell)
        return x + TILE // 2, y + TILE // 2

    def text(self, msg: str, pos: tuple[int, int], color: str = "text") -> None:
        self.canvas.blit(render_text(msg, PALETTE[color]), pos)

    def text_right(self, msg: str, y: int, color: str = "text") -> None:
        x = self.canvas.get_width() - text_width(msg) - 4
        self.text(msg, (x, y), color)

    def draw(self) -> None:
        if self.mode == "menu":
            self.menu.draw(self.canvas, self.sprites.skater)
        else:
            self.draw_game()
        # Nearest-neighbour upscale = crisp pixels
        pygame.transform.scale(self.canvas, self.screen.get_size(), self.screen)
        pygame.display.flip()

    def draw_game(self) -> None:
        self.canvas.fill(PALETTE["bg"])
        self.draw_board()
        self.draw_trail()
        if self.show_solution:
            self.draw_solution()
        self.draw_weights()
        self.canvas.blit(self.sprites.skater, self.cell_pos(self.path[-1]))
        self.draw_hud()
        self.draw_footer()
        if self.active_question is not None:
            self.draw_question_popup()

    def draw_board(self) -> None:
        visited = set(self.path)
        for r in range(self.level.rows):
            for c in range(self.level.cols):
                cell = (r, c)
                pos = self.cell_pos(cell)
                if cell in self.level.blocked:
                    self.canvas.blit(self.sprites.ice, pos)
                    self.canvas.blit(self.sprites.rock, pos)
                elif cell in visited:
                    self.canvas.blit(self.sprites.ice_visited, pos)
                else:
                    self.canvas.blit(self.sprites.ice, pos)

        # Start marker: small green corner
        x, y = self.cell_pos(self.level.start)
        pygame.draw.rect(self.canvas, PALETTE["start"], (x + 1, y + 1, 3, 3))

        for cell in self.level.questions:
            x, y = self.cell_pos(cell)
            badge = pygame.Rect(x + TILE - 8, y + 1, 7, 8)
            color = PALETTE["muted"] if cell in self.answered_questions else PALETTE["question"]
            pygame.draw.rect(self.canvas, PALETTE["outline"], badge)
            pygame.draw.rect(self.canvas, color, badge.inflate(-2, -2))
            self.canvas.blit(render_text("?", PALETTE["outline"]), (badge.x + 2, badge.y + 1))

    def draw_weights(self) -> None:
        """Badge on edges heavier than 1, placed on the shared tile border."""
        for u, v, w in self.level.graph.edges():
            if w <= 1:
                continue
            (x1, y1), (x2, y2) = self.cell_center(u), self.cell_center(v)
            mx, my = (x1 + x2) // 2, (y1 + y2) // 2
            label = render_text(str(w), PALETTE["outline"])
            badge = pygame.Rect(0, 0, label.get_width() + 4, label.get_height() + 4)
            badge.center = (mx, my)
            pygame.draw.rect(self.canvas, PALETTE["outline"], badge)
            pygame.draw.rect(self.canvas, PALETTE["gold"], badge.inflate(-2, -2))
            self.canvas.blit(label, (badge.x + 2, badge.y + 2))

    def draw_trail(self) -> None:
        if len(self.path) > 1:
            points = [self.cell_center(c) for c in self.path]
            pygame.draw.lines(self.canvas, PALETTE["trail"], False, points, 1)

    def draw_solution(self) -> None:
        if self.solution is None:
            return
        points = [self.cell_center(c) for c in self.solution.path]
        pygame.draw.lines(self.canvas, PALETTE["solution"], False, points, 2)
        end_x, end_y = points[-1]
        pygame.draw.rect(self.canvas, PALETTE["solution"], (end_x - 2, end_y - 2, 5, 5))

    def draw_hud(self) -> None:
        width = self.canvas.get_width()
        pygame.draw.rect(self.canvas, PALETTE["hud"], (0, 0, width, HUD_HEIGHT))

        title = f"{self.index + 1}/{len(self.levels)} {self.level.name}"
        self.text(title, (4, 4))
        tag, color = ("Viable", "win") if self.feasible else ("Imposible", "lose")
        self.text_right(tag, 4, color)

        stats = f"Puntos {self.score}  Celdas {len(self.path)}/{self.total_cells}"
        self.text(stats, (4, 13), "muted")
        if self.solved:
            best = "-" if self.solution is None else str(self.solution.score)
            self.text_right(f"Optimo {best}", 13, "gold")

    def draw_footer(self) -> None:
        y = self.canvas.get_height() - FOOTER_HEIGHT + 1
        if self.won:
            self.text("Pista completa! N: siguiente", (4, y), "win")
        elif self.stuck:
            self.text("Sin salida. Z deshacer / R reset", (4, y), "lose")
        else:
            self.text(CONTROLS, (4, y), "muted")

    def draw_question_popup(self) -> None:
        question: InteractiveQuestion = self.level.questions[self.active_question]
        width, height = self.canvas.get_size()
        panel_w = min(width - 8, 156)
        text_w = panel_w - 16
        lines: list[str] = []
        line = ""
        for word in question.prompt.split():
            candidate = word if not line else f"{line} {word}"
            if line and text_width(candidate) > text_w:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)

        button_w, button_h, gap = panel_w - 20, 12, 3
        panel_h = 18 + len(lines) * 7 + 4 + button_h * 2 + gap + 6
        panel = pygame.Rect((width - panel_w) // 2, (height - panel_h) // 2, panel_w, panel_h)

        veil = pygame.Surface((width, height), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        self.canvas.blit(veil, (0, 0))
        pygame.draw.rect(self.canvas, PALETTE["outline"], panel)
        pygame.draw.rect(self.canvas, PALETTE["modal"], panel.inflate(-2, -2))
        pygame.draw.rect(self.canvas, PALETTE["question"], (panel.x + 2, panel.y + 2, panel_w - 4, 2))

        text_y = panel.y + 8
        for line in lines:
            text = render_text(line, PALETTE["text"])
            self.canvas.blit(text, (panel.centerx - text.get_width() // 2, text_y))
            text_y += 7

        self.question_buttons = []
        options = ((True, "Respuesta correcta"), (False, "Respuesta incorrecta"))
        for correct, label in options:
            rect = pygame.Rect(panel.centerx - button_w // 2, text_y + 3, button_w, button_h)
            pygame.draw.rect(self.canvas, PALETTE["outline"], rect)
            pygame.draw.rect(self.canvas, PALETTE["button"], rect.inflate(-2, -2))
            text = render_text(label, PALETTE["text"])
            self.canvas.blit(text, (rect.centerx - text.get_width() // 2, rect.centery - text.get_height() // 2))
            self.question_buttons.append((rect, correct))
            text_y += button_h + gap

    # ---------- loop ----------

    def run(self) -> None:
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    running = self.handle_key(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_mouse(event.pos)
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
