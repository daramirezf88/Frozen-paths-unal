"""Game loop: level menu, manual play and optimal solution overlay."""

from pathlib import Path

import pygame

from frozen_paths.analysis import hamiltonian_path_feasible
from frozen_paths.game.config import (
    FOOTER_HEIGHT, FPS, HUD_HEIGHT, MARGIN, MIN_PANEL_HEIGHT, MIN_WIDTH, PALETTE, SCALE, TILE,
)
from frozen_paths.game.menu import LevelMenu
from frozen_paths.game.pixel_art import SpriteSheet
from frozen_paths.game.text import TextLayer, fit, text_width, wrap
from frozen_paths.graph import Cell
from frozen_paths.level import level_labels, load_level
from frozen_paths.logic import Question, QuestionGenerator
from frozen_paths.solver import Solution, solve

KEY_TO_DIR = {
    pygame.K_UP: (-1, 0),
    pygame.K_DOWN: (1, 0),
    pygame.K_LEFT: (0, -1),
    pygame.K_RIGHT: (0, 1),
}

CONTROLS = "Flechas Z:deshacer R:reset S:sol Esc:menu"
PANEL_HINT = "V:VERDADERO F:FALSO Esc:cancelar"
LINE_H = 7  # alto de una linea de texto en el panel (art pixels)


