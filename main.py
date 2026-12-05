#!/usr/bin/env python3
"""Saturday 5 December 2026 - world news in one image (news-image-20261205 v7).

Pure Python 3.13 stdlib only. No PIL, no font files, no network, no file reads.
Renders 1024x1024 PNG: a hand-built single-stroke proportional vector font
(glyphs as polylines on a 0..12 grid, variable advance widths), drawn at 2x
supersample and box-downsampled to 1024 for smooth edges. Fully deterministic:
same bytes on every run. Writes only to MAKEFUN_OUTPUT_DIR (or /output).
"""
import math
import os
import struct
import zlib

# ---------------------------------------------------------------- font table
# Format per glyph: "advance|stroke1;stroke2" ; stroke = "x,y x,y ..." points,
# y up from the baseline (cap height 12, x-height 8, descender -3).
_RAW = {
    "A": "8|0,0 4,12 8,0;2,4.5 6,4.5",
    "B": "8|0,0 0,12 5,12 7,10 7,7 5,5;5,5 7,3 7,1 5,0 0,0",
    "C": "8|7,11 5,12 2,12 0,10 0,2 2,0 5,0 7,1",
    "D": "8|0,0 0,12 5,12 7,10 7,2 5,0 0,0",
    "E": "7|6,12 0,12 0,0 6,0;0,6 5,6",
    "F": "7|0,0 0,12 6,12;0,6 5,6",
    "G": "8|7,11 5,12 2,12 0,10 0,2 2,0 5,0 7,2 7,5 4,5",
    "H": "8|0,0 0,12;8,0 8,12;0,6 8,6",
    "I": "4|2,0 2,12;0,12 4,12;0,0 4,0",
    "J": "6|5,12 5,1 4,0 2,0 1,1 1,3",
    "K": "8|0,0 0,12;7,12 1,6;2,5 7,0",
    "L": "7|0,12 0,0 6,0",
    "M": "9|0,0 0,12 4.5,5 9,12 9,0",
    "N": "8|0,0 0,12 8,0 8,12",
    "O": "8|2,12 5,12 7,10 7,2 5,0 2,0 0,2 0,10 2,12",
    "P": "8|0,0 0,12 5,12 7,10 7,7 5,5 0,5",
    "Q": "8|2,12 5,12 7,10 7,2 5,0 2,0 0,2 0,10 2,12;5,1 8,-1",
    "R": "8|0,0 0,12 5,12 7,10 7,7 5,5 0,5;2,5 7,0",
    "S": "8|7,11 5,12 2,12 0,10 0,7 2,6 6,6 7,5 7,2 5,0 2,0 0,1",
    "T": "8|0,12 8,12;4,12 4,0",
    "U": "8|0,12 0,2 2,0 6,0 8,2 8,12",
    "V": "8|0,12 4,0 8,12",
    "W": "9|0,12 2,0 4.5,7 7,0 9,12",
    "X": "8|0,12 8,0;8,12 0,0",
    "Y": "8|0,12 4,6 8,12;4,6 4,0",
    "Z": "8|0,12 8,12 0,0 8,0",
    "a": "7|0,2 0,6 2,8 4,8 6,6 6,1 4,0 2,0 0,2;6,8 6,0",
    "b": "7|0,0 0,12;0,2 2,0 4,0 6,2 6,6 4,8 2,8 0,6",
    "c": "6|6,7 4,8 2,8 0,6 0,2 2,0 4,0 6,1",
    "d": "7|6,0 6,12;6,2 4,0 2,0 0,2 0,6 2,8 4,8 6,6",
    "e": "6|6,1 6,2 4,0 2,0 0,2 0,6 2,8 4,8 6,6;0,4 5,4",
    "f": "5|1,10 2,12 4,12 4,0;0,8 4,8",
    "g": "7|6,6 6,2 4,0 2,0 0,2 0,6 2,8 4,8 6,6;6,8 6,-2 5,-3 3,-3 1,-2 0,0",
    "h": "7|0,0 0,12;0,4 2,8 4,8 6,6 6,0",
    "i": "3|1.5,0 1.5,8;1,11 2,11",
    "j": "4|2,8 2,-2 1,-3 0,-2;1.5,11 2.5,11",
    "k": "7|0,0 0,12;6,8 1,3;2,2 6,0",
    "l": "3|1.5,0 1.5,12",
    "m": "9|0,0 0,8 2,8 3.5,6 3.5,0;3.5,6 5,8 7,8 8.5,6 8.5,0",
    "n": "7|0,0 0,8 2,8 4,8 6,6 6,0",
    "o": "6|2,8 4,8 6,6 6,2 4,0 2,0 0,2 0,6 2,8",
    "p": "7|0,-3 0,8;0,2 2,0 4,0 6,2 6,6 4,8 2,8 0,6",
    "q": "7|6,-3 6,8;6,2 4,0 2,0 0,2 0,6 2,8 4,8 6,6",
    "r": "5|0,0 0,8;0,5 2,8 4,8 5,7",
    "s": "6|5,7 4,8 2,8 0,6 0,5 2,4 4,4 5,3 5,1 4,0 2,0 0,1",
    "t": "4|2,12 2,0 3,0;0,8 3.5,8",
    "u": "7|0,8 0,2 2,0 4,0 6,2 6,8",
    "v": "7|0,8 3.5,0 7,8",
    "w": "9|0,8 2,0 4.5,6 7,0 9,8",
    "x": "7|0,8 6,0;6,8 0,0",
    "y": "7|0,8 3.5,0 7,8;3.5,0 6,-3",
    "z": "6|0,8 6,8 0,0 6,0",
    "0": "7|2,12 5,12 7,10 7,2 5,0 2,0 0,2 0,10 2,12",
    "1": "5|1,10 3,12 3,0;0.5,0 4.5,0",
    "2": "7|0,11 2,12 5,12 7,10 7,7 5,5 0,0 7,0",
    "3": "7|1,11 2,12 5,12 7,10 7,7 5,5;5,5 7,5 7,2 5,0 2,0 0,1",
    "4": "7|5,12 0,4 6,4;5,12 5,0",
    "5": "7|6,12 0,12 0,6 5,6 7,4 7,1 5,0 2,0 0,1",
    "6": "7|6,11 5,12 2,12 0,10 0,2 2,0 5,0 7,2 7,5 5,7 2,7 0,5",
    "7": "7|0,12 7,12 3,0",
    "8": "7|2,12 5,12 7,10 7,7 5,5 2,5 0,7 0,10 2,12;2,5 5,5 7,3 7,1 5,0 2,0 0,2 0,4 2,5",
    "9": "7|7,0 7,10 5,12 2,12 0,10 0,7 2,5 5,5 7,3;7,3 7,1 5,0 2,0 0,1",
    ".": "3|1,0",
    ",": "3|1,0 1,-2 0,-3",
    ";": "3|1,5;1,3 1,0 0,-1",
    ":": "3|1,8;1,3",
    "!": "3|1.5,12 1.5,3;1.5,0",
    "?": "6|1,10 2,12 4,12 5,10 5,8 3,6 2,5 2,3;2,0",
    "'": "3|1.5,12 1,9",
    '"': "5|0.5,12 0,9;2.5,12 2,9",
    "-": "6|0,6 6,6",
    "–": "8|0,6 8,6",
    "—": "11|0,6 10,6",
    "(": "4|3,12 1.5,10 1.5,2 3,0",
    ")": "4|0,12 1.5,10 1.5,2 0,0",
    "/": "6|1,0 5,12",
    "&": "8|6,10 5,12 3,12 1,10 1,7 3,5 6,3 6,0 4,0 2,1;0,4 7,8",
    "%": "8|1,0 6,12;0,9 2,9 2,11 0,11;4,2 6,2 6,4 4,4",
    "$": "7|3,13 3,-1;6,10 5,12 2,12 0,10 0,8 2,7 5,6 6,5 6,3 5,1 3,0 1,0 0,1",
    "#": "8|2,12 2,0;5,12 5,0;0,8 7,8;0,4 7,4",
    "@": "9|5,10 3,12 1,10 1,4 3,2 5,2 6,4 6,8 4,10 2,10 2,6 3,4 5,4 6,6",
    "+": "8|0,6 8,6;4,2 4,10",
    "×": "8|1,9 7,3;7,9 1,3",
    "°": "5|1,10 3,10 3,12 1,12",
    "·": "3|1,6",
    "=": "7|0,8 6,8;0,4 6,4",
    "_": "7|0,0 7,0",
    "*": "7|3.5,12 3.5,4;0,10 7,6;7,10 0,6",
    "<": "7|6,10 1,6 6,2",
    ">": "7|1,10 6,6 1,2",
    " ": "4|",
}


