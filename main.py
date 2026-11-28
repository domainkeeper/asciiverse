#!/usr/bin/env python3
"""ASCII Christmas Wonderland - a real-time 3D Christmas scene rendered in your terminal.

Run:  python main.py            (Windows Terminal / PowerShell / CMD, macOS, Linux)
Options: --low  --fps N  --color {truecolor,256,16}  --seconds N
"""
import argparse
import sys
import time

import config as C
from engine.renderer import Renderer
from engine.terminal import Terminal
from scene import Scene


def parse_args(argv):
    p = argparse.ArgumentParser(description=C.APP_NAME)
    p.add_argument("--low", action="store_true", help="start in low-performance mode")
    p.add_argument("--fps", type=int, default=None, help="target frames per second")
    p.add_argument("--color", choices=("truecolor", "256", "16"), default=None, help="force colour mode")
    p.add_argument("--seconds", type=float, default=0.0, help="auto-quit after N seconds (testing)")
    return p.parse_args(argv)


def run(args):
    term = Terminal(args.color)
    if not sys.stdout.isatty():
        print("This program needs an interactive terminal.")
        return 1
    target = args.fps or (C.LOW_PERF_FPS if args.low else C.TARGET_FPS)
    with term:
        cols, rows = term.size()
        scene = Scene(cols, rows)
        if args.low:
            scene.set_quality(2)
        renderer = Renderer(term)
        last = time.perf_counter()
        start, last_check, frames, ema = last, last, 0, 1.0 / target
        while not scene.quit:
            frame_start = time.perf_counter()
            dt = min(frame_start - last, 0.1)
            last = frame_start
            for key in term.poll_keys():
                scene.handle_key(key)
            if frame_start - last_check > 0.25:                      # adapt to resizing
                last_check = frame_start
                size = term.size()
                if size != (scene.fb.w, scene.fb.h):
                    scene.resize(*size)
            if scene.fb.w < C.MIN_COLS or scene.fb.h < C.MIN_ROWS:
                term.write("\x1b[2J\x1b[1;1HPlease enlarge the terminal (min %dx%d)." % (C.MIN_COLS, C.MIN_ROWS))
                time.sleep(0.2)
                continue
            scene.update(dt)
            renderer.present(scene.render())
            frames += 1
            spent = time.perf_counter() - frame_start
            ema += (spent - ema) * 0.08
            scene.fps = 1.0 / max(1e-3, max(spent, 1.0 / target))
            if frames % 90 == 0 and not args.low:                    # graceful performance scaling
                if ema > 1.15 / target and scene.quality < 2:
                    scene.set_quality(scene.quality + 1)
            if args.seconds and frame_start - start > args.seconds:
                break
            remaining = 1.0 / target - (time.perf_counter() - frame_start)
            if remaining > 0:
                time.sleep(remaining)
    return 0


def main(argv=None):
    try:
        return run(parse_args(argv))
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
