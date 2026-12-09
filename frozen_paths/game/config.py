"""Visual constants. Everything is drawn at low resolution and scaled up."""

TILE = 16        # tile size in "art" pixels
SCALE = 4        # art pixel -> screen pixels
HUD_HEIGHT = 25  # art pixels reserved for the top bar
FOOTER_HEIGHT = 34
MARGIN = 10
MIN_WIDTH = 208  # leaves room for readable pixel labels and control hints
FPS = 30
MIN_PANEL_HEIGHT = 144  # levels with icebergs need room for the question card

# Limited palette (pixel art look)
PALETTE = {
    "bg": (24, 32, 52),
    "hud": (14, 20, 36),
    "text": (236, 244, 255),
    "muted": (128, 150, 190),
    "ice": (164, 220, 248),
    "ice_light": (226, 246, 255),
    "ice_dark": (112, 176, 220),
    "visited": (76, 128, 184),
    "visited_dark": (52, 92, 148),
    "rock": (120, 112, 128),
    "rock_light": (168, 160, 176),
    "rock_dark": (72, 64, 84),
    "outline": (20, 16, 28),
    "start": (120, 230, 140),
    "berg_light": (240, 250, 255),
    "berg_mid": (170, 214, 240),
    "berg_dark": (92, 148, 204),
    "gold": (252, 204, 72),
    "trail": (255, 120, 120),
    "solution": (252, 204, 72),
    "skin": (248, 200, 160),
    "hat": (224, 64, 72),
    "jacket": (56, 104, 216),
    "pants": (40, 48, 80),
    "blade": (220, 228, 236),
    "win": (120, 230, 140),
    "lose": (255, 120, 120),
}