def _parse_glyphs():
    out = {}
    for ch, raw in _RAW.items():
        adv_s, strokes_s = raw.split("|", 1)
        strokes = []
        if strokes_s:
            for st in strokes_s.split(";"):
                pts = []
                for tok in st.split(" "):
                    xs, ys = tok.split(",")
                    pts.append((float(xs), float(ys)))
                strokes.append(pts)
        out[ch] = (float(adv_s), strokes)
    return out


GLYPHS = _parse_glyphs()
_FALLBACK = GLYPHS["?"]


def glyph(ch):
    return GLYPHS.get(ch, _FALLBACK)


# ---------------------------------------------------------------- canvas
W, H = 1024, 1024
SS = 2  # supersample factor
W2, H2 = W * SS, H * SS


class Canvas:
    def __init__(self):
        self.buf = bytearray(W2 * H2 * 3)

    def fill(self, color):
        self.buf[:] = bytes(color) * (W2 * H2)

    def _clip(self, x0, y0, x1, y1):
        x0 = max(0, min(W2, x0))
        y0 = max(0, min(H2, y0))
        x1 = max(0, min(W2, x1))
        y1 = max(0, min(H2, y1))
        return x0, y0, x1, y1

    def rect(self, x0, y0, x1, y1, color):
        """Fill rect, coords in 1024 space (floats ok)."""
        ax0, ay0, ax1, ay1 = self._clip(int(x0 * SS), int(y0 * SS),
                                       int(round(x1 * SS)), int(round(y1 * SS)))
        if ax1 <= ax0 or ay1 <= ay0:
            return
        row = bytes(color) * (ax1 - ax0)
        stride = W2 * 3
        for yy in range(ay0, ay1):
            off = yy * stride + ax0 * 3
            self.buf[off:off + len(row)] = row

    def hline(self, x0, x1, y, color, thick=1.0):
        self.rect(x0, y - thick / 2.0, x1, y + thick / 2.0, color)

    def vline(self, y0, y1, x, color, thick=1.0):
        self.rect(x - thick / 2.0, y0, x + thick / 2.0, y1, color)

    def stamp(self, cx, cy, color, t):
        """Filled square stamp centred at hi-res pixel (cx, cy), side t."""
        half = t // 2
        x0, y0, x1, y1 = self._clip(cx - half, cy - half,
                                   cx - half + t, cy - half + t)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        stride = W2 * 3
        for yy in range(y0, y1):
            off = yy * stride + x0 * 3
            self.buf[off:off + len(row)] = row

    def line(self, x0, y0, x1, y1, color, thick=2):
        """Thick line, coords in 1024 space."""
        ax0, ay0 = int(round(x0 * SS)), int(round(y0 * SS))
        ax1, ay1 = int(round(x1 * SS)), int(round(y1 * SS))
        dx, dy = ax1 - ax0, ay1 - ay0
        steps = max(abs(dx), abs(dy), 1)
        t = max(1, int(thick))
        for i in range(steps + 1):
            cx = ax0 + dx * i // steps
            cy = ay0 + dy * i // steps
            self.stamp(cx, cy, color, t)

    def polyline(self, pts, color, thick=2):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], color, thick)

    def circle(self, cx, cy, r, color):
        """Filled circle, coords in 1024 space."""
        acx, acy, ar = int(round(cx * SS)), int(round(cy * SS)), int(round(r * SS))
        for dy in range(-ar, ar + 1):
            dx = int(math.sqrt(max(0, ar * ar - dy * dy)))
            self.rect((acx - dx) / SS, (acy + dy) / SS,
                      (acx + dx + 1) / SS, (acy + dy + 1) / SS, color)

    def ring(self, cx, cy, r, color, thick=1.5):
        acx, acy = int(round(cx * SS)), int(round(cy * SS))
        ar, at = int(round(r * SS)), max(1, int(round(thick * SS)))
        for dy in range(-ar - at, ar + at + 1):
            half = int(math.sqrt(max(0, (ar + at) ** 2 - dy * dy)))
            inner = int(math.sqrt(max(0, (ar - at) ** 2 - dy * dy))) if abs(dy) < ar - at else 0
            self.rect((acx - half) / SS, (acy + dy) / SS,
                      (acx - inner) / SS, (acy + dy + 1) / SS, color)
            self.rect((acx + inner) / SS, (acy + dy) / SS,
                      (acx + half + 1) / SS, (acy + dy + 1) / SS, color)

    def poly(self, pts, color):
        """Scanline-filled polygon, coords in 1024 space."""
        pts2 = [(p[0] * SS, p[1] * SS) for p in pts]
        ys = [p[1] for p in pts2]
        y0, y1 = int(math.floor(min(ys))), int(math.ceil(max(ys)))
        n = len(pts2)
        for yy in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x_a, y_a = pts2[i]
                x_b, y_b = pts2[(i + 1) % n]
                if (y_a <= yy < y_b) or (y_b <= yy < y_a):
                    t = (yy - y_a) / (y_b - y_a)
                    xs.append(x_a + t * (x_b - x_a))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(xs[k] / SS, yy / SS, xs[k + 1] / SS, (yy + 1) / SS, color)


