"""Visual constants. Art is drawn on a low-resolution canvas and scaled up."""

TILE = 16        # tile size in "art" pixels
SCALE = 4        # art pixel -> screen pixels
HUD_HEIGHT = 21  # art pixels reserved for the top bar
FOOTER_HEIGHT = 15
MARGIN = 8
GAP = 8          # space between the board and the penguin column
SIDE_W = 118     # penguin column: guide sprite and speech bubbles
MIN_WIDTH = 240
MIN_HEIGHT = 164
FPS = 30

# Limited palette (pixel art look)
PALETTE = {
    "bg": (24, 32, 52),
    "bg_dark": (14, 20, 36),
    "hud": (14, 20, 36),
    "text": (236, 244, 255),
    "muted": (140, 162, 200),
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
    "gold_dark": (196, 132, 32),
    "trail": (255, 120, 120),
    "solution": (252, 204, 72),
    "skin": (248, 200, 160),
    "hat": (224, 64, 72),
    "jacket": (56, 104, 216),
    "pants": (40, 48, 80),
    "blade": (220, 228, 236),
    "win": (120, 230, 140),
    "win_dark": (40, 140, 80),
    "lose": (255, 120, 120),
    "lose_dark": (180, 50, 64),
    # Penguin guide
    "p_outline": (16, 20, 48),
    "p_navy": (34, 62, 138),
    "p_blue": (60, 104, 200),
    "p_light": (118, 178, 236),
    "p_white": (246, 250, 255),
    "p_eye": (16, 16, 28),
    "p_beak": (252, 204, 72),
    "p_beak_dark": (220, 140, 40),
    "p_feet": (248, 176, 48),
    # Skater (same style as the penguin: dark outline and two tones per color)
    "s_hair": (120, 70, 40),
    "s_skin": (252, 210, 172),
    "s_skin_dark": (222, 160, 124),
    "s_blush": (244, 140, 150),
    "s_mouth": (150, 40, 56),
    "s_hat_dark": (160, 36, 56),
    "s_jacket": (40, 170, 150),
    "s_jacket_dark": (24, 116, 112),
    "s_pants": (44, 52, 96),
    "s_boot": (240, 244, 250),
    "s_boot_dark": (176, 190, 214),
    "s_blade": (150, 160, 180),
    # Water around irregular boards
    "water": (34, 78, 146),
    "water_dark": (26, 58, 116),
    "water_light": (88, 142, 210),
    "foam": (200, 230, 250),
    # Interface widgets
    "bubble": (246, 250, 255),
    "bubble_shade": (196, 216, 236),
    "ink": (26, 34, 70),
    "ink_soft": (90, 108, 150),
    "ink_blue": (40, 86, 180),
    "key_face": (226, 234, 248),
    "key_side": (128, 146, 184),
    "panel": (30, 42, 72),
    "panel_edge": (92, 148, 204),
}
