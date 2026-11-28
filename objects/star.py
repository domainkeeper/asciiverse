"""Faceted 3D five-pointed star with pulsing glow and orbiting sparkles."""
import math
import random
import config as C
from engine.lighting import make_lut, pack
from engine.renderer import draw_cloud
from effects.glow import radial_glow

STAR_LUT = make_lut([(0.0, (150, 90, 10)), (0.4, (240, 170, 25)), (0.75, (255, 222, 80)), (1.0, (255, 252, 210))],
                    [(0.0, ("▒", "▓", "▒", "▓")), (0.35, ("▓", "▓", "█", "▓")), (0.7, ("█", "█", "█", "█"))])


class Star:
    def __init__(self, seed=17):
        rng = random.Random(seed)
        R, rin, T = C.STAR_RADIUS, C.STAR_RADIUS * 0.42, C.STAR_RADIUS * 0.34
        verts = []
        for i in range(10):
            a = math.pi / 2 + i * math.pi / 5
            rad = R if i % 2 == 0 else rin
            verts.append((rad * math.cos(a), rad * math.sin(a)))
        self.pts = []
        for sgn in (1, -1):
            A = (0.0, 0.0, sgn * T)
            for i in range(10):
                P1 = (verts[i][0], verts[i][1], 0.0)
                P2 = (verts[(i + 1) % 10][0], verts[(i + 1) % 10][1], 0.0)
                u = (P1[0] - A[0], P1[1] - A[1], P1[2] - A[2])
                v = (P2[0] - A[0], P2[1] - A[1], P2[2] - A[2])
                n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                if n[2] * sgn < 0:
                    n = (-n[0], -n[1], -n[2])
                nl = math.sqrt(sum(c * c for c in n))
                n = (n[0] / nl, n[1] / nl, n[2] / nl)
                for _ in range(36):
                    s, t = rng.random(), rng.random()
                    if s + t > 1:
                        s, t = 1 - s, 1 - t
                    p = (A[0] + s * u[0] + t * v[0], A[1] + s * u[1] + t * v[1], A[2] + s * u[2] + t * v[2])
                    self.pts.append((p[0], p[1] + C.STAR_Y, p[2], n[0], n[1], n[2], rng.random(), 1.0))
        self.sparks = [(rng.uniform(0, 6.28), rng.uniform(1.5, 2.3), rng.uniform(0.6, 1.4), rng.uniform(0, 6.28))
                       for _ in range(16)]

    def draw(self, fb, cam, angle, t, light, sparkle=False):
        pulse = 1.0 + 0.12 * math.sin(t * 2.4)
        draw_cloud(fb, cam, self.pts, STAR_LUT, angle, light, gain=pulse, ambient=0.55)
        pr = cam.project(0.0, C.STAR_Y, 0.0)
        if pr:
            radial_glow(fb, pr[0], pr[1], cam.unit_rows * 6.5, cam.unit_rows * 3.4, (95, 70, 18), 0.8 * pulse)
        ca, sa = math.cos(angle), math.sin(angle)
        for i, (a0, rad, sp, ph) in enumerate(self.sparks[: 16 if sparkle else 9]):
            a = a0 + t * sp
            lx, ly, lz = rad * math.cos(a), C.STAR_Y + rad * 0.85 * math.sin(a), 0.7 * rad * math.sin(a * 1.7 + ph)
            wx, wz = lx * ca + lz * sa, lz * ca - lx * sa
            p = cam.project(wx, ly, wz)
            if not p:
                continue
            tw = 0.5 + 0.5 * math.sin(t * 6 + ph)
            ch = "✦" if tw > 0.8 else "*" if tw > 0.45 else "·"
            fb.put(int(p[0]), int(p[1]), p[2] - 0.4, ch, pack(255 * (0.5 + tw / 2), 225 * (0.5 + tw / 2), 120))
