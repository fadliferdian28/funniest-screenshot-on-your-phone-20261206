#!/usr/bin/env python3
"""Funniest Screenshot On Your Phone — make.fun entry.

Draws a phone lock screen having a worse day than its owner: a notification
avalanche (snoozed alarm, 47 unread messages from Mom, a $0.42 bank balance,
a full storage warning and a 2% battery) and writes it as entry.png.

Pure Python standard library only: no Pillow, no network, no files read from
outside this repository. The output is fully deterministic — two runs produce
byte-identical PNGs.
"""

import os
import struct
import sys
import zlib

WIDTH = 768
HEIGHT = 1024
MAX_BYTES = 1048576


# ---------------------------------------------------------------------------
# Minimal PNG writer (RGB, 8 bit, filter 0 per scanline)
# ---------------------------------------------------------------------------

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, width, height, pixels):
    """pixels: list of rows, each a bytes object of width*3 RGB bytes."""
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + row for row in pixels)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(raw, 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ---------------------------------------------------------------------------
# Canvas: a flat RGB bytearray with simple shape primitives
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height, top, bottom):
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 3)
        for y in range(height):
            t = y / max(1, height - 1)
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            row_bytes = bytes((r, g, b)) * width
            self.buf[y * width * 3:(y + 1) * width * 3] = row_bytes

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(colour)

    def blend(self, x, y, colour, alpha):
        """Blend colour over the pixel with alpha in 0..255."""
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for c in range(3):
                old = self.buf[i + c]
                self.buf[i + c] = (colour[c] * alpha + old * (255 - alpha)) // 255

    def rect(self, x0, y0, x1, y1, colour, alpha=255):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w, x1)
        y1 = min(self.h, y1)
        for y in range(y0, y1):
            for x in range(x0, x1):
                if alpha == 255:
                    self.set(x, y, colour)
                else:
                    self.blend(x, y, colour, alpha)

    def disc(self, cx, cy, r, colour, alpha=255):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r:
                    if alpha == 255:
                        self.set(x, y, colour)
                    else:
                        self.blend(x, y, colour, alpha)

    def rounded_rect(self, x0, y0, x1, y1, r, colour, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, colour, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, colour, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, colour, alpha)

    def rows(self):
        return [bytes(self.buf[y * self.w * 3:(y + 1) * self.w * 3])
                for y in range(self.h)]


# ---------------------------------------------------------------------------
# Bitmap font: 5x7 glyphs, hand-drawn. '#' is ink, '.' is empty.
# Uppercase, digits and punctuation first; lowercase follows below.
# ---------------------------------------------------------------------------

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
    "0": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ".": (".....", ".....", ".....", ".....", ".....", "01100", "01100"),
    ",": (".....", ".....", ".....", ".....", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", ".....", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", ".....", "00100"),
    ":": (".....", "01100", "01100", ".....", "01100", "01100", "....."),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "'": ("00100", "00100", "01000", ".....", ".....", ".....", "....."),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "-": (".....", ".....", ".....", "01110", ".....", ".....", "....."),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
}

