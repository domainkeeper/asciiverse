"""Perspective snow field: per-cell ray/plane intersection, mounds, soft shadows, fog, ice sparkle."""
import math
from config import PALETTE
from engine.lighting import pack

FOG = pack(*PALETTE["sky_horizon"])
SNOW = PALETTE["snow"]
SHADOW_YS = (0.9, 2.5, 4.3, 6.1, 7.9, 9.7)


class Ground:
    def __init__(self, light, tree, presents):
        self.light, self.tree = light, tree
        self.shadows = [p.shadow for p in presents]
        L = light.dir
        self.sx, self.sz = L[0] / L[1], L[2] / L[1]
        self.sparkles = []
        self.env = [tree.envelope(y) * 0.92 for y in SHADOW_YS]

    def build(self, fb, cam, rows=None):
        W, H = fb.w, fb.h
        px, py, pz = cam.px, cam.py, cam.pz
        r, u, f = cam.r, cam.u, cam.f
        fx, fy, cx0, cy0 = cam.fx, cam.fy, cam.cx0, cam.cy0
        Lx, Ly, Lz = self.light.dir
        sx, sz, env, shadows = self.sx, self.sz, self.env, self.shadows
        bch, bfg, bbg, bz = fb.base_ch, fb.base_fg, fb.base_bg, fb.base_z
        sin, cos, sqrt, exp = math.sin, math.cos, math.sqrt, math.exp
        snow_r, snow_g, snow_b = SNOW
        fog_r, fog_g, fog_b = (FOG >> 16) & 255, (FOG >> 8) & 255, FOG & 255
        full = rows is None
        if full:
            self.sparkles = []
        row_iter = range(H) if full else rows
        for row in row_iter:
            if not 0 <= row < H:
                continue
            b = -(row + 0.5 - cy0) / fy
            dy = b * u[1] + f[1]
            base = row * W
            if dy > -1e-4:                                    # above the horizon: leave the sky
                if full:
                    pass
                continue
            t = -py / dy
            fog = (t - 14.0) / 85.0
            fog = 0.0 if fog < 0 else 1.0 if fog > 1 else fog ** 0.7
            dxb, dzb = b * u[0] + f[0], b * u[2] + f[2]
            for col in range(W):
                i = base + col
                h = (col * 73856093 ^ row * 19349663) & 255
                tex = h / 255.0
                if fog > 0.985 or t > 400:
                    bch[i], bfg[i], bbg[i], bz[i] = (".", pack(fog_r * 1.5, fog_g * 1.5, fog_b * 1.4), FOG, 400.0) if h < 7 else (" ", 0, FOG, 400.0)
                    continue
                a = (col + 0.5 - cx0) / fx
                gx = px + t * (a * r[0] + dxb)
                gz = pz + t * (a * r[2] + dzb)
                rr = sqrt(gx * gx + gz * gz) + 1e-6
                s1, c1 = sin(gx * 0.9 + 1.3), cos(gx * 0.9 + 1.3)
                s2, c2 = sin(gz * 0.7 + 0.4), cos(gz * 0.7 + 0.4)
                p = gx * 2.1 - gz * 1.7
                q = gx * 4.3 + gz * 3.1 + 1.0
                cp, cq = cos(p), cos(q)
                hx = 0.54 * c1 * s2 + 0.63 * cp + 0.52 * cq
                hz = 0.42 * s1 * c2 - 0.51 * cp + 0.37 * cq
                m = 0.9 * exp(-((rr - 3.3) / 1.1) ** 2)       # snow drift ring around the tree
                dm = -m * 2.0 * (rr - 3.3) / 1.21
                hx += dm * gx / rr
                hz += dm * gz / rr
                nxg, nzg = -0.30 * hx, -0.30 * hz
                nl = sqrt(nxg * nxg + 1.0 + nzg * nzg)
                lit = (nxg * Lx + Ly + nzg * Lz) / nl
                bright = 0.22 + 0.62 * (lit if lit > 0 else 0.0) + 0.10 * (m - 0.3)
                # tree + present shadows
                sh = 0.0
                for k in range(6):
                    y = SHADOW_YS[k]
                    qx, qz = gx + sx * y, gz + sz * y
                    e = (env[k] - sqrt(qx * qx + qz * qz)) / 0.9
                    if e > sh:
                        sh = e
                if rr < 1.6 and sh < 0.9:
                    sh = max(sh, (1.6 - rr) / 1.2)
                for cx_, cz_, rx_, rz_, yaw, st in shadows:
                    dx, dz = gx - cx_, gz - cz_
                    cy_, sy_ = cos(yaw), sin(yaw)
                    lx, lz = (dx * cy_ - dz * sy_) / rx_, (dx * sy_ + dz * cy_) / rz_
                    qd = lx * lx + lz * lz
                    if qd < 1.0:
                        v = (1.0 - qd) * st * 1.6
                        if v > sh:
                            sh = v
                sh = 0.0 if sh < 0 else 0.62 if sh > 0.62 else sh
                bright *= 1.0 - sh
                warm = 0.34 * exp(-rr * rr / 38.0) * (1.0 - 0.6 * sh)
                cr = snow_r * bright + 255 * warm * 0.9
                cg = snow_g * bright + 190 * warm * 0.85
                cb = snow_b * bright + 105 * warm * 0.7
                cr, cg, cb = cr + (fog_r - cr) * fog, cg + (fog_g - cg) * fog, cb + (fog_b - cb) * fog
                bbg[i] = pack(cr * 0.60, cg * 0.60, cb * 0.64)
                score = (bright + 0.4 * warm) * (1 - 0.6 * fog) + (tex - 0.5) * 0.28
                if score < 0.16:
                    ch = " "
                elif score < 0.28:
                    ch = "."
                elif score < 0.40:
                    ch = "·"
                elif score < 0.55:
                    ch = "░"
                elif score < 0.75:
                    ch = "▒"
                else:
                    ch = "▓" if tex > 0.5 else "▒"
                bch[i], bfg[i], bz[i] = ch, pack(cr * 1.05 + 10, cg * 1.05 + 10, cb * 1.08 + 14), t
                if full and h % 13 == 0 and t < 60:
                    self.sparkles.append((i, h * 0.37, 1.5 + (h % 5) * 0.5))

    def draw_sparkles(self, fb, t, quality=0):
        zb, chb, fgb = fb.z, fb.ch, fb.fg
        step = (1, 2, 3)[quality]
        sin = math.sin
        for n in range(0, len(self.sparkles), step):
            i, ph, rate = self.sparkles[n]
            s = sin(t * rate + ph)
            if s > 0.9 and fb.base_z[i] == zb[i]:             # only if nothing stands in front
                chb[i] = "✦" if s > 0.97 else "*"
                fgb[i] = 0xDCF0FF if s > 0.97 else 0x9CC4F0
