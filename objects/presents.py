"""Gift boxes: sampled box faces, ribbons, bows, snow dusting and ground-shadow blobs."""
import math
import random
from engine.lighting import color_lut, make_lut
from engine.renderer import draw_cloud

SNOW_LUT = make_lut([(0.0, (70, 85, 125)), (0.5, (185, 200, 235)), (1.0, (245, 250, 255))],
                    [(0.0, ("░", "░", "▒", "░")), (0.4, ("▒", "▓", "▒", "▓")), (0.75, ("▓", "█", "▓", "█"))])
STEP, VSTEP, RIB = 0.13, 0.26, 0.30

# (x, z, w, h, d, yaw, box colour, ribbon colour)
LAYOUT = [
    (-3.9, -3.2, 1.5, 1.1, 1.3, 0.40, (205, 35, 45), (255, 205, 70)),     # red + gold
    (2.9, -3.9, 1.2, 0.8, 1.2, -0.50, (45, 95, 225), (215, 222, 235)),    # blue + silver
    (-1.3, -5.0, 1.0, 0.7, 0.9, 0.15, (150, 70, 210), (255, 135, 195)),   # purple + pink
    (4.7, -2.2, 1.7, 1.3, 1.4, 0.90, (30, 140, 70), (255, 205, 70)),      # green + gold
    (1.0, -4.7, 0.9, 0.9, 0.9, -0.20, (240, 244, 250), (215, 35, 45)),    # white + red
    (-5.0, 0.8, 1.3, 0.9, 1.5, -0.90, (45, 95, 225), (255, 205, 70)),     # blue + gold (behind-left)
    (3.4, 3.4, 1.4, 1.0, 1.2, 0.60, (150, 70, 210), (255, 205, 70)),      # behind trunk
    (-2.4, 3.8, 1.0, 1.5, 1.0, 0.20, (240, 244, 250), (215, 35, 45)),     # behind trunk, tall
]


def _spans(length, step):
    n = max(2, int(round(length / step)))
    return [-length / 2 + length * (i + 0.5) / n for i in range(n)]


class Present:
    def __init__(self, x, z, w, h, d, yaw, box_rgb, rib_rgb, rng):
        self.x, self.z, self.w, self.h, self.d, self.yaw = x, z, w, h, d, yaw
        self.box_lut, self.rib_lut = color_lut(box_rgb), color_lut(rib_rgb)
        self.box, self.rib, self.snow, self.bow = [], [], [], []
        cy, sy = math.cos(yaw), math.sin(yaw)

        def add(dest, lx, ly, lz, n, ao=1.0, lift=0.0):
            wx = x + (lx + n[0] * lift) * cy + (lz + n[2] * lift) * sy
            wz = z - (lx + n[0] * lift) * sy + (lz + n[2] * lift) * cy
            nx, nz = n[0] * cy + n[2] * sy, n[2] * cy - n[0] * sy
            dest.append((wx, ly + n[1] * lift, wz, nx, n[1], nz, rng.random(), ao))

        hw, hd = w / 2, d / 2
        # vertical faces: (normal, horizontal-axis half-extent, fixed coord builder)
        for nrm, span, fixed, axis in (((0, 0, 1), w, hd, "x"), ((0, 0, -1), w, hd, "x"),
                                       ((1, 0, 0), d, hw, "z"), ((-1, 0, 0), d, hw, "z")):
            for u in _spans(span, STEP):
                for v in _spans(h, VSTEP):
                    ly = h / 2 + v
                    edge = abs(u) > span / 2 - 0.09 or ly > h - 0.12
                    pos = (u, ly, nrm[2] * fixed) if axis == "x" else (nrm[0] * fixed, ly, u)
                    if abs(u) < RIB / 2:
                        add(self.rib, *pos, nrm, 1.0, 0.03)
                    else:
                        add(self.box, *pos, nrm, 1.28 if edge else 1.0)
        for lx in _spans(w, STEP):                          # top face
            for lz in _spans(d, STEP):
                edge = abs(lx) > hw - 0.09 or abs(lz) > hd - 0.09
                if abs(lx) < RIB / 2 or abs(lz) < RIB / 2:
                    add(self.rib, lx, h, lz, (0, 1, 0), 1.1, 0.03)
                elif rng.random() < 0.55:
                    add(self.snow, lx, h + 0.04, lz, (0, 1, 0), 1.0)      # accumulated snow
                else:
                    add(self.box, lx, h, lz, (0, 1, 0), 1.28 if edge else 1.0)
        sz = max(0.75, min(w, d))                           # bow: two loops + knot
        for sgn in (-1, 1):
            self._ellipsoid(add, sgn * 0.30 * sz, h + 0.17 * sz, 0.0, 0.32 * sz, 0.22 * sz, 0.15 * sz, 44, rng)
        self._ellipsoid(add, 0.0, h + 0.14 * sz, 0.0, 0.12 * sz, 0.12 * sz, 0.12 * sz, 16, rng)
        # soft contact shadow (cast away from the light: +x, +z)
        self.shadow = (x + 0.30 * h, z + 0.33 * h, w / 2 + 0.35, d / 2 + 0.35, yaw, 0.55)

    def _ellipsoid(self, add, cx, cy, cz, ax, ay, az, n, rng):
        for _ in range(n):
            ux, uy, uz = rng.gauss(0, 1), abs(rng.gauss(0, 1)) * 0.9 + 0.1, rng.gauss(0, 1)
            nn = math.sqrt(ux * ux + uy * uy + uz * uz)
            ux, uy, uz = ux / nn, uy / nn, uz / nn
            gx, gy, gz = ux / ax, uy / ay, uz / az
            gl = math.sqrt(gx * gx + gy * gy + gz * gz)
            add(self.bow, cx + ax * ux, cy + ay * uy, cz + az * uz, (gx / gl, gy / gl, gz / gl), 1.15)

    def draw(self, fb, cam, light):
        draw_cloud(fb, cam, self.box, self.box_lut, 0.0, light, ambient=0.30)
        draw_cloud(fb, cam, self.snow, SNOW_LUT, 0.0, light, ambient=0.35)
        draw_cloud(fb, cam, self.rib, self.rib_lut, 0.0, light, ambient=0.34)
        draw_cloud(fb, cam, self.bow, self.rib_lut, 0.0, light, ambient=0.36)


def make_presents(seed=41, spread=1.22):
    rng = random.Random(seed)
    return [Present(r[0] * spread, r[1] * spread, *r[2:], rng) for r in LAYOUT]
