"""Black studio intro: the DALIDI GAMES logo assembles from flying ice blocks.

DALIDI joins the first syllables of the team: DAni, LIa and DIego.
"""

import math
import random

import pygame

from frozen_paths.game.config import PALETTE, SCALE
from frozen_paths.game.pixel_font import DEFAULT_SIZE, GLYPHS, TextLayer, font_width

BLOCK = 5            # art pixels per logo pixel (one pixel gap between blocks)
ASSEMBLE_START = 0.3
IMPACT = 1.25        # logo complete: flash + chord
LETTERS_START = 1.65
LETTER_STEP = 0.11
STUDIO_LOGO = "DALIDI"
STUDIO_WORD = "GAMES"
TEAM = (("DA", "NI"), ("LI", "A"), ("DI", "EGO"))  # highlighted syllable + rest of each name
TEAM_AT = LETTERS_START + len(STUDIO_WORD) * LETTER_STEP + 0.25
TAGLINE_AT = TEAM_AT + 0.55
FADE_START = 3.6
END = 4.1


def ease_out_back(t: float) -> float:
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def lerp_color(a: tuple, b: tuple, t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class StudioIntro:
    def __init__(self, size: tuple[int, int]) -> None:
        self.width, self.height = size
        rng = random.Random(2026)
        logo_cells = []
        x_offset = 0
        for letter in STUDIO_LOGO:
            glyph = GLYPHS[letter]
            for y, row in enumerate(glyph):
                for x, pixel in enumerate(row):
                    if pixel == "#":
                        logo_cells.append((x_offset + x, y))
            x_offset += len(glyph[0]) + 1
        logo_w = (x_offset - 1) * BLOCK
        self.logo_rect = pygame.Rect((self.width - logo_w) // 2, self.height // 2 - 34, logo_w, 7 * BLOCK)

        self.blocks = []
        for gx, gy in logo_cells:
            target = (self.logo_rect.x + gx * BLOCK, self.logo_rect.y + gy * BLOCK)
            angle = rng.uniform(0, 2 * math.pi)
            distance = rng.uniform(130, 200)
            origin = (target[0] + math.cos(angle) * distance, target[1] + math.sin(angle) * distance)
            delay = ASSEMBLE_START + rng.uniform(0, 0.45)
            self.blocks.append((target, origin, delay, gy))
        self.sparkles = [
            (self.logo_rect.x + rng.randint(-25, logo_w + 25), self.logo_rect.y + rng.randint(-12, 45),
             rng.uniform(0, 1))
            for _ in range(9)
        ]

    def done(self, seconds: float) -> bool:
        return seconds >= END

    def draw(self, canvas: pygame.Surface, layer: TextLayer, seconds: float) -> None:
        t = seconds
        canvas.fill((0, 0, 0))
        fade = 1.0
        if t > FADE_START:
            fade = max(0.0, 1 - (t - FADE_START) / (END - FADE_START))

        def shade(color: tuple) -> tuple[int, int, int]:
            return lerp_color((0, 0, 0), color, fade)

        shine_x = None
        if IMPACT + 0.35 < t < IMPACT + 0.85:
            shine_x = self.logo_rect.x - 20 + (t - IMPACT - 0.35) / 0.5 * (self.logo_rect.width + 50)

        for (tx, ty), (ox, oy), delay, row in self.blocks:
            progress = (t - delay) / 0.5
            if progress <= 0:
                continue
            eased = ease_out_back(min(progress, 1.0))
            x = ox + (tx - ox) * eased
            y = oy + (ty - oy) * eased
            color = lerp_color(PALETTE["ice_light"], PALETTE["berg_dark"], row / 6)
            if progress < 1:
                color = lerp_color(PALETTE["berg_dark"], color, progress)
            if shine_x is not None and abs((tx - (ty - self.logo_rect.y) * 0.6) - shine_x) < 6:
                color = (255, 255, 255)
            pygame.draw.rect(canvas, shade(color), (round(x), round(y), BLOCK - 1, BLOCK - 1))
            if t > IMPACT:  # top highlight once settled
                pygame.draw.line(canvas, shade((255, 255, 255)), (tx, ty), (tx + BLOCK - 3, ty))

        if t > IMPACT:
            for sx, sy, phase in self.sparkles:
                twinkle = math.sin((t * 2.2 + phase) * math.pi * 2)
                if twinkle > 0.35:
                    color = shade(PALETTE["gold"] if twinkle > 0.8 else PALETTE["ice_light"])
                    canvas.set_at((sx, sy), color)
                    if twinkle > 0.8:
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            canvas.set_at((sx + dx, sy + dy), shade(PALETTE["ice"]))

        # Studio name typed letter by letter, each letter drops into place
        word_y = self.logo_rect.bottom + 10
        letter_w = 8
        word_x = self.width / 2 - (len(STUDIO_WORD) - 1) * letter_w / 2
        for i, letter in enumerate(STUDIO_WORD):
            appear = LETTERS_START + i * LETTER_STEP
            if t < appear:
                continue
            drop = max(0.0, 1 - (t - appear) / 0.08) * 3
            layer.add_centered(letter, (word_x + i * letter_w, word_y - drop), shade(PALETTE["gold"]), 4)
        if t > LETTERS_START + len(STUDIO_WORD) * LETTER_STEP:
            grow = min(1.0, (t - LETTERS_START - len(STUDIO_WORD) * LETTER_STEP) / 0.25)
            half = int(26 * grow)
            pygame.draw.line(canvas, shade(PALETTE["gold_dark"]),
                             (self.width // 2 - half, word_y + 7), (self.width // 2 + half, word_y + 7))
        if t > TEAM_AT:
            # DAni · LIa · DIego: the syllables that form the studio name shine in gold
            appear = min(1.0, (t - TEAM_AT) / 0.3) * fade
            gold = lerp_color((0, 0, 0), PALETTE["gold"], appear)
            muted = lerp_color((0, 0, 0), PALETTE["text"], appear)
            dot = lerp_color((0, 0, 0), PALETTE["muted"], appear)
            parts = []
            for i, (syllable, rest) in enumerate(TEAM):
                if i:
                    parts.append(("  ·  ", dot))
                parts.append((syllable, gold))
                parts.append((rest, muted))
            art = DEFAULT_SIZE / SCALE  # font pixels -> art pixels
            line = "".join(text for text, _ in parts)
            x = self.width / 2 - font_width(line) * art / 2
            for text, color in parts:
                layer.add(text, (x, word_y + 13), color)
                x += (font_width(text) + 1) * art
        if t > TAGLINE_AT:
            appear = min(1.0, (t - TAGLINE_AT) / 0.3)
            color = lerp_color((0, 0, 0), PALETTE["muted"], appear * fade)
            layer.add_centered("PRESENTAN", (self.width / 2, word_y + 24), color)

        if IMPACT <= t < IMPACT + 0.25:
            flash = pygame.Surface(canvas.get_size())
            flash.fill((255, 255, 255))
            flash.set_alpha(int(190 * (1 - (t - IMPACT) / 0.25)))
            canvas.blit(flash, (0, 0))
