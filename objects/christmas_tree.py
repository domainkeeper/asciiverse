"""The tree: layered, irregular pine tiers + trunk + snow-dusted tips + spiral garlands."""
import math
import random
import config as C
from engine.lighting import make_lut
from engine.renderer import draw_cloud

TAU = 2 * math.pi

FOLIAGE_LUT = make_lut(
    [(0.0, (5, 20, 15)), (0.25, (10, 56, 33)), (0.5, (18, 125, 62)), (0.78, (72, 192, 94)),
     (0.93, (150, 235, 130)), (1.0, (235, 215, 120))],
    [(0.0, (".", ":", "░", ".")), (0.2, ("░", "░", "▒", ".")), (0.4, ("▒", "▒", "░", "♣")),
     (0.6, ("▓", "▒", "▓", "♣")), (0.8, ("▓", "▲", "▓", "♣")), (0.95, ("▓", "✦", "▲", "▓"))])
SNOW_TIP_LUT = make_lut(
    [(0.0, (70, 88, 125)), (0.5, (170, 190, 225)), (1.0, (240, 246, 255))],
    [(0.0, ("▒", "░", "▒", "░")), (0.5, ("▓", "▒", "▓", "▒")), (0.85, ("▓", "*", "▓", "▓"))])
BARK_LUT = make_lut([(0.0, (22, 12, 8)), (0.6, (96, 58, 32)), (1.0, (160, 105, 62))],
                    [(0.0, ("▒", "▒", "▓", "▒")), (0.5, ("▓", "▓", "█", "▓"))])
GOLD_LUT = make_lut([(0.0, (120, 80, 10)), (0.5, (235, 170, 30)), (1.0, (255, 245, 170))],
                    [(0.0, ("•", "•", "·", "•")), (0.5, ("•", "*", "•", "•")), (0.85, ("●", "*", "•", "✦"))])
SILVER_LUT = make_lut([(0.0, (70, 78, 95)), (0.5, (185, 195, 215)), (1.0, (250, 252, 255))],
                      [(0.0, ("•", "•", "·", "•")), (0.5, ("•", "*", "•", "•")), (0.85, ("●", "*", "•", "✦"))])