# ---------------------------------------------------------------- text
def text_width(s, size, bold=False, tracking=0.0):
    scale = size / 12.0
    w = 0.0
    for ch in s:
        adv, _ = glyph(ch)
        w += adv * scale
    if s:
        w += tracking * (len(s) - 1)
    if bold:
        w += size * 0.06
    return w


def draw_text(cv, x, y, s, size, color, bold=False, align="l", tracking=0.0):
    """Draw text; (x, y) = baseline start (or centre/right anchor)."""
    w = text_width(s, size, bold, tracking)
    if align == "c":
        x = x - w / 2.0
    elif align == "r":
        x = x - w
    scale = size / 12.0
    thick = max(2, int(round(size * SS * (0.16 if bold else 0.10))))
    cx = x
    for ch in s:
        adv, strokes = glyph(ch)
        for st in strokes:
            if len(st) == 1:
                gx, gy = st[0]
                px = int(round((cx + gx * scale) * SS))
                py = int(round((y - gy * scale) * SS))
                cv.stamp(px, py, color, thick)
            else:
                pts = [((cx + gx * scale), (y - gy * scale)) for gx, gy in st]
                cv.polyline(pts, color, thick)
        cx += adv * scale + tracking
    return w


def wrap_text(s, size, max_w, bold=False, tracking=0.0):
    words = s.split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_width(trial, size, bold, tracking) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def fit_text(cv, x, y, s, size, max_w, max_lines, color, bold=False,
             line_h=None, align="l", min_size=9.0):
    """Draw wrapped text, shrinking size until it fits max_lines. Returns lines used."""
    sz = size
    lines = wrap_text(s, sz, max_w, bold)
    while len(lines) > max_lines and sz > min_size:
        sz -= 0.5
        lines = wrap_text(s, sz, max_w, bold)
    lh = line_h if line_h is not None else sz * 1.18
    for i, ln in enumerate(lines[:max_lines]):
        draw_text(cv, x, y + i * lh, ln, sz, color, bold=bold, align=align)
    return len(lines[:max_lines]), sz


# ---------------------------------------------------------------- png out
def _chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data +
            struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))


