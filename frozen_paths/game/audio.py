"""Short original startup sound synthesized locally."""

from array import array
import math
import warnings

import pygame


def play_intro_chime() -> None:
    if not pygame.mixer.get_init():
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        except pygame.error as error:
            warnings.warn(f"Startup chime unavailable: {error}", RuntimeWarning, stacklevel=2)
            return

    sample_rate, sample_format, channels = pygame.mixer.get_init()
    if sample_format != -16:
        warnings.warn("Startup chime requires signed 16-bit mixer audio.", RuntimeWarning, stacklevel=2)
        return
    samples = array("h")
    for frequency, duration in ((659.25, 0.18), (987.77, 0.26), (1318.51, 0.32)):
        count = int(sample_rate * duration)
        for index in range(count):
            progress = index / count
            envelope = min(progress * 12, 1.0) * min((1 - progress) * 5, 1.0)
            value = math.sin(2 * math.pi * frequency * index / sample_rate)
            samples.extend([int(value * envelope * 4500)] * channels)
        samples.extend([0] * int(sample_rate * 0.035) * channels)

    pygame.mixer.Sound(buffer=samples.tobytes()).play()
