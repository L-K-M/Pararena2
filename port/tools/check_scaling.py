#!/usr/bin/env python3
"""Check SDL output pixels without opening a window or modifying the game data."""

import argparse
import os
from pathlib import Path
import struct
import subprocess
import tempfile


# Native, exact and uneven multiples, an odd centring offset, and a small display.
SIZES = [(640, 480), (1280, 960), (1920, 1080), (1300, 980), (1301, 981),
         (1000, 700), (400, 340)]
WIDTH, HEIGHT = 640, 480


def read_bmp(path):
    """Return top-down BGR rows from SDL's uncompressed window capture."""
    data = path.read_bytes()
    if len(data) < 54 or data[:2] != b"BM":
        raise ValueError("missing BMP header")
    offset = struct.unpack_from("<I", data, 10)[0]
    w, h, _, bits, compression = struct.unpack_from("<iiHHI", data, 18)
    if bits not in (24, 32) or compression not in (0, 3) or w <= 0 or not h:
        raise ValueError("expected a 24-bit or 32-bit SDL screenshot")
    step = bits // 8
    stride = (w * step + 3) & ~3
    if offset + abs(h) * stride > len(data):
        raise ValueError("truncated screenshot")
    rows = [data[i:i + w * step] for i in range(offset, offset + abs(h) * stride, stride)]
    if h > 0:
        rows.reverse()
    return w, rows, step


def check_bmp(path, size):
    w, rows, step = read_bmp(path)
    h = len(rows)
    if (w, h) != size:
        raise ValueError(f"unexpected window size {w}x{h}")

    scale = min(w // WIDTH, h // HEIGHT)
    if scale:
        width, height = WIDTH * scale, HEIGHT * scale
    else:
        # Below native size the entire game must still fit.
        width, height = min(w, h * WIDTH // HEIGHT), min(h, w * HEIGHT // WIDTH)
    left, top = (w - width) // 2, (h - height) // 2
    # Exclude the side panels. Check the vertical extent of actual game
    # content, including at 1x where every pixel is on the grid by definition.
    game = [row[left * step:(left + width) * step] for row in rows]
    lit = [y for y, row in enumerate(game) if any(any(row[c::step]) for c in range(3))]
    if not lit or not (top <= lit[0] < top + 8 * max(scale, 1)
                       and top + height - 8 * max(scale, 1) <= lit[-1] < top + height):
        raise ValueError("unexpected picture height or borders")

    if scale <= 1:
        return
    for y, row in enumerate(game[top:top + height]):
        if y % scale and row != game[top + y - 1]:
            raise ValueError(f"unequal rows inside a {scale}x pixel at row {top + y}")
        # All columns in each output pixel must match, channel by channel.
        for c in range(3):
            for x in range(1, scale):
                if row[c::step * scale] != row[c + step * x::step * scale]:
                    raise ValueError(f"unequal columns inside a {scale}x pixel at row {top + y}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", nargs="?", type=Path,
                        default=Path(__file__).resolve().parents[1] / "build" / "pararena2")
    args = parser.parse_args()
    exe = args.binary.resolve()
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_RENDER_DRIVER="software",
               SDL_AUDIODRIVER="dummy")
    with tempfile.TemporaryDirectory(prefix="pararena-scaling-") as tmp:
        for width, height in SIZES:
            size = f"{width}x{height}"
            shot = Path(tmp) / f"{size}.bmp"
            subprocess.run([exe, "--cpu-demo", "--frames", "50", "--fast", "8",
                            "--window-size", size, "--window-shot", shot],
                           env=env, cwd=exe.parent, timeout=30, check=True)
            check_bmp(shot, (width, height))
            print(f"{size} passed")


if __name__ == "__main__":
    main()
