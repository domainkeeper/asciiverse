"""Night sky: gradient, twinkling stars, moon, layered pine silhouettes, atmospheric tree glow."""
import math
import random
from config import PALETTE
from engine.lighting import pack, mix, ramp_char
from effects.glow import GlowLayer, radial_glow

TOP, HORIZON = pack(*PALETTE["sky_top"]), pack(*PALETTE["sky_horizon"])
PINE_FAR, PINE_NEAR = pack(14, 26, 52), pack(8, 16, 32)


class Background:
    def __init__(self, seed=5):
        self.rng = random.Random(seed)
        self.glow = GlowLayer()
        self.hz = 8
        self.stars, self.pines = [], []

    def resize(self, fb, cam):
        W, H, rng = fb.w, fb.h, self.rng
        self.hz = max(4, int(cam.horizon_row))
        for row in range(H):
            t = min(1.0, row / max(1, self.hz)) ** 1.4
            c = mix(TOP, HORIZON, t)
            fb.base_bg[row * W:(row + 1) * W] = [c] * W
        fb.base_ch[:] = [" "] * fb.n
        fb.base_fg[:] = [0] * fb.n
        fb.base_z[:] = [float("inf")] * fb.n
        self.stars = [(rng.random(), rng.random(), rng.uniform(0, 6.28), rng.uniform(0.8, 3.0), rng.random())
                      for _ in range(max(40, W * self.hz // 40))]
        self.pines = []
        for layer, (hmax, spacing) in enumerate(((0.16, 7), (0.11, 9))):
            heights = [0] * W
            n = W // spacing + 2
            for _ in range(n):
                cx = rng.randrange(W)
                hp = max(4.0, self.hz * hmax * rng.uniform(0.8, 1.5))
                hw = int(hp * 0.9) + 1                      # cells are ~2x taller than wide
                for dc in range(-hw, hw + 1):
                    slope = 1 - abs(dc) / (hw + 1.0)
                    hh = int(hp * slope + 0.5 * ((int(hp * slope * 2) % 2) - 0.5) + 0.5)   # stepped tiers
                    c = (cx + dc) % W
                    heights[c] = max(heights[c], hh)
            self.pines.append(heights)
        self.moon_r = max(2, round(H * 0.075))
        pr = (cam.cx0, cam.cy0 - 6.0 * cam.unit_rows)
        self.glow.build(fb, cam.cx0, cam.cy0 - 0.5 * cam.unit_rows, 15.0 * cam.unit_rows, 8.6 * cam.unit_rows,
                        (46, 66, 30), 0.85)

    def draw(self, fb, cam, t):
        W, H, hz = fb.w, fb.h, self.hz
        yaw = cam.yaw
        # distant glow of the tree + stars
        self.glow.apply(fb, 0.9 + 0.1 * math.sin(t * 1.3))
        shift = int(yaw * 0.15 * W)
        sin = math.sin
        for nx, ny, ph, sp, size in self.stars:
            row = int(ny * (hz - 5))
            col = (int(nx * W) - shift) % W
            tw = 0.5 + 0.5 * sin(t * sp + ph)
            if tw < 0.3:
                continue
            ch = "✦" if size > 0.985 else "*" if size > 0.93 else "+" if size > 0.8 else "·" if size > 0.45 else "."
            k = 0.45 + 0.55 * tw
            fb.put(col, row, 1e8, ch, pack(255 * k, 250 * k, 225 * k))
        # moon
        mc = (int(0.80 * W) - shift) % W
        mr = max(2, int(hz * 0.2))
        ry = self.moon_r
        rx = ry * 2
        radial_glow(fb, mc, mr, rx * 3.0, ry * 3.0, (38, 44, 66), 0.9)
        for row in range(mr - ry, mr + ry + 1):
            for col in range(mc - rx, mc + rx + 1):
                v, u = -(row + 0.5 - mr) / ry, (col + 0.5 - mc) / rx
                r2 = u * u + v * v
                if r2 > 1.0:
                    continue
                w = math.sqrt(1 - r2)
                lit = max(0.0, -0.55 * u + 0.35 * v + 0.76 * w)
                crater = 0.12 * math.sin(u * 9 + v * 5) * math.sin(v * 7 - u * 3)
                b = min(1.0, 0.35 + 0.65 * lit + crater)
                k = 0.55 + 0.45 * b
                fb.put((col) % W, row, 1e7, ramp_char(b * 0.95 + 0.05), pack(250 * k, 244 * k, 205 * k))
        # layered pine silhouettes on the horizon (background colour only)
        bg = fb.bg
        for heights, color, par in ((self.pines[0], PINE_FAR, 0.22), (self.pines[1], PINE_NEAR, 0.34)):
            sh = int(yaw * par * W)
            for col in range(W):
                hh = heights[(col + sh) % W]
                for row in range(hz - hh + 1, hz + 1):
                    if 0 <= row < H:
                        bg[row * W + col] = color
                        fb.ch[row * W + col] = " "
