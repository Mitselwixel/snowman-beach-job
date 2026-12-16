#!/usr/bin/env python3
"""Snowman on his first beach job: a melting ice-cream seller.

Draws one original 1024x1024 picture with only the Python standard
library. The scene is rasterised at twice the final size and box
down-sampled, which gives clean anti-aliased edges without any
external image or graphics package. Output: /output/entry.png
"""
import math
import os
import struct
import zlib

S = 2                 # supersampling factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


def blend(x, y, rgb, a=255):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i:i + 3] = bytes(rgb)
        else:
            ia = 255 - a
            buf[i] = (rgb[0] * a + buf[i] * ia) // 255
            buf[i + 1] = (rgb[1] * a + buf[i + 1] * ia) // 255
            buf[i + 2] = (rgb[2] * a + buf[i + 2] * ia) // 255


def span(y, x0, x1, rgb, a=255):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    if a >= 255:
        i = (y * W + x0) * 3
        buf[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, rgb, a)


def rect(x0, y0, x1, y1, rgb, a=255):
    for y in range(int(y0 * S), int(y1 * S)):
        span(y, x0 * S, x1 * S - 1, rgb, a)


def ellipse(cx, cy, rx, ry, rgb, a=255):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) <= 1:
            dx = rx * math.sqrt(1 - t * t)
            span(y, cx - dx, cx + dx, rgb, a)


def circle(cx, cy, r, rgb, a=255):
    ellipse(cx, cy, r, r, rgb, a)


def poly(pts, rgb, a=255):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], rgb, a)


def capsule(x0, y0, x1, y1, r, rgb, a=255):
    x0, y0, x1, y1, r = x0 * S, y0 * S, x1 * S, y1 * S, r * S
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1
    for y in range(int(min(y0, y1) - r), int(max(y0, y1) + r) + 1):
        for x in range(int(min(x0, x1) - r), int(max(x0, x1) + r) + 1):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                blend(x, y, rgb, a)


def arc(cx, cy, r, a0, a1, thick, rgb):
    steps = 90
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(t), cy + r * math.sin(t))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], thick, rgb)
        prev = p


def drop(cx, cy, r, rgb, a=255):
    poly([(cx, cy - r * 2.1), (cx - r, cy + r * 0.4), (cx + r, cy + r * 0.4)], rgb, a)
    circle(cx, cy + r * 0.45, r, rgb, a)


# ---- palette -------------------------------------------------------------
SKY_T, SKY_B = (64, 170, 235), (190, 238, 250)
SEA_T, SEA_B = (18, 150, 190), (46, 196, 205)
SAND, SAND_D = (250, 222, 150), (238, 196, 112)
WHITE, SHADE, OUT = (255, 255, 255), (196, 226, 244), (38, 74, 110)
INK = (30, 42, 60)
RED, PINK, ORANGE, YELLOW = (235, 64, 84), (255, 150, 170), (245, 124, 32), (255, 205, 45)
TEAL, BROWN = (16, 160, 160), (122, 76, 42)
WATER = (120, 210, 250)


