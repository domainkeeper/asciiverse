# ASCII Christmas Wonderland 🎄

A real-time 3D Christmas diorama rendered purely with terminal characters: a rotating, perspective-projected
tree with a Z-buffer, directional lighting, twinkling lights, shaded baubles, spiral garlands, a faceted star,
a perspective snow field with soft shadows, 3D snowfall, magic dust, fireflies, a moon and distant pines.
Pure Python standard library - no dependencies.

## Run

```powershell
python main.py
```

Needs Python 3.8+ (3.11+ recommended). Best in **Windows Terminal** (24-bit colour); PowerShell/CMD on
Windows 10+ also work (VT mode is enabled automatically). macOS/Linux terminals work too.
Use a font with block/box glyphs (Cascadia Mono, Consolas, DejaVu Sans Mono) and a window of at least 56x20
(100x32 or bigger looks best).

Options: `--low` (low-performance mode) · `--fps N` · `--color truecolor|256|16` · `--seconds N` (auto-quit)

## Controls (no Enter needed)

| Key | Action | Key | Action |
|---|---|---|---|
| `1` | Normal view (clears modes) | `7` | Toggle camera orbit |
| `2` / `3` | Faster / slower rotation | `SPACE` | Pause / resume |
| `4` | Snowstorm | `R` | Reset camera + animation |
| `5` | Magical sparkle mode | `H` | Show / hide help |
| `6` | Lights-only festive mode | `L` | Low-performance mode |
| `Q` | Quit (cursor + screen restored) | | |

## Architecture

```
main.py            entry point, frame loop, resize + adaptive quality
scene.py           owns objects/effects, input state, update + render order
config.py          every tunable constant and the palette
engine/            transforms (rotation matrices), projection (camera/perspective), zbuffer (frame buffer),
                   lighting (directional light, LUTs), renderer (point rasteriser + diff ANSI output), terminal
objects/           christmas_tree, ornaments (lights + baubles), star, presents, ground, background
effects/           snowfall, particles (dust/fireflies/flashes), glow, twinkling
```

How it works: objects are oriented point clouds; each point is rotated (Y-matrix), perspective-projected, lit by
`max(0, n·L)`, depth-tested in a Z-buffer and mapped to a character + colour via brightness LUTs. Baubles are
shaded analytically per cell (diffuse + specular), the ground is ray-intersected per screen cell.
Output is double-buffered: only changed cells are written, using absolute cursor positioning in one write.
If frames run long the engine automatically lowers quality; `L` forces low-performance mode.
