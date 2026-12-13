"""Game loop: studio intro, title screen, tutorials, play, logic icebergs and results."""

import asyncio
import math
import random
import threading
from dataclasses import dataclass, field
from pathlib import Path

import pygame

from frozen_paths.analysis import hamiltonian_path_feasible
from frozen_paths.game import audio, ui
from frozen_paths.game.config import (
    FOOTER_HEIGHT, FPS, GAP, HUD_HEIGHT, MARGIN, MIN_HEIGHT, MIN_WIDTH, PALETTE, SCALE, SIDE_W, TILE,
)
from frozen_paths.game.intro import IMPACT, LETTER_STEP, LETTERS_START, STUDIO_WORD, StudioIntro
from frozen_paths.game.menu import LevelMenu, stars_for
from frozen_paths.game.pixel_art import SpriteSheet
from frozen_paths.game.pixel_font import LINE_H, TextLayer, text_height, text_width, wrap
from frozen_paths.graph import Cell
from frozen_paths.level import level_labels, load_level
from frozen_paths.logic import Question, QuestionGenerator
from frozen_paths.solver import Solution, solve, solve_steps

KEY_TO_DIR = {
    pygame.K_UP: (-1, 0),
    pygame.K_DOWN: (1, 0),
    pygame.K_LEFT: (0, -1),
    pygame.K_RIGHT: (0, 1),
}

# Key caps drawn on screen can also be clicked: label -> key it presses
HINT_KEYS = {
    "ENTER": pygame.K_RETURN, "ESC": pygame.K_ESCAPE, "V": pygame.K_v, "F": pygame.K_f,
    "R": pygame.K_r, "Z": pygame.K_z, "S": pygame.K_s,
}

SLIDE_TIME = 0.09    # seconds for the skater to glide one tile
BUBBLE_POP = 0.16    # seconds for a speech bubble to grow out of the penguin
BUBBLE_PAD = 5

# Tutorial pages: (title, text or list of lines, element to highlight on the board)
TUTORIALS = {
    1: [
        ("¡HOLA!", "Soy tu guía en el hielo. Tu meta: pasar por TODAS las casillas, una sola vez cada una.",
         "skater"),
        ("PUNTOS", "Cada casilla es un nodo y cada paso es una arista. Las placas doradas son pesos: dan más puntos.",
         "weights"),
        ("MOVERTE", "Usa las flechas. No puedes volver a una casilla ya visitada (se pone oscura).", "skater"),
        ("SI TE ATASCAS", "Z deshace el último paso y R reinicia. S muestra una ruta con el máximo puntaje "
                          "(suele haber varias).", None),
    ],
    2: [
        ("ICEBERGS", "Los icebergs ? bloquean el paso. Choca contra uno y te haré una pregunta de lógica.",
         "icebergs"),
        ("SÍMBOLOS", ["∧  Y", "∨  O", "¬  NO", "→  SI ... ENTONCES", "↔  SI Y SOLO SI"], None),
        ("RESPONDE", "Pulsa V si es verdadero o F si es falso. Si aciertas se rompe todo el iceberg; "
                     "si fallas, sale otra pregunta.", "icebergs"),
    ],
}


@dataclass
class Speech:
    """What the penguin says in its bubble."""

    key: tuple  # identity: when it changes the bubble pops out again
    title: str
    title_color: str
    lines: list[tuple[str, str, int]]  # (text, color, font size)
    hints: list[tuple[str, str]] = field(default_factory=list)
    mood: str = "open"  # penguin eyes: open, closed or happy


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    color: tuple[int, int, int]
    size: int = 1
    age: float = 0.0


