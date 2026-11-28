"""Software rasteriser: point-cloud splatting with Z-buffer + differential ANSI output."""
import math
from engine.lighting import unpack

QMASK = 0xFCFCFC     # colour quantisation: avoids re-emitting escapes for imperceptible changes


def draw_cloud(fb, cam, pts, lut, angle, light, gain=1.0, ambient=0.2, cull=True):
    """Transform, light and depth-test a cloud of oriented points.

    pts: tuples (x, y, z, nx, ny, nz, tex, ao) in object space; the object is rotated by `angle`
    about the Y axis. lut: (colours, 4-char tuples) indexed by brightness bucket."""
    cols, chars = lut
    nb = len(cols) - 1
    W, H, zb, chb, fgb = fb.w, fb.h, fb.z, fb.ch, fb.fg
    m00, m01, m02, m10, m11, m12, m20, m21, m22, o0, o1, o2 = cam.object_matrix(angle)
    ca, sa = math.cos(angle), math.sin(angle)
    Lx, Ly, Lz = light.dir
    inten = light.intensity
    Vx, Vy, Vz = cam.view_vec
    fx, fy, cx0, cy0 = cam.fx, cam.fy, cam.cx0, cam.cy0
    for x, y, z, nx, ny, nz, tex, ao in pts:
        nxr = nx * ca + nz * sa
        nzr = nz * ca - nx * sa
        if cull and nxr * Vx + ny * Vy + nzr * Vz < -0.08:
            continue
        cz = m20 * x + m21 * y + m22 * z + o2
        if cz < 0.5:
            continue
        inv = 1.0 / cz
        col = int((m00 * x + m01 * y + m02 * z + o0) * inv * fx + cx0)
        row = int(cy0 - (m10 * x + m11 * y + m12 * z + o1) * inv * fy)
        if 0 <= col < W and 0 <= row < H:
            i = row * W + col
            if cz < zb[i]:
                lit = nxr * Lx + ny * Ly + nzr * Lz
                b = (ambient + (lit * inten if lit > 0.0 else 0.0)) * ao * gain * (0.8 + 0.4 * tex)
                bi = int(b * nb)
                if bi > nb:
                    bi = nb
                elif bi < 0:
                    bi = 0
                zb[i] = cz
                chb[i] = chars[bi][int(tex * 4)]
                fgb[i] = cols[bi]


def _rgb_to_256(c):
    r, g, b = unpack(c)
    if abs(r - g) < 10 and abs(g - b) < 10:
        gray = (r + g + b) // 3
        if gray < 8:
            return 16
        if gray > 248:
            return 231
        return 232 + (gray - 8) * 24 // 248
    return 16 + 36 * round(r / 255 * 5) + 6 * round(g / 255 * 5) + round(b / 255 * 5)


def _rgb_to_16(c):
    r, g, b = unpack(c)
    top = max(r, g, b)
    if top < 40:
        return 0
    idx = (1 if r > top * 0.55 else 0) | (2 if g > top * 0.55 else 0) | (4 if b > top * 0.55 else 0)
    return idx + (8 if top > 150 else 0)


class Renderer:
    """Writes only the cells that changed since the previous frame, in one buffered write."""

    def __init__(self, terminal):
        self.term = terminal
        self.mode = terminal.color_mode
        self._fg_cache, self._bg_cache = {}, {}
        self.reset(0, 0)

    def reset(self, w, h):
        n = w * h
        self.w, self.h = w, h
        self.pch, self.pfg, self.pbg = [None] * n, [-1] * n, [-1] * n

    def _seq(self, c, bg):
        cache = self._bg_cache if bg else self._fg_cache
        s = cache.get(c)
        if s is None:
            if len(cache) > 30000:
                cache.clear()
            if self.mode == "truecolor":
                r, g, b = unpack(c)
                s = "\x1b[%d;2;%d;%d;%dm" % (48 if bg else 38, r, g, b)
            elif self.mode == "256":
                s = "\x1b[%d;5;%dm" % (48 if bg else 38, _rgb_to_256(c))
            else:
                k = _rgb_to_16(c)
                s = "\x1b[%dm" % ((40 if bg else 30) + k if k < 8 else (100 if bg else 90) + k - 8)
            cache[c] = s
        return s

    def present(self, fb):
        W, H = fb.w, fb.h
        if (W, H) != (self.w, self.h):
            self.reset(W, H)
            self.term.write("\x1b[2J")
        ch, fg, bg = fb.ch, fb.fg, fb.bg
        pch, pfg, pbg = self.pch, self.pfg, self.pbg
        seq = self._seq
        out = []
        ap = out.append
        cur_fg = cur_bg = -2
        last = W * H - 1
        for row in range(H):
            base = row * W
            cursor = -1
            for col in range(W):
                i = base + col
                if i == last:
                    break
                c = ch[i]
                b = bg[i] & QMASK
                f = (fg[i] & QMASK) if c != " " else 0
                if c == pch[i] and f == pfg[i] and b == pbg[i]:
                    continue
                pch[i], pfg[i], pbg[i] = c, f, b
                if col != cursor:
                    ap("\x1b[%d;%dH" % (row + 1, col + 1))
                if b != cur_bg:
                    ap(seq(b, True))
                    cur_bg = b
                if c != " " and f != cur_fg:
                    ap(seq(f, False))
                    cur_fg = f
                ap(c)
                cursor = col + 1
        if out:
            self.term.write("".join(out))

    @staticmethod
    def to_text(fb):
        """Plain-text snapshot of the frame (used by tests)."""
        return "\n".join("".join(fb.ch[r * fb.w:(r + 1) * fb.w]) for r in range(fb.h))