def write_png(cv, path):
    out = bytearray(W * H * 3)
    stride = W2 * 3
    for oy in range(H):
        r0 = cv.buf[(oy * 2) * stride:(oy * 2 + 1) * stride]
        r1 = cv.buf[(oy * 2 + 1) * stride:(oy * 2 + 2) * stride]
        row = bytearray(W * 3)
        for ox in range(W):
            i = ox * 6
            row[ox * 3] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            row[ox * 3 + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            row[ox * 3 + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
        out[oy * W * 3:(oy + 1) * W * 3] = row
    raw = bytearray()
    rowlen = W * 3
    for oy in range(H):
        raw.append(0)
        raw += out[oy * rowlen:(oy + 1) * rowlen]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
           _chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + _chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)
INK = (26, 26, 26)
RED = (179, 32, 44)
NAVY = (22, 50, 79)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
MUTED = (96, 96, 96)
GREEN = (31, 122, 68)
GOLD = (201, 162, 39)
SKY = (135, 190, 220)
SAND = (232, 214, 170)
DARK = (38, 48, 64)
ORANGE = (214, 106, 32)
TEAL = (18, 120, 118)

# ---------------------------------------------------------------- card scenes
# Each scene draws >=3 pictorial elements inside (x, y, w, h) in 1024 space.


def scene_gambia(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (168, 208, 148))
    cv.circle(x + w * 0.82, y + h * 0.28, 9, (250, 204, 72))
    cv.rect(x + w * 0.14, y + h * 0.42, x + w * 0.44, y + h * 0.92, WHITE)
    cv.rect(x + w * 0.14, y + h * 0.42, x + w * 0.44, y + h * 0.52, RED)
    cv.rect(x + w * 0.24, y + h * 0.46, x + w * 0.34, y + h * 0.50, INK)
    cv.polyline([(x + w * 0.20, y + h * 0.72), (x + w * 0.26, y + h * 0.82),
                 (x + w * 0.38, y + h * 0.60)], INK, 4)
    for i, px in enumerate((0.56, 0.68, 0.80)):
        cv.circle(x + w * px, y + h * 0.86, 5, (22, 50, 79) if i != 1 else RED)
        cv.circle(x + w * px, y + h * 0.72, 4, (250, 204, 72))
    cv.rect(x, y + h * 0.92, x + w, y + h, (120, 160, 110))


def scene_ukraine(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (44, 68, 110))
    cv.rect(x, y, x + w, y + h * 0.45, (28, 44, 76))
    cv.polyline([(x + w * 0.10, y + h * 0.30), (x + w * 0.10, y + h * 0.95),
                 (x + w * 0.30, y + h * 0.55), (x + w * 0.10, y + h * 0.55),
                 (x + w * 0.30, y + h * 0.95)], WHITE, 3)
    cv.polyline([(x + w * 0.52, y + h * 0.12), (x + w * 0.44, y + h * 0.42),
                 (x + w * 0.56, y + h * 0.42), (x + w * 0.46, y + h * 0.72)],
                (250, 204, 72), 5)
    cv.rect(x + w * 0.68, y + h * 0.55, x + w * 0.92, y + h * 0.95, (250, 204, 72))
    cv.rect(x + w * 0.68, y + h * 0.55, x + w * 0.92, y + h * 0.65, INK)
    cv.circle(x + w * 0.80, y + h * 0.22, 7, (250, 204, 72))
    cv.line(x + w * 0.30, y + h * 0.30, x + w * 0.68, y + h * 0.18, WHITE, 2)


def scene_forthood(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (206, 196, 172))
    cv.poly([(x + w * 0.12, y + h * 0.34), (x + w * 0.50, y + h * 0.10),
             (x + w * 0.88, y + h * 0.34)], NAVY)
    cv.circle(x + w * 0.50, y + h * 0.24, 4, GOLD)
    for px in (0.20, 0.38, 0.56, 0.74):
        cv.rect(x + w * px, y + h * 0.36, x + w * (px + 0.07), y + h * 0.88, WHITE)
    cv.rect(x + w * 0.10, y + h * 0.88, x + w * 0.90, y + h * 0.95, NAVY)
    cv.line(x + w * 0.90, y + h * 0.10, x + w * 0.90, y + h * 0.60, INK, 3)
    cv.poly([(x + w * 0.90, y + h * 0.10), (x + w * 0.99, y + h * 0.16),
             (x + w * 0.90, y + h * 0.22)], RED)


def scene_spicejet(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, SKY)
    cv.circle(x + w * 0.18, y + h * 0.22, 8, WHITE)
    cv.circle(x + w * 0.26, y + h * 0.18, 10, WHITE)
    cv.circle(x + w * 0.80, y + h * 0.70, 7, WHITE)
    cv.poly([(x + w * 0.18, y + h * 0.55), (x + w * 0.30, y + h * 0.42),
             (x + w * 0.78, y + h * 0.42), (x + w * 0.88, y + h * 0.50),
             (x + w * 0.78, y + h * 0.58), (x + w * 0.30, y + h * 0.58)],
            (214, 60, 44))
    cv.poly([(x + w * 0.52, y + h * 0.42), (x + w * 0.58, y + h * 0.28),
             (x + w * 0.64, y + h * 0.42)], (214, 60, 44))
    cv.poly([(x + w * 0.78, y + h * 0.42), (x + w * 0.84, y + h * 0.28),
             (x + w * 0.86, y + h * 0.44)], (214, 60, 44))
    cv.rect(x, y + h * 0.82, x + w, y + h * 0.88, (90, 90, 90))
    cv.rect(x + w * 0.42, y + h * 0.60, x + w * 0.58, y + h * 0.76, RED)
    cv.line(x + w * 0.42, y + h * 0.60, x + w * 0.58, y + h * 0.76, WHITE, 4)


def scene_doha(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, SAND)
    cv.circle(x + w * 0.80, y + h * 0.24, 9, (250, 204, 72))
    cv.rect(x + w * 0.08, y + h * 0.55, x + w * 0.92, y + h * 0.95, (122, 92, 60))
    cv.poly([(x + w * 0.30, y + h * 0.55), (x + w * 0.50, y + h * 0.18),
             (x + w * 0.70, y + h * 0.55)], TEAL)
    cv.circle(x + w * 0.50, y + h * 0.52, 5, GOLD)
    cv.rect(x + w * 0.14, y + h * 0.30, x + w * 0.18, y + h * 0.95, NAVY)
    cv.rect(x + w * 0.82, y + h * 0.30, x + w * 0.86, y + h * 0.95, NAVY)
    cv.poly([(x + w * 0.14, y + h * 0.30), (x + w * 0.20, y + h * 0.36),
             (x + w * 0.14, y + h * 0.42)], RED)
    cv.poly([(x + w * 0.86, y + h * 0.30), (x + w * 0.80, y + h * 0.36),
             (x + w * 0.86, y + h * 0.42)], (31, 122, 68))
    for px in (0.30, 0.42, 0.54, 0.66):
        cv.rect(x + w * px, y + h * 0.68, x + w * (px + 0.05), y + h * 0.82, GOLD)


def scene_sydney(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (240, 170, 90))
    cv.circle(x + w * 0.78, y + h * 0.26, 11, (230, 60, 30))
    cv.poly([(x + w * 0.16, y + h * 0.92), (x + w * 0.24, y + h * 0.55),
             (x + w * 0.30, y + h * 0.72), (x + w * 0.36, y + h * 0.48),
             (x + w * 0.44, y + h * 0.92)], (214, 60, 44))
    cv.poly([(x + w * 0.24, y + h * 0.55), (x + w * 0.28, y + h * 0.40),
             (x + w * 0.32, y + h * 0.55)], (250, 204, 72))
    cv.rect(x + w * 0.58, y + h * 0.30, x + w * 0.64, y + h * 0.92, WHITE)
    cv.circle(x + w * 0.61, y + h * 0.26, 5, RED)
    cv.rect(x + w * 0.58, y + h * 0.55, x + w * 0.64, y + h * 0.60, RED)
    cv.rect(x + w * 0.58, y + h * 0.72, x + w * 0.64, y + h * 0.77, RED)
    cv.line(x + w * 0.10, y + h * 0.30, x + w * 0.40, y + h * 0.30, (230, 120, 40), 3)
    cv.line(x + w * 0.10, y + h * 0.38, x + w * 0.34, y + h * 0.38, (230, 120, 40), 3)


def scene_kzn(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (96, 116, 140))
    cv.circle(x + w * 0.30, y + h * 0.26, 12, (70, 84, 104))
    cv.circle(x + w * 0.44, y + h * 0.22, 10, (70, 84, 104))
    cv.circle(x + w * 0.58, y + h * 0.28, 11, (70, 84, 104))
    cv.polyline([(x + w * 0.72, y + h * 0.10), (x + w * 0.64, y + h * 0.38),
                 (x + w * 0.76, y + h * 0.38), (x + w * 0.66, y + h * 0.66)],
                (250, 204, 72), 5)
    for i, px in enumerate((0.20, 0.34, 0.48, 0.62)):
        cv.line(x + w * px, y + h * (0.52 + 0.04 * (i % 2)),
                x + w * (px - 0.04), y + h * 0.72, (170, 205, 230), 3)
    cv.line(x + w * 0.14, y + h * 0.92, x + w * 0.52, y + h * 0.60, (60, 44, 30), 6)
    cv.circle(x + w * 0.55, y + h * 0.58, 7, (31, 122, 68))
    cv.circle(x + w * 0.62, y + h * 0.64, 6, (31, 122, 68))


def scene_bolivia(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (196, 176, 140))
    cv.rect(x, y + h * 0.62, x + w, y + h, (90, 88, 84))
    cv.rect(x + w * 0.12, y + h * 0.40, x + w * 0.52, y + h * 0.62, (214, 60, 44))
    cv.rect(x + w * 0.52, y + h * 0.46, x + w * 0.68, y + h * 0.62, (22, 50, 79))
    cv.circle(x + w * 0.24, y + h * 0.64, 6, INK)
    cv.circle(x + w * 0.58, y + h * 0.64, 6, INK)
    cv.rect(x + w * 0.74, y + h * 0.38, x + w * 0.80, y + h * 0.62, (250, 204, 72))
    cv.rect(x + w * 0.74, y + h * 0.38, x + w * 0.80, y + h * 0.44, INK)
    cv.rect(x + w * 0.74, y + h * 0.50, x + w * 0.80, y + h * 0.56, INK)
    cv.line(x + w * 0.08, y + h * 0.72, x + w * 0.92, y + h * 0.72, WHITE, 3)
    cv.line(x + w * 0.08, y + h * 0.86, x + w * 0.92, y + h * 0.86, WHITE, 3)
    cv.circle(x + w * 0.86, y + h * 0.20, 7, (250, 204, 72))


def scene_venezuela(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (250, 204, 72))
    cv.rect(x, y + h * 0.33, x + w, y + h * 0.66, (30, 90, 180))
    cv.rect(x, y + h * 0.66, x + w, y + h, (214, 60, 44))
    cv.poly([(x + w * 0.42, y + h * 0.62), (x + w * 0.58, y + h * 0.62),
             (x + w * 0.50, y + h * 0.34)], (245, 240, 220))
    cv.circle(x + w * 0.50, y + h * 0.30, 4, GOLD)
    for i, px in enumerate((0.14, 0.26, 0.38, 0.62, 0.74, 0.86)):
        cv.circle(x + w * px, y + h * 0.86, 5, (250, 235, 210) if i % 2 else (22, 50, 79))
        cv.circle(x + w * px, y + h * 0.74, 4, (250, 235, 210) if i % 2 else (22, 50, 79))
    cv.rect(x + w * 0.08, y + h * 0.10, x + w * 0.20, y + h * 0.16, WHITE)
    cv.rect(x + w * 0.08, y + h * 0.10, x + w * 0.20, y + h * 0.13, RED)


def scene_rome(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (222, 198, 160))
    cv.circle(x + w * 0.82, y + h * 0.24, 9, (250, 204, 72))
    cv.rect(x + w * 0.10, y + h * 0.45, x + w * 0.62, y + h * 0.92, (178, 138, 92))
    for i, px in enumerate((0.16, 0.32, 0.48)):
        cv.rect(x + w * px, y + h * 0.58, x + w * (px + 0.08), y + h * 0.92, (222, 198, 160))
        cv.rect(x + w * px, y + h * 0.48, x + w * (px + 0.08), y + h * 0.52, (222, 198, 160))
    cv.rect(x + w * 0.68, y + h * 0.60, x + w * 0.94, y + h * 0.92, NAVY)
    cv.rect(x + w * 0.68, y + h * 0.60, x + w * 0.94, y + h * 0.66, WHITE)
    cv.circle(x + w * 0.81, y + h * 0.52, 5, (250, 235, 210))
    cv.line(x + w * 0.10, y + h * 0.92, x + w * 0.94, y + h * 0.92, INK, 3)


def scene_football(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (46, 148, 74))
    cv.rect(x, y, x + w, y + h * 0.18, (30, 110, 54))
    cv.line(x + w * 0.10, y + h * 0.55, x + w * 0.90, y + h * 0.55, WHITE, 3)
    cv.rect(x + w * 0.62, y + h * 0.30, x + w * 0.92, y + h * 0.92, WHITE)
    cv.rect(x + w * 0.64, y + h * 0.32, x + w * 0.90, y + h * 0.90, (46, 148, 74))
    for i in range(1, 4):
        cv.line(x + w * (0.64 + 0.065 * i), y + h * 0.32,
                x + w * (0.64 + 0.065 * i), y + h * 0.90, WHITE, 2)
        cv.line(x + w * 0.64, y + h * (0.32 + 0.145 * i),
                x + w * 0.90, y + h * (0.32 + 0.145 * i), WHITE, 2)
    cv.circle(x + w * 0.30, y + h * 0.72, 9, WHITE)
    cv.poly([(x + w * 0.27, y + h * 0.68), (x + w * 0.33, y + h * 0.68),
             (x + w * 0.30, y + h * 0.76)], INK)
    cv.circle(x + w * 0.46, y + h * 0.30, 6, (250, 204, 72))


SCENES = [scene_gambia, scene_ukraine, scene_forthood, scene_spicejet,
          scene_doha, scene_sydney, scene_kzn, scene_bolivia,
          scene_venezuela, scene_rome, scene_football]

# ---------------------------------------------------------------- world map
# Rough continent outlines in (lon, lat); equirectangular into the map box.
CONTINENTS = [
    [(-168, 66), (-150, 70), (-130, 71), (-110, 72), (-95, 80), (-80, 73),
     (-65, 62), (-55, 47), (-65, 44), (-70, 42), (-76, 36), (-81, 26),
     (-84, 30), (-90, 21), (-97, 16), (-95, 18), (-105, 20), (-112, 29),
     (-120, 34), (-125, 48), (-140, 60), (-155, 58), (-165, 60)],
    [(-79, 9), (-75, 4), (-77, -3), (-81, -6), (-75, -15), (-70, -18),
     (-65, -25), (-58, -34), (-52, -33), (-48, -28), (-41, -22), (-35, -9),
     (-40, -3), (-50, 0), (-60, 5), (-68, 11), (-72, 12)],
    [(-17, 15), (-16, 21), (-10, 31), (-6, 35), (0, 36), (10, 37),
     (20, 32), (30, 31), (32, 31), (35, 28), (39, 21), (43, 12),
     (51, 11), (48, 2), (41, -4), (40, -10), (36, -18), (33, -26),
     (28, -33), (19, -35), (16, -29), (12, -18), (9, -4), (9, 4),
     (-8, 5), (-13, 8)],
    [(-10, 36), (-9, 43), (-2, 44), (-2, 48), (0, 50), (2, 51),
     (5, 53), (8, 57), (10, 59), (12, 56), (18, 56), (21, 55),
     (24, 58), (28, 59), (30, 62), (30, 70), (25, 71), (18, 69),
     (12, 65), (5, 60), (5, 58), (-2, 57), (-5, 50), (-10, 44)],
    [(30, 70), (40, 68), (55, 69), (70, 72), (90, 75), (110, 77),
     (130, 72), (150, 71), (170, 67), (162, 60), (158, 53), (142, 50),
     (135, 43), (127, 40), (122, 38), (120, 32), (110, 20), (106, 10),
     (100, 7), (97, 15), (91, 22), (86, 20), (80, 15), (77, 8),
     (73, 16), (68, 23), (61, 25), (57, 26), (52, 28), (48, 30),
     (44, 29), (40, 36), (36, 36), (30, 36), (28, 41), (27, 45),
     (28, 55), (30, 62)],
    [(113, -22), (114, -30), (115, -35), (124, -33), (130, -32),
     (136, -35), (140, -38), (146, -39), (150, -37), (153, -32),
     (150, -22), (146, -19), (142, -11), (137, -12), (132, -12),
     (126, -14), (122, -17), (118, -20)],
]

PINS = [
    (-16.6, 13.4), (31.0, 49.0), (-97.8, 31.1), (78.0, 21.0),
    (51.5, 25.3), (151.2, -33.9), (31.0, -29.0), (-64.0, -17.0),
    (-66.0, 6.5), (12.5, 41.9), (2.0, 48.5),
]


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, (214, 231, 240))
    lon0, lon1, lat0, lat1 = -180.0, 195.0, 78.0, -60.0

    def proj(lon, lat):
        px = x + (lon - lon0) / (lon1 - lon0) * w
        py = y + (lat0 - lat) / (lat0 - lat1) * h
        return (px, py)

    for lon in (-120, -60, 0, 60, 120, 180):
        px, _ = proj(lon, 0)
        cv.vline(y, y + h, px, (255, 255, 255), 1.0)
    for lat in (60, 30, 0, -30):
        _, py = proj(0, lat)
        cv.hline(x, x + w, py, (255, 255, 255), 1.0)
    for cont in CONTINENTS:
        cv.poly([proj(lon, lat) for lon, lat in cont], (96, 138, 104))
    for i, (lon, lat) in enumerate(PINS, 1):
        px, py = proj(lon, lat)
        cv.circle(px, py, 8.5, RED)
        cv.ring(px, py, 8.5, WHITE, 1.2)
        draw_text(cv, px, py + 3.2, str(i), 9, WHITE, bold=True, align="c")