class Game:
    def __init__(
        self,
        level_paths: list[Path],
        start_index: int | None = None,
        skip_intro: bool = False,
        web_mode: bool = False,
    ) -> None:
        pygame.init()
        pygame.display.set_caption("Frozen Paths")
        self.web_mode = web_mode
        self.sprites = SpriteSheet()
        self.layer = TextLayer()
        self.clock = pygame.time.Clock()
        self.rng = random.Random()
        self.particles: list[Particle] = []
        self.click_targets: list[tuple[pygame.Rect, int]] = []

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
        self.optimal: dict[int, Solution | None] = {}  # filled by the solver
        self.solver_threads: dict[int, threading.Thread] = {}
        self.solver_tasks: dict[int, asyncio.Task[None]] = {}
        self.pending_solver_indices: set[int] = set()
        self.menu = LevelMenu(self.levels, self.feasibility, self.best_scores, self.labels)

        # One fixed window for every screen: big enough for the largest board
        widest = max(level.cols for level in self.levels) * TILE
        tallest = max(level.rows for level in self.levels) * TILE
        width = max(MARGIN + widest + GAP + SIDE_W + MARGIN, MIN_WIDTH)
        height = max(HUD_HEIGHT + 2 * MARGIN + tallest + FOOTER_HEIGHT, MIN_HEIGHT)
        # Both surfaces are created before the window so they stay opaque RGB; the scaled copy is
        # blitted (not scaled straight into the window) so macOS' ARGB window gets alpha = 255
        self.canvas = pygame.Surface((width, height))
        self.scaled = pygame.Surface((width * SCALE, height * SCALE))
        self.screen = pygame.display.set_mode(self.scaled.get_size())
        self.board_area = pygame.Rect(MARGIN, HUD_HEIGHT + MARGIN, width - 2 * MARGIN - GAP - SIDE_W,
                                      height - HUD_HEIGHT - FOOTER_HEIGHT - 2 * MARGIN)
        self.side = pygame.Rect(width - MARGIN - SIDE_W, HUD_HEIGHT + 3, SIDE_W,
                                height - HUD_HEIGHT - FOOTER_HEIGHT - 5)
        self.backdrop = self._build_backdrop()
        audio.preload()

        if start_index is not None:
            self.load(start_index)
        elif skip_intro:
            self.open_splash()
        else:
            self.open_intro()

    # ---------- time ----------

    def now(self) -> float:
        return pygame.time.get_ticks() / 1000

    def elapsed(self) -> float:
        return self.now() - self.mode_started

    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        self.mode_started = self.now()
        self.particles.clear()

    # ---------- screens ----------

    def open_intro(self) -> None:
        self.intro = StudioIntro(self.canvas.get_size())
        audio.play_intro(IMPACT, LETTERS_START, LETTER_STEP, len(STUDIO_WORD))
        self._set_mode("intro")  # after building the sound so animation and audio stay in sync

    def open_splash(self) -> None:
        self._set_mode("splash")
        width = self.canvas.get_width()
        self.splash_button = pygame.Rect(width // 2 - 33, 86, 66, 19)

    def start_game(self) -> None:
        """START: go straight to the first tutorial."""
        audio.play("start")
        self.load(0)

    def open_menu(self) -> None:
        self._set_mode("menu")

    def open_ending(self) -> None:
        self._set_mode("ending")
        audio.play("win")

    def load(self, index: int) -> None:
        self._set_mode("play")
        self.index = index % len(self.levels)
        self.menu.selected = self.index
        self.level = self.levels[self.index]
        self.feasible = self.feasibility[self.index]
        self.solution: Solution | None = None
        self.solved = False  # solution requested (shown in the HUD)
        self.show_solution = False
        self.tutorial_pages = self._tutorial_pages()
        self.tutorial_page: int | None = 0 if self.tutorial_pages else None
        board_w, board_h = self.level.cols * TILE, self.level.rows * TILE
        self.board_origin = (self.board_area.centerx - board_w // 2, self.board_area.centery - board_h // 2)
        self._start_solver(self.index)
        self.solution = self.optimal.get(self.index)
        self.reset()

    def _tutorial_pages(self) -> list[tuple]:
        if not self.level.tutorial:
            return []
        stage = sum(level.tutorial for level in self.levels[: self.index + 1])
        return TUTORIALS.get(stage, [])

    def reset(self) -> None:
        self.path: list[Cell] = [self.level.start]
        self.score = 0
        self.broken: set[Cell] = set()  # celdas de iceberg ya rotas
        self.pending: tuple[Cell, frozenset[Cell], Question] | None = None  # iceberg con pregunta en pantalla
        self.message: tuple[str, str] | None = None  # ('correct' | 'wrong', explicacion)
        self.errors = 0
        self.slide: tuple[Cell, float] | None = None
        self.won_at: float | None = None
        self.bubble_key: tuple | None = None
        self.bubble_since = self.now()

    # ---------- optimal route (computed in the background) ----------

    def _start_solver(self, index: int) -> None:
        if (index in self.optimal or index in self.solver_threads or index in self.solver_tasks
                or index in self.pending_solver_indices):
            return
        level = self.levels[index]

        if self.web_mode:
            self.pending_solver_indices.add(index)
            return

        def work() -> None:
            self.optimal[index] = solve(level.graph, level.start)

        thread = threading.Thread(target=work, daemon=True)
        self.solver_threads[index] = thread
        thread.start()

    def _start_pending_web_solvers(self) -> None:
        for index in sorted(self.pending_solver_indices):
            self.pending_solver_indices.remove(index)
            self.solver_tasks[index] = asyncio.create_task(self._solve_web_level(index))

    async def _solve_web_level(self, index: int) -> None:
        level = self.levels[index]
        steps = solve_steps(level.graph, level.start)
        try:
            while True:
                for _ in range(256):
                    try:
                        next(steps)
                    except StopIteration as result:
                        self.optimal[index] = result.value
                        if self.index == index:
                            self.solution = result.value
                        return
                await asyncio.sleep(0)
        finally:
            self.solver_tasks.pop(index, None)

    def optimum_score(self) -> int | None:
        solution = self.optimal.get(self.index)
        return None if solution is None else solution.score

    def toggle_solution(self) -> None:
        if self.index not in self.optimal:
            if self.web_mode:
                self._start_solver(self.index)
                self.solved = True
                self.show_solution = not self.show_solution
                return
            else:
                self.solver_threads[self.index].join()
        self.solution = self.optimal[self.index]
        self.solved = True
        self.show_solution = not self.show_solution

    # ---------- rules ----------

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
            audio.play("question")
            return
        self._advance(target)

    def _advance(self, target: Cell) -> None:
        self.slide = (self.path[-1], self.now())
        self.score += self.level.graph.weight(self.path[-1], target)
        self.path.append(target)
        if self.won:
            previous = self.best_scores.get(self.index, -1)
            self.best_scores[self.index] = max(previous, self.score)
            self.won_at = self.now()
            audio.play("win")
            self._confetti()
        elif self.stuck:
            audio.play("stuck")
        else:
            audio.play("move")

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
            self.message = ("correct", question.explanation)
            audio.play("correct")
            self._shatter(group)
            self._advance(target)
        else:
            self.errors += 1
            self.message = ("wrong", question.explanation)
            audio.play("wrong")

    def undo(self) -> None:
        if len(self.path) > 1:
            last = self.path.pop()
            self.score -= self.level.graph.weight(self.path[-1], last)
            self.won_at = None
            self.slide = None
            audio.play("undo")

    def next_level(self) -> None:
        if self.index == len(self.levels) - 1:
            self.open_ending()
        else:
            self.load(self.index + 1)

    # ---------- input ----------

    def handle_mouse(self, position: tuple[int, int]) -> bool:
        point = (position[0] / SCALE, position[1] / SCALE)
        if self.mode == "intro":
            self.open_splash()
            return True
        if self.mode == "splash":
            if self.splash_button.collidepoint(point):
                self.start_game()
            return True
        for rect, key in self.click_targets:
            if rect.collidepoint(point):
                if self.mode == "menu" and key >= 1000:
                    self.menu.selected = key - 1000
                    key = pygame.K_RETURN
                return self.handle_key(key)
        return True

    def handle_key(self, key: int) -> bool:
        """Returns False when the game should quit."""
        if self.mode == "intro":
            self.open_splash()
            return True

        if self.mode == "splash":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start_game()
            elif key == pygame.K_i:
                self.open_intro()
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
                audio.play("start")
                self.load(self.menu.selected)
            elif action == "move":
                audio.play("blip")
            return action != "quit"

        if self.tutorial_page is not None:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                audio.play("blip")
                self.tutorial_page += 1
                if self.tutorial_page >= len(self.tutorial_pages):
                    self.tutorial_page = None
            elif key == pygame.K_ESCAPE:
                self.tutorial_page = None
            return True

        if self.pending is not None:  # mientras hay pregunta, solo V / F / Esc
            self.answer_iceberg(key)
            return True

        if self.won:
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_n):
                self.next_level()
            elif key == pygame.K_r:
                self.reset()
            elif key in (pygame.K_z, pygame.K_BACKSPACE):
                self.undo()
            elif key == pygame.K_ESCAPE:
                self.open_menu()
            return True

        if key in KEY_TO_DIR or key in (pygame.K_z, pygame.K_BACKSPACE, pygame.K_r):
            self.message = None
        if key == pygame.K_ESCAPE:
            self.open_menu()
        elif key in KEY_TO_DIR:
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

    # ---------- effects ----------

    def _shatter(self, group: frozenset[Cell]) -> None:
        for cell in group:
            cx, cy = self.cell_center(cell)
            for _ in range(10):
                angle = self.rng.uniform(0, 2 * math.pi)
                speed = self.rng.uniform(20, 55)
                color = self.rng.choice((PALETTE["berg_light"], PALETTE["berg_mid"], PALETTE["ice_light"]))
                self.particles.append(Particle(cx, cy, math.cos(angle) * speed, math.sin(angle) * speed - 25,
                                               self.rng.uniform(0.35, 0.7), color, self.rng.choice((1, 2))))

    def _confetti(self) -> None:
        width = self.canvas.get_width()
        colors = (PALETTE["gold"], PALETTE["win"], PALETTE["lose"], PALETTE["ice"], PALETTE["text"])
        for _ in range(60):
            x = width / 2 + self.rng.uniform(-60, 60)
            self.particles.append(Particle(x, self.rng.uniform(20, 40), self.rng.uniform(-35, 35),
                                           self.rng.uniform(-70, -20), self.rng.uniform(1.2, 2.2),
                                           self.rng.choice(colors), self.rng.choice((1, 2))))

    def update_particles(self, dt: float) -> None:
        alive = []
        for particle in self.particles:
            particle.age += dt
            if particle.age >= particle.life:
                continue
            particle.vy += 90 * dt
            particle.x += particle.vx * dt
            particle.y += particle.vy * dt
            alive.append(particle)
        self.particles = alive

    def draw_particles(self) -> None:
        for particle in self.particles:
            rect = (round(particle.x), round(particle.y), particle.size, particle.size)
            pygame.draw.rect(self.canvas, particle.color, rect)

    # ---------- drawing helpers ----------

    def cell_pos(self, cell: Cell) -> tuple[int, int]:
        ox, oy = self.board_origin
        return ox + cell[1] * TILE, oy + cell[0] * TILE

    def cell_center(self, cell: Cell) -> tuple[int, int]:
        x, y = self.cell_pos(cell)
        return x + TILE // 2, y + TILE // 2

    def text(self, msg: str, pos: tuple[float, float], color: str = "text", size: int = 2) -> None:
        self.layer.add(msg, pos, PALETTE[color], size)

    def text_right(self, msg: str, y: float, color: str = "text") -> None:
        x = self.canvas.get_width() - text_width(msg) - 5
        self.text(msg, (x, y), color)

    def add_hints(self, hints: list[tuple[str, str]], x: int, y: int, color: str = "text", gap: int = 5) -> None:
        """Draw key hints and make each one clickable."""
        for key, label in hints:
            width = ui.control_hint(self.canvas, self.layer, key, label, x, y, color)
            if key in HINT_KEYS:
                self.click_targets.append((pygame.Rect(x, y, width, ui.KEY_H), HINT_KEYS[key]))
            x += width + gap

    def pulse(self, speed: float = 4.0) -> bool:
        return math.sin(self.now() * speed * math.pi) > 0

    def _build_backdrop(self) -> pygame.Surface:
        """Night sky with stars for the title and ending screens."""
        width, height = self.canvas.get_size()
        sky = pygame.Surface((width, height))
        top, bottom = (8, 12, 28), (36, 60, 108)
        for y in range(height):
            t = y / height
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            pygame.draw.line(sky, color, (0, y), (width, y))
        rng = random.Random(9)
        for _ in range(45):
            x, y = rng.randrange(width), rng.randrange(height * 2 // 3)
            sky.set_at((x, y), (150, 170, 220) if rng.random() < 0.7 else (255, 255, 255))
        return sky

    def draw_snow(self, count: int = 34) -> None:
        width, height = self.canvas.get_size()
        t = self.now()
        for i in range(count):
            speed = 8 + (i * 7) % 13
            x = (i * 53 + math.sin(t * 0.8 + i) * 6) % width
            y = (i * 37 + t * speed) % height
            self.canvas.set_at((int(x), int(y)), PALETTE["ice_light"] if i % 3 else PALETTE["muted"])

    def penguin_sprite(self, mood: str) -> pygame.Surface:
        if mood == "happy":
            return self.sprites.penguin_happy
        blinking = (self.now() % 3.4) < 0.12
        if mood == "closed" or blinking:
            return self.sprites.penguin_blink
        return self.sprites.penguin

    # ---------- frame ----------

    def draw(self) -> None:
        self.layer.clear()
        self.click_targets = []
        if self.mode == "intro":
            self.intro.draw(self.canvas, self.layer, self.elapsed())
        elif self.mode == "splash":
            self.draw_splash()
        elif self.mode == "menu":
            for rect, index in self.menu.draw(self.canvas, self.sprites.penguin, self.layer):
                self.click_targets.append((rect, 1000 + index))
        elif self.mode == "ending":
            self.draw_ending()
        else:
            self.draw_game()
        pygame.transform.scale(self.canvas, self.scaled.get_size(), self.scaled)
        self.screen.blit(self.scaled, (0, 0))
        self.layer.draw(self.screen)
        pygame.display.flip()

    def draw_splash(self) -> None:
        width, height = self.canvas.get_size()
        self.canvas.blit(self.backdrop, (0, 0))
        self.draw_snow()

        # Ice floor
        ground = height - 30
        for x in range(0, width, TILE):
            for y in range(ground, height, TILE):
                self.canvas.blit(self.sprites.ice, (x, y))
        pygame.draw.line(self.canvas, PALETTE["berg_light"], (0, ground), (width, ground))
        self.canvas.blit(self.sprites.iceberg, (width - 22, ground - 12))
        self.canvas.blit(self.sprites.rock, (4, ground - 10))

        # Both characters are 32x32 sprites drawn in the same style and shown at the same 2x scale
        bob = int(self.now() * 2) % 2
        penguin = pygame.transform.scale(self.penguin_sprite("open"), (64, 64))
        self.canvas.blit(penguin, (18, ground - 62 + bob))
        glide = math.sin(self.now() * 1.2) * 10
        skater = pygame.transform.scale(self.sprites.skater_big, (64, 64))
        if math.cos(self.now() * 1.2) < 0:
            skater = pygame.transform.flip(skater, True, False)
        self.canvas.blit(skater, (int(width - 86 + glide), ground - 63))

        cx = width / 2
        self.layer.add_centered("FROZEN", (cx, 30), PALETTE["ice_light"], 10, PALETTE["berg_dark"], PALETTE["p_outline"])
        self.layer.add_centered("PATHS", (cx, 52), PALETTE["ice"], 10, PALETTE["berg_dark"], PALETTE["p_outline"])
        self.layer.add_centered("EL DESAFÍO DEL PATINADOR", (cx, 70), PALETTE["gold"], 2, PALETTE["outline"])

        ui.button(self.canvas, self.layer, self.splash_button, "START")
        self.layer.add_centered("I: VER INTRO", (width / 2, self.splash_button.bottom + 10),
                                PALETTE["muted"])
        if self.pulse(1.5):
            self.layer.add_centered("→", (self.splash_button.x - 8, self.splash_button.centery - 1), PALETTE["gold"], 3)
            self.layer.add_centered("←", (self.splash_button.right + 8, self.splash_button.centery - 1),
                                    PALETTE["gold"], 3)
        self.layer.add_centered("© 2026 DALIDI GAMES (DANI, LIA Y DIEGO)", (cx, height - 8), PALETTE["ink_blue"])

    def draw_ending(self) -> None:
        width, height = self.canvas.get_size()
        self.canvas.blit(self.backdrop, (0, 0))
        self.draw_snow()
        if self.rng.random() < 0.25:
            self._confetti_burst()
        self.update_particles(1 / FPS)
        self.draw_particles()

        bob = int(self.now() * 3) % 2
        penguin = pygame.transform.scale(self.sprites.penguin_happy, (64, 64))
        skater = pygame.transform.scale(self.sprites.skater_big, (64, 64))
        self.canvas.blit(penguin, (width // 2 - 66, 8 + bob))
        self.canvas.blit(skater, (width // 2 + 2, 8 + (1 - bob)))
        cx = width / 2
        self.layer.add_centered("¡ENHORABUENA!", (cx, 82), PALETTE["gold"], 6, PALETTE["gold_dark"], PALETTE["outline"])
        self.layer.add_centered("COMPLETASTE TODOS LOS NIVELES", (cx, 96), PALETTE["text"])

        y = 106
        for i, label in enumerate(self.labels):
            best = self.best_scores.get(i)
            optimum = None if self.optimal.get(i) is None else self.optimal[i].score
            stars = stars_for(best or 0, optimum) if best is not None else 0
            row = f"{label.upper()}  {'-' if best is None else best} PTS"
            self.layer.add(row, (cx - 50, y + i * 7), PALETTE["muted"])
            for s in range(3):
                color = PALETTE["gold"] if s < stars else PALETTE["panel_edge"]
                self.layer.add("★", (cx + 30 + s * 6, y + i * 7), color)
        self.add_hints([("ENTER", "MENÚ")], int(cx) - 20, height - 13)

    def _confetti_burst(self) -> None:
        width = self.canvas.get_width()
        colors = (PALETTE["gold"], PALETTE["win"], PALETTE["lose"], PALETTE["ice"])
        self.particles.append(Particle(self.rng.uniform(0, width), -2, self.rng.uniform(-10, 10),
                                       self.rng.uniform(5, 20), 2.5, self.rng.choice(colors), 2))

    # ---------- play screen ----------

    def draw_game(self) -> None:
        dt = 1 / FPS
        self.canvas.fill(PALETTE["bg"])
        self.draw_board()
        self.draw_trail()
        if self.show_solution and self.solution is not None:
            self.draw_solution()
        self.draw_weights()
        self.draw_focus()
        self.draw_skater()
        self.update_particles(dt)
        self.draw_hud()
        self.draw_footer()
        if self.won and self.won_at is not None:
            self.draw_win_popup()
        else:
            self.draw_guide()
        self.draw_particles()

    def draw_board(self) -> None:
        visited = set(self.path)
        ox, oy = self.board_origin
        frame = pygame.Rect(ox - 2, oy - 2, self.level.cols * TILE + 4, self.level.rows * TILE + 4)
        ui.rounded_rect(self.canvas, frame.move(0, 2), PALETTE["outline"])
        ui.rounded_rect(self.canvas, frame, PALETTE["berg_dark"])
        for r in range(self.level.rows):
            for c in range(self.level.cols):
                cell = (r, c)
                pos = self.cell_pos(cell)
                if cell in self.level.water:
                    self.draw_water(cell, pos)
                elif cell in self.level.blocked:
                    self.canvas.blit(self.sprites.ice, pos)
                    self.canvas.blit(self.sprites.rock, pos)
                elif cell in visited:
                    self.canvas.blit(self.sprites.ice_visited, pos)
                else:
                    self.canvas.blit(self.sprites.ice, pos)
                if cell in self.level.iceberg_of and cell not in self.broken:
                    berg = self.sprites.iceberg if (r + c) % 2 == 0 else self.sprites.iceberg_flip
                    self.canvas.blit(berg, pos)

        # Start marker: small green flag in the corner
        x, y = self.cell_pos(self.level.start)
        pygame.draw.line(self.canvas, PALETTE["outline"], (x + 2, y + 1), (x + 2, y + 6))
        pygame.draw.rect(self.canvas, PALETTE["start"], (x + 3, y + 1, 3, 2))

    def draw_water(self, cell: Cell, pos: tuple[int, int]) -> None:
        """Water tile with foam where it touches ice, so the board takes the shape of the ice."""
        r, c = cell
        phase = (int(self.now() * 2) + r + c) % len(self.sprites.water)
        self.canvas.blit(self.sprites.water[phase], pos)
        x, y = pos
        sides = (((-1, 0), (x, y, x + TILE - 1, y)), ((1, 0), (x, y + TILE - 1, x + TILE - 1, y + TILE - 1)),
                 ((0, -1), (x, y, x, y + TILE - 1)), ((0, 1), (x + TILE - 1, y, x + TILE - 1, y + TILE - 1)))
        for (dr, dc), (x1, y1, x2, y2) in sides:
            nb = (r + dr, c + dc)
            inside = 0 <= nb[0] < self.level.rows and 0 <= nb[1] < self.level.cols
            if inside and nb not in self.level.water:
                pygame.draw.line(self.canvas, PALETTE["foam"], (x1, y1), (x2, y2))

    def draw_weights(self) -> None:
        """Gold plate on edges heavier than 1, placed on the shared tile border."""
        for u, v, w in self.level.graph.edges():
            if w <= 1:
                continue
            (x1, y1), (x2, y2) = self.cell_center(u), self.cell_center(v)
            badge = pygame.Rect(0, 0, 9, 9)
            badge.center = ((x1 + x2) // 2, (y1 + y2) // 2)
            ui.rounded_rect(self.canvas, badge, PALETTE["gold"], PALETTE["outline"])
            pygame.draw.line(self.canvas, PALETTE["gold_dark"], (badge.x + 1, badge.bottom - 2),
                             (badge.right - 2, badge.bottom - 2))
            self.layer.add_centered(str(w), (badge.centerx + 0.5, badge.centery - 0.25), PALETTE["outline"])

    def draw_trail(self) -> None:
        if len(self.path) > 1:
            points = [self.cell_center(c) for c in self.path]
            pygame.draw.lines(self.canvas, PALETTE["trail"], False, points, 1)
            for point in points[:-1]:
                pygame.draw.rect(self.canvas, PALETTE["trail"], (point[0] - 1, point[1] - 1, 2, 2))

    def draw_solution(self) -> None:
        points = [self.cell_center(c) for c in self.solution.path]
        pygame.draw.lines(self.canvas, PALETTE["solution"], False, points, 2)
        end_x, end_y = points[-1]
        pygame.draw.rect(self.canvas, PALETTE["solution"], (end_x - 2, end_y - 2, 5, 5))

    def draw_skater(self) -> None:
        x, y = self.cell_pos(self.path[-1])
        if self.slide is not None:
            origin, started = self.slide
            progress = (self.now() - started) / SLIDE_TIME
            if progress < 1:
                fx, fy = self.cell_pos(origin)
                x = round(fx + (x - fx) * progress)
                y = round(fy + (y - fy) * progress)
        self.canvas.blit(self.sprites.skater, (x, y))

    def draw_focus(self) -> None:
        """Blinking outline on what the tutorial or the question is about."""
        cells: list[Cell] = []
        if self.pending is not None:
            cells = list(self.pending[1])
        elif self.tutorial_page is not None:
            focus = self.tutorial_pages[self.tutorial_page][2]
            if focus == "skater":
                cells = [self.path[-1]]
            elif focus == "icebergs":
                cells = [cell for cell in self.level.iceberg_of if cell not in self.broken]
            elif focus == "weights" and self.pulse(3):
                for u, v, w in self.level.graph.edges():
                    if w > 1:
                        (x1, y1), (x2, y2) = self.cell_center(u), self.cell_center(v)
                        pygame.draw.rect(self.canvas, PALETTE["text"], ((x1 + x2) // 2 - 6, (y1 + y2) // 2 - 6, 13, 13), 1)
        if cells and self.pulse(3):
            for cell in cells:
                x, y = self.cell_pos(cell)
                pygame.draw.rect(self.canvas, PALETTE["gold"], (x, y, TILE, TILE), 1)

    def draw_hud(self) -> None:
        width = self.canvas.get_width()
        pygame.draw.rect(self.canvas, PALETTE["hud"], (0, 0, width, HUD_HEIGHT))
        pygame.draw.line(self.canvas, PALETTE["panel_edge"], (0, HUD_HEIGHT), (width, HUD_HEIGHT))

        self.text(f"{self.labels[self.index].upper()}: {self.level.name.upper()}", (5, 4))
        tag, color = ("POSIBLE", "win") if self.feasible else ("IMPOSIBLE", "lose")
        self.text_right(tag, 4, color)

        stats = f"PUNTOS {self.score}   CASILLAS {len(self.path)}/{self.total_cells}"
        if self.level.icebergs:
            stats += f"   FALLOS {self.errors}"
        self.text(stats, (5, 12), "muted")
        if self.solved:
            best = "-" if self.solution is None else str(self.solution.score)
            self.text_right(f"ÓPTIMO {best}", 12, "gold")

    def draw_footer(self) -> None:
        width, height = self.canvas.get_size()
        pygame.draw.rect(self.canvas, PALETTE["hud"], (0, height - FOOTER_HEIGHT, width, FOOTER_HEIGHT))
        pygame.draw.line(self.canvas, PALETTE["panel_edge"], (0, height - FOOTER_HEIGHT), (width, height - FOOTER_HEIGHT))
        hints = [("↑↓←→", "MOVER"), ("Z", "DESHACER"), ("R", "REINICIAR"), ("S", "ÓPTIMO"), ("ESC", "MENÚ")]
        busy = self.tutorial_page is not None or self.pending is not None
        self.add_hints(hints, (width - ui.hint_row_width(hints)) // 2, height - 12, "muted" if busy else "text")

    # ---------- penguin guide ----------

    def speech(self) -> Speech | None:
        wrap_w = SIDE_W - 2 * BUBBLE_PAD
        if self.tutorial_page is not None:
            title, body, _ = self.tutorial_pages[self.tutorial_page]
            lines = []
            raw = body if isinstance(body, list) else wrap(body.upper(), wrap_w)
            for line in raw:
                lines.append((line, "ink", 2))
            page = f"{self.tutorial_page + 1}/{len(self.tutorial_pages)}"
            return Speech(("tutorial", self.index, self.tutorial_page), f"{title}  {page}", "ink_blue", lines,
                          [("ENTER", "SIGUIENTE"), ("ESC", "SALTAR")])

        if self.pending is not None:
            question = self.pending[2]
            lines = []
            for line in question.context:
                for chunk in wrap(line, wrap_w):
                    lines.append((chunk, "ink", 2))
            for symbols, reading in zip(question.symbols, question.lines):
                lines.append((symbols, "ink_blue", 3))
                if reading[:1].isdigit() and reading[1:3] == ": ":
                    reading = reading[3:]
                for chunk in wrap(reading, wrap_w - 6):
                    lines.append(("  " + chunk, "ink_soft", 2))
            for chunk in wrap(question.ask, wrap_w):
                lines.append((chunk, "ink", 2))
            return Speech(("question", id(question)), "PREGUNTA DEL ICEBERG", "ink_blue", lines,
                          [("V", "VERDADERO"), ("F", "FALSO")])

        if self.message is not None:
            kind, explanation = self.message
            if kind == "correct":
                lines = [("EL ICEBERG SE ROMPIÓ.", "ink", 2), (explanation, "ink_soft", 2)]
                return Speech(("msg", kind, explanation), "¡CORRECTO!", "win_dark", lines, mood="happy")
            lines = [(explanation, "ink", 2)]
            for chunk in wrap("CHOCA DE NUEVO Y SALDRÁ OTRA PREGUNTA.", wrap_w):
                lines.append((chunk, "ink_soft", 2))
            return Speech(("msg", kind, explanation, self.errors), "¡UY! NO ERA ASÍ", "lose_dark", lines)

        if self.stuck:
            lines = [(chunk, "ink", 2) for chunk in wrap("NO QUEDAN CASILLAS LIBRES AL LADO.", wrap_w)]
            return Speech(("stuck",), "SIN SALIDA", "lose_dark", lines, [("Z", "DESHACER"), ("R", "REINICIAR")],
                          mood="closed")

        remaining = self.total_cells - len(self.path)
        if any(cell not in self.broken for cell in self.level.iceberg_of):
            tip = "CHOCA CONTRA UN ICEBERG ? PARA ABRIRLO."
        else:
            tip = "LAS PLACAS DORADAS DAN MÁS PUNTOS."
        lines = [(f"TE FALTAN {remaining} CASILLAS.", "ink", 2)]
        lines += [(chunk, "ink_soft", 2) for chunk in wrap(tip, wrap_w)]
        return Speech(("tip", self.index), "PISTA", "ink_blue", lines)

    def draw_guide(self) -> None:
        speech = self.speech()
        mood = speech.mood if speech is not None else "open"
        bob = int(self.now() * 2) % 2
        px = self.side.x + 4
        py = self.side.bottom - 32
        self.canvas.blit(self.penguin_sprite(mood), (px, py + bob))
        if speech is None:
            return
        if speech.key != self.bubble_key:
            self.bubble_key = speech.key
            self.bubble_since = self.now()

        heights = {2: LINE_H, 3: 7.5}
        content_h = text_height() + 4
        for _, _, size in speech.lines:
            content_h += heights.get(size, LINE_H)
        if speech.hints:
            content_h += ui.KEY_H + 2
        bubble_h = math.ceil(content_h + 2 * BUBBLE_PAD - 2)
        full = pygame.Rect(self.side.x, py - 6 - bubble_h, SIDE_W, bubble_h)
        if full.y < self.side.y:
            full.y = self.side.y
        tail = (px + 13, py + 2)

        grow = min((self.now() - self.bubble_since) / BUBBLE_POP, 1.0)
        if grow < 1:
            eased = 1 - (1 - grow) ** 3
            rect = pygame.Rect(0, 0, max(int(full.width * eased), 8), max(int(full.height * eased), 6))
            rect.midbottom = (int(tail[0] + (full.centerx - tail[0]) * eased), full.bottom)
            ui.bubble(self.canvas, rect, tail)
            return

        ui.bubble(self.canvas, full, tail)
        x = full.x + BUBBLE_PAD
        y = full.y + BUBBLE_PAD
        self.layer.add(speech.title, (x, y), PALETTE[speech.title_color])
        y += text_height() + 4
        for text, color, size in speech.lines:
            self.layer.add(text, (x, y), PALETTE[color], size)
            y += heights.get(size, LINE_H)
        if speech.hints:
            self.add_hints(speech.hints, x, int(y + 1), "ink", gap=4)

    # ---------- results ----------

    def draw_win_popup(self) -> None:
        width, height = self.canvas.get_size()
        shade = pygame.Surface((width, height), pygame.SRCALPHA)
        shade.fill((6, 8, 20, 170))
        self.canvas.blit(shade, (0, 0))
        box = pygame.Rect(0, 0, 144, 70)
        box.center = (width // 2, height // 2 + 10)
        self.layer.dim(0.4, hide=box.inflate(4, 4))
        self.click_targets = []

        appear = min((self.now() - self.won_at) / 0.22, 1.0)
        scale = 1 - (1 - appear) ** 3
        if scale < 1:
            small = pygame.Rect(0, 0, int(box.width * scale), int(box.height * scale))
            small.center = box.center
            ui.panel(self.canvas, small, border="gold")
            return

        ui.panel(self.canvas, box, border="gold")
        bob = int(self.now() * 3) % 2
        self.canvas.blit(self.sprites.penguin_happy, (box.centerx - 16, box.y - 27 + bob))

        cx = box.centerx
        self.layer.add_centered("¡NIVEL COMPLETADO!", (cx, box.y + 10), PALETTE["gold"], 3, PALETTE["outline"])
        optimum = self.optimum_score()
        stars = stars_for(self.score, optimum) if optimum is not None else 0
        since = self.now() - self.won_at
        for s in range(3):
            shown = optimum is not None and s < stars and since > 0.35 + s * 0.25
            color = PALETTE["gold"] if shown else PALETTE["panel_edge"]
            self.layer.add_centered("★", (cx - 14 + s * 14, box.y + 24), color, 4,
                                    PALETTE["gold_dark"] if shown else None)

        if optimum is None:
            result, verdict, tone = f"PUNTOS {self.score}", "CALCULANDO EL MÁXIMO...", "muted"
        else:
            result = f"PUNTOS {self.score} DE {optimum}"
            if self.score >= optimum:
                verdict, tone = "¡PUNTAJE MÁXIMO!", "win"
            else:
                verdict, tone = "SE PUEDEN LOGRAR MÁS PUNTOS", "muted"
        self.layer.add_centered(result, (cx, box.y + 36), PALETTE["text"])
        self.layer.add_centered(verdict, (cx, box.y + 43), PALETTE[tone])

        last = self.index == len(self.levels) - 1
        hints = [("ENTER", "FINAL" if last else "SIGUIENTE"), ("R", "REPETIR")]
        self.add_hints(hints, cx - ui.hint_row_width(hints) // 2, box.bottom - 14)

    # ---------- loop ----------

    def _run_frame(self) -> bool:
        running = True
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                running = self.handle_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                running = self.handle_mouse(event.pos)
        if self.mode == "intro" and self.intro.done(self.elapsed()):
            self.open_splash()
        self.draw()
        return running

    def run(self) -> None:
        running = True
        while running:
            running = self._run_frame()
            self.clock.tick(FPS)
        pygame.quit()

    async def run_web(self) -> None:
        running = True
        while running:
            self._start_pending_web_solvers()
            running = self._run_frame()
            self._start_pending_web_solvers()
            await asyncio.sleep(1 / FPS)
        pygame.quit()
