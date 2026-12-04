#!/usr/bin/env python3
"""Render a one-image summary of world news for 4 December 2026.

Pure Python standard library. The glyph atlas in fonts.dat was baked locally
from Noto Sans; this program only blends those alpha masks onto a canvas and
writes a deterministic 1024x1024 PNG to /output/entry.png.
"""

import base64
import binascii
import json
import math
import os
import struct
import zlib

W = H = 1024

INK = (24, 28, 38)
PAPER = (247, 242, 231)
CARD = (255, 253, 248)
MUTED = (92, 96, 104)
LINE = (216, 208, 192)
RED = (190, 44, 40)
TEAL = (0, 112, 112)
BLUE = (35, 82, 160)
GOLD = (184, 118, 16)
PLUM = (112, 58, 128)
GREEN = (44, 116, 64)
RUST = (176, 74, 28)
SLATE = (62, 76, 96)


def load_fonts():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "fonts.dat"), "rb") as fh:
        raw = json.loads(zlib.decompress(fh.read()).decode("utf-8"))
    fonts = {}
    for name, spec in raw.items():
        glyphs = {}
        for ch, g in spec["glyphs"].items():
            alpha = zlib.decompress(base64.b85decode(g[5].encode("ascii"))) if g[5] else b""
            glyphs[ch] = (g[0], g[1], g[2], g[3], g[4], alpha)
        fonts[name] = (spec["ascent"], spec["descent"], glyphs)
    return fonts


FONTS = load_fonts()
PIX = bytearray(W * H * 3)


def blend(x, y, colour, alpha):
    if 0 <= x < W and 0 <= y < H and alpha:
        i = (y * W + x) * 3
        inv = 255 - alpha
        PIX[i] = (colour[0] * alpha + PIX[i] * inv) // 255
        PIX[i + 1] = (colour[1] * alpha + PIX[i + 1] * inv) // 255
        PIX[i + 2] = (colour[2] * alpha + PIX[i + 2] * inv) // 255


def rect(x, y, w, h, colour):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    row = bytes(colour) * max(0, x1 - x0)
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        PIX[i:i + len(row)] = row


def frame(x, y, w, h, colour, thick=2):
    rect(x, y, w, thick, colour)
    rect(x, y + h - thick, w, thick, colour)
    rect(x, y, thick, h, colour)
    rect(x + w - thick, y, thick, h, colour)


def disc(cx, cy, r, colour):
    for yy in range(cy - r, cy + r + 1):
        span = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
        rect(cx - span, yy, 2 * span + 1, 1, colour)


def ring(cx, cy, r, colour, thick=3):
    for yy in range(cy - r - thick, cy + r + thick + 1):
        for xx in range(cx - r - thick, cx + r + thick + 1):
            d = math.hypot(xx - cx, yy - cy)
            if abs(d - r) <= thick / 2:
                blend(xx, yy, colour, 255)


