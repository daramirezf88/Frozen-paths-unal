"""Original chiptune sounds synthesized locally (no audio files).

Every function fails silently (with a warning) when audio is unavailable so the
game keeps working on machines without a sound device.
"""

from __future__ import annotations

from array import array
import math
import random
import warnings

import pygame

VOLUME = 0.32
_cache: dict[str, pygame.mixer.Sound] = {}
_disabled = False


def _mixer_ready() -> bool:
    global _disabled
    if _disabled:
        return False
    mixer = getattr(pygame, "mixer", None)
    if mixer is None:
        warnings.warn("Audio unavailable: pygame.mixer is not available on this platform.",
                      RuntimeWarning, stacklevel=2)
        _disabled = True
        return False
    if not mixer.get_init():
        try:
            mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        except pygame.error as error:
            warnings.warn(f"Audio unavailable: {error}", RuntimeWarning, stacklevel=3)
            _disabled = True
            return False
    if mixer.get_init()[1] != -16:
        warnings.warn("Sounds require signed 16-bit mixer audio.", RuntimeWarning, stacklevel=3)
        _disabled = True
        return False
    return True


class Track:
    """Float mono buffer where notes and noise are mixed at given times."""

    def __init__(self, seconds: float) -> None:
        self.rate = pygame.mixer.get_init()[0]
        self.data = [0.0] * int(seconds * self.rate)

    def tone(self, start: float, duration: float, freq: float, volume: float = 0.5,
             wave: str = "square", freq_end: float | None = None, attack: float = 0.005) -> None:
        begin = int(start * self.rate)
        count = int(duration * self.rate)
        phase = 0.0
        for i in range(count):
            index = begin + i
            if index >= len(self.data):
                break
            progress = i / count
            f = freq if freq_end is None else freq + (freq_end - freq) * progress
            phase += f / self.rate
            cycle = phase % 1.0
            if wave == "square":
                value = 1.0 if cycle < 0.5 else -1.0
            elif wave == "triangle":
                value = 4 * abs(cycle - 0.5) - 1
            else:
                value = math.sin(2 * math.pi * phase)
            envelope = min(i / max(attack * self.rate, 1), 1.0) * (1 - progress) ** 1.6
            self.data[index] += value * envelope * volume

    def noise(self, start: float, duration: float, volume: float = 0.3, seed: int = 3) -> None:
        rng = random.Random(seed)
        begin = int(start * self.rate)
        count = int(duration * self.rate)
        held = 0.0
        for i in range(count):
            index = begin + i
            if index >= len(self.data):
                break
            if i % 3 == 0:  # sample-and-hold gives a crunchier, 8-bit noise
                held = rng.uniform(-1, 1)
            self.data[index] += held * volume * (1 - i / count) ** 2

    def sound(self) -> pygame.mixer.Sound:
        channels = pygame.mixer.get_init()[2]
        samples = array("h")
        for value in self.data:
            clipped = max(-1.0, min(1.0, value * VOLUME))
            samples.extend([int(clipped * 32000)] * channels)
        return pygame.mixer.Sound(buffer=samples.tobytes())


def _build(name: str) -> Track:
    if name == "move":
        track = Track(0.06)
        track.tone(0, 0.05, 520, 0.25, "triangle", 760)
    elif name == "undo":
        track = Track(0.07)
        track.tone(0, 0.06, 620, 0.25, "triangle", 380)
    elif name == "blip":
        track = Track(0.06)
        track.tone(0, 0.05, 1046, 0.2)
    elif name == "start":
        track = Track(0.5)
        for i, freq in enumerate((523, 659, 784, 1046)):
            track.tone(i * 0.07, 0.2, freq, 0.3)
    elif name == "question":
        track = Track(0.25)
        track.tone(0, 0.1, 880, 0.22)
        track.tone(0.1, 0.14, 1175, 0.22)
    elif name == "correct":
        track = Track(0.55)
        track.noise(0, 0.18, 0.5)
        for i, freq in enumerate((784, 988, 1318)):
            track.tone(0.08 + i * 0.08, 0.26, freq, 0.28)
    elif name == "wrong":
        track = Track(0.4)
        track.tone(0, 0.16, 220, 0.35, "square", 180)
        track.tone(0.16, 0.22, 165, 0.35, "square", 120)
    elif name == "stuck":
        track = Track(0.45)
        track.tone(0, 0.18, 440, 0.25, "triangle")
        track.tone(0.18, 0.25, 349, 0.25, "triangle")
    elif name == "win":
        track = Track(1.1)
        for i, freq in enumerate((523, 659, 784, 1046, 784, 1046)):
            track.tone(i * 0.09, 0.22, freq, 0.28)
        track.tone(0.54, 0.5, 1318, 0.3, "triangle")
    else:
        raise ValueError(f"unknown sound {name!r}")
    return track


SOUND_NAMES = ("move", "undo", "blip", "start", "question", "correct", "wrong", "stuck", "win")


def _sound(name: str) -> pygame.mixer.Sound:
    sound = _cache.get(name)
    if sound is None:
        sound = _build(name).sound()
        _cache[name] = sound
    return sound


def preload() -> None:
    """Synthesize every effect up front so the first play has no delay."""
    if _mixer_ready():
        for name in SOUND_NAMES:
            _sound(name)


def play(name: str) -> None:
    if _mixer_ready():
        _sound(name).play()


def play_intro(impact: float, letters_start: float, letter_step: float, letters: int) -> None:
    """Studio sting: whoosh while the logo assembles, impact chord, one blip per letter."""
    if not _mixer_ready():
        return
    track = Track(impact + 2.2)
    track.tone(0.25, impact - 0.25, 160, 0.18, "sine", 1100, attack=0.6)
    track.noise(impact - 0.08, 0.25, 0.35, seed=7)
    track.tone(impact, 0.22, 90, 0.5, "sine", 50)
    for i, freq in enumerate((523, 659, 784, 1046)):
        track.tone(impact + i * 0.05, 0.9, freq, 0.24, "triangle")
    for i in range(letters):
        track.tone(letters_start + i * letter_step, 0.05, 1318, 0.16)
    sparkle = letters_start + letters * letter_step + 0.15
    track.tone(sparkle, 0.35, 2093, 0.12, "sine")
    track.tone(sparkle + 0.08, 0.45, 2637, 0.12, "sine")
    track.sound().play()
