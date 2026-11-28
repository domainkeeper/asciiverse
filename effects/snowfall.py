"""3D snowfall: depth-sorted flakes with parallax, drift, sinusoidal wind and respawn."""
import math
import random
from engine.lighting import pack

NEAR, FAR = pack(240, 247, 255), pack(120, 140, 185)


class Snowfall:
    TOP = 17.0

    def __init__(self, cols, rows, seed=3):
        self.rng = random.Random(seed)
        self.resize(cols, rows)

    def resize(self, cols, rows):
        n = max(250, min(520, cols * rows // 9))
        self.cap = n
        self.normal = max(150, int(n * 0.58))
        self.active = self.normal
        rng = self.rng
        self.x, self.y, self.z = [0.0] * n, [0.0] * n, [0.0] * n
        self.vy, self.vx = [0.0] * n, [0.0] * n
        self.ph, self.kind = [0.0] * n, [0] * n
        for i in range(n):
            self._spawn(i, True)

    def _spawn(self, i, initial=False):
        rng = self.rng
        k = rng.random()
        self.kind[i] = 3 if k < 0.05 else 2 if k < 0.25 else 1 if k < 0.6 else 0
        if self.kind[i] == 3:                       # larger foreground flakes
            self.x[i], self.z[i] = rng.uniform(-13, 13), rng.uniform(-16, -10)
            self.vy[i] = rng.uniform(1.6, 2.4)
        else:
            a, r = rng.uniform(0, 6.2832), 17.0 * math.sqrt(rng.random())
            self.x[i], self.z[i] = r * math.cos(a), r * math.sin(a)
            self.vy[i] = rng.uniform(0.7, 1.7) + 0.2 * self.kind[i]
        self.y[i] = rng.uniform(0, self.TOP) if initial else self.TOP + rng.random() * 2
        self.vx[i] = rng.uniform(-0.35, 0.35)
        self.ph[i] = rng.uniform(0, 6.283)

    def update(self, dt, t, storm=False, quality=0):
        frac = (1.0, 0.8, 0.6)[quality]
        self.active = int((self.cap if storm else self.normal) * frac)
        speed = 2.0 if storm else 1.0
        wind = (1.8 if storm else 0.45) * math.sin(t * 0.35) + (1.2 if storm else 0.0)
        y, x, vy, vx, ph = self.y, self.x, self.vy, self.vx, self.ph
        sin = math.sin
        for i in range(self.active):
            y[i] -= vy[i] * speed * dt
            x[i] += (vx[i] + wind * 0.5 + 0.4 * sin(t * 0.9 + ph[i])) * dt * speed
            if y[i] < 0.0:
                self._spawn(i)

    def draw(self, fb, cam):
        m00, m01, m02, m10, m11, m12, m20, m21, m22, o0, o1, o2 = cam.object_matrix(0.0)
        fx, fy, cx0, cy0 = cam.fx, cam.fy, cam.cx0, cam.cy0
        W, H, zb, chb, fgb = fb.w, fb.h, fb.z, fb.ch, fb.fg
        x, y, z, kind = self.x, self.y, self.z, self.kind
        for i in range(self.active):
            xx, yy, zz = x[i], y[i], z[i]
            cz = m20 * xx + m21 * yy + m22 * zz + o2
            if cz < 2.0:
                continue
            inv = 1.0 / cz
            col = int((m00 * xx + m01 * yy + m02 * zz + o0) * inv * fx + cx0)
            row = int(cy0 - (m10 * xx + m11 * yy + m12 * zz + o1) * inv * fy)
            if not (0 <= col < W and 0 <= row < H):
                continue
            k = 1.2 - cz / 48.0
            k = 0.3 if k < 0.3 else 1.0 if k > 1.0 else k
            r, g, b = 120 + 120 * k, 140 + 107 * k, 185 + 70 * k
            c = ((int(r * k + 30) & 255) << 16) | ((int(g * k + 20) & 255) << 8) | min(255, int(b * k + 15))
            if kind[i] == 3 or cz < 9.0:
                ch, big = "❄", True
            elif cz < 17.0:
                ch, big = ("*" if kind[i] > 1 else "+"), False
            elif cz < 27.0:
                ch, big = ("+" if kind[i] == 2 else "·"), False
            else:
                ch, big = ("·" if kind[i] else "."), False
            j = row * W + col
            if cz < zb[j]:
                zb[j], chb[j], fgb[j] = cz, ch, c
            if big and cz < 9.0:                       # soft wings make near flakes read larger
                dim = ((int(r * 0.5) & 255) << 16) | ((int(g * 0.5) & 255) << 8) | int(b * 0.5)
                for dc in (-1, 1):
                    if 0 <= col + dc < W and cz < zb[j + dc]:
                        zb[j + dc], chb[j + dc], fgb[j + dc] = cz, "·", dim
