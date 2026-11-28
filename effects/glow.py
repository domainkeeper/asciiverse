"""Additive background glow: soft halos around lights, the star and the tree."""
import math


def add_bg(fb, idx, r, g, b):
    c = fb.bg[idx]
    nr = ((c >> 16) & 255) + r
    ng = ((c >> 8) & 255) + g
    nb = (c & 255) + b
    fb.bg[idx] = ((255 if nr > 255 else nr) << 16) | ((255 if ng > 255 else ng) << 8) | (255 if nb > 255 else nb)


def halo(fb, col, row, rgb, k_center, k_side):
    """Light bleed on a cell and its 4 neighbours."""
    W, H = fb.w, fb.h
    r, g, b = rgb
    if 0 <= col < W and 0 <= row < H:
        add_bg(fb, row * W + col, int(r * k_center), int(g * k_center), int(b * k_center))
    sr, sg, sb = int(r * k_side), int(g * k_side), int(b * k_side)
    for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c, rr = col + dc, row + dr
        if 0 <= c < W and 0 <= rr < H:
            add_bg(fb, rr * W + c, sr, sg, sb)


def radial_glow(fb, cx, cy, rx, ry, rgb, strength):
    """Smooth elliptical glow centred on (cx, cy) in cells."""
    W, H = fb.w, fb.h
    r, g, b = rgb
    for row in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        dy = (row + 0.5 - cy) / ry
        for col in range(max(0, int(cx - rx)), min(W, int(cx + rx) + 1)):
            dx = (col + 0.5 - cx) / rx
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                k = (1.0 - d2) ** 2 * strength
                add_bg(fb, row * W + col, int(r * k), int(g * k), int(b * k))


class GlowLayer:
    """Pre-computed static glow, applied each frame with one pass."""

    def __init__(self):
        self.cells = []

    def build(self, fb, cx, cy, rx, ry, rgb, strength):
        self.cells = []
        W, H = fb.w, fb.h
        for row in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
            dy = (row + 0.5 - cy) / ry
            for col in range(max(0, int(cx - rx)), min(W, int(cx + rx) + 1)):
                dx = (col + 0.5 - cx) / rx
                d2 = dx * dx + dy * dy
                if d2 < 1.0:
                    k = (1.0 - d2) ** 2 * strength
                    self.cells.append((row * W + col, int(rgb[0] * k), int(rgb[1] * k), int(rgb[2] * k)))

    def apply(self, fb, pulse=1.0):
        bg = fb.bg
        for i, r, g, b in self.cells:
            c = bg[i]
            nr = ((c >> 16) & 255) + int(r * pulse)
            ng = ((c >> 8) & 255) + int(g * pulse)
            nb = (c & 255) + int(b * pulse)
            bg[i] = ((255 if nr > 255 else nr) << 16) | ((255 if ng > 255 else ng) << 8) | (255 if nb > 255 else nb)


def resolve_halos(fb, strength=1.0):
    """Apply glow for every light that actually won the depth test."""
    zb, W = fb.z, fb.w
    for col, row, rgb, b, z in fb.halos:
        if 0 <= col < fb.w and 0 <= row < fb.h and zb[row * W + col] == z:
            halo(fb, col, row, rgb, 0.22 * b * strength, 0.10 * b * strength)
