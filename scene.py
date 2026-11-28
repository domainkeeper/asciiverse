"""Scene orchestration: owns every object/effect, handles input state, update and render order."""
import math
import config as C
from engine.lighting import DirectionalLight, pack
from engine.projection import Camera
from engine.zbuffer import FrameBuffer
from objects.background import Background
from objects.christmas_tree import ChristmasTree
from objects.ground import Ground
from objects.ornaments import Ornaments, TreeLights
from objects.presents import make_presents
from objects.star import Star
from effects.glow import resolve_halos
from effects.particles import Fireflies, Flashes, MagicDust
from effects.snowfall import Snowfall

HELP = ("  ASCII CHRISTMAS WONDERLAND",
        "  1 normal view      2 faster     3 slower",
        "  4 snowstorm        5 sparkle    6 lights-only",
        "  7 camera orbit     SPACE pause  R reset",
        "  L low-perf mode    H help       Q quit")


class Scene:
    def __init__(self, cols, rows):
        self.light = DirectionalLight(C.LIGHT_DIR)
        self.cam = Camera()
        self.fb = FrameBuffer(cols, rows)
        self.tree = ChristmasTree()
        self.lights = TreeLights(self.tree)
        self.ornaments = Ornaments(self.tree)
        self.star = Star()
        self.presents = make_presents()
        self.ground = Ground(self.light, self.tree, self.presents)
        self.background = Background()
        self.snow = Snowfall(cols, rows)
        self.dust, self.fireflies, self.flashes = MagicDust(), Fireflies(), Flashes()
        self.t = self.angle = 0.0
        self.quality = 0
        self.fps = 0.0
        self.quit = False
        self.reset()
        self.resize(cols, rows)

    # ---- state ----------------------------------------------------------------------
    def reset(self):
        self.speed_idx = C.DEFAULT_SPEED_INDEX
        self.storm = self.sparkle = self.festive = self.orbit = self.paused = False
        self.help = True
        self.help_until = self.t + 9.0
        self.angle = 0.0
        self.cam.reset()
        if self.fb.w:
            self.rebake()

    def handle_key(self, k):
        if k == "1":
            self.storm = self.sparkle = self.festive = False
            self.speed_idx = C.DEFAULT_SPEED_INDEX
        elif k == "2":
            self.speed_idx = min(len(C.ROTATION_SPEEDS) - 1, self.speed_idx + 1)
        elif k == "3":
            self.speed_idx = max(0, self.speed_idx - 1)
        elif k == "4":
            self.storm = not self.storm
        elif k == "5":
            self.sparkle = not self.sparkle
        elif k == "6":
            self.festive = not self.festive
        elif k == "7":
            self.orbit = not self.orbit
        elif k == " ":
            self.paused = not self.paused
        elif k == "r":
            self.reset()
        elif k == "h":
            self.help = not self.help
            self.help_until = 1e9
        elif k == "l":
            self.set_quality(0 if self.quality else 2)
        elif k in ("q", "\x03", "\x1b"):
            self.quit = True

    def set_quality(self, q):
        self.quality = q
        self.tree.set_quality(q)

    # ---- layout -------------------------------------------------------------------------
    def resize(self, cols, rows):
        self.fb.resize(cols, rows)
        self.cam.resize(cols, rows)
        self.snow.resize(cols, rows)
        self.rebake()

    def rebake(self):
        self.background.resize(self.fb, self.cam)
        self.ground.build(self.fb, self.cam)
        self._gphase = 0

    # ---- update ------------------------------------------------------------------------------
    def update(self, dt):
        if self.paused:
            dt = 0.0
        self.t += dt
        t = self.t
        self.angle += C.ROTATION_SPEEDS[self.speed_idx] * dt
        if self.orbit and dt > 0:
            self.cam.yaw += C.CAMERA_ORBIT_SPEED * dt
            self.cam.update()
            # re-raster the snow field a quarter of the rows per frame (cheap, tear-free at this speed)
            rows = range(self._gphase % 4, self.fb.h, 4)
            self.ground.build(self.fb, self.cam, rows)
            self._gphase += 1
        if self.help and t > self.help_until:
            self.help = False
        self.snow.update(dt, t, self.storm, self.quality)
        self.dust.update(dt)
        self.ornaments.update(t, self.sparkle)
        self.flashes.update(dt, t, 2.8 if self.sparkle else 0.7)

    # ---- render ---------------------------------------------------------------------------------
    def render(self):
        fb, cam, light, t, ang = self.fb, self.cam, self.light, self.t, self.angle
        fb.clear()
        self.background.draw(fb, cam, t)
        self.ground.draw_sparkles(fb, t, self.quality)
        for p in self.presents:
            p.draw(fb, cam, light)
        self.tree.draw(fb, cam, ang, light, self.festive)
        self.ornaments.draw(fb, cam, ang, t, light)
        self.lights.draw(fb, cam, ang, t, self.festive, None if self.quality < 2 else self.lights.count // 2)
        self.star.draw(fb, cam, ang, t, light, self.sparkle)
        dust_n = (130 if self.sparkle else 50) // (1 + self.quality)
        self.dust.draw(fb, cam, t, dust_n)
        if self.quality < 2:
            self.fireflies.draw(fb, cam, t)
        self.flashes.draw(fb, cam, t)
        self.snow.draw(fb, cam)
        resolve_halos(fb, 1.6 if self.festive else 1.0)
        self._hud()
        return fb

    def _hud(self):
        fb = self.fb
        bg = pack(8, 12, 28)
        if self.help and fb.w >= 50 and fb.h >= 14:
            width = max(len(s) for s in HELP) + 2
            for i, line in enumerate(HELP):
                fb.text(1, 1 + i, line.ljust(width), pack(255, 226, 150) if i == 0 else pack(205, 220, 245), bg)
            state = "  FPS %2d | %s%s%s%s%s" % (
                self.fps, "paused " if self.paused else "", "storm " if self.storm else "",
                "sparkle " if self.sparkle else "", "lights-only " if self.festive else "",
                "orbit " if self.orbit else "")
            fb.text(1, 1 + len(HELP), state.ljust(width), pack(150, 175, 210), bg)
        elif fb.h > 6:
            fb.text(1, fb.h - 1, " H = help  Q = quit ", pack(120, 140, 180), bg)
