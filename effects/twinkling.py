"""Independent per-light brightness animation (steady, slow blink, fast twinkle, chase)."""
import math
import random


class Twinkler:
    def __init__(self, n, seed=5):
        rng = random.Random(seed)
        self.n = n
        self.phase = [rng.uniform(0, 6.283) for _ in range(n)]
        self.rate = [rng.uniform(0.6, 2.2) for _ in range(n)]
        self.mode = [rng.choice((0, 0, 1, 1, 2, 3)) for _ in range(n)]
        self.out = [1.0] * n          # reused every frame (no per-frame allocation)

    def update(self, t, festive=False, ys=None):
        out, sin = self.out, math.sin
        for i in range(self.n):
            m, ph, r = self.mode[i], self.phase[i], self.rate[i]
            if festive:                      # travelling wave climbing the tree
                v = 0.5 + 0.5 * sin(t * 3.0 - ys[i] * 1.1 + (i % 7) * 0.12)
                v = 0.15 + 0.85 * v * v
            elif m == 0:                     # always on, subtle shimmer
                v = 0.88 + 0.12 * sin(t * r * 2 + ph)
            elif m == 1:                     # slow blink with real off-time
                v = 0.5 + 0.5 * sin(t * r * 0.55 + ph)
                v = min(1.0, max(0.0, v * 1.5 - 0.2))
                v = v * v * (3 - 2 * v)
            elif m == 2:                     # lively twinkle
                v = 0.5 + 0.5 * sin(t * r * 4 + ph) * sin(t * r * 1.3 + ph * 2)
            else:
                v = 0.95
            out[i] = v
        return out
