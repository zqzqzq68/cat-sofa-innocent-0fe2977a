#!/usr/bin/env python3
"""One image: an innocent cat beside a sofa that clearly tells on it.

Pure-stdlib procedural illustration. Draws at 2x and box-downsamples to
1024x1024, then writes a PNG to /output/entry.png (falling back to a
local output/ folder when /output is not available, for local runs).
"""
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = 1024 * S
H = 1024 * S
buf = bytearray(W * H * 3)


def blend(i, color, alpha):
    if alpha >= 1.0:
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]
    elif alpha > 0.0:
        inv = 1.0 - alpha
        buf[i] = int(buf[i] * inv + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * inv + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * inv + color[2] * alpha)


def put(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        blend((y * W + x) * 3, color, alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    x0, y0 = max(0, int(x0 * S)), max(0, int(y0 * S))
    x1, y1 = min(W, int(x1 * S)), min(H, int(y1 * S))
    for y in range(y0, y1):
        base = y * W * 3
        for x in range(x0, x1):
            blend(base + x * 3, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    reach = math.hypot(rx, ry) + 2
    x0, x1 = int((cx - reach) * S), int((cx + reach) * S)
    y0, y1 = int((cy - reach) * S), int((cy + reach) * S)
    for py in range(max(0, y0), min(H, y1)):
        y = py / S - cy
        base = py * W * 3
        for px in range(max(0, x0), min(W, x1)):
            x = px / S - cx
            u = (x * cr + y * sr) / rx
            v = (-x * sr + y * cr) / ry
            if u * u + v * v <= 1.0:
                blend(base + px * 3, color, alpha)


def rrect(cx, cy, hw, hh, rad, color, alpha=1.0, rot=0.0):
    """Rounded rectangle centred at (cx, cy), half-size (hw, hh)."""
    cr, sr = math.cos(rot), math.sin(rot)
    reach = math.hypot(hw, hh) + 2
    x0, x1 = int((cx - reach) * S), int((cx + reach) * S)
    y0, y1 = int((cy - reach) * S), int((cy + reach) * S)
    for py in range(max(0, y0), min(H, y1)):
        y = py / S - cy
        base = py * W * 3
        for px in range(max(0, x0), min(W, x1)):
            x = px / S - cx
            u = abs(x * cr + y * sr) - (hw - rad)
            v = abs(-x * sr + y * cr) - (hh - rad)
            outside = math.hypot(max(u, 0.0), max(v, 0.0))
            if outside + min(max(u, v), 0.0) <= rad:
                blend(base + px * 3, color, alpha)


def polygon(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, x1 = int(min(xs) * S), int(max(xs) * S)
    y0, y1 = int(min(ys) * S), int(max(ys) * S)
    n = len(points)
    for py in range(max(0, y0), min(H, y1)):
        y = py / S
        base = py * W * 3
        for px in range(max(0, x0), min(W, x1)):
            x = px / S
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                blend(base + px * 3, color, alpha)


def line(x0, y0, x1, y1, width, color, alpha=1.0):
    """Thick round-capped segment."""
    hw = width / 2.0
    minx, maxx = min(x0, x1) - hw - 2, max(x0, x1) + hw + 2
    miny, maxy = min(y0, y1) - hw - 2, max(y0, y1) + hw + 2
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    for py in range(max(0, int(miny * S)), min(H, int(maxy * S))):
        y = py / S
        base = py * W * 3
        for px in range(max(0, int(minx * S)), min(W, int(maxx * S))):
            x = px / S
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= hw:
                blend(base + px * 3, color, alpha)


def curve(points, width, color, alpha=1.0):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    steps = 48
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    curve(pts, width, color, alpha)


# Palette
WALL = (246, 231, 205)
WALL_D = (238, 216, 182)
FLOOR = (176, 124, 82)
FLOOR_D = (150, 102, 64)
RUG = (196, 84, 72)
RUG_D = (168, 64, 56)
SOFA = (38, 122, 128)
SOFA_L = (58, 148, 152)
SOFA_D = (26, 92, 100)
SOFA_XD = (18, 68, 76)
CUSHION = (232, 164, 76)
CUSHION_D = (204, 132, 52)
CAT = (240, 148, 62)
CAT_L = (252, 186, 110)
CAT_D = (206, 108, 38)
CREAM = (255, 244, 224)
INK = (52, 38, 34)
WHITE = (255, 252, 246)
SHADOW = (90, 60, 40)


def room():
    for y in range(H):
        t = y / H
        if y < 700 * S:
            c = tuple(int(WALL[i] + (WALL_D[i] - WALL[i]) * t) for i in range(3))
        else:
            c = FLOOR
        row = bytes(c) * W
        buf[y * W * 3:(y + 1) * W * 3] = row
    # skirting board and floor planks
    rect(0, 688, 1024, 706, (252, 246, 232))
    for i, y in enumerate(range(742, 1024, 56)):
        rect(0, y, 1024, y + 5, FLOOR_D, 0.55)
    for x in (140, 430, 720, 950):
        rect(x, 706, x + 5, 1024, FLOOR_D, 0.35)
    # picture frame with a fish (the cat is not looking at it either)
    rrect(150, 150, 104, 84, 10, (122, 84, 54))
    rrect(150, 150, 90, 70, 6, (214, 234, 230))
    ellipse(138, 150, 44, 24, (86, 160, 178))
    polygon([(176, 150), (208, 126), (208, 174)], (86, 160, 178))
    ellipse(118, 142, 6, 6, INK)
    # rug
    ellipse(540, 922, 500, 104, RUG_D)
    ellipse(540, 914, 478, 94, RUG)
    ellipse(540, 914, 400, 72, (208, 102, 88))
    arc(540, 914, 440, 84, 0.15, math.pi - 0.15, 5, (240, 196, 150), 0.8)


def stuffing(cx, cy, scale, seed):
    """A puffy cloud of white cushion stuffing."""
    puffs = [(-34, 6, 30), (-8, -14, 38), (24, -6, 32), (2, 14, 34),
             (42, 12, 24), (-46, -8, 22)]
    for i, (dx, dy, r) in enumerate(puffs):
        wob = math.sin(seed + i * 2.3) * 5
        ellipse(cx + dx * scale, cy + (dy + wob) * scale,
                r * scale, r * 0.82 * scale, (226, 220, 208))
    for i, (dx, dy, r) in enumerate(puffs):
        wob = math.sin(seed + i * 2.3) * 5
        ellipse(cx + dx * scale, cy + (dy + wob - 5) * scale,
                r * 0.82 * scale, r * 0.66 * scale, WHITE)


def fur_tuft(cx, cy, angle, scale=1.0, color=CAT_L):
    # a small loose clump: several short strands fanning from one root
    for k in (-2, -1, 0, 1, 2):
        a = angle + k * 0.28
        bend = a + 0.35
        mx = cx + 11 * scale * math.cos(a)
        my = cy + 11 * scale * math.sin(a)
        curve([(cx, cy), (mx, my),
               (mx + 10 * scale * math.cos(bend),
                my + 10 * scale * math.sin(bend))],
              3.5 * scale, color, 0.95)


def sofa():
    ellipse(680, 862, 360, 52, SHADOW, 0.35)
    # backrest
    rrect(686, 452, 322, 196, 58, SOFA_D)
    rrect(686, 438, 322, 196, 58, SOFA)
    # back cushions
    rrect(540, 442, 138, 150, 42, SOFA_L)
    rrect(822, 442, 138, 150, 42, SOFA_L)
    rrect(540, 430, 124, 136, 38, (66, 158, 160))
    rrect(822, 430, 124, 136, 38, (66, 158, 160))
    # seat base
    rrect(686, 690, 330, 104, 40, SOFA_D)
    # seat cushions: left one bears a cat-shaped dent
    rrect(548, 648, 142, 66, 30, SOFA_L)
    rrect(830, 648, 142, 66, 30, SOFA_L)
    curve([(420, 596), (680, 584), (958, 596)], 7, SOFA_D, 0.8)
    line(689, 592, 689, 706, 7, SOFA_D, 0.8)
    # the dent: a sleeping-cat silhouette pressed into the left cushion
    ellipse(548, 652, 96, 40, SOFA_XD, 0.75)
    ellipse(492, 636, 34, 30, SOFA_XD, 0.75)          # dent head
    polygon([(470, 618), (478, 592), (494, 614)], SOFA_XD, 0.75)
    polygon([(498, 614), (514, 592), (518, 620)], SOFA_XD, 0.75)
    arc(612, 640, 46, 30, -0.4, 2.4, 13, SOFA_XD, 0.65)  # dent tail curl
    ellipse(548, 644, 88, 30, SOFA_D, 0.45)
    # armrests
    rrect(392, 596, 62, 168, 52, SOFA)
    rrect(980, 596, 62, 168, 52, SOFA)
    ellipse(392, 452, 62, 46, SOFA_L)
    ellipse(980, 452, 62, 46, SOFA_L)
    rrect(392, 640, 50, 110, 40, SOFA_D, 0.55)
    rrect(980, 640, 50, 110, 40, SOFA_D, 0.55)
    # claw scratches raking down the near armrest
    for i in range(4):
        x = 356 + i * 24
        curve([(x, 470), (x + 8, 560), (x + 2, 660)], 7, (238, 246, 238), 0.95)
        curve([(x + 5, 470), (x + 13, 560), (x + 7, 660)], 3, SOFA_XD, 0.7)
    # more scratches on the right back cushion
    for i in range(3):
        x = 872 + i * 26
        curve([(x, 356), (x - 10, 430), (x - 4, 500)], 6, (238, 246, 238), 0.9)
    # torn seam on the right seat cushion, stuffing escaping
    curve([(742, 618), (790, 640), (838, 622)], 8, SOFA_XD)
    stuffing(792, 606, 1.05, 1.7)
    stuffing(716, 656, 0.62, 4.1)
    # orange fur absolutely everywhere on the sofa
    for (x, y, a) in [(470, 380, 0.4), (596, 520, 2.6), (700, 372, 1.2),
                      (908, 556, 0.2), (640, 606, 3.4), (452, 700, 1.9),
                      (884, 700, 2.9), (770, 470, 0.8), (520, 300, 2.2),
                      (950, 350, 1.5), (400, 760, 0.6), (700, 730, 2.4)]:
        fur_tuft(x, y, a, 1.0)
    # little wooden feet
    rect(420, 786, 452, 838, (110, 74, 46))
    rect(922, 786, 954, 838, (110, 74, 46))


def toppled_cushion():
    """The mustard throw cushion, face-down on the floor, ripped."""
    ellipse(806, 928, 150, 30, SHADOW, 0.35)
    rrect(800, 872, 142, 72, 34, CUSHION_D, 1.0, rot=0.16)
    rrect(800, 860, 142, 72, 34, CUSHION, 1.0, rot=0.16)
    # rip with stuffing spilling out toward the viewer
    curve([(724, 846), (786, 880), (852, 852)], 9, (146, 92, 34))
    stuffing(788, 884, 1.15, 2.9)
    stuffing(660, 922, 0.7, 5.3)
    stuffing(918, 916, 0.55, 0.4)
    for (x, y, a) in [(716, 818, 0.7), (884, 822, 2.4), (800, 800, 1.4)]:
        fur_tuft(x, y, a, 1.05)


def cat():
    ellipse(212, 934, 168, 36, SHADOW, 0.38)
    # tail curled around the front, tip twitching, stuffing stuck to it
    arc(216, 880, 150, 58, 0.25, math.pi * 0.98, 40, CAT)
    arc(216, 880, 150, 58, 0.25, math.pi * 0.98, 40, CAT_D, 0.25)
    for a in (0.55, 0.95, 1.35, 1.75, 2.15):
        x = 216 + 150 * math.cos(a)
        y = 880 + 58 * math.sin(a)
        line(x, y - 18, x + 6, y + 18, 11, CAT_D, 0.85)
    ellipse(362, 906, 34, 26, CAT_L)                    # tail tip
    line(348, 888, 356, 924, 9, CAT_D, 0.8)
    stuffing(330, 884, 0.5, 3.3)
    # haunches and upright body, sitting very properly
    ellipse(150, 806, 86, 108, CAT)
    ellipse(282, 806, 86, 108, CAT)
    ellipse(216, 742, 118, 168, CAT)
    ellipse(216, 786, 76, 122, CAT_L)
    ellipse(216, 800, 56, 98, CREAM)
    # tabby stripes on the shoulders
    for i, y in enumerate((640, 676, 712)):
        arc(128, y, 34, 16, 2.6, 5.6, 10, CAT_D, 0.8)
        arc(304, y, 34, 16, -0.5, 2.5, 10, CAT_D, 0.8)
    # front legs straight down, paws neatly together (too neatly)
    rrect(182, 828, 30, 92, 28, CAT)
    rrect(250, 828, 30, 92, 28, CAT)
    ellipse(182, 918, 38, 24, CREAM)
    ellipse(250, 918, 38, 24, CREAM)
    for x in (168, 182, 196, 236, 250, 264):
        line(x, 906, x, 924, 4, CAT_D, 0.7)
    # one paw has stuffing stuck between the toes
    stuffing(262, 900, 0.42, 6.1)
    # ears, pricked up in outrage at the very suggestion
    polygon([(118, 430), (104, 300), (196, 372)], CAT)
    polygon([(314, 430), (328, 300), (236, 372)], CAT)
    polygon([(128, 408), (120, 332), (178, 378)], (246, 168, 160))
    polygon([(304, 408), (312, 332), (254, 378)], (246, 168, 160))
    # head
    ellipse(216, 482, 128, 112, CAT)
    ellipse(150, 540, 52, 40, CAT_L, 0.8)
    ellipse(282, 540, 52, 40, CAT_L, 0.8)
    ellipse(216, 548, 62, 44, CREAM)
    # forehead stripes
    for dx in (-44, 0, 44):
        curve([(216 + dx, 386), (216 + dx * 0.9, 424)], 11, CAT_D, 0.85)
    # huge innocent eyes, glancing hard away from the sofa (to the left)
    for cx in (162, 270):
        ellipse(cx, 486, 36, 42, WHITE)
        ellipse(cx - 17, 478, 19, 26, (64, 128, 84))   # iris pushed left
        ellipse(cx - 20, 478, 9, 19, INK)
        ellipse(cx - 25, 464, 7, 7, WHITE)
        arc(cx, 478, 38, 44, math.pi * 1.08, math.pi * 1.92, 7, INK)
    # raised brows: who, me?
    arc(162, 430, 40, 20, math.pi * 1.12, math.pi * 1.88, 8, CAT_D)
    arc(270, 430, 40, 20, math.pi * 1.12, math.pi * 1.88, 8, CAT_D)
    # nose and a tiny, prim, closed mouth
    polygon([(202, 532), (230, 532), (216, 548)], (232, 110, 116))
    arc(202, 548, 15, 11, 0.15, math.pi * 0.95, 5, INK)
    arc(230, 548, 15, 11, 0.05, math.pi * 0.85, 5, INK)
    # whiskers, fanned wide with dignity
    for (y0, y1) in ((522, 500), (538, 538), (554, 576)):
        curve([(150, y0), (84, (y0 + y1) // 2), (26, y1)], 4, (120, 96, 84), 0.85)
        curve([(282, y0), (348, (y0 + y1) // 2), (404, y1)], 4, (120, 96, 84), 0.85)
    # a single tell-tale tuft of sofa-teal thread on the chest
    curve([(196, 660), (222, 686), (206, 714)], 6, SOFA)
    curve([(222, 686), (244, 700)], 5, SOFA)


def evidence_trail():
    """Fur and stuffing drifting from the sofa straight to the cat."""
    for (x, y, a) in [(430, 884, 0.5), (500, 920, 2.8), (574, 892, 1.6),
                      (640, 930, 0.1), (386, 826, 2.2), (452, 790, 3.6)]:
        fur_tuft(x, y, a, 0.95)
    stuffing(540, 862, 0.5, 7.7)
    stuffing(452, 936, 0.45, 8.9)
    # paw prints in spilled stuffing dust, sofa to cat
    for (x, y) in [(612, 848), (528, 884), (448, 852)]:
        ellipse(x, y, 17, 13, WHITE, 0.85)
        for dx in (-16, -6, 6, 16):
            ellipse(x + dx, y - 18, 6, 8, WHITE, 0.85)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * 1024 + x) * 3
            n = S * S
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    room()
    sofa()
    toppled_cushion()
    evidence_trail()
    cat()
    pixels = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, pixels)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
        size = write_png(path, pixels)
    print(f"wrote {path} ({size} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
