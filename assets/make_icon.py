"""Draws icon.ico (a white cursor on a purple tile). Standard library only."""

import struct
import zlib
from pathlib import Path

PURPLE_TOP, PURPLE_BOTTOM, WHITE = (146, 131, 255), (98, 78, 230), (255, 255, 255)
# Cursor arrow and three "click" strokes, on a 0..1 canvas.
ARROW = [(.40, .38), (.40, .82), (.51, .72), (.58, .87), (.68, .82), (.61, .68), (.75, .67)]
STROKES = [((.38, .27), (.38, .14)), ((.29, .37), (.16, .37)), ((.31, .30), (.22, .21))]


def inside_tile(x, y, r=.22):
    dx, dy = max(r - x, x - (1 - r), 0), max(r - y, y - (1 - r), 0)
    return dx * dx + dy * dy <= r * r


def inside_arrow(x, y):
    hit = False
    for (x1, y1), (x2, y2) in zip(ARROW, ARROW[1:] + ARROW[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def on_stroke(x, y, half=.033):
    for (x1, y1), (x2, y2) in STROKES:
        dx, dy = x2 - x1, y2 - y1
        t = min(max(((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy), 0), 1)
        if (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2 <= half * half:
            return True
    return False


def png(size, samples=4):
    rows = bytearray()
    for py in range(size):
        rows.append(0)
        for px in range(size):
            total, covered = [0, 0, 0], 0
            for sy in range(samples):
                for sx in range(samples):
                    x = (px + (sx + .5) / samples) / size
                    y = (py + (sy + .5) / samples) / size
                    if not inside_tile(x, y):
                        continue
                    if inside_arrow(x, y) or on_stroke(x, y):
                        color = WHITE
                    else:
                        color = [a + (b - a) * y for a, b in zip(PURPLE_TOP, PURPLE_BOTTOM)]
                    total = [t + c for t, c in zip(total, color)]
                    covered += 1
            rgb = [round(t / covered) if covered else 0 for t in total]
            rows.extend((*rgb, round(255 * covered / samples ** 2)))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


def main():
    folder = Path(__file__).parent
    images = [(size, png(size)) for size in (16, 24, 32, 48, 64, 128, 256)]
    offset = 6 + 16 * len(images)
    entries, blobs = b"", b""
    for size, data in images:
        entries += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
        blobs += data
    (folder / "icon.ico").write_bytes(struct.pack("<HHH", 0, 1, len(images)) + entries + blobs)
    (folder / "icon.png").write_bytes(images[-1][1])


if __name__ == "__main__":
    main()