# ---------------------------------------------------------------- content
CHIP_COLORS = {"TODAY": RED, "OFFICIAL": NAVY, "CONFIRMED": GREEN}

CARDS = [
    {"num": 1, "kicker": "GAMBIA · ELECTION",
     "headline": "Gambians vote as Barrow seeks a third term",
     "body": "Over 1.1 million voters pick from seven candidates, led by President "
             "Adama Barrow, UDP veteran Ousainou Darboe and Talib Bensouda.",
     "why": "Only vote since Yahya Jammeh's 2017 ouster, testing West African "
            "term-limit norms.",
     "sources": "IEC · ECOWAS · Al Jazeera", "chip": "TODAY"},
    {"num": 2, "kicker": "UKRAINE · ENERGY & WAR",
     "headline": "Ukraine enforces all-day power cuts after grid strikes",
     "body": "Ukrenergo runs all-day hourly outages, while Rosatom floats a 5 Dec "
             "truce to fix Zaporizhzhia NPP's 330 kV line after its 28th blackout.",
     "why": "Winter strain deepens as nuclear cooling safety relies on emergency diesels.",
     "sources": "Ukrenergo · IAEA · ISW", "chip": "OFFICIAL"},
    {"num": 3, "kicker": "UNITED STATES · JUSTICE",
     "headline": "Fort Hood set for first military execution since 1961",
     "body": "The Supreme Court denied a final stay Friday; ex-Maj. Nidal Hasan "
             "faces a firing squad at 1 p.m. CST for the 2009 shooting that killed 13.",
     "why": "First US military execution in 65 years and first military firing squad since WWII.",
     "sources": "SCOTUS · Guardian · AP", "chip": "OFFICIAL"},
    {"num": 4, "kicker": "INDIA · AVIATION",
     "headline": "SpiceJet halts scheduled flights for six days",
     "body": "Cash-strapped carrier suspends commercial schedules 5-10 Dec amid "
             "soaring jet-fuel costs and lease pressures; charters run.",
     "why": "Six-day halt strands peak-season flyers and tests India's aviation rescue options.",
     "sources": "The Hindu · India Today", "chip": "OFFICIAL"},
    {"num": 5, "kicker": "QATAR · DIPLOMACY",
     "headline": "24th Doha Forum opens on 'Global Trust'",
     "body": "UN chief Guterres, World Bank head Banga, German President Steinmeier "
             "and Gulf leaders open two days of talks.",
     "why": "Two days of talks test whether global institutions can rebuild trust.",
     "sources": "Doha Forum · Gulf Times", "chip": "OFFICIAL"},
    {"num": 6, "kicker": "AUSTRALIA · WEATHER",
     "headline": "Total fire bans grip Sydney in 40°C heat",
     "body": "Dry north-westerlies and El Nino heat keep Greater Sydney, Blue "
             "Mountains and NSW under extreme fire alerts.",
     "why": "Extreme heat and wind put Australia's east coast on its highest fire footing.",
     "sources": "BoM · RFS · Guardian", "chip": "OFFICIAL"},
    {"num": 7, "kicker": "S. AFRICA · WEATHER",
     "headline": "Gales and hail batter KwaZulu-Natal coast",
     "body": "Severe Saturday storms fell trees, ripped roofs and collapsed walls "
             "along the KZN coastline after SAWS alerts.",
     "why": "Storms show how fast summer weather turns destructive on the coast.",
     "sources": "SAWS · SABC · Citizen", "chip": "CONFIRMED"},
    {"num": 8, "kicker": "BOLIVIA · UNREST",
     "headline": "Diesel-subsidy strike hits day six nationwide",
     "body": "Transport unions keep highway blockades in Santa Cruz and Potosi after "
             "talks with President Paz's government broke down.",
     "why": "Fuel-subsidy anger keeps Bolivia's highways blocked into a second week.",
     "sources": "Infobae · ANF · AA", "chip": "CONFIRMED"},
    {"num": 9, "kicker": "VENEZUELA · POLITICS",
     "headline": "Gonzalez & Machado rally at Coromoto",
     "body": "Days after returning from exile in Spain, Edmundo Gonzalez joins Maria "
             "Corina Machado at Guanare's patron-saint rally.",
     "why": "Exile's return rallies the opposition around its patron saint.",
     "sources": "El Pais · MercoPress", "chip": "TODAY"},
    {"num": 10, "kicker": "ITALY · EUROPE",
     "headline": "Meloni gives keynote at Rome Atreju rally",
     "body": "Italian PM addresses Circus Maximus at 18:00 CET with Marine Le Pen "
             "and Spain's Abascal ahead of her US visit.",
     "why": "Meloni rallies Europe's right before flying to Washington.",
     "sources": "Atreju · Guardian", "chip": "TODAY"},
    {"num": 11, "kicker": "EUROPE · FOOTBALL",
     "headline": "16 UEFA sides play 2027 WWC deciders",
     "body": "Round 2 second legs, incl. Ukraine-England and Finland-Italy, settle "
             "Europe's final direct Brazil 2027 berths.",
     "why": "Europe's last direct World Cup tickets are decided tonight.",
     "sources": "UEFA · FIFA", "chip": "TODAY"},
]

