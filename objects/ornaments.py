"""Tree lights (twinkling bulbs with halos) and analytically shaded spherical baubles."""
import math
import random
import config as C
from engine.lighting import pack, unpack, mix
from effects.twinkling import Twinkler

TAU = 2 * math.pi


class TreeLights:
    def __init__(self, tree, count=C.LIGHT_COUNT, seed=11):
        rng = random.Random(seed)
        self.pts = []
        for _ in range(count):
            k = rng.randrange(tree.tiers)
            x, y, z, nx, ny, nz = tree.surface(k, rng.uniform(0.02, tree.vmax[k] * 0.9), rng.uniform(0, TAU))
            self.pts.append((x + nx * 0.07, y + ny * 0.07, z + nz * 0.07, nx, ny, nz))
        self.ys = [p[1] for p in self.pts]
        self.rgb = [rng.choice(C.LIGHT_COLORS) for _ in range(count)]
        self.dim = [pack(*(c * 0.3 for c in rgb)) for rgb in self.rgb]
        self.full = [pack(*rgb) for rgb in self.rgb]
        self.hot = [mix(pack(*rgb), pack(255, 255, 255), 0.4) for rgb in self.rgb]
        self.tw = Twinkler(count)
        self.count = count

    def draw(self, fb, cam, angle, t, festive=False, count=None):
        br = self.tw.update(t, festive, self.ys)
        m00, m01, m02, m10, m11, m12, m20, m21, m22, o0, o1, o2 = cam.object_matrix(angle)
        ca, sa = math.cos(angle), math.sin(angle)
        Vx, Vy, Vz = cam.view_vec
        fx, fy, cx0, cy0 = cam.fx, cam.fy, cam.cx0, cam.cy0
        W, H, zb = fb.w, fb.h, fb.z
        pts, halos = self.pts, fb.halos
        for i in range(count or self.count):
            x, y, z, nx, ny, nz = pts[i]
            if (nx * ca + nz * sa) * Vx + ny * Vy + (nz * ca - nx * sa) * Vz < -0.05:
                continue
            cz = m20 * x + m21 * y + m22 * z + o2 - 0.25        # small bias: bulbs sit on top of foliage
            if cz < 0.5:
                continue
            col = int((m00 * x + m01 * y + m02 * z + o0) / (cz + 0.25) * fx + cx0)
            row = int(cy0 - (m10 * x + m11 * y + m12 * z + o1) / (cz + 0.25) * fy)
            if 0 <= col < W and 0 <= row < H:
                j = row * W + col
                if cz < zb[j]:
                    b = br[i]
                    zb[j] = cz
                    fb.ch[j] = "●" if b > 0.45 else "•"
                    fb.fg[j] = self.hot[i] if b > 0.86 else self.full[i] if b > 0.45 else mix(self.dim[i], self.full[i], b)
                    if b > 0.25:
                        halos.append((col, row, self.rgb[i], b, cz))