def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class ChristmasTree:
    def __init__(self, seed=7):
        self.rng = random.Random(seed)
        n = C.TIER_COUNT
        self.tiers = n
        self.yb = [C.TREE_BASE_Y + k * C.TIER_STEP for k in range(n)]
        self.yt = [y + C.TIER_HEIGHT for y in self.yb]
        self.rb = [1.12 * self.R(y) + 0.08 for y in self.yb]
        self.rt = [0.55 * self.R(y) + 0.02 for y in self.yt]
        vm = min(1.0, (C.TIER_STEP + 0.4) / C.TIER_HEIGHT)
        self.vmax = [vm] * (n - 1) + [1.0]
        self.foliage_all = self._foliage(C.FOLIAGE_POINTS)
        self.foliage = self.foliage_all
        self.tips = self._tips(300)
        self.trunk = self._trunk(260)
        self.garlands = [(self._garland(4.6, 0.0, 2.3, 10.1), GOLD_LUT),
                         (self._garland(4.6, math.pi, 2.6, 10.0), SILVER_LUT)]

    # ---- geometry ---------------------------------------------------------------
    def R(self, y):
        return max(0.0, C.TREE_RADIUS * (1.0 - (y - C.TREE_BASE_Y) / C.TREE_HEIGHT))

    def envelope(self, y):
        return 1.12 * self.R(y) + 0.08 if y > C.TREE_BASE_Y - 0.5 else 0.0

    def surface(self, k, v, th):
        """Deterministic point on tier k (v: 0 = skirt edge .. 1 = top) with outward normal."""
        rb, rt = self.rb[k], self.rt[k]
        rad = rb + (rt - rb) * v
        irr = 1 + 0.07 * math.sin(5 * th + 1.7 * k) + 0.04 * math.sin(11 * th + 0.9 * k + 1.0)
        lobe = max(0.0, math.sin((9 + k % 3) * th + 1.3 * k))
        rad *= irr * (1 + 0.12 * lobe * lobe * (1 - v))
        h = self.yt[k] - self.yb[k]
        y = self.yb[k] + v * h
        if v < 0.35:                                   # branch tips droop
            d = 1 - v / 0.35
            y -= 0.42 * d * d * (0.65 + 0.35 * math.sin(7 * th + k))
        s = (rb - rt) / h
        n = 1.0 / math.sqrt(1 + s * s)
        c, sn = math.cos(th), math.sin(th)
        return rad * c, y, rad * sn, c * n, s * n, sn * n

    def _foliage(self, total):
        rng, pts = self.rng, []
        wts = [(self.rb[k] + self.rt[k]) * self.vmax[k] for k in range(self.tiers)]
        sw = sum(wts)
        for k in range(self.tiers):
            r0 = self.rb[k]
            r1 = self.rb[k] + (self.rt[k] - self.rb[k]) * self.vmax[k]
            for _ in range(int(total * wts[k] / sw)):
                rad = math.sqrt(r1 * r1 + rng.random() * (r0 * r0 - r1 * r1))   # area-uniform
                v = (r0 - rad) / (r0 - self.rt[k])
                th = rng.uniform(0, TAU)
                x, y, z, nx, ny, nz = self.surface(k, v, th)
                x += rng.gauss(0, 0.05); y += rng.gauss(0, 0.05); z += rng.gauss(0, 0.05)
                nx += rng.gauss(0, 0.16); ny += rng.gauss(0, 0.16); nz += rng.gauss(0, 0.16)
                nn = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                ao = (1.0 - 0.55 * _smooth(0.30, 0.78, v)) * (0.78 + 0.30 * (0.5 + 0.5 * math.sin(13 * th + 2 * k)))
                pts.append((x, y, z, nx / nn, ny / nn, nz / nn, rng.random(), ao))
        rng.shuffle(pts)                                # so quality stride keeps an even spread
        return pts

    def _tips(self, count):
        rng, pts = self.rng, []
        for _ in range(count):
            k = rng.randrange(self.tiers)
            x, y, z, nx, ny, nz = self.surface(k, rng.uniform(0.0, 0.2), rng.uniform(0, TAU))
            pts.append((x + nx * 0.07, y + 0.05, z + nz * 0.07, nx, ny, nz, rng.random(), rng.uniform(0.9, 1.3)))
        return pts

    def _trunk(self, count):
        rng, pts = self.rng, []
        for _ in range(count):
            a, y = rng.uniform(0, TAU), rng.uniform(0.0, 2.2)
            c, s = math.cos(a), math.sin(a)
            pts.append((0.42 * c, y, 0.42 * s, c, 0.0, s, rng.random(), 0.9 + 0.2 * rng.random()))
        return pts

    def _garland(self, turns, phase, y0, y1):
        rng, pts = self.rng, []
        steps = int(turns * 95)
        for i in range(steps):
            s = i / steps
            th = phase + turns * TAU * s
            y = y0 + (y1 - y0) * s - 0.30 * math.sin(th * 1.5) ** 2      # swags
            rad = self.envelope(y) + 0.2
            c, sn = math.cos(th), math.sin(th)
            nn = 1 / math.sqrt(1.12)
            pts.append((rad * c, y, rad * sn, c * nn, 0.35 * nn, sn * nn, rng.random(), 1.0))
        return pts

    # ---- quality ----------------------------------------------------------------------
    def set_quality(self, q):
        self.foliage = self.foliage_all if q == 0 else self.foliage_all[::2] if q == 1 else self.foliage_all[::3]

    # ---- rendering -----------------------------------------------------------------------
    def draw(self, fb, cam, angle, light, festive=False):
        gain = 0.22 if festive else 0.85
        draw_cloud(fb, cam, self.trunk, BARK_LUT, angle, light, gain=gain, ambient=0.25)
        draw_cloud(fb, cam, self.foliage, FOLIAGE_LUT, angle, light, gain=gain, ambient=0.17)
        draw_cloud(fb, cam, self.tips, SNOW_TIP_LUT, angle, light, gain=gain * 0.95, ambient=0.30)
        for pts, lut in self.garlands:
            draw_cloud(fb, cam, pts, lut, angle, light, gain=0.8 if not festive else 0.6, ambient=0.45)
