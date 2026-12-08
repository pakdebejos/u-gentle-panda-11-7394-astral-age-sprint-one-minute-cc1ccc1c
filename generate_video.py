#!/usr/bin/env python3
"""Astral Age Sprint - "One Minute of Star Magic".

Generates the entry video end to end: every frame is drawn with Pillow,
the soundtrack is synthesized with numpy, ffmpeg assembles video.mp4
(H.264 + AAC, 1080x1920, 60 s) and the keyframes.jpg sheet is built with
the exact commands printed in the competition brief.

Original everything: the hooded traveller, the sigil ring, the crystal
valley, the star whale and the chrome lotus are drawn from primitives in
this file. No footage, art, music or characters from anywhere else.
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 24
DUR = 60.0
FRAMES = int(FPS * DUR)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

rng = np.random.RandomState(20261208)

# ---------------------------------------------------------------- stars
N_STARS = 260
STAR_X = rng.rand(N_STARS) * W
STAR_Y = rng.rand(N_STARS) ** 1.6 * H * 0.82
STAR_R = rng.rand(N_STARS) * 1.9 + 0.6
STAR_P = rng.rand(N_STARS) * math.tau

# ------------------------------------------------------------- particles
N_MOTE = 70
MOTE_X = rng.rand(N_MOTE) * W
MOTE_Y = rng.rand(N_MOTE) * H
MOTE_S = rng.rand(N_MOTE) * 26 + 14
MOTE_R = rng.rand(N_MOTE) * 2.6 + 1.2


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def vgrad(top, mid, bot):
    """Vertical 3-stop gradient as an RGB image (numpy)."""
    y = np.linspace(0, 1, H)[:, None]
    top_a = np.array(top, float)
    mid_a = np.array(mid, float)
    bot_a = np.array(bot, float)
    upper = y < 0.55
    t_up = np.clip(y / 0.55, 0, 1)
    t_dn = np.clip((y - 0.55) / 0.45, 0, 1)
    img = np.where(upper, top_a * (1 - t_up) + mid_a * t_up,
                   mid_a * (1 - t_dn) + bot_a * t_dn)
    img = np.repeat(img[:, None, :], W, axis=1)
    return Image.fromarray(img.astype(np.uint8), "RGB")


def nebula_sprite(size, color):
    """Soft radial blob sprite in the given colour."""
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (size / 2)
    a = np.clip(1 - d, 0, 1) ** 2.2
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = (a * 150).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


NEB_PINK = nebula_sprite(560, (255, 92, 168))
NEB_TEAL = nebula_sprite(520, (64, 224, 208))
NEB_GOLD = nebula_sprite(460, (255, 196, 86))
NEB_VIOLET = nebula_sprite(640, (138, 92, 255))


def paste_nebula(img, sprite, x, y, alpha=1.0):
    if alpha < 1.0:
        s = sprite.copy()
        a = s.split()[3].point(lambda v: int(v * alpha))
        s.putalpha(a)
    else:
        s = sprite
    img.paste(s, (int(x), int(y)), s)


def draw_stars(d, t, strength=1.0):
    for i in range(N_STARS):
        tw = 0.55 + 0.45 * math.sin(t * 1.7 + STAR_P[i])
        b = int(255 * tw * strength)
        if b < 30:
            continue
        x, y, r = STAR_X[i], STAR_Y[i], STAR_R[i]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 30)))
        if r > 2.1 and tw > 0.9:
            d.line([x - r * 3, y, x + r * 3, y], fill=(b // 2, b // 2, b // 2))
            d.line([x, y - r * 3, x, y + r * 3], fill=(b // 2, b // 2, b // 2))


def draw_motes(d, t):
    for i in range(N_MOTE):
        y = (MOTE_Y[i] - t * MOTE_S[i]) % H
        x = MOTE_X[i] + math.sin(t * 0.6 + i) * 14
        r = MOTE_R[i]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 236, 190))


def glow_disc(size, color, power=2.0, peak=255):
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (size / 2)
    a = np.clip(1 - d, 0, 1) ** power
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = (a * peak).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


GLOW_GOLD = glow_disc(300, (255, 205, 110))
GLOW_CYAN = glow_disc(260, (140, 240, 255))
GLOW_PINK = glow_disc(280, (255, 150, 220))


def paste_glow(img, sprite, cx, cy, scale=1.0):
    s = sprite
    if scale != 1.0:
        ns = max(8, int(sprite.width * scale))
        s = sprite.resize((ns, ns), Image.BILINEAR)
    img.paste(s, (int(cx - s.width / 2), int(cy - s.height / 2)), s)


# -------------------------------------------------------------- traveller
def traveller(d, cx, base_y, scale, staff_up=False, orb=False,
              body=(16, 12, 34), rim=(150, 120, 255)):
    """The hooded traveller: cloak, hood, staff. Drawn from polygons."""
    s = scale
    top = base_y - 300 * s
    # cloak: a tapered bell from shoulders to the ground
    cloak = [(cx - 26 * s, top + 92 * s), (cx + 26 * s, top + 92 * s),
             (cx + 74 * s, base_y), (cx - 74 * s, base_y)]
    d.polygon(cloak, fill=body)
    # rim light down the right edge of the cloak
    d.line([(cx + 26 * s, top + 92 * s), (cx + 74 * s, base_y)],
           fill=rim, width=max(2, int(4 * s)))
    # shoulders
    d.ellipse([cx - 40 * s, top + 66 * s, cx + 40 * s, top + 122 * s], fill=body)
    # hood: outer hood and the dark face hollow inside it
    d.ellipse([cx - 34 * s, top, cx + 34 * s, top + 84 * s], fill=body)
    d.ellipse([cx - 21 * s, top + 22 * s, cx + 21 * s, top + 74 * s],
              fill=(4, 3, 10))
    d.arc([cx - 34 * s, top, cx + 34 * s, top + 84 * s], 300, 60,
          fill=rim, width=max(2, int(3 * s)))
    # a small bright star-pin on the chest
    px, py = cx, top + 128 * s
    d.polygon([(px, py - 9 * s), (px + 3 * s, py - 3 * s), (px + 9 * s, py),
               (px + 3 * s, py + 3 * s), (px, py + 9 * s),
               (px - 3 * s, py + 3 * s), (px - 9 * s, py),
               (px - 3 * s, py - 3 * s)], fill=(255, 230, 160))
    # staff: planted at the right side, or raised toward the sky
    if staff_up:
        x0, y0 = cx + 30 * s, top + 120 * s
        x1, y1 = cx + 96 * s, top - 60 * s
    else:
        x0, y0 = cx + 52 * s, top + 130 * s
        x1, y1 = cx + 66 * s, base_y - 6 * s
    d.line([x0, y0, x1, y1], fill=(96, 74, 140), width=max(2, int(5 * s)))
    tipx, tipy = (x1, y1 - 8 * s) if staff_up else (x0, y0 - 66 * s)
    d.ellipse([tipx - 8 * s, tipy - 8 * s, tipx + 8 * s, tipy + 8 * s],
              fill=(255, 226, 150))
    if orb:
        # both hands forward holding a glowing crystal orb
        oy = top + 168 * s
        d.polygon([(cx - 34 * s, oy + 26 * s), (cx + 34 * s, oy + 26 * s),
                   (cx + 18 * s, oy + 52 * s), (cx - 18 * s, oy + 52 * s)],
                  fill=body)
        d.polygon([(cx, oy - 26 * s), (cx + 20 * s, oy), (cx, oy + 26 * s),
                   (cx - 20 * s, oy)], fill=(190, 245, 255))
        d.polygon([(cx, oy - 26 * s), (cx + 20 * s, oy), (cx, oy + 4 * s)],
                  fill=(255, 255, 255))


def sigil_ring(d, cx, cy, r, rot, color=(255, 214, 130), width=5,
               inner=True):
    """A glowing magic circle: outer ring, rune ticks, inner triangle."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)
    r2 = r * 0.86
    d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=color,
              width=max(2, width - 2))
    for k in range(24):
        a = rot + k * math.tau / 24
        x0, y0 = cx + math.cos(a) * r * 0.90, cy + math.sin(a) * r * 0.90
        x1, y1 = cx + math.cos(a) * r * 0.97, cy + math.sin(a) * r * 0.97
        d.line([x0, y0, x1, y1], fill=color, width=max(2, width - 1))
        if k % 3 == 0:
            gx, gy = cx + math.cos(a) * r * 0.72, cy + math.sin(a) * r * 0.72
            gr = r * 0.045
            d.polygon([(gx, gy - gr), (gx + gr, gy), (gx, gy + gr),
                       (gx - gr, gy)], outline=color, width=2)
    if inner:
        pts = []
        for k in range(3):
            a = rot * 0.7 - math.pi / 2 + k * math.tau / 3
            pts.append((cx + math.cos(a) * r * 0.58,
                        cy + math.sin(a) * r * 0.58))
        d.polygon(pts, outline=color, width=max(2, width - 2))
        pts2 = []
        for k in range(3):
            a = -rot * 0.7 + math.pi / 2 + k * math.tau / 3
            pts2.append((cx + math.cos(a) * r * 0.58,
                         cy + math.sin(a) * r * 0.58))
        d.polygon(pts2, outline=color, width=max(2, width - 2))


