#!/usr/bin/env python3
"""
ASCIIverse - tiny 3D ASCII animation studio.
Run: python asciiverse.py
Controls: 1-5 switch scenes, Q/Esc quit.
Only uses the Python standard library.
"""
import math
import os
import sys
import time
import shutil
import random

RAMP = " .:-=+*#%@"
RESET = "\x1b[0m"
GREEN = "\x1b[38;5;82m"
CYAN = "\x1b[38;5;45m"
PURPLE = "\x1b[38;5;141m"
ORANGE = "\x1b[38;5;208m"
WHITE = "\x1b[97m"

def enable_ansi():
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)  # stdout
            mode = ctypes.c_uint()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass

def key_pressed():
    if os.name == "nt":
        import msvcrt
        if msvcrt.kbhit():
            key = msvcrt.getwch()
            if key in ("\x00", "\xe0"):
                msvcrt.getwch()
                return ""
            return key.lower()
        return ""
    else:
        import select
        ready, _, _ = select.select([sys.stdin], [], [], 0)
        return sys.stdin.read(1).lower() if ready else ""

def terminal_size():
    size = shutil.get_terminal_size((100, 34))
    # Keep a little room for the title and help line.
    return max(50, min(size.columns, 150)), max(18, min(size.lines - 3, 55))

class Screen:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.clear()

    def clear(self):
        self.chars = [[" " for _ in range(self.w)] for _ in range(self.h)]
        self.depth = [[-1e9 for _ in range(self.w)] for _ in range(self.h)]
        self.bright = [[0 for _ in range(self.w)] for _ in range(self.h)]

    def put(self, x, y, z, shade, char=None):
        ix, iy = int(x), int(y)
        if 0 <= ix < self.w and 0 <= iy < self.h and z > self.depth[iy][ix]:
            self.depth[iy][ix] = z
            shade = max(0, min(len(RAMP)-1, int(shade)))
            self.chars[iy][ix] = char if char is not None else RAMP[shade]
            self.bright[iy][ix] = shade

    def project(self, x, y, z, scale=None):
        if scale is None:
            scale = min(self.w * 0.42, self.h * 0.85)
        camera = 5.0
        denom = z + camera
        if denom <= 0.15:
            return None
        px = self.w / 2 + (x * scale * 1.7) / denom
        py = self.h / 2 - (y * scale) / denom
        return px, py, 1.0 / denom

    def line3d(self, a, b, color=9, steps=None):
        if steps is None:
            steps = 35
        for i in range(steps + 1):
            t = i / steps
            x = a[0] * (1-t) + b[0] * t
            y = a[1] * (1-t) + b[1] * t
            z = a[2] * (1-t) + b[2] * t
            p = self.project(x, y, z)
            if p:
                self.put(p[0], p[1], p[2], color, "█")

    def render(self, title, color=GREEN, fps=30):
        # Build one colored string per frame. Shade characters by brightness.
        out = ["\x1b[H"]
        out.append(f"{WHITE}  ASCIIverse {RESET}{color}◆ {title}{RESET}   "
                   f"{WHITE}[1-5 scenes | Q quit]{RESET}\n")
        for y in range(self.h):
            row = []
            for x in range(self.w):
                ch = self.chars[y][x]
                if ch == " ":
                    row.append(" ")
                else:
                    shade = self.bright[y][x]
                    if shade >= 8:
                        c = WHITE
                    elif shade >= 5:
                        c = color
                    else:
                        c = "\x1b[38;5;240m"
                    row.append(c + ch + RESET)
            out.append("".join(row) + "\n")
        out.append(f"{WHITE}  FPS target: {fps}  |  Resize terminal for a different canvas.{RESET}")
        sys.stdout.write("".join(out))
        sys.stdout.flush()

def rotate(x, y, z, ax, ay, az=0):
    # X, then Y, then Z rotation.
    c, s = math.cos(ax), math.sin(ax)
    y, z = y*c-z*s, y*s+z*c
    c, s = math.cos(ay), math.sin(ay)
    x, z = x*c+z*s, -x*s+z*c
    c, s = math.cos(az), math.sin(az)
    x, y = x*c-y*s, x*s+y*c
    return x, y, z

def donut(screen, t):
    A, B = t * 0.8, t * 1.15
    ca, sa, cb, sb = math.cos(A), math.sin(A), math.cos(B), math.sin(B)
    for j in range(90):
        theta = j * 2 * math.pi / 90
        ct, st = math.cos(theta), math.sin(theta)
        for i in range(32):
            phi = i * 2 * math.pi / 32
            cp, sp = math.cos(phi), math.sin(phi)
            circle = 2 + ct
            x = circle * (cb*cp + sb*st*sp) - st*sa*sp
            y = circle * (ca*st*cp - sa*sp) + sb*ct
            z = circle * (sa*st*cp + ca*sp) + cb*ct
            # Surface normal dotted with a moving light.
            nx = ct * cb * cp - st * sb
            ny = ct * ca * cp
            nz = ct * sb * cp + st * cb
            lum = max(0, nx*0.2 + ny*0.7 + nz*0.6)
            p = screen.project(x*0.72, y*0.72, z*0.72)
            if p:
                screen.put(p[0], p[1], p[2], 1 + lum*9)

