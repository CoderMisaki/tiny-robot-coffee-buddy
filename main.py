#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — entry program.

Draws one square PNG (1024x1024) of the cutest tiny robot buddy holding a
cup of coffee, using only the Python standard library (no Pillow, no
network, no randomness). Writes the picture to /output/entry.png
(or $OUTPUT_DIR/entry.png when set, for local runs).

Art direction: warm cozy palette, big readable silhouette, the robot and
its coffee cup as the clear main subject, filling the square frame.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024          # output pixels (square)
SS = 2               # supersampling factor for tidy edges
W = SIZE * SS
H = SIZE * SS

# ---------------------------------------------------------------- palette
CREAM_BG_TOP = (255, 238, 211)
CREAM_BG_BOT = (255, 214, 160)
GLOW = (255, 248, 232)
ROBOT_CREAM = (255, 248, 238)
FACE_PANEL = (255, 241, 214)
ORANGE = (245, 158, 66)
ORANGE_DARK = (239, 138, 60)
TERRA = (217, 93, 57)
TERRA_DARK = (190, 74, 44)
BROWN = (124, 74, 33)
DARK = (58, 42, 30)
COFFEE = (107, 66, 38)
COFFEE_LIGHT = (247, 232, 200)
BLUSH = (242, 164, 155)
HEART = (232, 93, 93)
HEART_LIGHT = (245, 130, 120)
BELLY = (255, 231, 194)
GOLD = (244, 183, 76)
RUG = (232, 148, 90)
RUG_INNER = (240, 170, 110)
BEAN = (96, 58, 32)

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def _idx(x, y):
    return (y * W + x) * 3


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = _idx(x, y)
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def blend_px(x, y, color, alpha):
    """Alpha-blend one pixel (alpha 0..255)."""
    if 0 <= x < W and 0 <= y < H and alpha > 0:
        i = _idx(x, y)
        if alpha >= 255:
            buf[i] = color[0]
            buf[i + 1] = color[1]
            buf[i + 2] = color[2]
        else:
            inv = 255 - alpha
            buf[i] = (color[0] * alpha + buf[i] * inv) // 255
            buf[i + 1] = (color[1] * alpha + buf[i + 1] * inv) // 255
            buf[i + 2] = (color[2] * alpha + buf[i + 2] * inv) // 255


def fill_row(y, x0, x1, color, alpha=255):
    """Fill one horizontal run on scanline y (SS coords, inclusive)."""
    if y < 0 or y >= H:
        return
    x0 = _clamp(x0, 0, W - 1)
    x1 = _clamp(x1, 0, W - 1)
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[base:base + n * 3] = bytes(color) * n
    else:
        inv = 255 - alpha
        r, g, b = color
        for x in range(x0, x1 + 1):
            i = (y * W + x) * 3
            buf[i] = (r * alpha + buf[i] * inv) // 255
            buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
            buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255


def S(v):
    """Scale a 1024-space coordinate into supersampled space (integer)."""
    return int(round(v * SS))


def fill_rect(x0, y0, x1, y1, color, alpha=255):
    x0, y0, x1, y1 = S(x0), S(y0), S(x1), S(y1)
    for y in range(y0, y1 + 1):
        fill_row(y, x0, x1, color, alpha)


def fill_circle(cx, cy, r, color, alpha=255):
    cx, cy, r = S(cx), S(cy), S(r)
    r2 = r * r
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        fill_row(y, cx - dx, cx + dx, color, alpha)


def fill_ellipse(cx, cy, rx, ry, color, alpha=255):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        fill_row(y, cx - dx, cx + dx, color, alpha)


def fill_rounded_rect(x0, y0, x1, y1, rad, color, alpha=255):
    x0, y0, x1, y1, rad = S(x0), S(y0), S(x1), S(y1), S(rad)
    for y in range(y0, y1 + 1):
        if y < y0 + rad:
            t = y - (y0 + rad)
            hw = int(math.sqrt(max(0, rad * rad - t * t)))
            fill_row(y, x0 + rad - hw, x1 - rad + hw, color, alpha)
        elif y > y1 - rad:
            t = y - (y1 - rad)
            hw = int(math.sqrt(max(0, rad * rad - t * t)))
            fill_row(y, x0 + rad - hw, x1 - rad + hw, color, alpha)
        else:
            fill_row(y, x0, x1, color, alpha)


