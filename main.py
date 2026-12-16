#!/usr/bin/env python3
"""Sofa Fluff Denial: one proud golden retriever, one exploded cushion.

Pure-stdlib procedural cartoon. Draws at 2x and box-downsamples to a
1024x1024 PNG at /output/entry.png (falls back to ./entry.png locally).
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)

INK = (59, 42, 32)
CREAM = (255, 243, 214)
WHITE = (255, 252, 244)
FLUFF = (255, 250, 238)
FLUFF_SH = (226, 214, 196)
FLUFF_LN = (190, 172, 150)
GOLD = (232, 164, 76)
GOLD_LT = (246, 195, 110)
GOLD_DK = (196, 122, 48)
EAR = (176, 102, 40)
MUZZLE = (252, 228, 178)
TEAL = (38, 128, 128)
TEAL_DK = (26, 96, 102)
TEAL_LT = (86, 168, 160)
CORAL = (232, 106, 88)
RED = (205, 62, 58)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def poly(pts, color, alpha=255):
    """Scanline even-odd polygon fill; pts are in 1024-space."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(p)
    r, g, b = color
    solid = bytes((r, g, b))
    for yy in range(y0, y1 + 1):
        yc = yy + 0.5
        xs = []
        for i in range(n):
            x1, y1e = p[i]
            x2, y2e = p[(i + 1) % n]
            if (y1e <= yc < y2e) or (y2e <= yc < y1e):
                xs.append(x1 + (yc - y1e) * (x2 - x1) / (y2e - y1e))
        if len(xs) < 2:
            continue
        xs.sort()
        base = yy * W * 3
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[k]))
            xb = min(W - 1, int(xs[k + 1]))
            if xb < xa:
                continue
            if alpha == 255:
                buf[base + xa * 3: base + (xb + 1) * 3] = solid * (xb - xa + 1)
            else:
                ia = 255 - alpha
                for xx in range(xa, xb + 1):
                    o = base + xx * 3
                    buf[o] = (r * alpha + buf[o] * ia) // 255
                    buf[o + 1] = (g * alpha + buf[o + 1] * ia) // 255
                    buf[o + 2] = (b * alpha + buf[o + 2] * ia) // 255


def ellipse(cx, cy, rx, ry, color, alpha=255, rot=0.0, seg=56):
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(seg):
        t = 2 * math.pi * i / seg
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    poly(pts, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha, seg=44)


def rrect(x, y, w, h, r, color, alpha=255):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(9):
            t = math.radians(a0 + i * 11.25)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    poly(pts, color, alpha)


def rect(x, y, w, h, color, alpha=255):
    poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, alpha)


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def line(pts, width, color, alpha=255):
    """Thick round-capped polyline."""
    r = width / 2
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        d = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(d / max(2.0, r * 0.55)))
        for s in range(steps + 1):
            t = s / steps
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, alpha)
    if pts:
        circle(pts[-1][0], pts[-1][1], r, color, alpha)


def blob(cx, cy, rx, ry, color, wob=0.16, seed=1.0, alpha=255, seg=64):
    pts = []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        k = 1 + wob * math.sin(5 * t + seed) + wob * 0.6 * math.sin(9 * t + seed * 2.7)
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    poly(pts, color, alpha)
    return pts


def fluff(cx, cy, s, seed=1.0):
    """One cloud of cushion stuffing: round lobes, bright top, curl lines."""
    lobes = ((-36, 8, 27), (-14, -10, 33), (16, -12, 34), (40, 6, 26),
             (-20, 16, 28), (14, 16, 29), (0, 2, 36))
    for dx, dy, rr in lobes:
        circle(cx + (dx + 4) * s, cy + (dy + 9) * s, rr * s, FLUFF_SH)
    for dx, dy, rr in lobes:
        circle(cx + dx * s, cy + dy * s, rr * s, FLUFF)
    for dx, dy, rr in ((-16, -18, 22), (14, -20, 20), (0, -4, 24)):
        circle(cx + dx * s, cy + dy * s, rr * s, WHITE)
    for dx, dy, rr, a0 in ((-26, 10, 13, 200), (4, 16, 15, 180),
                           (30, 4, 11, 210)):
        arc = [(cx + (dx + rr * math.cos(math.radians(a0 + i * 14))) * s,
                cy + (dy + rr * 0.72 * math.sin(math.radians(a0 + i * 14))) * s)
               for i in range(11)]
        line(arc, 3.2 * s, FLUFF_LN)


