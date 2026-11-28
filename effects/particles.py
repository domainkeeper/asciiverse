"""Magical atmosphere particles: golden dust, fireflies and brief light flashes."""
import math
import random
from engine.lighting import pack
from effects.glow import halo

GOLD = (255, 210, 110)


def _project_setup(cam):
    return cam.object_matrix(0.0), cam.fx, cam.fy, cam.cx0, cam.cy0


class MagicDust:
    def __init__(self, n=140, seed=9):
        self.rng = random.Random(seed)
        self.n = n
        self.x, self.y, self.z = [0.0] * n, [0.0] * n, [0.0] * n
        self.sp, self.ph = [0.0] * n, [0.0] * n
        for i in range(n):
            self._spawn(i, True)

    def _spawn(self, i, initial=False):
        rng = self.rng
        a, r = rng.uniform(0, 6.2832), 1.5 + 6.5 * math.sqrt(rng.random())
        self.x[i], self.z[i] = r * math.cos(a), r * math.sin(a)
        self.y[i] = rng.uniform(0.3, 13.0) if initial else rng.uniform(0.2, 1.0)
        self.sp[i], self.ph[i] = rng.uniform(0.15, 0.55), rng.uniform(0, 6.283)

    def update(self, dt):
        for i in range(self.n):
            self.y[i] += self.sp[i] * dt
            if self.y[i] > 13.5:
                self._spawn(i)

    def draw(self, fb, cam, t, count):
        (m00, m01, m02, m10, m11, m12, m20, m21, m22, o0, o1, o2), fx, fy, cx0, cy0 = _project_setup(cam)
        sin = math.sin
        for i in range(min(count, self.n)):
            x = self.x[i] + 0.35 * sin(t * 0.7 + self.ph[i])
            y, z = self.y[i], self.z[i] + 0.35 * math.cos(t * 0.6 + self.ph[i])
            cz = m20 * x + m21 * y + m22 * z + o2
            if cz < 2.0:
                continue
            col = int((m00 * x + m01 * y + m02 * z + o0) / cz * fx + cx0)
            row = int(cy0 - (m10 * x + m11 * y + m12 * z + o1) / cz * fy)
            tw = 0.5 + 0.5 * sin(t * self.sp[i] * 9 + self.ph[i])
            ch = "✦" if tw > 0.94 else "*" if tw > 0.72 else "·" if tw > 0.3 else "."
            k = 0.35 + 0.65 * tw
            fb.put(col, row, cz, ch, pack(GOLD[0] * k, GOLD[1] * k, GOLD[2] * k * 0.8))


class Fireflies:
    def __init__(self, n=8, seed=21):
        rng = random.Random(seed)
        self.p = [(rng.uniform(3, 9), rng.uniform(0, 6.28), rng.uniform(0.8, 5.5),
                   rng.uniform(0.2, 0.6), rng.uniform(0.3, 0.9), rng.uniform(0, 6.28)) for _ in range(n)]

    def draw(self, fb, cam, t):
        for rad, a0, y0, w1, w2, ph in self.p:
            a = a0 + t * w1 * 0.4
            x = rad * math.cos(a) + 0.8 * math.sin(t * w2 + ph)
            z = rad * math.sin(a) + 0.8 * math.cos(t * w2 * 1.3 + ph)
            y = y0 + 0.6 * math.sin(t * w1 * 2 + ph)
            pr = cam.project(x, y, z)
            if pr is None:
                continue
            col, row, cz = int(pr[0]), int(pr[1]), pr[2]
            b = 0.5 + 0.5 * math.sin(t * 2.2 + ph)
            if fb.put(col, row, cz, "●" if b > 0.45 else "•", pack(190 * (0.5 + b), 255 * (0.5 + 0.5 * b), 90)):
                fb.halos.append((col, row, (170, 255, 90), b, cz))


class Flashes:
    """Occasional tiny light flashes around the tree."""

    def __init__(self, seed=33):
        self.rng = random.Random(seed)
        self.items = []

    def update(self, dt, t, rate):
        if self.rng.random() < rate * dt:
            a, r = self.rng.uniform(0, 6.28), self.rng.uniform(0.8, 4.0)
            self.items.append((r * math.cos(a), self.rng.uniform(1.2, 10.0), r * math.sin(a) - 1.5, t))
        self.items = [f for f in self.items if t - f[3] < 0.4]

    def draw(self, fb, cam, t):
        for x, y, z, t0 in self.items:
            pr = cam.project(x, y, z)
            if pr is None:
                continue
            col, row, cz = int(pr[0]), int(pr[1]), pr[2] - 0.5
            k = 1.0 - (t - t0) / 0.4
            c = pack(255, 250, 225) if k > 0.5 else pack(255 * k * 2, 240 * k * 2, 200 * k * 2)
            fb.put(col, row, cz, "✦" if k > 0.5 else "+", c)
            for dc in (-1, 1):
                fb.put(col + dc, row, cz, "·", pack(200 * k, 200 * k, 180 * k))
            halo(fb, col, row, (255, 240, 200), 0.3 * k, 0.12 * k)
