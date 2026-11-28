"""Central configuration for ASCII Christmas Wonderland.

All tunable constants live here so the engine, objects and effects stay free of magic numbers.
Colours are (r, g, b) tuples; modules pack them with engine.lighting.pack().
"""
APP_NAME = "ASCII Christmas Wonderland"

# ---- timing -----------------------------------------------------------------
TARGET_FPS = 30
LOW_PERF_FPS = 20
MIN_COLS, MIN_ROWS = 56, 20

# ---- projection / camera ----------------------------------------------------
ASPECT = 2.0                 # terminal cells are ~2x taller than wide
CAMERA_DISTANCE = 20.0
CAMERA_HEIGHT = 5.4
CAMERA_TARGET_Y = 5.0
CAMERA_ORBIT_SPEED = 0.12    # rad/s when orbit mode is on
CAMERA_VERTICAL_CENTER = 0.52
SCENE_UNITS_TALL = 17.8      # world units that must fit vertically (tree+star+ground)
SCENE_UNITS_WIDE = 30.0      # ...and horizontally (in "row" units, see Camera.resize)

# ---- tree -------------------------------------------------------------------
TREE_BASE_Y = 1.3
TREE_RADIUS = 4.0
TREE_HEIGHT = 9.8
TIER_COUNT = 8
TIER_STEP = 1.15
TIER_HEIGHT = 1.9
FOLIAGE_POINTS = 9500
LIGHT_COUNT = 120
ORNAMENT_COUNT = 30
STAR_Y = 11.7
STAR_RADIUS = 1.5

# ---- animation ---------------------------------------------------------------
ROTATION_SPEEDS = (0.18, 0.32, 0.50, 0.80, 1.25, 1.9)   # rad/s
DEFAULT_SPEED_INDEX = 2

# ---- lighting (direction *towards* the light: left, above, in front) ----------
LIGHT_DIR = (-0.45, 0.75, -0.50)

# ---- palette ----------------------------------------------------------------
PALETTE = {
    "forest": (10, 52, 28), "emerald": (18, 130, 66), "leaf": (90, 215, 110),
    "gold": (255, 200, 60), "warm_yellow": (255, 232, 120), "warm_white": (255, 236, 205),
    "red": (214, 38, 48), "ice": (170, 210, 255), "silver": (205, 214, 228),
    "purple": (150, 70, 215), "blue": (50, 100, 235), "pink": (255, 130, 190),
    "snow": (150, 175, 225), "sky_top": (3, 5, 20), "sky_horizon": (30, 42, 86),
}
LIGHT_COLORS = [(255, 55, 50), (70, 120, 255), (70, 255, 110), (255, 225, 80),
                (190, 90, 255), (80, 240, 255), (255, 236, 205)]
