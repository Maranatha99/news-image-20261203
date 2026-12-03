#!/usr/bin/env python3
"""news-image-20261203: sum up Thursday 3 December 2026's world news in one image.

Draws a one-page newspaper (1024x1024 PNG) with a pure-Python PNG encoder.
Standard library only: zlib, struct, math, os. No network, no randomness,
no timestamps: two runs produce byte-identical output.

Layout: masthead with the date, one lead story (Buffett), a 2x3 grid of
stories each with its own drawn illustration, and a bottom strip (oil).
Every story was verified against reputable outlets (Reuters/AP/BBC/CNN/WSJ/
OHCHR) before being drawn.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 227)
INK = (26, 32, 44)
RED = (178, 34, 34)
GOLD = (201, 162, 39)
DARKGOLD = (168, 124, 18)
GREY = (110, 108, 96)
LIGHTGREY = (214, 208, 190)
WHITE = (255, 255, 255)
BLACK = (10, 10, 12)
NAVY = (31, 52, 84)
SKY = (126, 200, 227)
SEA = (20, 86, 140)
UNBLUE = (0, 158, 219)
GREEN = (31, 107, 58)
SAFFRON = (255, 153, 51)
IGREEN = (19, 136, 8)
CREAM = (250, 244, 224)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = c
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            self.fill_rect(x - t // 2, y - t // 2, t, t, c)

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for dy in range(-r, r + 1):
                dx = int(math.sqrt(max(0, r * r - dy * dy)))
                self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)
        else:
            for a in range(360):
                rad = math.radians(a)
                self.set(cx + int(r * math.cos(rad)),
                         cy + int(r * math.sin(rad)), c)

    def ellipse(self, cx, cy, rx, ry, c, fill=True):
        if fill:
            for dy in range(-ry, ry + 1):
                dx = int(rx * math.sqrt(max(0.0, 1.0 - (dy * dy) / (ry * ry))))
                self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)

    def polygon(self, pts, c):
        """Scanline fill of a simple polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = min(ys), max(ys)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_rect(int(math.ceil(xs[k])), y,
                               int(math.floor(xs[k + 1])) - int(math.ceil(xs[k])) + 1,
                               1, c)

    def arc(self, cx, cy, r, a0, a1, c, t=2):
        for a in range(a0, a1 + 1):
            rad = math.radians(a)
            self.fill_rect(cx + int(r * math.cos(rad)) - t // 2,
                           cy + int(r * math.sin(rad)) - t // 2, t, t, c)


# ---------------------------------------------------------------- PNG encoder
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(typ, data):
        return (struct.pack(">I", len(data)) + typ + data +
                struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits. Uppercase + digits + punctuation only;
# all copy is set in capitals, newspaper style.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_char(cv, x, y, ch, scale, color):
    glyph = FONT.get(ch, FONT[" "])
    for r in range(7):
        row = glyph[r]
        for c in range(5):
            if row[c] == "1":
                cv.fill_rect(x + c * scale, y + r * scale, scale, scale, color)


def draw_text(cv, x, y, text, scale, color, align="left", max_w=None):
    text = text.upper()
    w = text_width(text, scale)
    if align == "center":
        x = x - w // 2
    elif align == "right":
        x = x - w
    for i, ch in enumerate(text):
        draw_char(cv, x + i * 6 * scale, y, ch, scale, color)
    return w


def wrap_lines(text, scale, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_para(cv, x, y, text, scale, color, max_w, leading=None):
    text = text.upper()
    lh = leading if leading is not None else 7 * scale + 3 * scale
    lines = wrap_lines(text, scale, max_w)
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * lh, ln, scale, color)
    return len(lines) * lh

# ---------------------------------------------------------------- illustrations
# Each draws a flat, bright scene inside the box (x, y, w, h).

def draw_buffett(cv, x, y, w, h):
    # warm gold bands, like a rising market
    bands = [(247, 215, 116), (242, 193, 78), (232, 169, 60), (222, 148, 44)]
    for i, c in enumerate(bands):
        cv.fill_rect(x, y + i * h // 4, w, h // 4 + 1, c)
    # rising bars, bottom right
    bx = x + w - 118
    by = y + h - 14
    heights = [26, 44, 34, 58, 48, 76]
    for i, hh in enumerate(heights):
        cv.fill_rect(bx + i * 19, by - hh, 13, hh, (31, 107, 58))
    # portrait: suit, shirt, tie
    cx = x + w // 2 - 30
    suit_top = y + h - 78
    cv.polygon([(cx - 78, y + h), (cx - 62, suit_top), (cx + 62, suit_top),
                (cx + 78, y + h)], (31, 52, 84))
    cv.polygon([(cx - 16, suit_top), (cx, suit_top + 26), (cx + 16, suit_top),
                (cx, suit_top - 2)], WHITE)
    cv.polygon([(cx - 8, suit_top + 8), (cx + 8, suit_top + 8),
                (cx + 5, y + h), (cx - 5, y + h)], (178, 34, 34))
    # head
    hy = suit_top - 46
    cv.circle(cx, hy, 50, (240, 196, 154))
    # white hair: arc cap + side tufts
    cv.ellipse(cx, hy - 38, 50, 22, WHITE)
    cv.fill_rect(cx - 52, hy - 44, 104, 12, WHITE)
    cv.circle(cx - 48, hy - 18, 10, WHITE)
    cv.circle(cx + 48, hy - 18, 10, WHITE)
    # glasses: dark round frames
    for gx in (cx - 24, cx + 24):
        cv.circle(gx, hy - 4, 17, INK, fill=False)
        cv.circle(gx, hy - 4, 15, INK, fill=False)
        cv.circle(gx, hy - 4, 4, INK)
    cv.fill_rect(cx - 8, hy - 6, 16, 3, INK)
    cv.line(cx - 40, hy - 8, cx - 50, hy - 14, INK, 2)
    cv.line(cx + 40, hy - 8, cx + 50, hy - 14, INK, 2)
    # gentle smile
    cv.arc(cx, hy + 22, 16, 15, 165, (120, 70, 40), 3)
    # gold dollar badge, top right
    bx2, by2 = x + w - 42, y + 22
    cv.circle(bx2, by2, 20, GOLD)
    cv.circle(bx2, by2, 20, DARKGOLD, fill=False)
    draw_text(cv, bx2 - 5, by2 - 13, "$", 4, (120, 90, 10))


def draw_cinema(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (31, 36, 48))
    # red curtains, left and right
    for side in (0, 1):
        cx0 = x if side == 0 else x + w - 74
        for i in range(5):
            c = (158, 22, 34) if i % 2 == 0 else (120, 14, 26)
            cv.fill_rect(cx0 + i * 15, y, 15, h, c)
    # spotlight cone
    cv.polygon([(x + w // 2 - 12, y), (x + w // 2 + 12, y),
                (x + w // 2 + 95, y + h), (x + w // 2 - 95, y + h)],
               (250, 236, 170))
    # bowler hat
    hx, hy = x + w // 2, y + 34
    cv.ellipse(hx, hy + 12, 62, 10, BLACK)
    cv.polygon([(hx - 34, hy + 12), (hx - 30, hy - 22), (hx + 30, hy - 22),
                (hx + 34, hy + 12)], BLACK)
    cv.fill_rect(hx - 34, hy + 2, 68, 8, (178, 34, 34))
    # round glasses below the hat
    gy = y + h - 34
    for gx in (hx - 26, hx + 26):
        cv.circle(gx, gy, 15, GOLD, fill=False)
        cv.circle(gx, gy, 13, GOLD, fill=False)
    cv.fill_rect(hx - 12, gy - 2, 24, 3, GOLD)
    # film strip along the bottom
    cv.fill_rect(x + 74, y + h - 12, w - 148, 12, BLACK)
    for i in range(9):
        cv.fill_rect(x + 82 + i * 40, y + h - 10, 22, 8, WHITE)


def draw_kim(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (200, 16, 46))
    # sun
    cv.circle(x + w - 52, y + 24, 16, (247, 215, 116))
    # golden gate (Great Hall) behind the train
    gx = x + w // 2
    cv.fill_rect(gx - 130, y + 26, 260, 10, GOLD)
    cv.polygon([(gx - 140, y + 26), (gx, y + 6), (gx + 140, y + 26)], GOLD)
    cv.fill_rect(gx - 118, y + 36, 236, 30, (201, 162, 39))
    for i in range(9):
        cv.fill_rect(gx - 108 + i * 26, y + 36, 10, 30, (168, 124, 18))
    # armoured train, green, bottom
    ty = y + h - 34
    cv.fill_rect(x, ty + 12, w, 4, (60, 60, 60))
    cv.fill_rect(x, ty + 20, w, 3, (60, 60, 60))
    # locomotive + three cars
    tx = x + 40
    cv.polygon([(tx, ty + 12), (tx + 34, ty - 6), (tx + 78, ty - 6),
                (tx + 78, ty + 12)], (20, 84, 44))
    cv.fill_rect(tx + 8, ty - 2, 16, 10, (247, 215, 116))
    for car in range(3):
        cx0 = tx + 86 + car * 96
        cv.fill_rect(cx0, ty - 4, 88, 16, GREEN)
        for wi in range(4):
            cv.fill_rect(cx0 + 8 + wi * 21, ty, 12, 8, (247, 215, 116))
    for wx in range(tx + 12, tx + 380, 34):
        cv.circle(wx, ty + 16, 6, (20, 20, 20))
    # small flags on the gate
    cv.fill_rect(gx - 150, y + 8, 3, 22, WHITE)
    cv.fill_rect(gx - 150, y + 8, 20, 12, (222, 0, 0))
    cv.fill_rect(gx + 147, y + 8, 3, 22, WHITE)
    cv.fill_rect(gx + 130, y + 8, 20, 12, (0, 74, 173))


def draw_india(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h // 3, SAFFRON)
    cv.fill_rect(x, y + h // 3, w, h // 3 + 1, WHITE)
    cv.fill_rect(x, y + 2 * h // 3, w, h - 2 * h // 3, IGREEN)
    # parliament building, sandstone
    bx = x + w // 2
    cv.fill_rect(bx - 150, y + h - 30, 300, 12, (196, 140, 82))
    for i in range(11):
        cv.fill_rect(bx - 138 + i * 27, y + h - 58, 12, 28, (217, 160, 91))
    cv.fill_rect(bx - 150, y + h - 62, 300, 6, (196, 140, 82))
    cv.ellipse(bx, y + h - 62, 52, 26, (217, 160, 91))
    cv.fill_rect(bx - 4, y + h - 96, 8, 10, (196, 140, 82))
    cv.circle(bx, y + h - 98, 4, GOLD)
    # ballot box, right
    kx = x + w - 92
    ky = y + h - 52
    cv.fill_rect(kx, ky, 56, 34, NAVY)
    cv.fill_rect(kx + 8, ky - 8, 40, 10, NAVY)
    cv.fill_rect(kx + 22, ky - 12, 12, 6, WHITE)
    cv.polygon([(kx + 14, ky + 18), (kx + 24, ky + 28), (kx + 44, ky + 6)],
               WHITE)
    # chakra wheel, left
    cx0, cy0 = x + 52, y + h // 2
    cv.circle(cx0, cy0, 15, NAVY, fill=False)
    cv.circle(cx0, cy0, 13, NAVY, fill=False)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        cv.line(cx0, cy0, cx0 + int(13 * math.cos(rad)),
                cy0 + int(13 * math.sin(rad)), NAVY, 1)


def draw_epstein(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (191, 217, 232))
    # US Capitol dome, white
    cx = x + w // 2 - 40
    cv.fill_rect(cx - 110, y + h - 22, 220, 10, WHITE)
    for i in range(9):
        cv.fill_rect(cx - 100 + i * 24, y + h - 46, 10, 24, WHITE)
    cv.fill_rect(cx - 112, y + h - 50, 224, 6, WHITE)
    cv.ellipse(cx, y + h - 50, 46, 24, WHITE)
    cv.fill_rect(cx - 3, y + h - 82, 6, 10, WHITE)
    cv.circle(cx, y + h - 84, 4, GOLD)
    # manila folder with FILES label, right
    fx, fy = x + w - 128, y + h - 58
    cv.polygon([(fx, fy + 10), (fx, fy), (fx + 34, fy), (fx + 44, fy + 10),
                (fx + 108, fy + 10), (fx + 108, fy + 44), (fx, fy + 44)],
               (232, 201, 122))
    cv.fill_rect(fx + 6, fy + 16, 96, 4, (196, 160, 80))
    draw_text(cv, fx + 12, fy + 24, "FILES", 2, (90, 60, 10))
    # red stamp circle
    cv.circle(fx + 84, fy - 2, 14, RED, fill=False)
    cv.circle(fx + 84, fy - 2, 12, RED, fill=False)


def draw_un(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, UNBLUE)
    cx, cy = x + w // 2, y + h // 2 + 4
    # globe
    cv.circle(cx, cy, 34, WHITE)
    cv.circle(cx, cy, 34, (0, 90, 140), fill=False)
    cv.ellipse(cx, cy, 34, 12, (0, 90, 140), fill=False)
    cv.ellipse(cx, cy, 12, 34, (0, 90, 140), fill=False)
    cv.fill_rect(cx - 34, cy - 2, 68, 3, (0, 90, 140))
    cv.fill_rect(cx - 2, cy - 34, 3, 68, (0, 90, 140))
    # olive branches, left and right (simple arcs)
    for side in (-1, 1):
        bx = cx + side * 62
        cv.arc(bx, cy, 22, 40 if side < 0 else 140, 140 if side < 0 else 320,
               (31, 107, 58), 4)
    # small white stars above
    for sx in (x + 60, x + w - 60):
        draw_text(cv, sx - 4, y + 8, "*", 2, WHITE)


def draw_boat(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h // 2, SKY)
    cv.circle(x + 44, y + 16, 14, (247, 215, 116))
    cv.fill_rect(x, y + h // 2, w, h - h // 2, SEA)
    # waves
    for wy in range(y + h // 2 + 8, y + h - 4, 14):
        for wx in range(x, x + w, 36):
            cv.arc(wx + 18, wy, 12, 200, 340, (150, 210, 240), 3)
    # wooden boat
    bx = x + w // 2 - 90
    by = y + h - 34
    cv.polygon([(bx, by), (bx + 180, by), (bx + 158, by + 18),
                (bx + 22, by + 18)], (139, 90, 43))
    cv.fill_rect(bx + 86, by - 34, 4, 34, (90, 60, 30))
    cv.polygon([(bx + 92, by - 34), (bx + 92, by - 4), (bx + 138, by - 4)],
               WHITE)
    # people silhouettes in the boat
    for px in (bx + 34, bx + 62, bx + 120):
        cv.circle(px, by - 12, 7, (30, 30, 40))
        cv.polygon([(px - 9, by - 4), (px + 9, by - 4), (px + 12, by + 2),
                    (px - 12, by + 2)], (30, 30, 40))
    # orange life ring, floating right
    rx, ry = x + w - 48, y + h - 22
    cv.circle(rx, ry, 14, (255, 111, 0))
    cv.circle(rx, ry, 7, SEA)
    cv.fill_rect(rx - 14, ry - 3, 6, 6, WHITE)
    cv.fill_rect(rx + 8, ry - 3, 6, 6, WHITE)
    cv.fill_rect(rx - 3, ry - 14, 6, 6, WHITE)
    cv.fill_rect(rx - 3, ry + 8, 6, 6, WHITE)


def draw_oil(cv, x, y, w, h):
    bands = [(242, 165, 65), (232, 138, 44), (217, 108, 30)]
    for i, c in enumerate(bands):
        cv.fill_rect(x, y + i * h // 3, w, h // 3 + 1, c)
    cv.circle(x + 34, y + 16, 12, (250, 236, 170))
    cv.fill_rect(x, y + 2 * h // 3, w, h - 2 * h // 3, (30, 58, 95))
    # pumpjack silhouette, left
    px = x + 14
    py = y + 2 * h // 3
    cv.polygon([(px, py), (px + 26, py - 26), (px + 52, py)], BLACK)
    cv.line(px + 26, py - 26, px + 70, py - 34, BLACK, 3)
    cv.line(px + 70, py - 34, px + 70, py - 12, BLACK, 3)
    # tanker silhouette, right
    tx = x + w - 130
    ty = y + h - 22
    cv.polygon([(tx, ty), (tx + 118, ty), (tx + 104, ty + 14),
                (tx + 12, ty + 14)], BLACK)
    cv.fill_rect(tx + 74, ty - 16, 30, 16, WHITE)
    cv.fill_rect(tx + 30, ty - 10, 12, 10, (178, 34, 34))
    cv.fill_rect(tx + 46, ty - 10, 12, 10, (178, 34, 34))

# ---------------------------------------------------------------- layout
def tag(cv, x, y, text, color=INK):
    w = text_width(text, 2) + 10
    cv.fill_rect(x, y, w, 18, color)
    draw_text(cv, x + 5, y + 2, text, 2, WHITE)


def story_cell(cv, cx, cy, draw_fn, headline, subtext, label):
    # illustration strip
    draw_fn(cv, cx, cy, 488, 82)
    tag(cv, cx, cy, label)
    # headline + subtext
    hy = cy + 88
    hh = draw_para(cv, cx, hy, headline, 3, INK, 464, leading=27)
    draw_para(cv, cx, hy + hh + 4, subtext, 2, (60, 58, 48), 464, leading=18)
    cv.rect(cx - 2, cy - 2, 492, 193, LIGHTGREY, 2)


def build():
    cv = Canvas(W, H, PAPER)
    cv.rect(8, 8, 1008, 1008, INK, 3)

    # ---- masthead
    draw_text(cv, W // 2, 20, "THE WORLD TODAY", 9, INK, align="center")
    draw_text(cv, W // 2, 92, "THURSDAY, 3 DECEMBER 2026", 4, RED,
              align="center")
    cv.hline(16, 128, 992, INK, 3)

    # ---- lead story: Buffett
    draw_buffett(cv, 16, 136, 320, 200)
    draw_text(cv, 352, 142, "OBITUARY - BUSINESS", 2, RED)
    lh = draw_para(cv, 352, 168, "BUFFETT, ORACLE OF OMAHA, DIES AT 96",
                   5, INK, 656, leading=50)
    draw_para(cv, 352, 168 + lh + 8,
              "Berkshire Hathaway says the 96-year-old investor died "
              "peacefully. Tributes pour in worldwide.",
              2, (60, 58, 48), 656, leading=20)
    draw_text(cv, 352, 322, "1930-2026 - THE ORACLE OF OMAHA", 2, DARKGOLD)
    cv.hline(16, 344, 992, INK, 3)

    # ---- grid: 2 columns x 3 rows
    stories = [
        (draw_cinema, "MICHAEL CAINE DIES AT 93",
         "Two-time Oscar winner, star of Alfie and The Dark Knight, "
         "dies at home.", "CULTURE"),
        (draw_kim, "KIM IN BEIJING FOR FIRST STATE VISIT",
         "North Korea's leader meets Xi in Beijing; first state visit "
         "since 1982.", "ASIA"),
        (draw_india, "INDIA VOTES ON BIGGER PARLIAMENT",
         "Rajya Sabha votes today. House grows to 850 seats, a third "
         "for women.", "INDIA"),
        (draw_epstein, "CONGRESS FORCES EPSTEIN FILES OPEN",
         "House votes 419-4, Senate unanimous. Bill goes to Trump "
         "to sign.", "USA"),
        (draw_un, "UN: ISRAEL WAR CRIMES IN LEBANON",
         "UN report finds reasonable grounds; crimes against humanity "
         "also cited.", "MIDDLE EAST"),
        (draw_boat, "224 DEAD AS MIGRANT BOAT SINKS",
         "Senegal boat capsizes off Mauritania; 171 of 395 aboard "
         "survive.", "AFRICA"),
    ]
    rows = (352, 549, 746)
    cols = (16, 520)
    for i, (fn, head, sub, label) in enumerate(stories):
        story_cell(cv, cols[i % 2], rows[i // 2], fn, head, sub, label)

    # ---- bottom strip: oil
    cv.hline(16, 940, 992, INK, 3)
    draw_oil(cv, 16, 943, 200, 49)
    draw_para(cv, 232, 947, "OIL TOPS $96 AS TANKERS HIT MINES", 3, INK, 776,
              leading=28)
    draw_text(cv, 232, 972,
              "Two more tankers struck in the Strait of Hormuz; Brent jumps.",
              2, (60, 58, 48))

    # ---- footer
    draw_text(cv, W // 2, 998,
              "REPORTED 3 DEC 2026 - SOURCES: REUTERS, AP, BBC, CNN, WSJ, "
              "OHCHR", 2, GREY, align="center")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