def crystal(d, cx, base_y, hgt, wid, hue=(150, 235, 255)):
    """A faceted crystal shard standing on the ground."""
    top = base_y - hgt
    d.polygon([(cx - wid, base_y), (cx, top), (cx + wid, base_y)],
              fill=mix(hue, (10, 8, 30), 0.35))
    d.polygon([(cx, top), (cx + wid, base_y), (cx, base_y)],
              fill=mix(hue, (10, 8, 30), 0.62))
    d.polygon([(cx, top), (cx - wid * 0.4, base_y), (cx, base_y)],
              fill=mix(hue, (255, 255, 255), 0.25))
    d.line([(cx, top), (cx, base_y)], fill=(255, 255, 255),
           width=max(2, int(wid * 0.10)))


def pyramid(d, cx, base_y, hgt, wid, face=(58, 44, 96), edge=(210, 190, 255)):
    d.polygon([(cx - wid, base_y), (cx, base_y - hgt), (cx + wid, base_y)],
              fill=face)
    d.polygon([(cx, base_y - hgt), (cx + wid, base_y), (cx, base_y)],
              fill=mix(face, (0, 0, 0), 0.35))
    d.line([(cx - wid, base_y), (cx, base_y - hgt), (cx + wid, base_y)],
           fill=edge, width=3)
    d.line([(cx, base_y - hgt), (cx, base_y)], fill=edge, width=2)