class Ornaments:
    """Baubles rasterised as true shaded discs: per-cell sphere normal -> diffuse + specular."""

    def __init__(self, tree, count=C.ORNAMENT_COUNT, seed=23):
        rng = random.Random(seed)
        kinds = [("red", (214, 36, 46)), ("gold", (240, 180, 40)), ("blue", (50, 105, 235)),
                 ("silver", (205, 214, 230)), ("purple", (150, 70, 215))]
        self.items = []
        tries = 0
        while len(self.items) < count and tries < 4000:
            tries += 1
            k = rng.randrange(tree.tiers)
            x, y, z, nx, ny, nz = tree.surface(k, rng.uniform(0.04, tree.vmax[k] * 0.78), rng.uniform(0, TAU))
            rad = rng.uniform(0.27, 0.40)
            c = (x + nx * rad * 0.8, y + ny * rad * 0.8, z + nz * rad * 0.8)
            if any((c[0] - o[0]) ** 2 + (c[1] - o[1]) ** 2 + (c[2] - o[2]) ** 2 < 1.0 for o, _, _, _ in self.items):
                continue
            name, rgb = rng.choice(kinds)
            lut = self._lut(rgb, name in ("gold", "silver"))
            self.items.append((c, rad, lut, name))
        self.sparkle = {}                       # item index -> end time
        self.rng = rng
        self.lut_n = 16

    @staticmethod
    def _lut(rgb, metallic):
        dark = tuple(c * (0.10 if metallic else 0.16) + 6 for c in rgb)
        hi = tuple(c + (255 - c) * 0.55 for c in rgb)
        out = []
        for i in range(16):
            b = i / 15
            a, bb, f = (dark, rgb, b / 0.65) if b < 0.65 else (rgb, hi, (b - 0.65) / 0.35)
            out.append(pack(*(a[k] + (bb[k] - a[k]) * f for k in range(3))))
        return out

    def update(self, t, sparkle_mode):
        for k in [k for k, e in self.sparkle.items() if e < t]:
            del self.sparkle[k]
        if self.rng.random() < (0.35 if sparkle_mode else 0.06):
            self.sparkle[self.rng.randrange(len(self.items))] = t + 0.35

    def draw(self, fb, cam, angle, t, light):
        m = cam.object_matrix(angle)
        m00, m01, m02, m10, m11, m12, m20, m21, m22, o0, o1, o2 = m
        fx, fy, cx0, cy0 = cam.fx, cam.fy, cam.cx0, cam.cy0
        W, H, zb = fb.w, fb.h, fb.z
        # light + half-vector in camera space (computed once per frame, shared by all baubles)
        L = light.dir
        l0 = cam.r[0] * L[0] + cam.r[1] * L[1] + cam.r[2] * L[2]
        l1 = cam.u[0] * L[0] + cam.u[1] * L[1] + cam.u[2] * L[2]
        l2 = cam.f[0] * L[0] + cam.f[1] * L[1] + cam.f[2] * L[2]
        hx, hy, hz = l0, l1, l2 - 1.0                      # L + V, V = (0,0,-1) towards camera
        hn = math.sqrt(hx * hx + hy * hy + hz * hz) or 1.0
        hx, hy, hz = hx / hn, hy / hn, hz / hn
        for idx, ((x, y, z), rad, lut, name) in enumerate(self.items):
            ccz = m20 * x + m21 * y + m22 * z + o2
            if ccz < 2.0:
                continue
            ccx, ccy = m00 * x + m01 * y + m02 * z + o0, m10 * x + m11 * y + m12 * z + o1
            sx, sy = ccx / ccz * fx + cx0, cy0 - ccy / ccz * fy
            rx, ry = rad / ccz * fx, rad / ccz * fy
            for row in range(int(sy - ry) - 1, int(sy + ry) + 2):
                if not 0 <= row < H:
                    continue
                v = -(row + 0.5 - sy) / ry
                for col in range(int(sx - rx) - 1, int(sx + rx) + 2):
                    if not 0 <= col < W:
                        continue
                    u = (col + 0.5 - sx) / rx
                    r2 = u * u + v * v
                    if r2 > 1.0:
                        continue
                    w = math.sqrt(1.0 - r2)
                    cz = ccz - rad * w
                    j = row * W + col
                    if cz >= zb[j]:
                        continue
                    diff = u * l0 + v * l1 - w * l2
                    diff = diff if diff > 0 else 0.0
                    spec = u * hx + v * hy - w * hz
                    spec = spec ** 22 if spec > 0 else 0.0
                    b = 0.16 + 0.78 * diff + 0.2 * (1.0 - w)       # slight rim fill
                    bi = int(b * 15)
                    bi = 15 if bi > 15 else 0 if bi < 0 else bi
                    zb[j] = cz
                    if spec > 0.45:
                        fb.ch[j], fb.fg[j] = "*", pack(255, 255, 255)
                    else:
                        fb.ch[j] = "█" if b > 0.72 else "▓" if b > 0.45 else "▒" if b > 0.26 else "░"
                        fb.fg[j] = lut[bi]
            if idx in self.sparkle:                                  # occasional glint
                gc, gr = int(sx - rx * 0.35), int(sy - ry * 0.4)
                zz = ccz - rad - 0.3
                fb.put(gc, gr, zz, "✦", pack(255, 255, 255))
                for dc, dr, ch in ((-2, 0, "─"), (2, 0, "─"), (0, -1, "·"), (0, 1, "·")):
                    fb.put(gc + dc, gr + dr, zz, ch, pack(235, 235, 255))