def cube(screen, t):
    s = 1.35
    vertices = [(x*s, y*s, z*s) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
    edges = []
    for i, a in enumerate(vertices):
        for j, b in enumerate(vertices):
            if j > i and sum(a[k] != b[k] for k in range(3)) == 1:
                edges.append((a,b))
    transformed = [rotate(*v, t*0.8, t*1.0, t*0.45) for v in vertices]
    for a,b in edges:
        screen.line3d(transformed[vertices.index(a)], transformed[vertices.index(b)], 9, 45)

def sphere(screen, t):
    # Sample a sphere's surface and shade it with a moving directional light.
    light = (math.cos(t*0.8), 0.55, math.sin(t*0.8))
    for lat_i in range(1, 34):
        lat = -math.pi/2 + math.pi*lat_i/35
        for lon_i in range(72):
            lon = 2*math.pi*lon_i/72
            x = math.cos(lat)*math.cos(lon)
            y = math.sin(lat)
            z = math.cos(lat)*math.sin(lon)
            rx, ry, rz = rotate(x, y, z, t*0.35, t*0.6)
            dot = max(0, rx*light[0] + ry*light[1] + rz*light[2])
            p = screen.project(rx*1.5, ry*1.5, rz*1.5)
            if p:
                screen.put(p[0], p[1], p[2], 1 + dot*9)

def tunnel(screen, t):
    # Concentric polygon rings receding into the distance.
    sides = 12
    for ring in range(18):
        z = ((ring * 0.48 + t*2.2) % 8.5) - 4.0
        radius = 1.0 + 0.16*math.sin(ring*0.7 + t)
        pts = []
        twist = t*0.35 + z*0.12
        for k in range(sides):
            a = 2*math.pi*k/sides + twist
            pts.append((radius*math.cos(a), radius*math.sin(a), z))
        for k in range(sides):
            screen.line3d(pts[k], pts[(k+1)%sides], 4 + (ring%5), 16)

def galaxy(screen, t, particles):
    for p in particles:
        angle = p[0] + t*p[1]
        radius = p[2]
        x = math.cos(angle)*radius
        z = math.sin(angle)*radius
        y = p[3] + 0.12*math.sin(angle*2 + p[4])
        x,y,z = rotate(x,y,z, 0.65, t*0.18, 0.15)
        q = screen.project(x, y, z)
        if q:
            twinkle = 0.5 + 0.5*math.sin(t*4+p[4])
            screen.put(q[0], q[1], q[2], 2 + twinkle*8, random.choice([".", "*", "+", "·"]))

SCENES = {
    "1": ("Spinning 3D Donut", donut, GREEN),
    "2": ("Rotating Wireframe Cube", cube, CYAN),
    "3": ("Lit 3D Sphere", sphere, PURPLE),
    "4": ("Hyperspace Tunnel", tunnel, ORANGE),
    "5": ("Particle Galaxy", galaxy, CYAN),
}

def main():
    enable_ansi()
    w, h = terminal_size()
    screen = Screen(w, h)
    scene_key = "1"
    start = time.perf_counter()
    frame = 0
    particles = []
    for _ in range(260):
        particles.append((random.random()*math.tau,
                          random.uniform(0.12, 0.65),
                          random.uniform(0.25, 3.8),
                          random.uniform(-1.7, 1.7),
                          random.random()*math.tau))
    sys.stdout.write("\x1b[2J\x1b[?25l")
    try:
        while True:
            key = key_pressed()
            if key in ("q", "\x1b"):
                break
            if key in SCENES:
                scene_key = key
            now = time.perf_counter()
            t = now - start
            # Recheck terminal size occasionally.
            if frame % 20 == 0:
                nw, nh = terminal_size()
                if (nw, nh) != (w, h):
                    w, h = nw, nh
                    screen = Screen(w, h)
            screen.clear()
            title, draw, color = SCENES[scene_key]
            if scene_key == "5":
                draw(screen, t, particles)
            else:
                draw(screen, t)
            screen.render(title, color)
            frame += 1
            time.sleep(max(0, 1/30 - (time.perf_counter()-now)))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[2J\x1b[H")
        print("Thanks for exploring ASCIIverse! ✨")

if __name__ == "__main__":
    main()