def puff_bit(cx, cy, s, rot):
    """A single drifting wisp of stuffing."""
    ellipse(cx, cy, 20 * s, 11 * s, FLUFF_SH, rot=rot)
    ellipse(cx - 3 * s, cy - 4 * s, 18 * s, 10 * s, FLUFF, rot=rot)
    circle(cx + 12 * s, cy - 6 * s, 8 * s, WHITE)


# ---------------------------------------------------------------- room
for yy in range(0, 790, 4):
    rect(0, yy, 1024, 4, lerp((250, 226, 184), (240, 198, 150), yy / 790))
# wallpaper dots, faint
for gx in range(48, 1024, 96):
    for gy in range(44, 760, 96):
        circle(gx + (24 if (gy // 96) % 2 else 0), gy, 5, (244, 210, 166))
# floor
for yy in range(790, 1024, 4):
    rect(0, yy, 1024, 4, lerp((176, 116, 72), (138, 84, 50), (yy - 790) / 234))
for i, fx in enumerate(range(-160, 1200, 150)):
    line([(fx, 1024), (fx + 130, 790)], 4, (120, 72, 42))
line([(0, 790), (1024, 790)], 7, (120, 72, 42))
# rug
ellipse(512, 928, 470, 96, (178, 70, 62))
ellipse(512, 922, 442, 84, CORAL)
ellipse(512, 920, 360, 62, (240, 138, 104))
ellipse(512, 918, 272, 44, (248, 176, 124))

# crooked picture of the sofa in happier times (top left, tilted)
def tilt(pts, cx, cy, ang):
    cr, sr = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * cr - (y - cy) * sr,
             cy + (x - cx) * sr + (y - cy) * cr) for x, y in pts]

ang = math.radians(-7)
poly(tilt([(66, 64), (306, 64), (306, 238), (66, 238)], 186, 151, ang), INK)
poly(tilt([(80, 78), (292, 78), (292, 224), (80, 224)], 186, 151, ang), (214, 236, 228))
# tiny intact sofa inside the picture
for pts, col in (
        ([(112, 150), (260, 150), (260, 198), (112, 198)], TEAL),
        ([(100, 168), (132, 168), (132, 208), (100, 208)], TEAL_DK),
        ([(240, 168), (272, 168), (272, 208), (240, 208)], TEAL_DK),
        ([(132, 182), (186, 182), (186, 204), (132, 204)], TEAL_LT),
        ([(188, 182), (240, 182), (240, 204), (188, 204)], TEAL_LT)):
    poly(tilt(pts, 186, 151, ang), col)
hx, hy = tilt([(186, 128)], 186, 151, ang)[0]
circle(hx - 13, hy, 14, CORAL)
circle(hx + 13, hy, 14, CORAL)
poly([(hx - 25, hy + 6), (hx + 25, hy + 6), (hx, hy + 36)], CORAL)

# ---------------------------------------------------------------- sofa
ellipse(512, 806, 452, 44, (110, 62, 40))            # ground shadow
rrect(74, 344, 876, 392, 78, INK)                    # backrest outline
rrect(82, 352, 860, 376, 72, TEAL_DK)
rrect(82, 352, 860, 300, 72, TEAL)
for sx in (368, 656):                                # back cushion seams
    line(bez((sx, 378), (sx - 8, 480), (sx + 8, 580), (sx, 668)), 6, TEAL_DK)
for bx in (224, 512, 800):
    for by in (452, 556):
        circle(bx, by, 10, TEAL_DK)
        circle(bx - 3, by - 3, 4, TEAL_LT)
# seat base + legs
rrect(96, 676, 832, 122, 34, INK)
rrect(104, 682, 816, 108, 30, TEAL_DK)
for lx in (150, 850):
    poly([(lx, 792), (lx + 34, 792), (lx + 26, 838), (lx + 6, 838)], (96, 58, 34))
# right seat cushion, intact but dented and dusted with fluff
rrect(596, 606, 292, 96, 40, INK)
rrect(604, 612, 276, 84, 36, TEAL_LT)
ellipse(742, 640, 104, 26, (64, 148, 146))
line(bez((624, 622), (700, 646), (800, 646), (862, 620)), 5, TEAL_DK)
# left seat cushion: the crime scene. Dark torn hole, fabric flaps, spring.
poly([(150, 626), (250, 596), (392, 606), (452, 650), (430, 706),
      (300, 724), (178, 710), (138, 668)], INK)
poly([(162, 630), (252, 606), (386, 614), (438, 652), (418, 698),
      (300, 712), (188, 700), (152, 666)], (74, 52, 44))
for flap, col in (
        ([(168, 632), (104, 566), (196, 590)], TEAL_LT),
        ([(252, 606), (228, 512), (306, 588)], TEAL),
        ([(386, 614), (452, 540), (446, 636)], TEAL_LT),
        ([(188, 700), (120, 748), (226, 724)], TEAL_DK),
        ([(418, 698), (486, 736), (392, 726)], TEAL)):
    poly(flap, INK)
    cx = sum(q[0] for q in flap) / 3
    cy = sum(q[1] for q in flap) / 3
    poly([(cx + (x - cx) * 0.86, cy + (y - cy) * 0.86) for x, y in flap], col)
# escaped coil spring bouncing out of the hole
coil = []
for i in range(41):
    t = i / 40
    coil.append((300 + 46 * math.sin(t * math.pi * 7) * (1 - t * 0.4),
                 668 - 128 * t))
line(coil, 9, (90, 90, 98))
line(coil, 4, (196, 200, 210))
circle(300, 532, 13, (196, 200, 210))
# arms
for ax in (44, 806):
    rrect(ax, 496, 174, 272, 62, INK)
    rrect(ax + 8, 504, 158, 256, 56, TEAL)
    ellipse(ax + 87, 524, 72, 34, TEAL_LT)
    line(bez((ax + 26, 560), (ax + 20, 650), (ax + 24, 720), (ax + 34, 752)),
         6, TEAL_DK)

# stuffing eruption over the torn cushion + flying wisps
fluff(232, 522, 1.35, 2.0)
fluff(352, 496, 1.1, 7.0)
fluff(164, 446, 0.95, 4.0)
fluff(298, 410, 0.75, 9.0)
fluff(430, 596, 0.85, 5.0)
for cx, cy, s, rot in ((128, 372, 1.1, -0.5), (238, 322, 0.9, 0.4),
                       (366, 356, 0.8, -0.3), (96, 540, 0.9, 0.7),
                       (452, 452, 0.7, 0.5), (160, 262, 0.7, -0.8)):
    puff_bit(cx, cy, s, rot)
# burst motion ticks around the eruption
for x1, y1, x2, y2 in ((120, 420, 84, 386), (210, 348, 196, 302),
                       (330, 372, 352, 326), (430, 500, 472, 472),
                       (96, 620, 56, 612)):
    line([(x1, y1), (x2, y2)], 9, (240, 168, 60))

# ---------------------------------------------------------------- the dog
# tail, wagging hard to the right, cream tip
line(bez((648, 716), (748, 742), (826, 726), (866, 648)), 52, GOLD_DK)
line(bez((648, 716), (748, 742), (826, 726), (866, 648)), 38, GOLD)
line(bez((806, 700), (838, 682), (858, 664), (866, 648)), 34, MUZZLE)
for r in (58, 88):
    arc = [(866 + r * math.cos(math.radians(-70 + i * 9)),
            648 + r * math.sin(math.radians(-70 + i * 9))) for i in range(13)]
    line(arc, 7, (240, 168, 60))
# haunches and proud upright body
ellipse(402, 700, 104, 92, INK, rot=0.5)
ellipse(402, 696, 96, 84, GOLD, rot=0.5)
ellipse(646, 700, 104, 92, INK, rot=-0.5)
ellipse(646, 696, 96, 84, GOLD, rot=-0.5)
body = (bez((446, 452), (392, 560), (380, 664), (414, 748)) +
        bez((414, 748), (500, 776), (580, 776), (642, 748)) +
        bez((642, 748), (676, 664), (664, 560), (610, 452)) +
        bez((610, 452), (556, 424), (500, 424), (446, 452)))
poly([(528 + (x - 528) * 1.035, 600 + (y - 600) * 1.03) for x, y in body], INK)
poly(body, GOLD)
ellipse(620, 610, 44, 128, GOLD_LT, rot=-0.18)       # lit flank
# cream chest ruff, chest puffed out with pride
blob(528, 592, 92, 132, MUZZLE, 0.13, 3.0)
blob(528, 560, 66, 96, CREAM, 0.13, 8.0)
for fx, fy in ((486, 640), (528, 668), (570, 640)):
    line(bez((fx - 16, fy - 22), (fx, fy + 8), (fx + 4, fy + 16), (fx + 18, fy - 18)),
         5, (226, 196, 150))
# front legs, ramrod straight, paws planted neatly on the seat
for lx in (452, 556):
    rrect(lx, 618, 58, 148, 26, INK)
    rrect(lx + 6, 622, 46, 140, 22, GOLD_LT)
    ellipse(lx + 29, 772, 46, 26, INK)
    ellipse(lx + 29, 768, 40, 21, MUZZLE)
    for tx in (-16, 0, 16):
        line([(lx + 29 + tx, 756), (lx + 29 + tx, 776)], 5, GOLD_DK)
# one incriminating scrap of teal fabric pinned under the left paw
poly([(398, 782), (452, 756), (486, 788), (440, 806)], TEAL_DK)
poly([(410, 780), (450, 762), (474, 786), (440, 798)], TEAL_LT)

# ears first (behind head), long and floppy
for sgn in (-1, 1):
    ear = (bez((528 + sgn * 108, 292), (528 + sgn * 196, 330),
               (528 + sgn * 204, 452), (528 + sgn * 158, 528)) +
           bez((528 + sgn * 158, 528), (528 + sgn * 108, 548),
               (528 + sgn * 84, 470), (528 + sgn * 92, 392)) +
           bez((528 + sgn * 92, 392), (528 + sgn * 94, 336),
               (528 + sgn * 100, 308), (528 + sgn * 108, 292)))
    poly([(528 + (x - 528) * 1.05, 410 + (y - 410) * 1.04) for x, y in ear], INK)
    poly(ear, EAR)
    inner = (bez((528 + sgn * 128, 340), (528 + sgn * 168, 400),
                 (528 + sgn * 162, 470), (528 + sgn * 138, 504)) +
             bez((528 + sgn * 138, 504), (528 + sgn * 112, 452),
                 (528 + sgn * 112, 390), (528 + sgn * 128, 340)))
    poly(inner, (206, 138, 92))
# head, held high
ellipse(528, 372, 158, 142, INK)
ellipse(528, 366, 150, 134, GOLD)
ellipse(468, 300, 86, 56, GOLD_LT, rot=-0.35)        # forehead light
blob(428, 446, 56, 48, GOLD_LT, 0.14, 6.0)           # cheeks
blob(628, 446, 56, 48, GOLD_LT, 0.14, 11.0)
# top tuft
for tx, ty, tr in ((488, 238, 30), (530, 224, 36), (572, 240, 28)):
    circle(tx, ty, tr, GOLD)
    circle(tx - 6, ty - 8, tr - 12, GOLD_LT)
# collar + bone tag (the tag of a dog with nothing to hide)
line(bez((438, 492), (500, 528), (560, 528), (620, 490)), 30, RED)
line(bez((438, 492), (500, 528), (560, 528), (620, 490)), 30, RED)
circle(528, 532, 17, (244, 196, 84))
circle(528, 532, 17, (244, 196, 84))
for bx, by in ((512, 548), (512, 562), (544, 548), (544, 562)):
    circle(bx, by, 10, (244, 196, 84))
rrect(512, 546, 32, 18, 8, (244, 196, 84))
# muzzle, nose, and the whistling mouth of total innocence
ellipse(528, 448, 94, 66, MUZZLE)
ellipse(528, 438, 78, 52, CREAM)
ellipse(528, 414, 40, 28, INK)
ellipse(514, 404, 14, 8, (120, 104, 96), rot=-0.4)
line(bez((528, 440), (528, 456), (524, 464), (514, 468)), 6, INK)
circle(560, 472, 13, INK)                            # pursed whistle lips
circle(560, 472, 7, (150, 84, 74))
line(bez((500, 470), (486, 480), (472, 478), (462, 466)), 6, INK)  # smirk
# eyes glancing away from the wreckage, brows raised to the ceiling
for ex in (462, 594):
    ellipse(ex, 352, 40, 44, WHITE)
    ellipse(ex, 352, 40, 44, WHITE)
    circle(ex + 17, 342, 17, INK)                    # pupils: up and away
    circle(ex + 22, 335, 6, WHITE)
    line(bez((ex - 40, 336), (ex - 12, 308), (ex + 24, 306), (ex + 42, 330)),
         8, INK)                                     # upper lid line
    line(bez((ex - 42, 292), (ex - 8, 268), (ex + 30, 270), (ex + 46, 290)),
         11, EAR)                                    # raised brow
ellipse(416, 430, 30, 17, (244, 160, 138), rot=0.3)  # blush
ellipse(642, 430, 30, 17, (244, 160, 138), rot=-0.3)
# whistle notes drifting up
for nx, ny, s in ((724, 452, 0.9), (764, 398, 0.72)):
    ellipse(nx, ny, 15 * s, 11 * s, (90, 70, 140), rot=-0.35)
    line([(nx + 13 * s, ny - 4 * s), (nx + 13 * s, ny - 52 * s)], 7 * s, (90, 70, 140))
    poly([(nx + 13 * s, ny - 52 * s), (nx + 40 * s, ny - 42 * s),
          (nx + 13 * s, ny - 28 * s)], (90, 70, 140))

# halo of innocence, worn at a jaunty angle over a wig of evidence
halo = [(528 + 98 * math.cos(t), 196 + 23 * math.sin(t) - 14 * math.cos(t))
        for t in [i * math.pi / 28 for i in range(57)]]
line(halo, 13, (244, 196, 84))
line(halo, 5, (252, 226, 140))
# stuffing wig, ear decoration, chin bit, and a wisp escaping the smirk
fluff(452, 252, 0.72, 13.0)
fluff(694, 470, 0.55, 17.0)
puff_bit(452, 486, 0.8, 0.6)
puff_bit(474, 500, 0.55, -0.4)
# fluff piles: on the good cushion, both arms, the seat, and the floor
fluff(756, 618, 0.9, 21.0)
fluff(128, 516, 0.8, 23.0)
fluff(892, 520, 0.75, 27.0)
fluff(528, 786, 0.85, 29.0)
fluff(150, 884, 1.35, 31.0)
fluff(884, 896, 1.25, 37.0)
fluff(340, 952, 1.0, 41.0)
fluff(700, 958, 0.95, 43.0)
for cx, cy, s, rot in ((262, 852, 0.9, 0.3), (792, 838, 0.8, -0.5),
                       (512, 902, 0.7, 0.2), (66, 760, 0.8, 0.9),
                       (958, 742, 0.85, -0.7), (620, 300, 0.6, 0.4)):
    puff_bit(cx, cy, s, rot)
# one last teal scrap still airborne
poly([(330, 244), (368, 214), (398, 238), (382, 272), (402, 288),
      (356, 292), (338, 272)], INK)
poly([(340, 244), (368, 224), (390, 240), (376, 266), (390, 280),
      (358, 282), (346, 264)], TEAL_LT)
line([(352, 282), (340, 308)], 5, TEAL_DK)
line([(378, 280), (374, 306)], 5, TEAL_DK)

# ---------------------------------------------------------------- caption
GLYPHS = {
    "W": [[(0, 0), (0.17, 1), (0.35, 0.38), (0.53, 1), (0.7, 0)]],
    "H": [[(0.05, 0), (0.05, 1)], [(0.65, 0), (0.65, 1)],
          [(0.05, 0.5), (0.65, 0.5)]],
    "A": [[(0, 1), (0.35, 0), (0.7, 1)], [(0.16, 0.64), (0.54, 0.64)]],
    "T": [[(0, 0), (0.7, 0)], [(0.35, 0), (0.35, 1)]],
    "C": [[(0.66, 0.22), (0.46, 0.03), (0.2, 0.08), (0.04, 0.32),
           (0.04, 0.68), (0.2, 0.92), (0.46, 0.97), (0.66, 0.78)]],
    "U": [[(0.05, 0), (0.05, 0.72), (0.2, 0.95), (0.5, 0.95),
           (0.65, 0.72), (0.65, 0)]],
    "S": [[(0.64, 0.2), (0.44, 0.02), (0.18, 0.08), (0.06, 0.3),
           (0.2, 0.48), (0.52, 0.56), (0.64, 0.72), (0.5, 0.94),
           (0.2, 0.98), (0.04, 0.82)]],
    "I": [[(0.35, 0), (0.35, 1)], [(0.12, 0), (0.58, 0)],
          [(0.12, 1), (0.58, 1)]],
    "O": [[(0.35 + 0.32 * math.cos(i * math.pi / 10),
            0.5 + 0.48 * math.sin(i * math.pi / 10)) for i in range(21)]],
    "N": [[(0.05, 1), (0.05, 0), (0.65, 1), (0.65, 0)]],
    "?": [[(0.14, 0.24), (0.3, 0.04), (0.54, 0.08), (0.62, 0.3),
           (0.48, 0.48), (0.35, 0.58), (0.35, 0.74)]],
}


def draw_text(text, cx, top, size, color):
    width = len(text) * 0.84 * size - 0.14 * size
    x = cx - width / 2
    for ch in text:
        if ch == "?":
            circle(x + 0.35 * size, top + 0.94 * size, 0.09 * size, color)
        for stroke in GLYPHS.get(ch, []):
            line([(x + gx * size, top + gy * size) for gx, gy in stroke],
                 0.15 * size, color)
        x += 0.84 * size


# speech bubble: the entire defence, delivered with a straight face
poly([(700, 188), (636, 448), (776, 196)], INK)
poly([(708, 182), (650, 430), (768, 190)], WHITE)
rrect(642, 40, 352, 164, 52, INK)
rrect(650, 48, 336, 148, 46, WHITE)
draw_text("WHAT", 818, 66, 56, INK)
draw_text("CUSHION?", 818, 134, 44, (178, 52, 48))

# warm frame inset
for inset, col, wd in ((10, (150, 96, 58), 10), (22, CREAM, 4)):
    line([(inset, inset), (1024 - inset, inset), (1024 - inset, 1024 - inset),
          (inset, 1024 - inset), (inset, inset)], wd, col)

# ---------------------------------------------------------------- save
def save_png(path):
    small = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            a = r0 + 6 * x
            b = r1 + 6 * x
            small[o] = (buf[a] + buf[a + 3] + buf[b] + buf[b + 3]) >> 2
            small[o + 1] = (buf[a + 1] + buf[a + 4] + buf[b + 1] + buf[b + 4]) >> 2
            small[o + 2] = (buf[a + 2] + buf[a + 5] + buf[b + 2] + buf[b + 5]) >> 2
            o += 3
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += small[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        out = "entry.png"
    save_png(out)
