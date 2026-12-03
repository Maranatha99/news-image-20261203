#!/usr/bin/env python3
"""news-image-20261203 (rev 2): sum up Thursday 3 December 2026's world news.

One-page newspaper, 1024x1024 PNG, pure Python stdlib only (zlib, struct,
math, os). No network, no randomness, no timestamps: two runs produce
byte-identical output.

Rev 2 (3 Dec 2026, after user feedback "kotak-kotak"): the v1 bitmap font
is replaced by a smooth vector/stroke font (own design, embedded as line
coordinates, rasterised by this program), and the layout is denser, after
the 22 Nov top-1 pattern: masthead, biggest lead headline, big-number
stats strip, 13 numbered stories each with its own flat illustration,
world map with numbered pins, briefs, DATE CHECK box, sources footer.

Lead (per editorial decision): BUFFETT, ORACLE OF OMAHA, DIES AT 96.
Buffett died 1 Dec (Berkshire statement 1 Dec); tributes pour in on
3 Dec. All other stories happened, or were first reported, on
Thursday 3 December 2026, verified against Reuters/AP/BBC/CNN/WSJ/
OHCHR/USGS and the 3 Dec news roundups:
 2 Caine dies at 93 (3 Dec tributes) - 3 Kim first state visit to
 China in 15 years, Beijing - 4 Lok Sabha passes Delimitation Bill,
 790 -> 850 seats, 33% women, 363 votes - 5 House votes 419-4 to
 force Epstein files open - 6 UN report: Israel war crimes in
 Lebanon - 7 Senegal migrant boat sinks off Mauritania, 224 dead -
 8 Brent tops $96 as tankers hit mines in the Strait of Hormuz -
 9 India-New Zealand 2nd Test drawn, series 0-0, KL Rahul
 player of the series - 10 Tata Sons approves Rs 11,500 crore
 for Air India - 11 Sensex falls 852 points - 12 Oxford Word of
 the Year: 'slopaganda' - 13 Schumer survives leadership
 challenge, reelected Senate Majority Leader.
Briefs: Eisenkot near Israel coalition; Canada cyberattack; LA
flash-flood warnings; Epstein estate $35m settlement approved;
Peru candidate Belaunde shot, survives; 20,000 German army
bullets stolen; US lawmakers to force war-powers vote on
Venezuela; Israeli forces kill 2 Palestinian teenagers.
DATE CHECK excludes earlier news: Aleutian 7.5 quake (29-30 Nov),
Mexico 6.8 quake (30 Nov), Myanmar bus crash (29 Nov), Messi's
27 Nov playoff exit, OpenAI's 27 Nov countersuit, Trump's
2 Dec drug-threat warning.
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
MAPSEA = (203, 224, 232)
MAPLAND = (233, 214, 170)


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
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            base = yy * stride + x0 * 3
            self.px[base:base + (x1 - x0) * 3] = row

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

    def seg(self, x0, y0, x1, y1, c, t=1):
        """Thick segment with round joints (for the vector font)."""
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        r = t // 2
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            self.fill_rect(x - r, y - r, t, t, c)
        self.circle(x0, y0, r, c)
        self.circle(x1, y1, r, c)

    def circle(self, cx, cy, r, c, fill=True):
        if r <= 0:
            return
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
        if rx <= 0 or ry <= 0:
            return
        if fill:
            for dy in range(-ry, ry + 1):
                dx = int(rx * math.sqrt(max(0.0, 1.0 - (dy * dy) / (ry * ry))))
                self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)
        else:
            for a in range(360):
                rad = math.radians(a)
                self.set(cx + int(rx * math.cos(rad)),
                         cy + int(ry * math.sin(rad)), c)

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

# ---------------------------------------------------------------- vector font
# Own stroke font: each glyph is a list of strokes on a 5x7 grid
# (x 0-4, y 0-6, baseline y=6, descenders to y=7). Strokes are polylines;
# the renderer draws them as smooth thick segments, so text stays smooth
# at any size instead of chunky pixels. All copy is set in capitals,
# newspaper style. Format: "x,y x,y|x,y ..." (strokes split by "|").
_FONT_RAW = {
    "A": "0,6 2,0 4,6|1,4 3,4",
    "B": "0,0 0,6|0,0 3,0 4,1 4,2 3,3 0,3|0,3 3,3 4,4 4,5 3,6 0,6",
    "C": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5",
    "D": "0,0 0,6|0,0 3,0 4,1 4,5 3,6 0,6",
    "E": "0,0 0,6|0,0 4,0|0,3 3,3|0,6 4,6",
    "F": "0,0 0,6|0,0 4,0|0,3 3,3",
    "G": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,3|3,3 4,3",
    "H": "0,0 0,6|4,0 4,6|0,3 4,3",
    "I": "2,0 2,6|0,0 4,0|0,6 4,6",
    "J": "1,0 4,0|4,0 4,5 3,6 1,6 0,5",
    "K": "0,0 0,6|4,0 0,3|1,3 4,6",
    "L": "0,0 0,6|0,6 4,6",
    "M": "0,6 0,0 2,3 4,0 4,6",
    "N": "0,6 0,0 4,6 4,0",
    "O": "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    "P": "0,0 0,6|0,0 3,0 4,1 4,2 3,3 0,3",
    "Q": "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0|3,4 4,6",
    "R": "0,0 0,6|0,0 3,0 4,1 4,2 3,3 0,3|2,3 4,6",
    "S": "4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "T": "0,0 4,0|2,0 2,6",
    "U": "0,0 0,5 1,6 3,6 4,5 4,0",
    "V": "0,0 2,6 4,0",
    "W": "0,0 1,6 2,3 3,6 4,0",
    "X": "0,0 4,6|4,0 0,6",
    "Y": "0,0 2,3 4,0|2,3 2,6",
    "Z": "0,0 4,0 0,6 4,6",
    "0": "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    "1": "1,1 2,0 2,6|0,6 4,6",
    "2": "0,1 1,0 3,0 4,1 4,2 0,6 4,6",
    "3": "0,1 1,0 3,0 4,1 4,2 3,3|3,3 4,4 4,5 3,6 1,6 0,5",
    "4": "0,0 0,3 4,3|3,0 3,6",
    "5": "4,0 0,0 0,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "6": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,4 3,3 0,3",
    "7": "0,0 4,0 2,6",
    "8": "1,0 3,0 4,1 4,2 3,3 1,3 0,2 0,1 1,0|1,3 3,3 4,4 4,5 3,6 1,6 0,5 0,4 1,3",
    "9": "1,0 3,0 4,1 4,3 3,4 1,4 0,3 0,1 1,0|4,2 4,6",
    " ": "",
    ".": "2,6 2,6",
    ",": "2,6 1,7",
    ":": "2,2 2,2|2,5 2,5",
    ";": "2,2 2,2|2,5 2,6 1,7",
    "!": "2,0 2,4|2,6 2,6",
    "?": "1,1 2,0 3,0 4,1 4,2 3,3 2,3|2,5 2,5",
    "-": "0,3 4,3",
    "(": "3,0 2,1 1,3 2,5 3,6",
    ")": "1,0 2,1 3,3 2,5 1,6",
    "/": "4,6 0,0",
    "&": "4,6 0,2 1,0 3,0 4,1 3,3 0,6 4,6",
    "%": "4,6 0,0|1,1 1,1|3,5 3,5",
    '"': "1,0 1,2|3,0 3,2",
    "'": "2,0 1,2",
    "$": "2,0 2,7|4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "+": "0,3 4,3|2,1 2,5",
    "=": "0,2 4,2|0,4 4,4",
    "*": "2,0 2,6|0,2 4,4|4,2 0,4",
    "#": "1,0 1,6|3,0 3,6|0,2 4,2|0,4 4,4",
}

_NARROW = set("I.,:;!'\"()/-")


def _parse_font(raw):
    out = {}
    for ch, s in raw.items():
        strokes = []
        if s:
            for st in s.split("|"):
                pts = []
                for p in st.split(" "):
                    a, b = p.split(",")
                    pts.append((int(a), int(b)))
                strokes.append(pts)
        out[ch] = strokes
    return out


FONT = _parse_font(_FONT_RAW)


def _adv(ch):
    return 4 if ch in _NARROW else 6


def _stroke_w(unit):
    if unit <= 2:
        return 1
    if unit <= 3.5:
        return 2
    if unit <= 5:
        return 3
    return 4


def text_width(text, unit):
    text = text.upper()
    if not text:
        return 0
    total = sum(_adv(ch) for ch in text)
    return int(round((total - 1) * unit))


def draw_char(cv, x, y, ch, unit, color):
    strokes = FONT.get(ch, FONT[" "])
    t = _stroke_w(unit)
    for pts in strokes:
        if len(pts) == 1:
            px = x + int(round(pts[0][0] * unit))
            py = y + int(round(pts[0][1] * unit))
            cv.circle(px, py, max(1, t // 2), color)
            continue
        for i in range(len(pts) - 1):
            x0 = x + int(round(pts[i][0] * unit))
            y0 = y + int(round(pts[i][1] * unit))
            x1 = x + int(round(pts[i + 1][0] * unit))
            y1 = y + int(round(pts[i + 1][1] * unit))
            cv.seg(x0, y0, x1, y1, color, t)


def draw_text(cv, x, y, text, unit, color, align="left"):
    text = text.upper()
    w = text_width(text, unit)
    if align == "center":
        x = x - w // 2
    elif align == "right":
        x = x - w
    cx = x
    for ch in text:
        draw_char(cv, cx, y, ch, unit, color)
        cx += int(round(_adv(ch) * unit))
    return w


def wrap_lines(text, unit, max_w):
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if text_width(trial, unit) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_para(cv, x, y, text, unit, color, max_w, leading=None):
    text = text.upper()
    lh = leading if leading is not None else int(round(8 * unit + 2))
    lines = wrap_lines(text, unit, max_w)
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * lh, ln, unit, color)
    return len(lines) * lh


def tag(cv, x, y, text, color=INK):
    """Small white-on-dark label, e.g. CULTURE."""
    unit = 1.5
    w = text_width(text, unit) + 10
    cv.fill_rect(x, y, w, 17, color)
    draw_text(cv, x + 5, y + 3, text, unit, WHITE)
    return w

# ---------------------------------------------------------------- illustrations
# Each draws a flat, bright scene inside the box (x, y, w, h).

def draw_buffett(cv, x, y, w, h):
    bands = [(247, 215, 116), (242, 193, 78), (232, 169, 60), (222, 148, 44)]
    for i, c in enumerate(bands):
        cv.fill_rect(x, y + i * h // 4, w, h // 4 + 1, c)
    bx = x + w - 118
    by = y + h - 12
    for i, hh in enumerate([24, 40, 32, 52, 44, 68]):
        cv.fill_rect(bx + i * 19, by - hh, 13, hh, (31, 107, 58))
    cx = x + w // 2 - 30
    suit_top = y + h - 72
    cv.polygon([(cx - 74, y + h), (cx - 58, suit_top), (cx + 58, suit_top),
                (cx + 74, y + h)], (31, 52, 84))
    cv.polygon([(cx - 15, suit_top), (cx, suit_top + 24), (cx + 15, suit_top),
                (cx, suit_top - 2)], WHITE)
    cv.polygon([(cx - 7, suit_top + 8), (cx + 7, suit_top + 8),
                (cx + 5, y + h), (cx - 5, y + h)], (178, 34, 34))
    hy = suit_top - 38
    cv.circle(cx, hy, 40, (240, 196, 154))
    cv.ellipse(cx, hy - 30, 40, 16, WHITE)
    cv.fill_rect(cx - 42, hy - 36, 84, 10, WHITE)
    cv.circle(cx - 38, hy - 14, 8, WHITE)
    cv.circle(cx + 38, hy - 14, 8, WHITE)
    for gx in (cx - 22, cx + 22):
        cv.circle(gx, hy - 4, 16, INK, fill=False)
        cv.circle(gx, hy - 4, 14, INK, fill=False)
        cv.circle(gx, hy - 4, 4, INK)
    cv.fill_rect(cx - 8, hy - 6, 16, 3, INK)
    cv.arc(cx, hy + 20, 15, 15, 165, (120, 70, 40), 3)
    bx2, by2 = x + w - 40, y + 20
    cv.circle(bx2, by2, 19, GOLD)
    cv.circle(bx2, by2, 19, DARKGOLD, fill=False)
    draw_text(cv, bx2, by2 - 10, "$", 3, (120, 90, 10), align="center")


def draw_cinema(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (31, 36, 48))
    for side in (0, 1):
        cx0 = x if side == 0 else x + w - 70
        for i in range(5):
            c = (158, 22, 34) if i % 2 == 0 else (120, 14, 26)
            cv.fill_rect(cx0 + i * 14, y, 14, h, c)
    cv.polygon([(x + w // 2 - 11, y), (x + w // 2 + 11, y),
                (x + w // 2 + 88, y + h), (x + w // 2 - 88, y + h)],
               (250, 236, 170))
    hx, hy = x + w // 2, y + 30
    cv.ellipse(hx, hy + 11, 58, 9, BLACK)
    cv.polygon([(hx - 32, hy + 11), (hx - 28, hy - 20), (hx + 28, hy - 20),
                (hx + 32, hy + 11)], BLACK)
    cv.fill_rect(hx - 32, hy + 2, 64, 7, (178, 34, 34))
    gy = y + h - 30
    for gx in (hx - 24, hx + 24):
        cv.circle(gx, gy, 14, GOLD, fill=False)
        cv.circle(gx, gy, 12, GOLD, fill=False)
    cv.fill_rect(hx - 11, gy - 2, 22, 3, GOLD)
    cv.fill_rect(x + 70, y + h - 11, w - 140, 11, BLACK)
    for i in range(9):
        cv.fill_rect(x + 78 + i * 38, y + h - 9, 21, 7, WHITE)


def draw_kim(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (200, 16, 46))
    cv.circle(x + w - 48, y + 22, 15, (247, 215, 116))
    gx = x + w // 2
    cv.fill_rect(gx - 122, y + 24, 244, 9, GOLD)
    cv.polygon([(gx - 132, y + 24), (gx, y + 5), (gx + 132, y + 24)], GOLD)
    cv.fill_rect(gx - 111, y + 33, 222, 28, (201, 162, 39))
    for i in range(9):
        cv.fill_rect(gx - 101 + i * 24, y + 33, 9, 28, (168, 124, 18))
    ty = y + h - 32
    cv.fill_rect(x, ty + 11, w, 4, (60, 60, 60))
    cv.fill_rect(x, ty + 19, w, 3, (60, 60, 60))
    tx = x + 36
    cv.polygon([(tx, ty + 11), (tx + 32, ty - 5), (tx + 74, ty - 5),
                (tx + 74, ty + 11)], (20, 84, 44))
    cv.fill_rect(tx + 8, ty - 2, 15, 9, (247, 215, 116))
    for car in range(3):
        cx0 = tx + 82 + car * 90
        cv.fill_rect(cx0, ty - 4, 82, 15, GREEN)
        for wi in range(4):
            cv.fill_rect(cx0 + 7 + wi * 20, ty, 11, 7, (247, 215, 116))
    for wx in range(tx + 12, tx + 360, 32):
        cv.circle(wx, ty + 15, 6, (20, 20, 20))
    cv.fill_rect(gx - 142, y + 7, 3, 20, WHITE)
    cv.fill_rect(gx - 142, y + 7, 19, 11, (222, 0, 0))
    cv.fill_rect(gx + 139, y + 7, 3, 20, WHITE)
    cv.fill_rect(gx + 123, y + 7, 19, 11, (0, 74, 173))


def draw_india(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h // 3, SAFFRON)
    cv.fill_rect(x, y + h // 3, w, h // 3 + 1, WHITE)
    cv.fill_rect(x, y + 2 * h // 3, w, h - 2 * h // 3, IGREEN)
    bx = x + w // 2
    cv.fill_rect(bx - 110, y + h - 10, 220, 8, (196, 140, 82))
    for i in range(9):
        cv.fill_rect(bx - 100 + i * 24, y + h - 26, 10, 16, (217, 160, 91))
    cv.fill_rect(bx - 110, y + h - 30, 220, 5, (196, 140, 82))
    cv.ellipse(bx, y + h - 30, 36, 11, (217, 160, 91))
    cv.fill_rect(bx - 3, y + h - 42, 6, 7, (196, 140, 82))
    cv.circle(bx, y + h - 44, 3, GOLD)
    kx = x + w - 72
    ky = y + h - 34
    cv.fill_rect(kx, ky, 44, 26, NAVY)
    cv.fill_rect(kx + 7, ky - 6, 30, 8, NAVY)
    cv.fill_rect(kx + 17, ky - 9, 10, 4, WHITE)
    cv.polygon([(kx + 11, ky + 14), (kx + 19, ky + 22), (kx + 34, ky + 5)],
               WHITE)
    cx0, cy0 = x + 42, y + h // 2
    cv.circle(cx0, cy0, 12, NAVY, fill=False)
    cv.circle(cx0, cy0, 10, NAVY, fill=False)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        cv.line(cx0, cy0, cx0 + int(10 * math.cos(rad)),
                cy0 + int(10 * math.sin(rad)), NAVY, 1)


def draw_epstein(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (191, 217, 232))
    cx = x + w // 2 - 40
    cv.ellipse(cx, y + 16, 34, 11, WHITE)
    cv.fill_rect(cx - 34, y + 16, 68, 5, WHITE)
    cv.fill_rect(cx - 3, y + 4, 6, 6, WHITE)
    cv.circle(cx, y + 3, 3, GOLD)
    for i in range(7):
        cv.fill_rect(cx - 80 + i * 24, y + 24, 9, 16, WHITE)
    cv.fill_rect(cx - 84, y + 40, 172, 6, WHITE)
    fx, fy = x + w - 112, y + 8
    cv.polygon([(fx, fy + 8), (fx, fy), (fx + 30, fy), (fx + 40, fy + 8),
                (fx + 96, fy + 8), (fx + 96, fy + 36), (fx, fy + 36)],
               (232, 201, 122))
    cv.fill_rect(fx + 6, fy + 13, 84, 4, (196, 160, 80))
    draw_text(cv, fx + 11, fy + 19, "FILES", 2, (90, 60, 10))
    cv.circle(fx + 74, fy + 8, 8, RED, fill=False)
    cv.circle(fx + 74, fy + 8, 6, RED, fill=False)


def draw_un(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, UNBLUE)
    cx, cy = x + w // 2, y + h // 2 + 2
    cv.circle(cx, cy, 26, WHITE)
    cv.circle(cx, cy, 26, (0, 90, 140), fill=False)
    cv.ellipse(cx, cy, 26, 9, (0, 90, 140), fill=False)
    cv.ellipse(cx, cy, 9, 26, (0, 90, 140), fill=False)
    cv.fill_rect(cx - 26, cy - 2, 52, 3, (0, 90, 140))
    cv.fill_rect(cx - 2, cy - 26, 3, 52, (0, 90, 140))
    for side in (-1, 1):
        bx = cx + side * 58
        cv.arc(bx, cy, 20, 40 if side < 0 else 140, 140 if side < 0 else 320,
               (31, 107, 58), 4)
    for sx in (x + 56, x + w - 56):
        draw_text(cv, sx - 4, y + 7, "*", 2, WHITE)


def draw_boat(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h // 2, SKY)
    cv.circle(x + 42, y + 12, 11, (247, 215, 116))
    cv.fill_rect(x, y + h // 2, w, h - h // 2, SEA)
    for wy in range(y + h // 2 + 6, y + h - 4, 12):
        for wx in range(x, x + w, 32):
            cv.arc(wx + 16, wy, 10, 200, 340, (150, 210, 240), 3)
    bx = x + w // 2 - 85
    by = y + h - 14
    cv.polygon([(bx, by), (bx + 170, by), (bx + 149, by + 13),
                (bx + 21, by + 13)], (139, 90, 43))
    cv.fill_rect(bx + 81, y + 8, 4, by - 8, (90, 60, 30))
    cv.polygon([(bx + 87, y + 8), (bx + 87, by - 2), (bx + 128, by - 2)],
               WHITE)
    for px in (bx + 32, bx + 58, bx + 114):
        cv.circle(px, by - 8, 6, (30, 30, 40))
        cv.polygon([(px - 8, by - 3), (px + 8, by - 3), (px + 10, by + 2),
                    (px - 10, by + 2)], (30, 30, 40))
    rx, ry = x + w - 44, y + h - 12
    cv.circle(rx, ry, 13, (255, 111, 0))
    cv.circle(rx, ry, 7, SEA)
    cv.fill_rect(rx - 13, ry - 3, 6, 6, WHITE)
    cv.fill_rect(rx + 7, ry - 3, 6, 6, WHITE)
    cv.fill_rect(rx - 3, ry - 13, 6, 6, WHITE)
    cv.fill_rect(rx - 3, ry + 7, 6, 6, WHITE)


def draw_oil(cv, x, y, w, h):
    bands = [(242, 165, 65), (232, 138, 44), (217, 108, 30)]
    for i, c in enumerate(bands):
        cv.fill_rect(x, y + i * h // 3, w, h // 3 + 1, c)
    cv.circle(x + 32, y + 15, 11, (250, 236, 170))
    cv.fill_rect(x, y + 2 * h // 3, w, h - 2 * h // 3, (30, 58, 95))
    px = x + 13
    py = y + 2 * h // 3
    cv.polygon([(px, py), (px + 24, py - 24), (px + 48, py)], BLACK)
    cv.line(px + 24, py - 24, px + 66, py - 31, BLACK, 3)
    cv.line(px + 66, py - 31, px + 66, py - 11, BLACK, 3)
    tx = x + w - 122
    ty = y + h - 21
    cv.polygon([(tx, ty), (tx + 112, ty), (tx + 99, ty + 13),
                (tx + 11, ty + 13)], BLACK)
    cv.fill_rect(tx + 70, ty - 15, 28, 15, WHITE)
    cv.fill_rect(tx + 28, ty - 9, 11, 9, (178, 34, 34))
    cv.fill_rect(tx + 43, ty - 9, 11, 9, (178, 34, 34))


def draw_cricket(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (46, 125, 61))
    cv.fill_rect(x + w // 2 - 52, y, 104, h, (196, 164, 110))
    cv.fill_rect(x + w // 2 - 52, y, 104, 6, WHITE)
    cv.fill_rect(x + w // 2 - 52, y + h - 6, 104, 6, WHITE)
    for sx in (x + w // 2 - 26, x + w // 2, x + w // 2 + 26):
        cv.fill_rect(sx - 2, y + 12, 4, 20, (247, 215, 116))
        cv.fill_rect(sx - 2, y + h - 32, 4, 20, (247, 215, 116))
    cv.fill_rect(x + w // 2 - 34, y + 26, 10, 16, (139, 90, 43))
    cv.polygon([(x + w // 2 - 34, y + 26),
                (x + w // 2 - 24, y + 26),
                (x + w // 2 - 16, y + 10),
                (x + w // 2 - 26, y + 10)], (139, 90, 43))
    cv.circle(x + w // 2 + 52, y + h // 2 + 8, 9, (178, 34, 34))
    cv.circle(x + w // 2 + 52, y + h // 2 + 8, 9, (120, 14, 26), fill=False)


def draw_plane(cv, x, y, w, h):
    for i, c in enumerate([(168, 205, 232), (191, 217, 232), (214, 230, 240)]):
        cv.fill_rect(x, y + i * h // 3, w, h // 3 + 1, c)
    cv.circle(x + w - 52, y + 18, 13, (247, 215, 116))
    for ex, ey in ((x + 60, y + 14), (x + 130, y + 26), (x + w - 120, y + 12)):
        cv.ellipse(ex, ey, 26, 8, WHITE)
        cv.ellipse(ex + 16, ey + 3, 20, 7, WHITE)
    cx, cy = x + w // 2, y + h // 2 + 6
    cv.ellipse(cx, cy, 96, 13, WHITE)
    cv.polygon([(cx - 96, cy - 4), (cx + 96, cy - 4), (cx + 108, cy + 2),
                (cx - 96, cy + 2)], WHITE)
    cv.polygon([(cx - 30, cy - 12), (cx + 30, cy - 12), (cx + 52, cy - 2),
                (cx - 8, cy - 2)], WHITE)
    cv.polygon([(cx + 78, cy - 20), (cx + 96, cy - 20), (cx + 100, cy - 2),
                (cx + 82, cy - 2)], WHITE)
    cv.fill_rect(cx - 70, cy - 9, 120, 3, (178, 34, 34))
    for wx in range(cx - 62, cx + 58, 16):
        cv.fill_rect(wx, cy - 6, 8, 4, NAVY)


def draw_sensex(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (31, 36, 48))
    for gy in range(y + 10, y + h - 8, 14):
        cv.hline(x + 8, gy, w - 16, (58, 62, 78), 1)
    pts = [(x + 14, y + 14), (x + 62, y + 26), (x + 110, y + 20),
           (x + 158, y + 38), (x + 206, y + 34), (x + 254, y + 52),
           (x + w - 16, y + h - 16)]
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                (232, 60, 60), 3)
    ex, ey = pts[-1]
    cv.polygon([(ex - 12, ey - 12), (ex + 2, ey - 2), (ex - 12, ey + 4)],
               (232, 60, 60))
    for i, bh in enumerate([18, 26, 16, 30, 22, 34]):
        bx0 = x + 22 + i * 44
        cv.fill_rect(bx0, y + h - 12 - bh, 22, bh, (31, 107, 58)
                     if i % 2 == 0 else (178, 34, 34))


def draw_book(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (232, 201, 122))
    cv.circle(x + w // 2, y + 14, 8, GOLD)
    for a in range(8):
        rad = math.radians(a * 45)
        cv.line(x + w // 2, y + 14,
                x + w // 2 + int(13 * math.cos(rad)),
                y + 14 + int(13 * math.sin(rad)), GOLD, 2)
    bx, by = x + w // 2, y + h - 12
    cv.polygon([(bx - 96, by - 30), (bx, by - 20), (bx, by + 10),
                (bx - 96, by)], WHITE)
    cv.polygon([(bx + 96, by - 30), (bx, by - 20), (bx, by + 10),
                (bx + 96, by)], WHITE)
    cv.line(bx, by - 20, bx, by + 10, LIGHTGREY, 2)
    for i in range(3):
        cv.line(bx - 84, by - 23 + i * 8, bx - 14, by - 15 + i * 8, GREY, 1)
        cv.line(bx + 14, by - 15 + i * 8, bx + 84, by - 23 + i * 8, GREY, 1)
    cv.polygon([(bx + 108, by - 30), (bx + 118, by - 20), (bx + 96, by - 2),
                (bx + 88, by - 10)], (178, 34, 34))


def draw_podium(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, NAVY)
    for i in range(4):
        c = (178, 34, 34) if i % 2 == 0 else WHITE
        cv.fill_rect(x + 12, y + 10 + i * 8, 74, 8, c)
    cv.fill_rect(x + 12, y + 10, 30, 18, (0, 74, 173))
    for sy in range(4):
        for sx in range(5):
            cv.set(x + 16 + sx * 5, y + 13 + sy * 4, WHITE)
    px = x + w // 2
    cv.polygon([(px - 52, y + h - 8), (px - 44, y + 30),
                (px + 44, y + 30), (px + 52, y + h - 8)], (120, 72, 32))
    cv.fill_rect(px - 44, y + 26, 88, 5, (90, 54, 24))
    cv.line(px - 58, y + 26, px - 46, y + 22, (200, 200, 200), 2)
    cv.circle(px - 46, y + 20, 6, (200, 200, 200))
    cv.fill_rect(px + 30, y + 8, 26, 8, (201, 162, 39))
    cv.line(px + 43, y + 16, px + 58, y + 30, (201, 162, 39), 3)


def draw_map(cv, x, y, w, h, pins, dots):
    cv.fill_rect(x, y, w, h, MAPSEA)
    land = [
        [(10, 32), (62, 18), (112, 26), (120, 44), (102, 58), (82, 74),
         (62, 70), (42, 60), (22, 48), (8, 40)],
        [(84, 84), (106, 82), (118, 96), (110, 118), (98, 126), (88, 104),
         (80, 92)],
        [(230, 28), (254, 22), (266, 32), (260, 44), (242, 46), (230, 40)],
        [(230, 58), (260, 54), (274, 66), (268, 92), (252, 104), (238, 88),
         (228, 72)],
        [(270, 26), (332, 16), (402, 22), (432, 40), (422, 60), (392, 72),
         (362, 66), (332, 58), (302, 52), (278, 44)],
    ]
    for poly in land:
        cv.polygon([(x + px, y + py) for px, py in poly], MAPLAND)
    cv.ellipse(x + 128, y + 16, 12, 6, MAPLAND)
    cv.ellipse(x + 392, y + 100, 16, 8, MAPLAND)
    cv.ellipse(x + 224, y + 30, 6, 4, MAPLAND)
    for fx, fy, num in pins:
        px = x + int(fx * w)
        py = y + int(fy * h)
        cv.circle(px, py, 9, RED)
        cv.circle(px, py, 9, WHITE, fill=False)
        draw_text(cv, px, py - 5, str(num), 1.5, WHITE, align="center")
    for fx, fy in dots:
        cv.circle(x + int(fx * w), y + int(fy * h), 3, INK)

# ---------------------------------------------------------------- layout
def story_cell(cv, cx, cy, num, draw_fn, headline, subtext, place, section):
    draw_fn(cv, cx, cy, 328, 48)
    cv.fill_rect(cx, cy + 48, 328, 15, RED)
    draw_text(cv, cx + 5, cy + 51, "%d - %s - %s" % (num, place, section),
              1.5, WHITE)
    hy = cy + 66
    hh = draw_para(cv, cx, hy, headline, 2, INK, 328, leading=16)
    draw_para(cv, cx, hy + hh + 2, subtext, 1.5, (60, 58, 48), 328,
              leading=12)
    cv.rect(cx - 1, cy - 1, 330, 126, LIGHTGREY, 1)


def build():
    cv = Canvas(W, H, PAPER)
    cv.rect(8, 8, 1008, 1008, INK, 3)

    # ---- masthead (smaller than the Buffett headline, per brief)
    draw_text(cv, W // 2, 16, "THE WORLD TODAY", 5, INK, align="center")
    draw_text(cv, W // 2, 56, "THURSDAY, 3 DECEMBER 2026", 2.5, RED,
              align="center")
    cv.hline(16, 80, 992, INK, 3)

    # ---- lead story: Buffett, the BIGGEST headline in the image
    draw_buffett(cv, 16, 88, 296, 156)
    draw_text(cv, 328, 92, "OBITUARY - BUSINESS - 1930-2026", 2, RED)
    draw_para(cv, 328, 112, "BUFFETT, ORACLE OF OMAHA, DIES AT 96",
              6, INK, 664, leading=48)
    draw_para(cv, 328, 214,
              "BERKSHIRE HATHAWAY SAYS THE 96-YEAR-OLD INVESTOR DIED "
              "PEACEFULLY. TRIBUTES POUR IN WORLDWIDE.",
              2, (60, 58, 48), 664, leading=18)
    cv.hline(16, 256, 992, INK, 3)

    # ---- stats strip
    stats = [
        ("96", "BUFFETT'S AGE"),
        ("93", "CAINE'S AGE"),
        ("850", "INDIA SEATS"),
        ("419-4", "HOUSE VOTE"),
        ("$96", "BRENT CRUDE"),
        ("15", "KIM'S YEARS AWAY"),
    ]
    for i, (num, label) in enumerate(stats):
        cx = 100 + i * 168
        draw_text(cv, cx, 262, num, 4, RED, align="center")
        draw_text(cv, cx, 292, label, 1.5, GREY, align="center")
    cv.hline(16, 310, 992, INK, 3)

    # ---- grid: 12 numbered stories, 4 rows x 3 cols
    stories = [
        (2, draw_cinema, "MICHAEL CAINE DIES AT 93",
         "OSCAR WINNER, STAR OF ALFIE AND THE DARK KNIGHT, DIES AT HOME.",
         "LONDON", "CULTURE"),
        (3, draw_kim, "KIM IN BEIJING FOR FIRST STATE VISIT",
         "NORTH KOREA'S LEADER MEETS XI; FIRST STATE VISIT IN 15 YEARS.",
         "BEIJING", "ASIA"),
        (4, draw_india, "INDIA VOTES ON BIGGER PARLIAMENT",
         "LOK SABHA PASSES BILL, 363 VOTES; HOUSE GROWS TO 850 SEATS.",
         "NEW DELHI", "INDIA"),
        (5, draw_epstein, "CONGRESS FORCES EPSTEIN FILES OPEN",
         "HOUSE VOTES 419-4, SENATE UNANIMOUS; BILL GOES TO TRUMP.",
         "WASHINGTON", "USA"),
        (6, draw_un, "UN: ISRAEL WAR CRIMES IN LEBANON",
         "UN REPORT FINDS REASONABLE GROUNDS; CRIMES AGAINST HUMANITY CITED.",
         "BEIRUT", "MIDDLE EAST"),
        (7, draw_boat, "224 DEAD AS MIGRANT BOAT SINKS",
         "SENEGAL BOAT CAPSIZES OFF MAURITANIA; 171 OF 395 ABOARD SURVIVE.",
         "NOUAKCHOTT", "AFRICA"),
        (8, draw_oil, "OIL TOPS $96 AS TANKERS HIT MINES",
         "TWO MORE TANKERS STRUCK IN THE STRAIT OF HORMUZ; BRENT JUMPS.",
         "HORMUZ", "MARKETS"),
        (9, draw_cricket, "INDIA-NZ TEST ENDS IN A DRAW",
         "RAIN ENDS FINAL DAY; SERIES 0-0, KL RAHUL PLAYER OF THE SERIES.",
         "INDIA", "SPORT"),
        (10, draw_plane, "TATA BETS BIG ON AIR INDIA",
         "TATA SONS APPROVES RS 11,500 CRORE AFTER A RS 22,238 CRORE LOSS.",
         "MUMBAI", "BUSINESS"),
        (11, draw_sensex, "SENSEX FALLS 852 AS STOCKS SLIDE",
         "BENCHMARK DROPS TO 83,630 FOR A SECOND STRAIGHT DAY.",
         "MUMBAI", "MARKETS"),
        (12, draw_book, "WORD OF THE YEAR IS 'SLOPAGANDA'",
         "OXFORD PICKS 'SLOPAGANDA' AMID THE SPREAD OF AI-GENERATED PROPAGANDA.",
         "OXFORD", "CULTURE"),
        (13, draw_podium, "SCHUMER SURVIVES LEADERSHIP FIGHT",
         "DEMOCRATS REELECT SCHUMER AS SENATE MAJORITY LEADER.",
         "WASHINGTON", "USA"),
    ]
    rows = (316, 444, 572, 700)
    cols = (16, 350, 684)
    for i, (num, fn, head, sub, place, section) in enumerate(stories):
        story_cell(cv, cols[i % 3], rows[i // 3], num, fn, head, sub,
                   place, section)
    cv.hline(16, 830, 992, INK, 3)

    # ---- map + briefs
    draw_text(cv, 16, 836, "WHERE IT HAPPENED", 2, INK)
    pins = [(0.20, 0.42, 1), (0.47, 0.28, 2), (0.83, 0.38, 3),
            (0.74, 0.55, 4), (0.27, 0.48, 5), (0.56, 0.48, 6),
            (0.45, 0.62, 7), (0.60, 0.55, 8), (0.75, 0.62, 9),
            (0.69, 0.72, 10), (0.73, 0.80, 11), (0.45, 0.24, 12),
            (0.29, 0.40, 13)]
    dots = [(0.55, 0.55), (0.22, 0.32), (0.16, 0.48), (0.29, 0.44),
            (0.20, 0.75), (0.49, 0.30), (0.23, 0.62), (0.58, 0.50)]
    draw_map(cv, 16, 854, 470, 96, pins, dots)
    draw_text(cv, 16, 952, "NUMBERED PIN: STORIES 1-13 - DOT: BRIEFS 14-21",
              1.5, GREY)
    cv.fill_rect(498, 836, 494, 16, INK)
    draw_text(cv, 503, 839, "ALSO ON THURSDAY 3 DECEMBER - MORE STORIES",
              1.5, WHITE)
    briefs = [
        "14 EISENKOT NEARS ISRAEL COALITION GOVERNMENT",
        "15 CANADA HIT BY SUSPECTED AI CYBERATTACK",
        "16 LA WARNS OF LIFE-THREATENING FLASH FLOODS",
        "17 JUDGE OKS EPSTEIN ESTATE $35M SETTLEMENT",
        "18 PERU CANDIDATE BELAUNDE SHOT, SURVIVES",
        "19 20,000 GERMAN ARMY BULLETS STOLEN",
        "20 US LAWMAKERS TO FORCE VENEZUELA WAR VOTE",
        "21 ISRAELI FORCES KILL 2 TEENAGERS IN W. BANK",
    ]
    for i, b in enumerate(briefs):
        draw_text(cv, 498, 856 + i * 12, b, 1.5, INK)

    # ---- date check
    cv.rect(16, 962, 992, 36, RED, 2)
    draw_text(cv, 24, 970, "DATE CHECK", 2, RED)
    draw_para(cv, 150, 968,
              "LEFT OUT: ALEUTIAN QUAKE 29 NOV; MEXICO QUAKE 30 NOV; "
              "MYANMAR BUS 29 NOV; MESSI OUT 27 NOV; OPENAI SUIT 27 NOV; "
              "TRUMP THREAT 2 DEC. NOT 3 DEC NEWS.",
              1.5, INK, 850, leading=12)

    # ---- footer
    draw_text(cv, W // 2, 1002,
              "REPORTED 3 DEC 2026 - SOURCES: REUTERS, AP, BBC, CNN, WSJ, "
              "OHCHR, USGS", 1.5, GREY, align="center")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