def horizon(img, y, color=(255, 170, 220)):
    d = ImageDraw.Draw(img, "RGBA")
    for i, a in enumerate((26, 52, 96)):
        d.line([0, y - i * 3, W, y - i * 3], fill=color + (a,), width=3)
    return d


# ----------------------------------------------------------------- scenes
def scene_base(top, mid, bot, t, star_strength=1.0):
    img = vgrad(top, mid, bot)
    d = ImageDraw.Draw(img, "RGBA")
    draw_stars(d, t, star_strength)
    return img


def scene1(t):
    """0-8s ARRIVAL: the traveller under a rising sigil ring."""
    lt = t / 8.0
    img = scene_base((26, 10, 54), (96, 32, 110), (30, 12, 44), t)
    paste_nebula(img, NEB_PINK, -120 + lt * 30, 120)
    paste_nebula(img, NEB_VIOLET, 300, 560 - lt * 40)
    paste_nebula(img, NEB_TEAL, 420, 60)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    ring_y = lerp(880, 560, min(1, lt * 1.25))
    sigil_ring(gd, W / 2, ring_y, 250, t * 0.12)
    img.paste(Image.alpha_composite(img.convert("RGBA"),
                                    glow.filter(ImageFilter.GaussianBlur(6))
                                    ).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    sigil_ring(d, W / 2, ring_y, 250, t * 0.12)
    paste_glow(img, GLOW_GOLD, W / 2, ring_y, 1.5)
    d = ImageDraw.Draw(img, "RGBA")
    horizon(img, 1080)
    d.ellipse([-200, 1080, W + 200, 1420], fill=(10, 6, 24))
    traveller(d, W / 2, 1120, 1.15)
    draw_motes(d, t)
    return img


def scene2(t):
    """8-16s CRYSTAL VALLEY: pyramids, crystals, the traveller walks."""
    lt = (t - 8) / 8.0
    img = scene_base((8, 26, 54), (24, 92, 108), (16, 14, 40), t)
    paste_nebula(img, NEB_TEAL, -80, 90)
    paste_nebula(img, NEB_PINK, 330, 420)
    d = ImageDraw.Draw(img, "RGBA")
    pyramid(d, 150, 900, 300, 190)
    pyramid(d, 560, 920, 380, 240)
    pyramid(d, 370, 880, 200, 130, face=(44, 60, 92))
    horizon(img, 940, (140, 240, 255))
    d.ellipse([-200, 940, W + 200, 1420], fill=(8, 10, 26))
    crystal(d, 96, 1080, 300, 52)
    crystal(d, 150, 1120, 190, 34, hue=(255, 170, 225))
    crystal(d, 620, 1100, 340, 58)
    crystal(d, 566, 1150, 210, 36, hue=(190, 255, 210))
    crystal(d, 300, 1180, 120, 22)
    wx = lerp(250, 460, lt)
    bob = abs(math.sin(t * 5.2)) * 7
    traveller(d, wx, 1115 - bob, 0.92)
    paste_glow(img, GLOW_CYAN, 620, 1100 - 340, 0.8)
    paste_glow(img, GLOW_PINK, 96, 1080 - 300, 0.7)
    d = ImageDraw.Draw(img, "RGBA")
    draw_motes(d, t)
    return img


def scene3(t):
    """16-24s THE GATE: the traveller raises the staff, the circle blooms."""
    lt = (t - 16) / 8.0
    img = scene_base((30, 8, 60), (110, 24, 96), (24, 10, 40), t)
    paste_nebula(img, NEB_VIOLET, -60, 60)
    paste_nebula(img, NEB_GOLD, 330, 300, alpha=0.8)
    d = ImageDraw.Draw(img, "RGBA")
    horizon(img, 1060)
    d.ellipse([-200, 1060, W + 200, 1420], fill=(12, 6, 26))
    bloom = min(1.0, lt * 1.6)
    r = lerp(60, 300, bloom)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    sigil_ring(gd, W / 2, 430, r, t * 0.2)
    img.paste(Image.alpha_composite(img.convert("RGBA"),
                                    glow.filter(ImageFilter.GaussianBlur(7))
                                    ).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    sigil_ring(d, W / 2, 430, r, t * 0.2)
    paste_glow(img, GLOW_GOLD, W / 2, 430, 0.6 + bloom)
    # rising sparks from the ground toward the ring
    for i in range(26):
        ph = (t * 0.35 + i * 0.618) % 1.0
        x = W / 2 + math.sin(i * 2.39) * 240 * (1 - ph * 0.6)
        y = lerp(1050, 470, ph)
        rr = 3.5 * (1 - ph) + 1
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 226, 160))
    d = ImageDraw.Draw(img, "RGBA")
    traveller(d, W / 2, 1120, 1.05, staff_up=True)
    draw_motes(d, t)
    return img