NUMBERS = [
    ("1.1M+", "Gambia voters · 7 on ballot"),
    ("28th", "Zaporizhzhia NPP blackout"),
    ("65 yrs", "since last US military execution"),
    ("6 days", "SpiceJet flight halt"),
    ("24th", "Doha Forum opens"),
    ("40°C", "NSW heatwave & Sydney fire bans"),
]

TIMELINE = [
    ("00:00", "SpiceJet halt & Ukraine power cuts"),
    ("08:00", "Gambia polls open"),
    ("12:30", "Chelsea-Liverpool"),
    ("14:00", "Abu Dhabi F1 Quali"),
    ("17:00", "Gambia polls close"),
    ("19:00", "Fort Hood 1 p.m. CT"),
]

PIN_KEY = [
    "Gambia — election", "Ukraine — power cuts", "Fort Hood — execution",
    "India — SpiceJet halt", "Doha — Forum", "Sydney — heatwave",
    "KZN — storms", "Bolivia — strike", "Venezuela — rally",
    "Rome — Atreju", "Europe — WWC qualifiers",
]

ALSO_ON = [
    ("India security", "Modi & Shah lead 61st DGP-IGP police summit at Tirupati (PIB)"),
    ("UAE diplomacy", "Greek PM Mitsotakis opens Gulf tour in Abu Dhabi with MBZ (To Vima)"),
    ("US space", "SpaceX targets Falcon 9 NROL-132 launch from Vandenberg (SpaceX)"),
    ("UAE F1", "Abu Dhabi qualifying sets Round 23 grid; Antonelli champ (F1)"),
    ("Japan judo", "Tokyo Grand Slam enters two days of IJF World Tour bouts (IJF)"),
    ("Jamaica CONCACAF", "Jamaica faces Canada in Houston final; US-Mexico 3rd (CONCACAF)"),
    ("UK football", "Chelsea host Liverpool at Stamford Bridge 12:30 GMT (EPL)"),
    ("Africa CAF", "Orlando Pirates host RS Berkane in CAF Champions League (CAF)"),
    ("US NBA", "NBA Cup quarterfinals: Grizzlies-Blazers (NBA)"),
    ("US college football", "Title Saturday: Georgia-Texas (SEC); Indiana-UCLA (Big Ten) (NCAA)"),
    ("Chess", "Geneva title match rests; Sindarov leads Gukesh 5.5-3.5 (FIDE)"),
    ("NZ", "FENZ warns of fire risk as east hits 32°C amid west gales (1News)"),
    ("UN civil", "International Volunteer Day closes UN Year of Volunteers (UNV)"),
    ("Faith", "First day of Hanukkah; second-night candles at dusk (Calendar)"),
    ("Thailand", "National Day & Father's Day honours late King Bhumibol (Official)"),
    ("US markets", "Bitcoin low $48,900, first sub-$50k since Aug 2024 (Market data)"),
]

