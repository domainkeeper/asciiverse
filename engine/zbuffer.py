"""Frame buffer holding characters, colours and a depth (Z) buffer, plus a baked background layer."""
INF = float("inf")


class FrameBuffer:
    def __init__(self, w, h):
        self.halos = []
        self.resize(w, h)

    def resize(self, w, h):
        self.w, self.h = w, h
        n = w * h
        self.n = n
        self.base_ch, self.base_fg = [" "] * n, [0] * n
        self.base_bg, self.base_z = [0] * n, [INF] * n
        self.ch, self.fg, self.bg, self.z = [" "] * n, [0] * n, [0] * n, [INF] * n

    def clear(self):
        """Reset to the baked background without allocating (slice assignment)."""
        self.ch[:] = self.base_ch
        self.fg[:] = self.base_fg
        self.bg[:] = self.base_bg
        self.z[:] = self.base_z
        self.halos.clear()

    def put(self, col, row, z, ch, fg):
        if 0 <= col < self.w and 0 <= row < self.h:
            i = row * self.w + col
            if z < self.z[i]:
                self.z[i] = z
                self.ch[i] = ch
                self.fg[i] = fg
                return True
        return False

    def text(self, col, row, s, fg, bg=None):
        """Overlay text ignoring depth (HUD)."""
        if not 0 <= row < self.h:
            return
        for k, c in enumerate(s):
            x = col + k
            if 0 <= x < self.w:
                i = row * self.w + x
                self.ch[i], self.fg[i], self.z[i] = c, fg, -1.0
                if bg is not None:
                    self.bg[i] = bg