# Lowercase letters sit on a 5-row x-height with descenders on g, j, p, q, y.
FONT.update({
    "a": (".....", ".....", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": (".....", ".....", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": (".....", ".....", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": (".....", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": (".....", "00100", ".....", "01100", "00100", "00100", "01110"),
    "j": (".....", "00010", ".....", "00110", "00010", "00010", "10010"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": (".....", ".....", "11010", "10101", "10101", "10101", "10101"),
    "n": (".....", ".....", "11110", "10001", "10001", "10001", "10001"),
    "o": (".....", ".....", "01110", "10001", "10001", "10001", "01110"),
    "p": (".....", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": (".....", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": (".....", ".....", "10110", "11001", "10000", "10000", "10000"),
    "s": (".....", ".....", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    "u": (".....", ".....", "10001", "10001", "10001", "10011", "01101"),
    "v": (".....", ".....", "10001", "10001", "10001", "01010", "00100"),
    "w": (".....", ".....", "10001", "10101", "10101", "10101", "01010"),
    "x": (".....", ".....", "10001", "01010", "00100", "01010", "10001"),
    "y": (".....", ".....", "10001", "10001", "01011", "00110", "00100"),
    "z": (".....", ".....", "11111", "00010", "00100", "01000", "11111"),
})


def text_width(text, scale):
    """Pixel width of text at the given scale (6 px advance per glyph)."""
    return len(text) * 6 * scale


def draw_text(canvas, x, y, text, colour, scale=3, alpha=255):
    """Draw text with the bitmap font; returns the x just past the text."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, cell in enumerate(row):
                if cell == "1":
                    canvas.rect(cx + col_i * scale, y + row_i * scale,
                                cx + (col_i + 1) * scale,
                                y + (row_i + 1) * scale, colour, alpha)
        cx += 6 * scale
    return cx


def draw_text_centred(canvas, cx, y, text, colour, scale=3, alpha=255):
    draw_text(canvas, cx - text_width(text, scale) // 2, y, text, colour,
              scale, alpha)


def wrap_lines(text, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    lines = []
    for chunk in text.split("\n"):
        words = chunk.split(" ")
        line = ""
        for word in words:
            trial = (line + " " + word).strip()
            if len(trial) <= max_chars:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------

WHITE = (255, 255, 255)
SOFT_WHITE = (235, 238, 245)
DIM = (158, 168, 186)
FAINT = (110, 120, 140)
CARD = (28, 35, 54)
CARD_EDGE = (58, 68, 92)
RED = (235, 70, 70)
GREEN = (52, 199, 123)
BLUE = (76, 141, 255)
AMBER = (245, 178, 66)
TEAL = (45, 190, 190)


# ---------------------------------------------------------------------------
# The lock screen itself
# ---------------------------------------------------------------------------

def paint_status_bar(pic):
    """Time at top left; signal, wifi and a nearly dead battery at right."""
    draw_text(pic, 36, 22, "06:00", WHITE, scale=3)
    # Four signal bars, climbing left to right.
    bar_x = WIDTH - 190
    for step, tall in enumerate((8, 12, 16, 20)):
        pic.rect(bar_x + step * 9, 40 - tall, bar_x + step * 9 + 6, 40, WHITE)
    # Wi-Fi: three shrinking bars plus a dot, like a tiny fan.
    wifi_x = WIDTH - 140
    for step, wide in enumerate((26, 18, 10)):
        left = wifi_x + (26 - wide) // 2
        pic.rect(left, 24 + step * 6, left + wide, 28 + step * 6, WHITE)
    pic.disc(wifi_x + 13, 44, 3, WHITE)
    # Battery shell, nearly empty, with a red sliver and a nub.
    pic.rect(WIDTH - 96, 22, WIDTH - 40, 42, WHITE)
    pic.rect(WIDTH - 94, 24, WIDTH - 42, 40, (5, 7, 15))
    pic.rect(WIDTH - 94, 24, WIDTH - 92, 40, RED)
    pic.rect(WIDTH - 38, 28, WIDTH - 34, 36, WHITE)
    # No "2%" label here: the red sliver says it, and the Battery card below
    # spells it out. A label would collide with the wifi mark.


def paint_card(pic, top, tint, mark, title, stamp, body, big=False):
    """One notification card; returns the y coordinate just under it."""
    tall = 34 + len(body) * 24 + 16
    pic.rounded_rect(28, top, WIDTH - 28, top + tall, 18, CARD, alpha=232)
    # App tile: a rounded square with a single letter on it.
    pic.rounded_rect(48, top + 22, 48 + 56, top + 22 + 56, 14, tint)
    draw_text_centred(pic, 48 + 28, top + 36, mark, WHITE, scale=4)
    # Small grey header: which app, and how long ago.
    draw_text(pic, 124, top + 16, title, DIM, scale=2)
    stamp_x = WIDTH - 48 - text_width(stamp, 2)
    draw_text(pic, stamp_x, top + 16, stamp, FAINT, scale=2)
    # The message itself, large white text; the best joke gets the big size.
    size = 4 if big else 3
    line_y = top + 44
    for sentence in body:
        draw_text(pic, 124, line_y, sentence, WHITE, scale=size)
        line_y += 7 * size + 6
    return top + tall


def compose_screen():
    """Lay out the whole lock screen and hand back the finished canvas."""
    pic = Canvas(WIDTH, HEIGHT, (16, 22, 48), (4, 6, 14))
    # A faint glow behind the clock, as if the wallpaper had one dim light.
    pic.disc(WIDTH // 2, 170, 150, (28, 38, 72))
    pic.disc(WIDTH // 2, 170, 105, (36, 48, 88))

    paint_status_bar(pic)

    # Oversized clock, date underneath.
    draw_text_centred(pic, WIDTH // 2, 78, "06:00", SOFT_WHITE, scale=11)
    draw_text_centred(pic, WIDTH // 2, 178, "Sunday, 6 December",
                      SOFT_WHITE, scale=3)

    # The avalanche: five notifications, each one worse than the last.
    gap = 14
    y = 236
    y = paint_card(pic, y, BLUE, "A", "Clock", "now",
                   ["Alarm snoozed 14 times.",
                    "Next alarm: never. Good luck."]) + gap
    y = paint_card(pic, y, GREEN, "M", "Mom - 47 unread", "now",
                   ["where are you. call me.",
                    "WHY IS YOUR PHONE OFF"]) + gap
    y = paint_card(pic, y, AMBER, "$", "Bank", "2m ago",
                   ["Balance: $0.42.",
                    "Yes, forty-two cents."],
                   big=True) + gap
    y = paint_card(pic, y, TEAL, "S", "Settings", "5m ago",
                   ["Storage almost full.",
                    "Delete something. Please."]) + gap
    y = paint_card(pic, y, RED, "!", "Battery", "1m ago",
                   ["Battery 2%.",
                    "Your phone is giving up first."]) + gap

    # Bottom hint and the little home bar.
    draw_text_centred(pic, WIDTH // 2, HEIGHT - 78, "Swipe up to open",
                      FAINT, scale=2)
    pic.rounded_rect(WIDTH // 2 - 70, HEIGHT - 36, WIDTH // 2 + 70,
                     HEIGHT - 28, 4, (200, 205, 215))
    return pic


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    pic = compose_screen()
    size = write_png(path, WIDTH, HEIGHT, pic.rows())
    print("wrote %s (%dx%d, %d bytes)" % (path, WIDTH, HEIGHT, size))
    if size > MAX_BYTES:
        print("error: entry.png exceeds 1 MiB", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