DAY_NUMBERS = [
    ("$48,900", "Bitcoin low, first sub-$50k since Aug 2024"),
    ("500", "Gaza peace force troops, 60-day mission"),
    ("22,500", "Gaza tents flooded by storm"),
    ("62", "dead in Papua unrest"),
    ("41°C", "Marble Bar forecast high"),
    ("65 yrs", "since last US military execution"),
]

DATE_CHECK = ("DATE CHECK — NOT 5 DECEMBER, SO LEFT OUT: Cuba leaflet plane (4 Dec) · "
              "Billie Holiday pardon (4 Dec) · Lebanon grenade attack (4 Dec) · Sarov nuclear "
              "blast, 5 dead (3 Dec) · India 6.8% hole (4 Dec) · Estonia border shut (1 Dec) · "
              "US payrolls -6k & Bolton 6-mo sentence (4 Dec) · US F-16 Hormuz crash & Mercosur "
              "chaos (4 Dec) · Kuno cheetah cubs & Kim return (4 Dec) · Gaza floods & Nepal "
              "3.915 toll (3 Dec) · Nobel prizes (10 Dec)")
LEGEND = ("CHIPS: CONFIRMED = 2+ outlets · OFFICIAL = court / agency / data · "
          "TODAY = scheduled 5 Dec · All stories dated 5 Dec 2026 unless noted.")


# ---------------------------------------------------------------- layout
def draw_card(cv, x, y, w, h, card):
    cv.rect(x, y, x + w, y + h, CARD)
    cv.rect(x, y, x + w, y + 1.0, (205, 200, 188))
    cv.rect(x, y + h - 1.0, x + w, y + h, (205, 200, 188))
    cv.rect(x, y, x + 1.0, y + h, (205, 200, 188))
    cv.rect(x + w - 1.0, y, x + w, y + h, (205, 200, 188))
    SCENES[card["num"] - 1](cv, x + 1, y + 1, w - 2, 42)
    cv.circle(x + 14, y + 14, 9.5, RED)
    cv.ring(x + 14, y + 14, 9.5, WHITE, 1.0)
    draw_text(cv, x + 14, y + 17.5, str(card["num"]), 10, WHITE, bold=True, align="c")
    chip = card["chip"]
    cw = text_width(chip, 7.5, bold=True) + 10
    cv.rect(x + w - 10 - cw, y + 5, x + w - 10, y + 16, CHIP_COLORS[chip])
    draw_text(cv, x + w - 10 - cw / 2, y + 14, chip, 7.5, WHITE, bold=True,
              align="c")
    draw_text(cv, x + 8, y + 54, card["kicker"], 8.5, RED, bold=True, tracking=0.7)
    fit_text(cv, x + 8, y + 68, card["headline"], 13, w - 16, 2, INK,
             bold=True, line_h=14.5)
    fit_text(cv, x + 8, y + 95, card["body"], 9, w - 16, 3, (62, 62, 62),
             line_h=10.5)
    fit_text(cv, x + 8, y + 127, "WHY IT MATTERS: " + card["why"], 8.5, w - 16, 2,
             (150, 32, 40), line_h=9.5)
    draw_text(cv, x + 8, y + h - 4, card["sources"], 8, MUTED)


