"""Game loop: level menu, manual play and optimal solution overlay."""

from pathlib import Path

import pygame

from frozen_paths.analysis import hamiltonian_path_feasible
from frozen_paths.game.config import (
    FOOTER_HEIGHT, FPS, HUD_HEIGHT, MARGIN, MIN_PANEL_HEIGHT, MIN_WIDTH, PALETTE, SCALE, TILE,
)
from frozen_paths.game.audio import play_intro_chime
from frozen_paths.game.menu import LevelMenu
from frozen_paths.game.pixel_art import SpriteSheet
from frozen_paths.game.pixel_font import TextLayer, fit, text_width, wrap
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

LINE_H = 8


class Game:
    def __init__(self, level_paths: list[Path], start_index: int | None = None) -> None:
        pygame.init()
        pygame.display.set_caption("Frozen Paths")
        self.sprites = SpriteSheet()
        self.layer = TextLayer()
        self.clock = pygame.time.Clock()
        self.started_at = pygame.time.get_ticks()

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
            play_intro_chime()
            self.open_splash()
        else:
            self.load(start_index)

    # ---------- state ----------

    def open_splash(self) -> None:
        self.mode = "splash"
        self._set_canvas(MIN_WIDTH, 144)
        button_width = text_width("ENTER") + text_width("INICIAR") + 14
        self.splash_button = pygame.Rect(
            (MIN_WIDTH - button_width) // 2, self.canvas.get_height() - 19, button_width, 8
        )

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
        self.tutorial_pages = self._tutorial_pages()
        self.tutorial_page: int | None = 0 if self.tutorial_pages else None
        self._resize()
        self.reset()

    def _tutorial_pages(self) -> list[tuple[str, str]]:
        if not self.level.tutorial:
            return []
        stage = sum(level.tutorial for level in self.levels[: self.index + 1])
        if stage == 1:
            return [
                ("BIENVENIDO", "EL OBJETIVO ES VISITAR CADA CASILLA UNA SOLA VEZ Y LOGRAR LA MAYOR PUNTUACIÓN."),
                ("CASILLAS Y PUNTOS", "CADA CASILLA ES UN NODO. LAS LINEAS SON ARISTAS; SU NUMERO ES EL PESO Y LOS PUNTOS QUE GANAS AL CRUZARLAS."),
                ("MUEVETE", "USA LAS FLECHAS PARA DESLIZARTE. PLANEA LA RUTA: NO PUEDES VOLVER A UNA CASILLA YA VISITADA."),
                ("META", "RECORRE TODAS LAS CASILLAS. SI TE EQUIVOCAS DE RUTA, USA Z PARA DESHACER Y PROBAR OTRA VEZ."),
            ]
        if stage == 2:
            return [
                ("ICEBERGS", "LAS CASILLAS ? ESTAN BLOQUEADAS. LAS PIEZAS QUE SE TOCAN FORMAN UN MISMO ICEBERG."),
                ("PREGUNTAS LÓGICAS", "LEE PRIMERO LA PREGUNTA. LOS SÍMBOLOS Y SU LECTURA TE AYUDAN A ENTENDERLA; RESPONDE V O F."),
                ("SI FALLAS", "SI FALLAS, EL ICEBERG NO SE ROMPE Y NO AVANZAS. PUEDES INTENTAR OTRA PREGUNTA; AL ACERTAR, SE ABRE TODO EL GRUPO."),
            ]
        return []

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
        if self.level.icebergs or self.level.tutorial:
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
            if self.index == len(self.levels) - 1:
                self.mode = "ending"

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

    def handle_mouse(self, position: tuple[int, int]) -> None:
        if self.mode != "splash":
            return
        point = (position[0] // SCALE, position[1] // SCALE)
        if self.splash_button.collidepoint(point):
            self.open_menu()

    def handle_key(self, key: int) -> bool:
        """Returns False when the game should quit."""
        if self.mode == "splash":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.open_menu()
            elif key == pygame.K_ESCAPE:
                return False
            return True

        if self.mode == "ending":
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                self.open_menu()
            return True

        if self.mode == "menu":
            action = self.menu.handle_key(key)
            if action == "play":
                self.load(self.menu.selected)
            return action != "quit"

        if self.tutorial_page is not None:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.tutorial_page += 1
                if self.tutorial_page >= len(self.tutorial_pages):
                    self.tutorial_page = None
            elif key == pygame.K_ESCAPE:
                self.tutorial_page = None
            return True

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
        if self.mode == "splash":
            self.draw_splash()
        elif self.mode == "menu":
            self.menu.draw(self.canvas, self.sprites.penguin, self.layer)
        elif self.mode == "ending":
            self.draw_ending()
        else:
            self.draw_game()
            if self.tutorial_page is not None:
                self.draw_tutorial()
        pygame.transform.scale(self.canvas, self.screen.get_size(), self.screen)
        self.layer.draw(self.screen)
        pygame.display.flip()

    def draw_splash(self) -> None:
        width, height = self.canvas.get_size()
        self.canvas.fill(PALETTE["bg"])
        elapsed = pygame.time.get_ticks() - self.started_at
        border = "gold" if elapsed // 450 % 2 else "berg_dark"
        pygame.draw.rect(self.canvas, PALETTE[border], (3, 3, width - 6, height - 6), 1)
        pygame.draw.rect(self.canvas, PALETTE["hud"], (7, 7, width - 14, height - 14), 1)
        for index in range(12):
            x = 12 + (index * 37) % (width - 24)
            y = 31 + (index * 19 + elapsed // (180 + index % 3 * 70)) % (height - 62)
            self.canvas.set_at((x, y), PALETTE["ice_light"])
        self.layer.add_centered("FROZEN PATHS", (width // 2, 15), PALETTE["text"])
        self.layer.add_centered("DA GAMES PRESENTA", (width // 2, 25), PALETTE["gold"])

        penguin = pygame.transform.scale(self.sprites.penguin, (32, 32))
        penguin_y = 33 + (elapsed // 350 % 2)
        self.canvas.blit(penguin, (width // 2 - 16, penguin_y))
        self.layer.add_centered("BIENVENIDO A FROZEN PATHS", (width // 2, 73), PALETTE["ice_light"])
        purpose = "RECORRE TODAS LAS CASILLAS UNA VEZ. PLANEA TU RUTA PARA LOGRAR LA MAYOR PUNTUACIÓN."
        for line_num, line in enumerate(wrap(purpose, width - 24)):
            self.layer.add_centered(line, (width // 2, 84 + line_num * LINE_H), PALETTE["muted"])

        self.layer.control_hint(
            self.canvas, "ENTER", "INICIAR", self.splash_button.x, self.splash_button.y
        )

    def draw_ending(self) -> None:
        width, height = self.canvas.get_size()
        self.canvas.fill(PALETTE["bg"])
        pygame.draw.rect(self.canvas, PALETTE["gold"], (4, 4, width - 8, height - 8), 1)
        penguin = pygame.transform.scale(self.sprites.penguin, (48, 48))
        self.canvas.blit(penguin, (width // 2 - 24, 16))
        self.layer.add_centered("ENHORABUENA", (width // 2, 72), PALETTE["gold"])
        self.layer.add_centered("COMPLETASTE TODOS LOS NIVELES", (width // 2, 84), PALETTE["text"])
        self.layer.add_centered("EL PINGUINO TE FELICITA", (width // 2, 96), PALETTE["ice_light"])
        hint_width = text_width("ENTER") + text_width("VOLVER AL MENU") + 14
        self.layer.control_hint(
            self.canvas, "ENTER", "VOLVER AL MENU", (width - hint_width) // 2, height - 19
        )

    def draw_tutorial(self) -> None:
        assert self.tutorial_page is not None
        title, description = self.tutorial_pages[self.tutorial_page]
        width, height = self.canvas.get_size()
        panel = pygame.Rect(5, HUD_HEIGHT + 3, width - 10, height - HUD_HEIGHT - FOOTER_HEIGHT - 6)
        pygame.draw.rect(self.canvas, PALETTE["hud"], panel)
        pygame.draw.rect(self.canvas, PALETTE["gold"], panel, 1)
        self.text(title, (panel.x + 7, panel.y + 6), "gold")

        guide = pygame.transform.scale(self.sprites.penguin, (24, 24))
        self.canvas.blit(guide, (panel.right - 32, panel.y + 5))
        lines = wrap(description, panel.width - 48)
        y = panel.y + 20
        for line in lines:
            self.text(line, (panel.x + 7, y))
            y += LINE_H

        page_label = f"{self.tutorial_page + 1}/{len(self.tutorial_pages)}"
        self.text(page_label, (panel.x + 7, panel.bottom - 22), "muted")
        self.layer.control_hint(self.canvas, "ENTER", "CONTINUAR", panel.x + 7, panel.bottom - 12)
        self.layer.control_hint(self.canvas, "ESC", "SALTAR", panel.x + 100, panel.bottom - 12)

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
        tag, color = ("POSIBLE", "win") if self.feasible else ("IMPOSIBLE", "lose")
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
            self.text("¡NIVEL COMPLETADO! N: SIGUIENTE", (4, y), "win")
        elif self.message is not None:
            msg, color = self.message
            self.text(fit(msg, self.canvas.get_width() - 8), (4, y), color)
        elif self.stuck:
            self.text("SIN SALIDA: Z DESHACER / R REINICIAR", (4, y), "lose")
        else:
            self.text("RESPONDE EN EL PANEL" if self.pending else "CONTROLES", (4, y), "muted")
        if self.pending is None:
            x = 4
            for key, label in (("FLECHAS", "MOVER"), ("Z", "DESHACER"), ("R", "REINICIO")):
                x += self.layer.control_hint(
                    self.canvas, key, label, x, self.canvas.get_height() - 21
                ) + 2
            x = 4
            for key, label in (("S", "SOLUCION"), ("N/P", "NIVEL"), ("ESC", "MENU")):
                x += self.layer.control_hint(
                    self.canvas, key, label, x, self.canvas.get_height() - 10
                ) + 2

    def draw_question(self) -> None:
        """Show the question first, then its symbolic and plain-language forms."""
        _, _, question = self.pending
        width, height = self.canvas.get_size()
        max_width = width - 28
        body = [(chunk, "gold") for chunk in wrap(question.ask, max_width)]
        body += [("SÍMBOLOS", "muted")]
        body += [(chunk, "text") for line in question.symbols for chunk in wrap(line, max_width)]
        body += [("LECTURA", "muted")]
        body += [(chunk, "text") for line in question.lines for chunk in wrap(line, max_width)]
        body += [(chunk, "muted") for chunk in wrap("∧ Y   ∨ O   ¬ NO", max_width)]
        body += [(chunk, "muted") for chunk in wrap("→ SI ENTONCES   ↔ SI Y SOLO SI", max_width)]

        panel_h = 8 + LINE_H + len(body) * LINE_H + 12
        free = height - HUD_HEIGHT - FOOTER_HEIGHT
        panel = pygame.Rect(6, HUD_HEIGHT + max((free - panel_h) // 2, 1), width - 12, panel_h)
        pygame.draw.rect(self.canvas, PALETTE["hud"], panel)
        pygame.draw.rect(self.canvas, PALETTE["berg_dark"], panel, 1)

        y = panel.y + 4
        self.text("PREGUNTA DE " + question.kind.upper(), (panel.x + 6, y), "berg_mid")
        y += LINE_H
        for chunk, color in body:
            self.text(chunk, (panel.x + 6, y), color)
            y += LINE_H
        y += 1
        x = panel.x + 6
        for key, action in (("V", "VERDAD"), ("F", "FALSO"), ("ESC", "CANCELA")):
            x += self.layer.control_hint(self.canvas, key, action, x, y) + 3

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
