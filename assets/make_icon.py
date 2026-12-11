"""Generate icon.png / icon.ico procedurally (4x supersampling, alpha-composited)."""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from png import write_ico, write_png  # noqa: E402

S = 256
SS = 4
CARD = (226, 232, 240, 255)      # back sheet
CARD2 = (34, 211, 238, 255)      # front sheet
GLASS = (255, 255, 255, 45)      # lens tint
RING = (255, 255, 255, 255)      # magnifier body


def rounded(x, y, x0, y0, x1, y1, r) -> bool:
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def ring(x, y, cx, cy, r, w) -> bool:
    return r - w <= math.hypot(x - cx, y - cy) <= r


def segment(x, y, x0, y0, x1, y1, w) -> bool:
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
    return math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= w / 2


def over(src, dst):
    """Straight-alpha source-over compositing."""
    sa = src[3] / 255.0
    if sa >= 1.0:
        return src
    da = dst[3] / 255.0
    oa = sa + da * (1 - sa)
    if oa <= 0:
        return (0, 0, 0, 0)
    return tuple(int(round((src[i] * sa + dst[i] * da * (1 - sa)) / oa)) for i in range(3)) + \
        (int(round(oa * 255)),)


def sample(x: float, y: float):
    c = (0, 0, 0, 0)
    if rounded(x, y, 42, 34, 146, 146, 22):
        c = over(CARD, c)
    if rounded(x, y, 66, 58, 170, 170, 22):
        c = over(CARD2, c)
    if math.hypot(x - 166, y - 166) <= 47:
        c = over(GLASS, c)
    if ring(x, y, 166, 166, 47, 15):
        c = over(RING, c)
    if segment(x, y, 199, 199, 229, 229, 19):
        c = over(RING, c)
    return c


def render() -> list[tuple[int, int, int, int]]:
    out = []
    n = SS * SS
    for py in range(S):
        for px in range(S):
            pr = pg = pb = pa = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    r, g, b, a = sample(px + (sx + 0.5) / SS, py + (sy + 0.5) / SS)
                    af = a / 255.0
                    pr += r * af
                    pg += g * af
                    pb += b * af
                    pa += af
            if pa <= 0:
                out.append((0, 0, 0, 0))
                continue
            out.append((int(round(pr / pa)), int(round(pg / pa)),
                        int(round(pb / pa)), int(round(255 * pa / n))))
    return out


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    px = render()
    rows = []
    for y in range(S):
        row = bytearray()
        for x in range(S):
            r, g, b, _ = px[y * S + x]
            row += bytes((r, g, b))
        rows.append(bytes(row))
    write_png(os.path.join(here, "icon.png"), S, S, rows)
    write_ico(os.path.join(here, "icon.ico"), S, px)
    print("wrote icon.png + icon.ico")
    return 0


if __name__ == "__main__":
    sys.exit(main())
