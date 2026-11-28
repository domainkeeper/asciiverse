"""Perspective camera: view basis, projection constants and per-object matrices."""
import math
from config import (ASPECT, CAMERA_DISTANCE, CAMERA_HEIGHT, CAMERA_TARGET_Y,
                    SCENE_UNITS_TALL, SCENE_UNITS_WIDE, CAMERA_VERTICAL_CENTER)
from engine.transforms import normalize, dot


class Camera:
    """Orbiting pin-hole camera looking at the tree. Terminal aspect is folded into `fx`."""

    def __init__(self):
        self.yaw = 0.0
        self.distance = CAMERA_DISTANCE
        self.height = CAMERA_HEIGHT
        self.target_y = CAMERA_TARGET_Y
        self.w = self.h = 0
        self.fx = self.fy = 1.0
        self.cx0 = self.cy0 = 0.0
        self.px = self.py = self.pz = 0.0
        self.r, self.u, self.f = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        self.view_vec = (0.0, 0.0, -1.0)
        self.horizon_row = 0.0
        self.unit_rows = 1.0

    def reset(self):
        self.yaw = 0.0
        self.update()

    def resize(self, w, h):
        self.w, self.h = w, h
        self.unit_rows = min(h / SCENE_UNITS_TALL, w / SCENE_UNITS_WIDE)
        focal = self.unit_rows * self.distance
        self.fy, self.fx = focal, focal * ASPECT
        self.cx0, self.cy0 = w / 2.0, h * CAMERA_VERTICAL_CENTER
        self.update()

    def update(self):
        d, yaw = self.distance, self.yaw
        self.px, self.py, self.pz = d * math.sin(yaw), self.height, -d * math.cos(yaw)
        f = normalize((-self.px, self.target_y - self.py, -self.pz))
        rx, rz = f[2], -f[0]                       # cross(up, f) with up = +Y
        rn = math.hypot(rx, rz) or 1.0
        r = (rx / rn, 0.0, rz / rn)
        u = (f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0])
        self.r, self.u, self.f = r, u, f
        self.view_vec = normalize((self.px, self.py - 5.0, self.pz))
        b = -f[1] / u[1] if abs(u[1]) > 1e-6 else 0.0
        self.horizon_row = self.cy0 - b * self.fy - 0.5

    def object_matrix(self, angle=0.0, ox=0.0, oy=0.0, oz=0.0):
        """Matrix taking object space (rotated by `angle` about Y, then translated) to camera space.
        Returns (m00..m22, o0, o1, o2) so that  c = M * p + o."""
        c, s = math.cos(angle), math.sin(angle)
        out = []
        offs = []
        for b in (self.r, self.u, self.f):
            out.extend((b[0] * c - b[2] * s, b[1], b[0] * s + b[2] * c))
            offs.append(b[0] * (ox - self.px) + b[1] * (oy - self.py) + b[2] * (oz - self.pz))
        return tuple(out) + tuple(offs)

    def project(self, x, y, z):
        """World point -> (col, row, depth) or None when behind the camera."""
        d = (x - self.px, y - self.py, z - self.pz)
        cz = dot(d, self.f)
        if cz < 0.5:
            return None
        cx, cy = dot(d, self.r), dot(d, self.u)
        return cx / cz * self.fx + self.cx0, self.cy0 - cy / cz * self.fy, cz
