# ASCIIverse

A mini 3D ASCII animation studio for your terminal, written in pure Python.

## Run it (Windows)

1. Install Python 3 if you don't already have it: https://www.python.org/downloads/
2. Open PowerShell or Windows Terminal in this folder.
3. Run:

```powershell
python asciiverse.py
```

If `python` is not recognized, try `py asciiverse.py`.

## Controls

- `1` — Spinning 3D donut
- `2` — Rotating wireframe cube
- `3` — Shaded 3D sphere
- `4` — Hyperspace tunnel
- `5` — Particle galaxy
- `Q` or `Esc` — Quit

## Tips

- Use Windows Terminal or a recent PowerShell for the best ANSI color support.
- Make the terminal window larger for a bigger animation.
- No third-party packages are required.

## How it works

The program creates 3D points, rotates them with trigonometry, projects them onto a 2D character grid, and uses a depth buffer so nearer points cover farther points.