class Game:
    def __init__(self, level_paths: list[Path], start_index: int | None = None) -> None:
        pygame.init()
        pygame.display.set_caption("Frozen Paths")
        self.sprites = SpriteSheet()
        self.layer = TextLayer()  # textos nitidos, se pintan tras escalar
        self.clock = pygame.time.Clock()

        # All levels are parsed up front: the menu needs their size and feasibility
        self.levels = []
        self.feasibility = []
        for path in level_paths:
            level = load_level(path)
            feasible, _ = hamiltonian_path_feasible(level.graph, level.start)
            self.levels.append(level)
            self.feasibility.append(feasible)

        self.labels = level_labels(self.levels)
        self.questions = QuestionGenerator()  # preguntas nuevas en cada iceberg
        self.best_scores: dict[int, int] = {}  # level index -> best completed score
        self.menu = LevelMenu(self.levels, self.feasibility, self.best_scores, self.labels)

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
        self.broken: set[Cell] = set()  # celdas de iceberg ya rotas
        self.pending: tuple[Cell, frozenset[Cell], Question] | None = None  # iceberg con pregunta en pantalla
        self.message: tuple[str, str] | None = None  # (texto, color) para el pie
        self.errors = 0

    def _resize(self) -> None:
        board_w = self.level.cols * TILE
        board_h = self.level.rows * TILE
        width = max(board_w + 2 * MARGIN, MIN_WIDTH)
        height = HUD_HEIGHT + board_h + 2 * MARGIN + FOOTER_HEIGHT
        if self.level.icebergs:
            height = max(height, MIN_PANEL_HEIGHT)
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
        r, c = self.path[-1]
        target = (r + dr, c + dc)
        graph = self.level.graph
        if not graph.has_edge(self.path[-1], target) or target in self.path:
            return
        if target in self.level.iceberg_of and target not in self.broken:
            self.pending = (target, self.level.iceberg_of[target], self.questions.next())  # hay que romper el hielo
            return
        self._advance(target)

    def _advance(self, target: Cell) -> None:
        self.score += self.level.graph.weight(self.path[-1], target)
        self.path.append(target)
        if self.won:
            previous = self.best_scores.get(self.index, -1)
            self.best_scores[self.index] = max(previous, self.score)

    def answer_iceberg(self, key: int) -> None:
        """Responde la pregunta del iceberg con V (verdadero) o F (falso)."""
        if key == pygame.K_ESCAPE:
            self.pending = None
            return
        if key not in (pygame.K_v, pygame.K_f):
            return
        target, group, question = self.pending
        self.pending = None
        if (key == pygame.K_v) == question.answer:
            self.broken |= group  # se rompe el iceberg completo
            self.message = (f"¡Hielo roto! {question.explanation}", "win")
            self._advance(target)
        else:
            self.errors += 1
            self.message = (f"Incorrecto: {question.explanation}", "lose")

    def undo(self) -> None:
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

        if self.pending is not None:  # mientras hay pregunta, solo V / F / Esc
            self.answer_iceberg(key)
            return True

        self.message = None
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
        self.layer.add(msg, pos, PALETTE[color])

    def text_right(self, msg: str, y: int, color: str = "text") -> None:
        x = self.canvas.get_width() - text_width(msg) - 4
        self.text(msg, (x, y), color)

    def draw(self) -> None:
        self.layer.clear()
        if self.mode == "menu":
            self.menu.draw(self.canvas, self.sprites.skater, self.layer)
        else:
            self.draw_game()
        # Nearest-neighbour upscale = crisp pixels; el texto va encima, a resolucion completa
        pygame.transform.scale(self.canvas, self.screen.get_size(), self.screen)
        self.layer.draw(self.screen)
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
        if self.pending is not None:
            self.draw_question()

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
                if cell in self.level.iceberg_of and cell not in self.broken:
                    berg = self.sprites.iceberg if (r + c) % 2 == 0 else self.sprites.iceberg_flip
                    self.canvas.blit(berg, pos)

        # Start marker: small green corner
        x, y = self.cell_pos(self.level.start)
        pygame.draw.rect(self.canvas, PALETTE["start"], (x + 1, y + 1, 3, 3))

    def draw_weights(self) -> None:
        """Badge on edges heavier than 1, placed on the shared tile border."""
        for u, v, w in self.level.graph.edges():
            if w <= 1:
                continue
            (x1, y1), (x2, y2) = self.cell_center(u), self.cell_center(v)
            mx, my = (x1 + x2) // 2, (y1 + y2) // 2
            badge = pygame.Rect(0, 0, 9, 9)
            badge.center = (mx, my)
            pygame.draw.rect(self.canvas, PALETTE["outline"], badge)
            pygame.draw.rect(self.canvas, PALETTE["gold"], badge.inflate(-2, -2))
            self.layer.add_centered(str(w), badge.center, PALETTE["outline"])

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

        title = f"{self.labels[self.index]}: {self.level.name}"
        self.text(title, (4, 4))
        tag, color = ("Viable", "win") if self.feasible else ("Imposible", "lose")
        self.text_right(tag, 4, color)

        stats = f"Puntos {self.score}  Celdas {len(self.path)}/{self.total_cells}"
        if self.level.icebergs:
            stats = f"Puntos {self.score} Celdas {len(self.path)}/{self.total_cells} Fallos {self.errors}"
        self.text(stats, (4, 13), "muted")
        if self.solved:
            best = "-" if self.solution is None else str(self.solution.score)
            self.text_right(f"Óptimo {best}", 13, "gold")

    def draw_footer(self) -> None:
        y = self.canvas.get_height() - FOOTER_HEIGHT + 1
        if self.won:
            self.text("¡Pista completa! N: siguiente", (4, y), "win")
        elif self.message is not None:
            msg, color = self.message
            self.text(fit(msg, self.canvas.get_width() - 8), (4, y), color)
        elif self.stuck:
            self.text("Sin salida. Z deshacer / R reiniciar", (4, y), "lose")
        else:
            self.text(CONTROLS, (4, y), "muted")

    def draw_question(self) -> None:
        """Panel centrado con la pregunta del iceberg."""
        _, _, question = self.pending
        width, height = self.canvas.get_size()
        max_width = width - 16  # ancho util del panel, en pixeles de arte
        body = [(chunk, "text") for line in question.lines for chunk in wrap(line, max_width)]
        body += [(chunk, "gold") for chunk in wrap(question.ask, max_width)]

        panel_h = 8 + LINE_H + len(body) * LINE_H + LINE_H + 4  # titulo + cuerpo + ayuda
        free = height - HUD_HEIGHT - FOOTER_HEIGHT
        panel = pygame.Rect(4, HUD_HEIGHT + max((free - panel_h) // 2, 1), width - 8, panel_h)
        pygame.draw.rect(self.canvas, PALETTE["hud"], panel)
        pygame.draw.rect(self.canvas, PALETTE["berg_dark"], panel, 1)

        y = panel.y + 4
        self.text(question.title, (panel.x + 4, y), "berg_mid")
        y += LINE_H + 2
        for chunk, color in body:
            self.text(chunk, (panel.x + 4, y), color)
            y += LINE_H
        self.text(PANEL_HINT, (panel.x + 4, y + 1), "muted")

    # ---------- loop ----------

    def run(self) -> None:
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    running = self.handle_key(event.key)
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