def scene4(t):
    """24-32s STAR WHALE: a comet-spirit crosses the deep sky."""
    lt = (t - 24) / 8.0
    img = scene_base((4, 6, 30), (20, 24, 78), (10, 8, 34), t, 1.0)
    paste_nebula(img, NEB_VIOLET, -100, 200)
    paste_nebula(img, NEB_TEAL, 360, 640, alpha=0.85)
    paste_nebula(img, NEB_PINK, 200, 30, alpha=0.7)
    d = ImageDraw.Draw(img, "RGBA")
    # the whale: layered body, tail fluke, fins, a dotted light spine
    ws = 1.55  # whale scale: big enough to own the top of the frame
    wx = lerp(-190, W + 190, lt)
    wy = 400 + math.sin(t * 0.9) * 26
    body = (120, 90, 190)
    d.polygon([(wx - 210 * ws, wy), (wx - 60 * ws, wy - 62 * ws),
               (wx + 130 * ws, wy - 44 * ws), (wx + 215 * ws, wy),
               (wx + 130 * ws, wy + 40 * ws), (wx - 60 * ws, wy + 52 * ws)],
              fill=body)
    d.polygon([(wx - 210 * ws, wy), (wx - 285 * ws, wy - 66 * ws),
               (wx - 268 * ws, wy + 4), (wx - 292 * ws, wy + 62 * ws)],
              fill=mix(body, (0, 0, 0), 0.15))
    d.polygon([(wx + 30 * ws, wy + 36 * ws), (wx + 88 * ws, wy + 118 * ws),
               (wx + 128 * ws, wy + 30 * ws)],
              fill=mix(body, (0, 0, 0), 0.25))
    d.polygon([(wx - 40 * ws, wy - 48 * ws), (wx + 6 * ws, wy - 118 * ws),
               (wx + 44 * ws, wy - 40 * ws)],
              fill=mix(body, (255, 255, 255), 0.12))
    for k in range(9):
        x = wx - 150 * ws + k * 38 * ws
        y = wy - 26 * ws + math.sin(k * 0.9) * 10
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 240, 190))
    d.ellipse([wx + 168 * ws, wy - 12, wx + 182 * ws, wy + 2],
              fill=(230, 250, 255))
    # its light trail
    for k in range(16):
        x = wx - 250 * ws - k * 26
        y = wy + math.sin(t * 2 + k * 0.7) * 12 + k * 2
        rr = max(1.2, 5 - k * 0.28)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(190, 220, 255))
    horizon(img, 1100, (150, 170, 255))
    d.ellipse([-200, 1100, W + 200, 1420], fill=(6, 5, 18))
    traveller(d, W / 2, 1150, 0.8)
    draw_motes(d, t)
    return img