def line(x0, y0, x1, y1, colour, thick=3):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = max(1, thick // 2)
    for s in range(steps + 1):
        x = round(x0 + (x1 - x0) * s / steps)
        y = round(y0 + (y1 - y0) * s / steps)
        disc(x, y, r, colour)


def polygon(points, colour):
    ys = [p[1] for p in points]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            rect(round(a), yy, max(1, round(b - a)), 1, colour)


def text_width(s, font):
    glyphs = FONTS[font][2]
    return sum(glyphs.get(ch, glyphs["?"])[0] for ch in s)


def draw_text(x, y, s, font, colour):
    """Draw with y as the baseline; returns the end x."""
    ascent, _, glyphs = FONTS[font]
    cx = x
    for ch in s:
        adv, ox, oy, gw, gh, alpha = glyphs.get(ch, glyphs["?"])
        for row in range(gh):
            base = row * gw
            for col in range(gw):
                a = alpha[base + col]
                if a:
                    blend(cx + ox + col, y - ascent + oy + row, colour, a)
        cx += adv
    return cx


def wrap(s, font, max_w):
    lines, cur = [], ""
    for word in s.split():
        trial = word if not cur else cur + " " + word
        if text_width(trial, font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(x, y, s, font, colour, max_w, leading):
    for ln in wrap(s, font, max_w):
        draw_text(x, y, ln, font, colour)
        y += leading
    return y


def icon_atom(cx, cy, colour):
    disc(cx, cy, 5, colour)
    for ang in (0, 60, 120):
        pts = []
        for t in range(0, 360, 6):
            a = math.radians(t)
            ex, ey = 26 * math.cos(a), 10 * math.sin(a)
            r = math.radians(ang)
            pts.append((cx + ex * math.cos(r) - ey * math.sin(r),
                        cy + ex * math.sin(r) + ey * math.cos(r)))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            line(round(x0), round(y0), round(x1), round(y1), colour, 3)


def icon_waves(cx, cy, colour):
    for k, yy in enumerate((cy - 14, cy, cy + 14)):
        pts = [(cx - 28 + i, yy + round(6 * math.sin(i / 7 + k))) for i in range(57)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            line(x0, y0, x1, y1, colour, 4)


def icon_shield(cx, cy, colour):
    polygon([(cx, cy - 28), (cx + 24, cy - 18), (cx + 24, cy + 8),
             (cx, cy + 30), (cx - 24, cy + 8), (cx - 24, cy - 18)], colour)
    line(cx - 11, cy + 1, cx - 3, cy + 10, CARD, 5)
    line(cx - 3, cy + 10, cx + 13, cy - 12, CARD, 5)


def icon_train(cx, cy, colour):
    rect(cx - 26, cy - 20, 52, 34, colour)
    rect(cx - 19, cy - 13, 15, 13, CARD)
    rect(cx + 4, cy - 13, 15, 13, CARD)
    disc(cx - 15, cy + 20, 6, colour)
    disc(cx + 15, cy + 20, 6, colour)
    line(cx - 30, cy + 29, cx + 30, cy + 29, colour, 4)


def icon_flame(cx, cy, colour):
    polygon([(cx, cy - 30), (cx + 18, cy - 4), (cx + 14, cy + 20),
             (cx, cy + 29), (cx - 14, cy + 20), (cx - 18, cy - 4)], colour)
    polygon([(cx, cy - 8), (cx + 9, cy + 8), (cx, cy + 22), (cx - 9, cy + 8)], GOLD)


def icon_chip(cx, cy, colour):
    rect(cx - 20, cy - 20, 40, 40, colour)
    rect(cx - 10, cy - 10, 20, 20, CARD)
    for off in (-14, 0, 14):
        line(cx + off, cy - 30, cx + off, cy - 20, colour, 4)
        line(cx + off, cy + 20, cx + off, cy + 30, colour, 4)
        line(cx - 30, cy + off, cx - 20, cy + off, colour, 4)
        line(cx + 20, cy + off, cx + 30, cy + off, colour, 4)


def icon_chart(cx, cy, colour):
    line(cx - 28, cy + 24, cx + 28, cy + 24, colour, 4)
    for i, hgt in enumerate((16, 26, 38, 50)):
        rect(cx - 24 + i * 14, cy + 24 - hgt, 9, hgt, colour)


def icon_sun(cx, cy, colour):
    disc(cx, cy, 15, colour)
    for deg in range(0, 360, 45):
        a = math.radians(deg)
        line(round(cx + 21 * math.cos(a)), round(cy + 21 * math.sin(a)),
             round(cx + 30 * math.cos(a)), round(cy + 30 * math.sin(a)), colour, 4)


def card(x, y, w, h, accent, kicker, headline, body, icon, head_font="b32"):
    rect(x, y, w, h, CARD)
    frame(x, y, w, h, LINE, 2)
    rect(x, y, w, 7, accent)
    pad = 20
    draw_text(x + pad, y + 32, kicker, "b20", accent)
    icon(x + w - 46, y + 42, accent)
    yy = draw_wrapped(x + pad, y + 66, headline, head_font, INK,
                      w - 2 * pad - 58, 33)
    draw_wrapped(x + pad, yy + 8, body, "r19", (52, 56, 64),
                 w - 2 * pad, 23)


def header():
    rect(0, 0, W, 132, INK)
    rect(0, 132, W, 8, RED)
    draw_text(36, 62, "THE WORLD IN ONE DAY", "b58", (255, 252, 244))
    draw_text(38, 104, "FRIDAY · 4 DECEMBER 2026", "b25", (244, 197, 120))
    draw_text(700, 104, "8 verified stories", "r19", (214, 219, 228))
    ring(952, 58, 34, (244, 197, 120), 3)
    line(918, 58, 986, 58, (244, 197, 120), 2)
    for t in range(0, 360, 3):
        a = math.radians(t)
        blend(round(952 + 17 * math.cos(a)), round(58 + 34 * math.sin(a)),
              (244, 197, 120), 255)


def footer():
    y = 884
    rect(28, y, 968, 112, INK)
    rect(28, y, 8, 112, GOLD)
    draw_text(52, y + 34, "ALSO ON THE WIRES", "b20", (244, 197, 120))
    draw_wrapped(52, y + 64,
                 "NSA and Big Tech urge a faster move to post-quantum encryption "
                 "after AI discoveries; officials assess no immediate, widespread "
                 "threat.  Reuters · 2–4 Dec",
                 "r19", (240, 242, 246), 900, 25)


def build():
    rect(0, 0, W, H, PAPER)
    header()
    rows = [
        (RED, "RUSSIA · REUTERS · 4 DEC", "Five dead at Sarov nuclear centre",
         "Fire in a non-fissile area killed five staff; radiation stayed "
         "normal, officials said.", icon_atom),
        (TEAL, "GAZA · UN NEWS/AP · 4 DEC", "Floods swamp tent camps",
         "1.4m people in tents/shelters; storms hit 2,800+ shelters. UN "
         "urges aid access.", icon_waves),
        (BLUE, "UKRAINE · EU COMMISSION · 4 DEC", "EU sends €1.79bn for air defence",
         "Funds drones, ammunition and SAMP/T systems after Kyiv mall "
         "strike killed four.", icon_shield),
        (PLUM, "CHINA/N. KOREA · REUTERS · 4 DEC", "Kim ends first state visit to China",
         "Returned home after 1–3 Dec trip; Pyongyang said ties reached "
         "a “new stage”.", icon_train),
        (RUST, "INDONESIA · REUTERS · 4 DEC", "At least 62 killed in Papua riots",
         "Police toll for unrest since Tuesday amid independence "
         "tensions.", icon_flame),
        (SLATE, "AI CHIPS · REUTERS · 3–4 DEC", "Senators grill Nvidia chief Huang",
         "Huang said chip computers were smuggled to China; no knowing "
         "sales to diverters.", icon_chip),
        (GREEN, "ECONOMY · OECD/REUTERS · 4 DEC", "World growth lifted to 3.2%",
         "2026 forecast raised from 2.9% despite energy shock; 3.3% "
         "seen in 2027–28.", icon_chart),
        (GOLD, "CLIMATE · WMO · 3–4 DEC", "Record El Niño runs into 2027",
         "Near-100% odds through Mar 2027; Pacific averages +3.6°C "
         "Dec–Feb.", icon_sun),
    ]
    for i, (accent, kicker, headline, body, icon) in enumerate(rows):
        x = 28 + (i % 2) * 492
        y = 156 + (i // 2) * 182
        card(x, y, 476, 170, accent, kicker, headline, body, icon)
    footer()


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for yy in range(H):
        raw.append(0)
        raw += PIX[yy * stride:(yy + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    build()
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as fh:
        fh.write(png_bytes())


if __name__ == "__main__":
    main()