def fill_polygon(points, color, alpha=255):
    """Scanline polygon fill. Points in 1024 space."""
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = min(ys), max(ys)
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= y < y_b) or (y_b <= y < y_a):
                t = (y - y_a) / (y_b - y_a)
                xs.append(int(x_a + t * (x_b - x_a)))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_row(y, xs[i], xs[i + 1], color, alpha)


def thick_segment(x0, y0, x1, y1, width, color, alpha=255):
    """Capsule segment between two 1024-space points."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    steps = max(2, int(length / max(1, width * 0.35)) + 1)
    r = width / 2.0
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x0 + dx * t, y0 + dy * t, r, color, alpha)


def capsule(x0, y0, x1, y1, width, color, outline_color=None, outline=8):
    """Capsule segment with an optional darker outline underneath, so limbs
    stay readable against the pale body and background."""
    if outline_color is not None:
        thick_segment(x0, y0, x1, y1, width + outline, outline_color)
    thick_segment(x0, y0, x1, y1, width, color)


def arc(cx, cy, r, a0, a1, width, color, alpha=255):
    """Thick arc (angles in degrees, 0 = east, positive clockwise = down)."""
    steps = max(8, int(abs(a1 - a0) / 3) + 1)
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        fill_circle(cx + r * math.cos(a), cy + r * math.sin(a),
                    width / 2.0, color, alpha)


def fill_heart(cx, cy, size, color, alpha=255):
    """Heart centred at (cx, cy), roughly `size` wide, in 1024 space."""
    s = size
    fill_circle(cx - s * 0.30, cy - s * 0.16, s * 0.30, color, alpha)
    fill_circle(cx + s * 0.30, cy - s * 0.16, s * 0.30, color, alpha)
    fill_polygon([(cx - s * 0.58, cy - s * 0.02),
                  (cx + s * 0.58, cy - s * 0.02),
                  (cx, cy + s * 0.62)], color, alpha)


def star4(cx, cy, r, color, alpha=255):
    """Small four-point sparkle."""
    w = r * 0.28
    fill_polygon([(cx, cy - r), (cx + w, cy - w), (cx + r, cy),
                  (cx + w, cy + w), (cx, cy + r), (cx - w, cy + w),
                  (cx - r, cy), (cx - w, cy - w)], color, alpha)


def ring(cx, cy, r_out, r_in, color, alpha=255):
    """Ring (donut) outline, used for the mug handle."""
    cx, cy, r_out, r_in = S(cx), S(cy), S(r_out), S(r_in)
    ro2, ri2 = r_out * r_out, r_in * r_in
    for y in range(cy - r_out, cy + r_out + 1):
        dy = y - cy
        dxo = int(math.sqrt(max(0, ro2 - dy * dy)))
        if abs(dy) < r_in:
            dxi = int(math.sqrt(max(0, ri2 - dy * dy)))
            fill_row(y, cx - dxo, cx - dxi, color, alpha)
            fill_row(y, cx + dxi, cx + dxo, color, alpha)
        else:
            fill_row(y, cx - dxo, cx + dxo, color, alpha)


def rounded_rect_outline(x0, y0, x1, y1, rad, color, width, alpha=255):
    """Rounded-rect stroke: draw the shape in the stroke colour, then the
    inner shape on top is drawn by the caller. Here we fake a stroke by
    drawing four thick segments + corner arcs."""
    thick_segment(x0 + rad, y0, x1 - rad, y0, width, color, alpha)
    thick_segment(x0 + rad, y1, x1 - rad, y1, width, color, alpha)
    thick_segment(x0, y0 + rad, x0, y1 - rad, width, color, alpha)
    thick_segment(x1, y0 + rad, x1, y1 - rad, width, color, alpha)
    arc(x0 + rad, y0 + rad, rad, 180, 270, width, color, alpha)
    arc(x1 - rad, y0 + rad, rad, 270, 360, width, color, alpha)
    arc(x1 - rad, y1 - rad, rad, 0, 90, width, color, alpha)
    arc(x0 + rad, y1 - rad, rad, 90, 180, width, color, alpha)


# ---------------------------------------------------------------- picture
def draw():
    # -- background: warm vertical gradient
    for y in range(H):
        t = y / (H - 1)
        r = int(CREAM_BG_TOP[0] + (CREAM_BG_BOT[0] - CREAM_BG_TOP[0]) * t)
        g = int(CREAM_BG_TOP[1] + (CREAM_BG_BOT[1] - CREAM_BG_TOP[1]) * t)
        b = int(CREAM_BG_TOP[2] + (CREAM_BG_BOT[2] - CREAM_BG_TOP[2]) * t)
        fill_row(y, 0, W - 1, (r, g, b))

    # -- soft bokeh dots, low alpha
    fill_circle(118, 138, 92, (255, 255, 255), 46)
    fill_circle(906, 108, 66, (255, 201, 138), 70)
    fill_circle(884, 306, 44, (255, 255, 255), 52)
    fill_circle(96, 336, 54, (255, 210, 160), 60)
    fill_circle(196, 116, 30, (255, 255, 255), 40)

    # -- soft glow behind the robot
    fill_ellipse(512, 566, 392, 402, GLOW, 92)
    fill_ellipse(512, 566, 330, 340, GLOW, 70)

    # -- rug + ground shadow
    fill_ellipse(512, 884, 404, 80, RUG)
    fill_ellipse(512, 884, 332, 58, RUG_INNER)
    fill_ellipse(512, 872, 252, 34, (90, 50, 25), 52)

    # -- sparkles around the robot
    star4(252, 296, 26, GOLD)
    star4(806, 246, 22, GOLD)
    star4(864, 700, 20, GOLD)
    star4(176, 648, 18, GOLD)
    star4(700, 150, 14, (255, 255, 255), 220)

    # -- coffee beans resting on the rug
    for bx, by, tilt in ((300, 896, -24), (726, 900, 18), (668, 922, 40)):
        fill_ellipse(bx, by, 22, 15, BEAN)
        arc(bx, by, 9, 200 + tilt, 340 + tilt, 5, (214, 170, 120))

    # ================= robot =================
    # -- feet
    fill_rounded_rect(392, 812, 506, 874, 24, ORANGE_DARK)
    fill_rounded_rect(518, 812, 632, 874, 24, ORANGE_DARK)
    fill_rounded_rect(398, 806, 500, 868, 22, ORANGE)
    fill_rounded_rect(524, 806, 626, 868, 22, ORANGE)

    # -- legs
    fill_rect(424, 776, 474, 816, ROBOT_CREAM)
    fill_rect(550, 776, 600, 816, ROBOT_CREAM)

    # -- waving arm (viewer left): shoulder -> elbow -> hand up, outlined
    #    so the pale limb reads against the pale glow behind it.
    capsule(378, 622, 308, 566, 46, ROBOT_CREAM, BROWN)
    capsule(308, 566, 292, 492, 46, ROBOT_CREAM, BROWN)
    fill_circle(292, 492, 32, ORANGE)          # cuff ring
    fill_circle(292, 492, 23, ROBOT_CREAM)
    fill_circle(292, 460, 30, BROWN)           # outlined mitten hand
    fill_circle(292, 460, 24, ROBOT_CREAM)

    # -- body outline + fill
    fill_rounded_rect(352, 552, 672, 836, 74, BROWN)
    fill_rounded_rect(360, 560, 664, 828, 68, ROBOT_CREAM)
    # belly panel
    fill_rounded_rect(408, 646, 616, 800, 46, BELLY)
    rounded_rect_outline(408, 646, 616, 800, 46, ORANGE, 7)
    # little heart badge on the belly
    fill_heart(512, 724, 52, HEART)
    fill_circle(500, 712, 8, HEART_LIGHT)

    # -- arm holding the cup (viewer right): shoulder -> hand under cup,
    #    outlined like the waving arm so it reads against the body.
    capsule(646, 622, 716, 642, 46, ROBOT_CREAM, BROWN)
    capsule(716, 642, 750, 608, 46, ROBOT_CREAM, BROWN)
    fill_circle(752, 600, 30, ORANGE)          # cuff ring
    fill_circle(752, 600, 22, ROBOT_CREAM)
    fill_circle(758, 588, 27, BROWN)           # hand tucked under the mug
    fill_circle(758, 588, 21, ROBOT_CREAM)

    # -- ear caps on the head
    fill_rounded_rect(300, 356, 338, 448, 18, ORANGE_DARK)
    fill_rounded_rect(686, 356, 724, 448, 18, ORANGE_DARK)
    fill_rounded_rect(306, 362, 334, 442, 15, ORANGE)
    fill_rounded_rect(690, 362, 718, 442, 15, ORANGE)
    fill_circle(320, 402, 9, (255, 255, 255), 200)
    fill_circle(704, 402, 9, (255, 255, 255), 200)

    # -- antenna with a heart tip
    thick_segment(512, 244, 512, 172, 12, BROWN)
    fill_heart(512, 148, 56, HEART)
    fill_circle(500, 136, 9, HEART_LIGHT)

    # -- head outline + fill
    fill_rounded_rect(322, 232, 702, 566, 92, BROWN)
    fill_rounded_rect(330, 240, 694, 558, 86, ROBOT_CREAM)
    # face panel
    fill_rounded_rect(366, 298, 658, 524, 58, FACE_PANEL)
    rounded_rect_outline(366, 298, 658, 524, 58, (255, 224, 178), 5)

    # -- eyes: big, dark, sparkling
    for ex in (448, 576):
        fill_circle(ex, 402, 44, DARK)
        fill_circle(ex - 15, 388, 15, (255, 255, 255))
        fill_circle(ex + 16, 418, 7, (255, 255, 255), 230)
    # happy eyebrows
    arc(448, 396, 58, 200, 340, 10, BROWN)
    arc(576, 396, 58, 200, 340, 10, BROWN)
    # blush
    fill_ellipse(392, 480, 30, 18, BLUSH, 210)
    fill_ellipse(632, 480, 30, 18, BLUSH, 210)
    # smile
    arc(512, 448, 48, 18, 162, 11, DARK)

    # ================= coffee cup =================
    # steam curls (drawn first so they sit behind the cup rim)
    for sx, phase in ((800, 0.0), (852, 1.4)):
        pts = []
        for i in range(21):
            t = i / 20.0
            pts.append((sx + 13 * math.sin(t * 5.2 + phase), 470 - t * 96))
        for i in range(len(pts) - 1):
            thick_segment(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                          11, (255, 255, 255), 165)
    # mug handle (ring, right side)
    ring(892, 536, 40, 24, TERRA_DARK)
    ring(892, 536, 40, 24, TERRA)
    # mug body outline + fill
    fill_rounded_rect(754, 464, 886, 606, 28, TERRA_DARK)
    fill_rounded_rect(760, 470, 880, 600, 24, TERRA)
    # cream band around the mug
    fill_rect(760, 528, 880, 566, (255, 244, 214))
    fill_heart(820, 548, 26, HEART)
    # coffee surface + latte heart
    fill_ellipse(820, 474, 58, 14, COFFEE)
    fill_ellipse(820, 473, 50, 11, (140, 88, 50))
    fill_heart(820, 473, 16, (247, 232, 200))

    # -- soft inner frame: one complete picture
    rounded_rect_outline(28, 28, 996, 996, 46, BROWN, 7, 58)


# ---------------------------------------------------------------- PNG out
def downsample():
    """2x2 box average of the supersampled buffer -> 1024x1024 RGB bytes."""
    out = bytearray(SIZE * SIZE * 3)
    for oy in range(SIZE):
        y0 = oy * 2
        for ox in range(SIZE):
            x0 = ox * 2
            acc_r = acc_g = acc_b = 0
            for dy in (0, 1):
                base = ((y0 + dy) * W + x0) * 3
                for dx in (0, 1):
                    i = base + dx * 3
                    acc_r += buf[i]
                    acc_g += buf[i + 1]
                    acc_b += buf[i + 2]
            o = (oy * SIZE + ox) * 3
            out[o] = (acc_r + 2) // 4
            out[o + 1] = (acc_g + 2) // 4
            out[o + 2] = (acc_b + 2) // 4
    return bytes(out)


def png_bytes(rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    except OSError:
        out_dir = "output"
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    print(f"wrote {path}: {SIZE}x{SIZE}, {len(data)} bytes")


if __name__ == "__main__":
    main()