def scene5(t):
    """32-40s CHROME LOTUS: the temple flower opens and pours light."""
    lt = (t - 32) / 8.0
    img = scene_base((24, 12, 52), (88, 40, 104), (20, 12, 38), t)
    paste_nebula(img, NEB_PINK, -90, 140)
    paste_nebula(img, NEB_GOLD, 360, 520, alpha=0.85)
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W / 2, 520
    open_a = min(1.0, lt * 1.4)
    # light rays behind the lotus
    for k in range(12):
        a = k * math.tau / 12 + 0.26
        x1 = cx + math.cos(a) * 420
        y1 = cy + math.sin(a) * 420
        d.line([cx, cy, x1, y1], fill=(255, 214, 140, 38), width=7)
    # petals: two fans of chrome petals that swing open like a lotus
    for ring, (n, ln, wd, col) in enumerate((
            (9, 320, 72, (196, 178, 235)), (7, 225, 54, (232, 214, 252)))):
        base_y = cy + 46 - ring * 16
        for k in range(n):
            frac = (k - (n - 1) / 2) / max(1, (n - 1) / 2)  # -1 .. 1
            spread = lerp(0.25, 1.0, open_a)
            ang = -math.pi / 2 + frac * 1.08 * spread
            plen = ln * (1 - 0.32 * abs(frac)) * (0.55 + 0.45 * open_a)
            tipx = cx + math.cos(ang) * plen
            tipy = base_y + math.sin(ang) * plen
            px, py = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
            wdt = wd * (1 - 0.3 * abs(frac))
            d.polygon([(cx + px * wdt, base_y + py * wdt * 0.4),
                       (tipx, tipy),
                       (cx - px * wdt, base_y - py * wdt * 0.4)], fill=col)
            d.line([(cx, base_y), (tipx, tipy)], fill=(255, 246, 220),
                   width=2)
    # the lotus bowl the petals rise from
    d.pieslice([cx - 120, cy + 6, cx + 120, cy + 110], 0, 180,
               fill=(150, 128, 205))
    d.pieslice([cx - 120, cy + 6, cx + 120, cy + 110], 0, 180,
               outline=(255, 240, 210), width=3)
    paste_glow(img, GLOW_GOLD, cx, cy + 10, 1.1 + open_a * 0.5)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - 34, cy - 16, cx + 34, cy + 52], fill=(255, 232, 170))
    horizon(img, 1080)
    d.ellipse([-200, 1080, W + 200, 1420], fill=(10, 6, 22))
    # reflecting pool: mirrored petal light
    for k in range(7):
        x = cx - 210 + k * 70
        d.line([x, 1130, x + 44, 1130], fill=(255, 214, 160), width=4)
    traveller(d, W / 2, 1130, 0.95)
    draw_motes(d, t)
    return img


