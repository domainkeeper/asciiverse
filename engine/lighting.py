"""Colour helpers, directional lighting and brightness -> character/colour ramps."""
import math

SHADE_RAMP = " .,:;irsXA253hMHGS#9B&@"


def clamp255(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def pack(r, g, b):
    return (clamp255(r) << 16) | (clamp255(g) << 8) | clamp255(b)


def unpack(c):
    return (c >> 16) & 255, (c >> 8) & 255, c & 255


def mix(c1, c2, t):
    r1, g1, b1 = unpack(c1)
    r2, g2, b2 = unpack(c2)
    return pack(r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def scale(c, k):
    r, g, b = unpack(c)
    return pack(r * k, g * k, b * k)


def ramp_char(b, ramp=SHADE_RAMP):
    i = int(b * (len(ramp) - 1) + 0.5)
    return ramp[0 if i < 0 else len(ramp) - 1 if i >= len(ramp) else i]


class DirectionalLight:
    """A single directional light. `dir` points from the surface towards the light."""

    def __init__(self, direction, intensity=1.0):
        n = math.sqrt(sum(c * c for c in direction))
        self.dir = tuple(c / n for c in direction)
        self.intensity = intensity

    def diffuse(self, nx, ny, nz):
        d = nx * self.dir[0] + ny * self.dir[1] + nz * self.dir[2]
        return d if d > 0 else 0.0


def make_lut(stops, char_sets, n=32):
    """Pre-compute n brightness buckets -> (colours, char-4-tuples).
    stops: [(pos, (r,g,b))...]; char_sets: [(threshold, (c0,c1,c2,c3))...] ascending."""
    cols, chars = [], []
    for i in range(n):
        b = i / (n - 1)
        for j in range(len(stops) - 1):
            if b <= stops[j + 1][0] or j == len(stops) - 2:
                (p0, c0), (p1, c1) = stops[j], stops[j + 1]
                t = 0.0 if p1 == p0 else min(1.0, max(0.0, (b - p0) / (p1 - p0)))
                cols.append(pack(*(c0[k] + (c1[k] - c0[k]) * t for k in range(3))))
                break
        sel = char_sets[0][1]
        for thr, cs in char_sets:
            if b >= thr:
                sel = cs
        chars.append(sel)
    return cols, chars


def color_lut(rgb, chars=None):
    """Convenient LUT for a solid-colour material (presents, ribbons)."""
    r, g, b = rgb
    stops = [(0.0, (r * 0.10 + 4, g * 0.10 + 6, b * 0.12 + 14)), (0.35, (r * 0.5, g * 0.5, b * 0.55)),
             (0.7, rgb), (1.0, (r + (255 - r) * 0.5, g + (255 - g) * 0.5, b + (255 - b) * 0.5))]
    chars = chars or [(0.0, ("░",) * 4), (0.2, ("▒",) * 4), (0.42, ("▓",) * 4), (0.72, ("█",) * 4)]
    return make_lut(stops, chars)