def draw_map_panel(cv, x, y, w, h):
    cv.rect(x, y, x + w, y + h, CARD)
    cv.rect(x, y, x + w, y + 1.0, (205, 200, 188))
    cv.rect(x, y + h - 1.0, x + w, y + h, (205, 200, 188))
    draw_text(cv, x + 8, y + 16, "WHERE IT HAPPENED", 12, INK, bold=True, tracking=0.8)
    draw_map(cv, x + 6, y + 24, 470, h - 32)
    kx = x + 492
    draw_text(cv, kx, y + 16, "PIN KEY", 10, RED, bold=True, tracking=1.0)
    for i, label in enumerate(PIN_KEY, 1):
        col = 0 if i <= 6 else 1
        row = (i - 1) if i <= 6 else (i - 7)
        px = kx + col * 258
        py = y + 44 + row * 17
        cv.circle(px + 7, py - 3, 7, RED)
        draw_text(cv, px + 7, py - 0.2, str(i), 8, WHITE, bold=True, align="c")
        draw_text(cv, px + 18, py, label, 9.5, INK)


def build():
    cv = Canvas()
    cv.fill(PAPER)

    # ---- masthead
    draw_text(cv, 10, 18, "THE WORLD IN ONE DAY", 10, RED, bold=True, tracking=1.6)
    draw_text(cv, 1014, 18, "SATURDAY EDITION · No. 340", 10, MUTED, align="r")
    draw_text(cv, 10, 62, "Saturday 5 December 2026", 40, INK, bold=True)
    cv.rect(10, 68, 1014, 69.2, RED)
    cv.rect(10, 72, 1014, 88, RED)
    draw_text(cv, 512, 85, "27 SOURCED STORIES · 6 CONTINENTS · ALL 5 DEC 2026 · UTC",
              12, WHITE, bold=True, align="c")

    # ---- numbers strip
    cv.hline(10, 1014, 92, (205, 200, 188), 1.0)
    cell_w = 1004.0 / 6.0
    for i, (num, label) in enumerate(NUMBERS):
        cx = 10 + i * cell_w
        if i:
            cv.vline(92, 146, cx, (205, 200, 188), 1.0)
        draw_text(cv, cx + 8, 118, num, 20, NAVY, bold=True)
        lab_lines = wrap_text(label, 8.5, cell_w - 16)
        for j, ln in enumerate(lab_lines[:2]):
            draw_text(cv, cx + 8, 131 + j * 10, ln, 8.5, MUTED)
    cv.hline(10, 1014, 148, (205, 200, 188), 1.0)

    # ---- timeline
    draw_text(cv, 10, 168, "SATURDAY", 10, NAVY, bold=True)
    draw_text(cv, 10, 180, "IN UTC", 10, NAVY, bold=True)
    tx0, tx1, ty = 170.0, 990.0, 172.0
    cv.hline(tx0, tx1, ty, (180, 175, 162), 2.0)
    for i, (tm, desc) in enumerate(TIMELINE):
        px = tx0 + i * (tx1 - tx0) / 5.0
        cv.circle(px, ty, 4.5, RED)
        draw_text(cv, px, 164, tm, 10, RED, bold=True, align="c")
        if i == 0:
            fit_text(cv, px - 70, 186, desc, 8, 150, 1, INK, align="l",
                     min_size=7.0)
        elif i == len(TIMELINE) - 1:
            fit_text(cv, 1014, 186, desc, 8, 150, 1, INK, align="r",
                     min_size=7.0)
        else:
            fit_text(cv, px, 186, desc, 8, 160, 1, INK, align="c", min_size=7.0)
    cv.hline(10, 1014, 194, (205, 200, 188), 1.0)

    # ---- 11 cards: rows of 4, 4, 3
    gap = 8.0
    cw4 = (1004.0 - 3 * gap) / 4.0
    cw3 = (1004.0 - 2 * gap) / 3.0
    cy = 198.0
    for r in range(3):
        if r < 2:
            for c in range(4):
                card = CARDS[r * 4 + c]
                draw_card(cv, 10 + c * (cw4 + gap), cy, cw4, 152, card)
        else:
            for c in range(3):
                card = CARDS[8 + c]
                draw_card(cv, 10 + c * (cw3 + gap), cy, cw3, 152, card)
        cy += 154.0

    # ---- map panel
    draw_map_panel(cv, 10, 658, 1004, 142)

    # ---- also on
    draw_text(cv, 10, 818, "ALSO ON SATURDAY 5 DECEMBER — 16 MORE", 12, INK,
              bold=True, tracking=0.8)
    cv.rect(10, 822, 1014, 823.2, RED)
    for i, (tag, item) in enumerate(ALSO_ON):
        col = 0 if i < 8 else 1
        row = i if i < 8 else i - 8
        ix = 10 + col * 506
        iy = 838 + row * 13.5
        cv.rect(ix, iy - 6, ix + 5, iy - 1, RED)
        draw_text(cv, ix + 10, iy, tag + " — ", 9.5, RED, bold=True)
        tw = text_width(tag + " — ", 9.5, bold=True)
        fit_text(cv, ix + 10 + tw, iy, item, 9.5, 496 - 10 - tw, 1, INK, min_size=8.0)

    # ---- day in numbers
    cv.rect(10, 934, 1014, 970, NAVY)
    for i, (num, label) in enumerate(DAY_NUMBERS):
        cx = 10 + i * (1004.0 / 6.0)
        if i:
            cv.vline(938, 966, cx, (120, 140, 165), 1.0)
        draw_text(cv, cx + 8, 950, num, 12, (250, 204, 72), bold=True)
        fit_text(cv, cx + 8, 962, label, 7.5, 1004.0 / 6.0 - 14, 1, WHITE,
                 min_size=6.5)

    # ---- footer: date check + legend
    fit_text(cv, 10, 986, DATE_CHECK, 8.5, 1004, 2, INK, line_h=10.5)
    draw_text(cv, 10, 1011, LEGEND, 8.5, MUTED)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