def scene6(t):
    """40-48s THE GIFT: close on the traveller holding the crystal orb."""
    lt = (t - 40) / 8.0
    img = scene_base((10, 20, 48), (36, 70, 110), (14, 10, 36), t)
    paste_nebula(img, NEB_TEAL, -70, 160)
    paste_nebula(img, NEB_VIOLET, 330, 700, alpha=0.8)
    d = ImageDraw.Draw(img, "RGBA")
    crystal(d, 84, 1160, 420, 66)
    crystal(d, 640, 1180, 480, 74, hue=(255, 170, 225))
    crystal(d, 150, 1200, 240, 38, hue=(190, 255, 210))
    crystal(d, 566, 1210, 260, 40)
    horizon(img, 1090, (140, 240, 255))
    d.ellipse([-200, 1090, W + 200, 1420], fill=(8, 8, 24))
    pulse = 1.0 + math.sin(t * 2.6) * 0.16
    traveller(d, W / 2, 1150, 1.35, orb=True)
    oy = 1150 - 300 * 1.35 + 168 * 1.35
    paste_glow(img, GLOW_CYAN, W / 2, oy, 1.15 * pulse)
    d = ImageDraw.Draw(img, "RGBA")
    # sparkles orbiting the orb
    for k in range(8):
        a = t * 1.4 + k * math.tau / 8
        x = W / 2 + math.cos(a) * 92
        y = oy + math.sin(a) * 40
        d.polygon([(x, y - 8), (x + 3, y - 3), (x + 8, y), (x + 3, y + 3),
                   (x, y + 8), (x - 3, y + 3), (x - 8, y), (x - 3, y - 3)],
                  fill=(255, 250, 220))
    draw_motes(d, t)
    return img