def scene():
    # sky gradient
    for y in range(0, 560 * S):
        t = y / (560 * S)
        c = tuple(int(SKY_T[i] + (SKY_B[i] - SKY_T[i]) * t) for i in range(3))
        span(y, 0, W - 1, c)
    # sun with rays, top right
    for k in range(12):
        a = k * math.pi / 6
        capsule(880 + 92 * math.cos(a), 138 + 92 * math.sin(a),
                880 + 132 * math.cos(a), 138 + 132 * math.sin(a), 9, YELLOW)
    circle(880, 138, 84, YELLOW)
    circle(880, 138, 70, (255, 224, 92))
    circle(852, 122, 9, INK); circle(908, 122, 9, INK)
    arc(880, 138, 34, math.radians(25), math.radians(155), 6, INK)
    circle(828, 152, 13, ORANGE, 150); circle(932, 152, 13, ORANGE, 150)
    # clouds
    for cx, cy, r in [(150, 120, 52), (205, 105, 64), (262, 125, 46),
                      (520, 84, 40), (572, 72, 50), (622, 88, 36)]:
        ellipse(cx, cy, r * 1.25, r * 0.62, WHITE, 235)
    # sea
    for y in range(470 * S, 660 * S):
        t = (y - 470 * S) / (190 * S)
        c = tuple(int(SEA_T[i] + (SEA_B[i] - SEA_T[i]) * t) for i in range(3))
        span(y, 0, W - 1, c)
    for cx, cy, ln in [(120, 520, 90), (330, 552, 120), (700, 512, 100),
                       (880, 560, 130), (180, 600, 140), (760, 612, 110)]:
        capsule(cx, cy, cx + ln, cy, 6, WHITE, 170)
    # sand
    rect(0, 640, 1024, 1024, SAND)
    ellipse(512, 668, 640, 62, SAND)
    for cx, cy in [(90, 900), (210, 965), (940, 930), (850, 985), (60, 760), (965, 800)]:
        ellipse(cx, cy, 46, 10, SAND_D, 160)
    # starfish + shells
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        capsule(128, 872, 128 + 34 * math.cos(a), 872 + 34 * math.sin(a), 11, ORANGE)
    circle(128, 872, 13, (255, 160, 70))
    ellipse(918, 878, 30, 20, PINK); ellipse(918, 878, 18, 12, (255, 190, 205))

    # beach umbrella, left, tilted
    capsule(150, 830, 205, 360, 9, BROWN)
    for i, col in enumerate([RED, WHITE, RED, WHITE, RED, WHITE]):
        a0 = math.pi + i * math.pi / 6
        pts = [(208, 352)]
        for j in range(9):
            a = a0 + j * (math.pi / 6) / 8
            pts.append((208 + 195 * math.cos(a), 352 + 138 * math.sin(a)))
        poly(pts, col)
    circle(208, 340, 13, RED)

    # ---- ice-cream cart, right ----
    ellipse(792, 912, 190, 26, (0, 0, 0), 45)          # shadow
    rect(650, 640, 940, 850, WHITE)
    rect(650, 640, 940, 850, OUT, 0)                    # (kept flat; outline below)
    for x in range(650, 940, 58):                       # awning stripes on body
        rect(x, 742, x + 29, 850, (255, 205, 215))
    rect(650, 640, 940, 668, TEAL)
    rect(638, 626, 952, 648, RED)
    # striped canopy
    for i in range(6):
        x = 632 + i * 55
        poly([(x, 560), (x + 55, 560), (x + 42, 626), (x + 13, 626)],
             RED if i % 2 == 0 else WHITE)
    capsule(652, 560, 652, 640, 7, BROWN)
    capsule(938, 560, 938, 640, 7, BROWN)
    # tubs of ice cream
    for cx, col in [(706, PINK), (795, (150, 230, 170)), (884, (255, 230, 140))]:
        ellipse(cx, 700, 42, 30, col)
        circle(cx - 14, 682, 10, WHITE, 200)
        rect(cx - 44, 706, cx + 44, 736, (210, 225, 238))
    # big cone sign on cart front
    poly([(762, 778), (828, 778), (795, 842)], (222, 160, 92))
    capsule(770, 796, 820, 796, 4, BROWN, 160)
    capsule(780, 816, 810, 816, 4, BROWN, 160)
    circle(795, 758, 34, PINK); circle(782, 746, 10, WHITE, 210)
    # wheels
    for cx in (700, 892):
        circle(cx, 868, 34, INK); circle(cx, 868, 15, (200, 215, 230))

    # ---- snowman, centre stage ----
    ellipse(448, 922, 250, 34, (0, 0, 0), 50)           # shadow
    # melt puddle spreading under him
    ellipse(448, 908, 252, 44, WATER)
    ellipse(448, 900, 205, 34, (170, 228, 252))
    ellipse(238, 918, 52, 14, WATER); ellipse(668, 922, 62, 15, WATER)
    drop(700, 884, 10, WATER); drop(206, 890, 9, WATER)

    # stick arms behind body: left waving up, right offering a cone
    capsule(356, 610, 238, 486, 13, BROWN)
    capsule(238, 486, 196, 438, 9, BROWN)
    capsule(238, 486, 262, 424, 9, BROWN)
    capsule(540, 616, 668, 540, 13, BROWN)
    capsule(668, 540, 700, 492, 9, BROWN)

    # body: big lower ball, sagging to his left (our right) as it melts
    ellipse(448, 742, 196, 176, OUT)
    ellipse(448, 738, 188, 168, WHITE)
    ellipse(540, 806, 96, 84, WHITE)                    # drooping melt bulge
    ellipse(540, 820, 84, 66, (240, 250, 255))
    ellipse(372, 660, 88, 110, SHADE, 120)              # cool shading
    # drips running down the body
    for cx, cy, r in [(560, 700, 15), (592, 762, 13), (330, 716, 12), (516, 640, 12)]:
        drop(cx, cy, r, WATER, 235)
    # buttons
    circle(448, 690, 15, INK); circle(448, 748, 15, INK); circle(448, 806, 15, INK)

    # striped seller apron over the belly
    poly([(372, 646), (524, 646), (556, 856), (340, 856)], TEAL)
    for i in range(5):
        x = 366 + i * 42
        poly([(x, 646), (x + 20, 646), (x + 26, 856), (x - 2, 856)], WHITE, 90)
    rect(340, 838, 556, 856, (12, 128, 128))
    ellipse(448, 646, 76, 26, TEAL)
    rect(492, 772, 540, 822, (12, 128, 128))
    poly([(504, 772), (528, 772), (516, 800)], (222, 160, 92))
    circle(516, 764, 14, PINK)
    circle(448, 690, 15, INK); circle(448, 748, 15, INK)  # buttons over apron

    # head, tilted proudly, one cheek sagging
    ellipse(448, 452, 140, 132, OUT)
    ellipse(448, 448, 132, 124, WHITE)
    ellipse(532, 512, 58, 62, WHITE)                    # sagging cheek
    drop(566, 586, 14, WATER)
    ellipse(380, 400, 52, 66, SHADE, 110)
    # carrot nose, drooping in the heat
    poly([(442, 448), (562, 500), (446, 494)], ORANGE)
    capsule(492, 480, 500, 494, 4, (196, 92, 20))
    capsule(522, 494, 528, 506, 4, (196, 92, 20))
    # eyes: cheerful, one winking at the customer
    circle(398, 428, 15, INK); circle(403, 422, 5, WHITE)
    arc(498, 428, 17, math.radians(200), math.radians(340), 7, INK)
    # proud grin
    arc(432, 466, 54, math.radians(20), math.radians(150), 10, INK)
    circle(378, 492, 24, PINK, 190); circle(520, 500, 24, PINK, 190)
    # sweat / melt drops flying off
    drop(322, 372, 13, WATER); drop(292, 440, 11, WATER)
    drop(592, 392, 12, WATER); drop(616, 470, 10, WATER)

    # little seller cap, sliding sideways
    poly([(356, 366), (372, 292), (520, 282), (548, 356)], TEAL)
    ellipse(452, 360, 104, 26, (12, 128, 128))
    ellipse(560, 368, 62, 17, TEAL)                      # brim
    drop(600, 404, 11, WATER)  # melt drip off the brim
    circle(452, 284, 17, WHITE)
    # scarf, one end limp and dripping
    ellipse(448, 580, 104, 30, RED)
    ellipse(448, 572, 104, 26, (245, 84, 102))
    poly([(512, 578), (566, 578), (556, 700), (508, 686)], RED)
    rect(510, 640, 560, 658, YELLOW)
    drop(532, 724, 12, WATER)

    # the cone he proudly offers, its scoop melting too
    poly([(664, 470), (724, 470), (694, 556)], (222, 160, 92))
    capsule(674, 494, 714, 494, 4, BROWN, 170)
    capsule(682, 518, 706, 518, 4, BROWN, 170)
    circle(694, 442, 42, PINK)
    ellipse(716, 478, 16, 30, PINK)                     # scoop drip
    drop(718, 522, 10, PINK)
    circle(678, 426, 11, WHITE, 220)
    circle(694, 402, 13, RED)                           # cherry


def write_png(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                i = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    j = i + dx * 3
                    r += buf[j]; g += buf[j + 1]; b += buf[j + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    scene()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    print("wrote", out, write_png(out), "bytes")


if __name__ == "__main__":
    main()