def scene7(t):
    """48-56s ASCENT: floating steps climb to the moon gate."""
    lt = (t - 48) / 8.0
    img = scene_base((16, 10, 48), (70, 34, 104), (22, 12, 40), t)
    paste_nebula(img, NEB_VIOLET, -80, 80)
    paste_nebula(img, NEB_PINK, 350, 620, alpha=0.8)
    d = ImageDraw.Draw(img, "RGBA")
    # the moon: a pale disc with a halo, top right
    paste_glow(img, GLOW_PINK, 520, 250, 1.6)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([452, 182, 588, 318], fill=(244, 228, 255))
    d.ellipse([470, 205, 505, 240], fill=(226, 205, 248))
    d.ellipse([520, 250, 548, 278], fill=(228, 208, 246))
    # the gate ring around the moon
    sigil_ring(d, 520, 250, 118, t * 0.15, color=(255, 190, 230), width=4)
    # floating steps, lower left to upper right
    steps = []
    for k in range(9):
        x = 90 + k * 62
        y = 1120 - k * 96
        steps.append((x, y))
        d.rounded_rectangle([x - 52, y - 13, x + 52, y + 13], 10,
                            fill=(88, 70, 150), outline=(230, 210, 255),
                            width=2)
        paste_glow(img, GLOW_CYAN, x, y + 20, 0.35)
        d = ImageDraw.Draw(img, "RGBA")
    # the traveller climbs: position follows the steps
    pos = min(8.0, lt * 8.6)
    k0 = int(pos)
    frac = pos - k0
    x0, y0 = steps[k0]
    x1, y1 = steps[min(8, k0 + 1)]
    tx = lerp(x0, x1, frac)
    ty = lerp(y0, y1, frac) - abs(math.sin(t * 5.2)) * 6
    traveller(d, tx, ty - 12, 0.72)
    draw_motes(d, t)
    return img


def scene8(t):
    """56-60s RETURN: the first clearing again, the ring complete."""
    lt = (t - 56) / 4.0
    img = scene_base((26, 10, 54), (96, 32, 110), (30, 12, 44), t)
    paste_nebula(img, NEB_PINK, -100, 120)
    paste_nebula(img, NEB_VIOLET, 300, 520)
    paste_nebula(img, NEB_TEAL, 420, 60)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    sigil_ring(gd, W / 2, 560, 250, t * 0.12)
    sigil_ring(gd, W / 2, 560, 168, -t * 0.09, color=(150, 240, 255))
    img.paste(Image.alpha_composite(img.convert("RGBA"),
                                    glow.filter(ImageFilter.GaussianBlur(6))
                                    ).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    sigil_ring(d, W / 2, 560, 250, t * 0.12)
    sigil_ring(d, W / 2, 560, 168, -t * 0.09, color=(150, 240, 255))
    paste_glow(img, GLOW_GOLD, W / 2, 560, 1.7)
    d = ImageDraw.Draw(img, "RGBA")
    horizon(img, 1080)
    d.ellipse([-200, 1080, W + 200, 1420], fill=(10, 6, 24))
    traveller(d, W / 2, 1120, 1.15, orb=True)
    # a gentle burst of sparkles as the minute closes
    if lt > 0.55:
        bt = (lt - 0.55) / 0.45
        for k in range(14):
            a = k * math.tau / 14 + 0.3
            x = W / 2 + math.cos(a) * 300 * bt
            y = 560 + math.sin(a) * 300 * bt
            rr = 6 * (1 - bt) + 2
            d.polygon([(x, y - rr), (x + rr * 0.3, y - rr * 0.3),
                       (x + rr, y), (x + rr * 0.3, y + rr * 0.3),
                       (x, y + rr), (x - rr * 0.3, y + rr * 0.3),
                       (x - rr, y), (x - rr * 0.3, y - rr * 0.3)],
                      fill=(255, 244, 205))
    draw_motes(d, t)
    return img


SCENES = [(0, scene1), (8, scene2), (16, scene3), (24, scene4),
          (32, scene5), (40, scene6), (48, scene7), (56, scene8)]


def render_frame(t):
    idx = 0
    for i, (start, _) in enumerate(SCENES):
        if t >= start:
            idx = i
    start, fn = SCENES[idx]
    img = fn(t)
    # 0.7 s crossfade into the next scene
    if idx + 1 < len(SCENES):
        nxt_start, nxt_fn = SCENES[idx + 1]
        if t > nxt_start - 0.7:
            a = (t - (nxt_start - 0.7)) / 0.7
            img = Image.blend(img, nxt_fn(t), a)
    return img


# ------------------------------------------------------------------ audio
def synth_audio(path):
    """A slow synthwave pad progression with a pentatonic sparkle arp."""
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    out = np.zeros(n)
    # Am(add9) - Fmaj7 - Cmaj7 - G6, fifteen seconds each
    chords = [
        [110.00, 220.00, 261.63, 329.63, 493.88],
        [87.31, 174.61, 220.00, 261.63, 329.63],
        [130.81, 196.00, 261.63, 329.63, 392.00],
        [98.00, 196.00, 246.94, 293.66, 392.00],
    ]
    for ci, chord in enumerate(chords):
        seg = (t >= ci * 15) & (t < (ci + 1) * 15)
        lt = t[seg] - ci * 15
        env = np.minimum(1, lt / 2.5) * np.minimum(1, (15 - lt) / 2.5)
        wave = np.zeros(seg.sum())
        for j, f in enumerate(chord):
            wave += np.sin(math.tau * f * lt + j * 0.7) * (0.16 - j * 0.018)
            wave += np.sin(math.tau * f * 2 * lt) * 0.035
        trem = 0.85 + 0.15 * np.sin(math.tau * 0.11 * lt + ci)
        out[seg] += wave * env * trem
    # sparkle arpeggio: A minor pentatonic plucks, one every 0.75 s
    scale = [440.00, 523.25, 587.33, 659.25, 783.99, 880.00]
    arp_rng = np.random.RandomState(7)
    for k in range(int(DUR / 0.75)):
        f = scale[arp_rng.randint(0, len(scale))]
        start = int(k * 0.75 * sr)
        ln = int(0.7 * sr)
        if start + ln > n:
            break
        tt = np.arange(ln) / sr
        pluck = np.sin(math.tau * f * tt) * np.exp(-tt * 5.5)
        pluck += 0.4 * np.sin(math.tau * f * 2 * tt) * np.exp(-tt * 8)
        out[start:start + ln] += pluck * 0.11
    # a soft sub pulse on the chord roots
    for ci, chord in enumerate(chords):
        seg = (t >= ci * 15) & (t < (ci + 1) * 15)
        lt = t[seg] - ci * 15
        pulse = (np.sin(math.tau * 0.5 * lt) > 0.6).astype(float)
        out[seg] += np.sin(math.tau * chord[0] / 2 * lt) * 0.05 * pulse
    fade = np.minimum(1, t / 1.5) * np.minimum(1, (DUR - t) / 2.5)
    out = out * fade
    out = out / max(1e-9, np.max(np.abs(out))) * 0.72
    stereo = np.stack([out, out * 0.96], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    import wave as wavemod
    with wavemod.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ------------------------------------------------------------------- main
def main():
    frames_dir = os.path.join(OUT_DIR, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    for i in range(FRAMES):
        t = i / FPS
        img = render_frame(t)
        img.save(os.path.join(frames_dir, f"f{i:04d}.png"))
        if i % 240 == 0:
            print(f"frame {i}/{FRAMES}", flush=True)
    wav = os.path.join(OUT_DIR, "soundtrack.wav")
    synth_audio(wav)
    video = os.path.join(OUT_DIR, "video.mp4")
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-framerate", str(FPS), "-i", os.path.join(frames_dir, "f%04d.png"),
        "-i", wav,
        "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.6:5:5:0.0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
        "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
        "-shortest", video,
    ], check=True)
    # the sheet, with exactly the commands from the competition brief
    os.chdir(OUT_DIR)
    dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", "video.mp4"],
        capture_output=True, text=True, check=True).stdout.strip()
    for i in range(8):
        tt = (i + 0.5) * float(dur) / 8
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.3f}", "-i",
            "video.mp4", "-frames:v", "1", "-vf",
            "scale=248:441:force_original_aspect_ratio=decrease,"
            "pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
            f"still-{i}.png",
        ], check=True)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", "still-%d.png", "-vf",
        "tile=4x2:padding=4:color=black", "-frames:v", "1", "-q:v", "3",
        "keyframes.jpg",
    ], check=True)
    for i in range(8):
        os.remove(f"still-{i}.png")
    print(video)
    return 0


if __name__ == "__main__":
    sys.exit(main())
