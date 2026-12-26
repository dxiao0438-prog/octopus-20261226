#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot - pure-stdlib raster illustration, 1024x1024 PNG."""
import math, os, struct, zlib

W = H = 1024
SS = 2                      # supersample factor, box-downsampled at the end
IW, IH = W * SS, H * SS
buf = bytearray(IW * IH * 3)
_TABLES = {}

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

def _span(y, x0, x1, col, a):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0); x1 = min(IW - 1, x1)
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    if a >= 255:
        row = bytes(col) * (x1 - x0 + 1)
        buf[i:i + len(row)] = row
    else:
        key = (col, a)
        tables = _TABLES.get(key)
        if tables is None:
            ia = 255 - a
            tables = tuple(bytes((c * a + v * ia) // 255 for v in range(256))
                           for c in col)
            _TABLES[key] = tables
        n = (x1 - x0 + 1) * 3
        for k in range(3):
            buf[i + k:i + n:3] = bytes(buf[i + k:i + n:3]).translate(tables[k])

def rect(x, y, w, h, col, a=255):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    for yy in range(y, y + h):
        _span(yy, x, x + w - 1, col, a)

def ellipse(cx, cy, rx, ry, col, a=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), col, a)

def circle(cx, cy, r, col, a=255):
    ellipse(cx, cy, r, r, col, a)

def poly(pts, col, a=255):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), col, a)

def line(x1, y1, x2, y2, w, col, a=255):
    d = math.hypot(x2 - x1, y2 - y1)
    n = max(2, int(d / max(1.0, w * 0.35)))
    for i in range(n + 1):
        t = i / n
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, a)

def bez(p0, p1, p2, p3, w0, w1, col, a=255, suckers=False):
    """Tapered cubic-bezier stroke (an octopus arm, a steam curl, a noodle)."""
    pts = []
    n = 90
    for i in range(n + 1):
        t = i / n; u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y, (w0 + (w1 - w0) * t) / 2))
    step = 1 if a >= 100 else 2          # alpha strokes: sparse dabs, no saturation
    for x, y, r in pts[::step]:
        circle(x, y, r, col, a)
    if suckers:
        for i in range(14, n - 4, 11):
            x, y, r = pts[i]
            circle(x, y + r * 0.45, max(3.5, r * 0.34), C('#ffd9c9'), 235)
            circle(x, y + r * 0.45, max(1.8, r * 0.17), C('#e88a72'), 235)
    return pts[-1]

def arm(p0, p1, p2, p3, w0=64, w1=26):
    bez(p0, p1, p2, p3, w0 + 13, w1 + 11, C('#7e2f3e'))          # outline
    bez(p0, p1, p2, p3, w0, w1, C('#f2765c'), suckers=True)     # flesh
    bez(p0, p1, p2, p3, w0 * 0.42, w1 * 0.4, C('#ff9d7e'), 88) # top light

def steam(cx, cy, hgt, sway=26, a=52):
    """Translucent ribbon curls: one alpha layer each, no dab saturation."""
    for k, off in enumerate((-34, 0, 34)):
        for wmul, amul in ((1.0, 0.55), (0.55, 0.8)):
            left, right = [], []
            for i in range(25):
                t = i / 24; u = 1 - t
                p0 = (cx + off, cy); p1 = (cx + off - sway, cy - hgt * 0.35)
                p2 = (cx + off + sway, cy - hgt * 0.7); p3 = (cx + off - sway * 0.4, cy - hgt)
                x = u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0]
                y = u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]
                wdt = (7 + 13 * t) * wmul * (1 - k * 0.12)
                left.append((x - wdt, y)); right.append((x + wdt, y))
            poly(left + right[::-1], C('#fff6e2'), int(a * amul))

# tiny 5x7 bitmap font for signage
FONT = {
 'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
 'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
 'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
 'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
 'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
 'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
 'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
 '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
 ' ': ["....."] * 7,
}
def text(s, x, y, scale, col):
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT[' '])
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '#':
                    rect(cx + c * scale, y + r * scale, scale, scale, col)
        cx += 6 * scale
    return cx - x

def bowl(cx, cy, r, body='#274b73', rim='#f3e2c2'):
    """A ramen bowl: rim ellipse, tapered body, broth, toppings, steam handled outside."""
    poly([(cx - r, cy), (cx + r, cy), (cx + r * 0.55, cy + r * 0.78),
          (cx - r * 0.55, cy + r * 0.78)], C(body))
    poly([(cx - r, cy), (cx + r, cy), (cx + r * 0.86, cy + r * 0.30),
          (cx - r * 0.86, cy + r * 0.30)], C('#ffffff'), 40)
    rect(cx - r * 0.42, cy + r * 0.78, r * 0.84, r * 0.13, C(body))
    ellipse(cx, cy, r, r * 0.30, C(rim))
    ellipse(cx, cy, r * 0.88, r * 0.24, C('#e8a33d'))          # broth
    ellipse(cx - r * 0.2, cy - r * 0.03, r * 0.55, r * 0.15, C('#f7c65c'))
    # noodle swirls
    for dx, dy, rr in ((-0.45, 0.0, 0.20), (0.05, 0.05, 0.24), (0.45, -0.02, 0.18)):
        ellipse(cx + dx * r, cy + dy * r, rr * r, rr * r * 0.42, C('#ffe3a1'))
        ellipse(cx + dx * r, cy + dy * r, rr * r * 0.55, rr * r * 0.22, C('#f2b84b'))
    # egg half
    ellipse(cx + r * 0.52, cy - r * 0.10, r * 0.20, r * 0.13, C('#fff6e6'))
    ellipse(cx + r * 0.52, cy - r * 0.10, r * 0.10, r * 0.07, C('#ff9d2e'))
    # narutomaki swirl
    circle(cx - r * 0.58, cy - r * 0.06, r * 0.13, C('#ffffff'))
    circle(cx - r * 0.58, cy - r * 0.06, r * 0.075, C('#ff8fab'))
    circle(cx - r * 0.58, cy - r * 0.06, r * 0.035, C('#ffffff'))
    for dx, dy in ((-0.28, -0.10), (0.30, 0.10)):             # chashu
        ellipse(cx + dx * r, cy + dy * r, r * 0.17, r * 0.10, C('#b5651d'))
        ellipse(cx + dx * r, cy + dy * r, r * 0.10, r * 0.055, C('#e0a458'))
    # spring onions
    for dx, dy in ((-0.1, -0.12), (0.18, -0.14), (0.32, 0.02), (-0.3, 0.08), (0.0, 0.12)):
        circle(cx + dx * r, cy + dy * r, r * 0.045, C('#57b34c'))
        circle(cx + dx * r, cy + dy * r, r * 0.022, C('#cdeeb0'))

def draw():
    # ---- warm kitchen backdrop -------------------------------------------
    for y in range(H):
        t = y / H
        col = (int(43 + 66 * t), int(24 + 34 * t), int(28 + 8 * t))
        rect(0, y, W, 1, col)
    # back-wall tiles, faint
    for gx in range(0, W, 86):
        rect(gx, 150, 3, 560, C('#000000'), 36)
    for gy in range(150, 720, 86):
        rect(0, gy, W, 3, C('#000000'), 36)
    # big warm glow behind the chef
    for r in range(480, 190, -38):
        ellipse(512, 470, r, r * 0.92, C('#ffb35c'), 21)

    # ---- noren curtain + sign --------------------------------------------
    rect(0, 0, W, 26, C('#3a1f14'))
    for i in range(6):
        x = 8 + i * 170
        rect(x, 26, 158, 118, C('#1f3a5f') if i % 2 == 0 else C('#274b73'))
        rect(x, 128, 158, 16, C('#16283f'))
        circle(x + 79, 84, 34, C('#f3e2c2'))
        circle(x + 79, 84, 25, C('#1f3a5f') if i % 2 == 0 else C('#274b73'))
        circle(x + 79, 84, 13, C('#e4572e'))
    # hanging sign
    rect(386, 150, 252, 62, C('#5a3418'))
    rect(394, 158, 236, 46, C('#f7e3b0'))
    text("RAMEN!", 512 - 6 * 6 * 5 // 2 + 3, 166, 5, C('#a62b1f'))

    # ---- paper lanterns ---------------------------------------------------
    for cx, cy in ((104, 268), (920, 268)):
        line(cx, 144, cx, cy - 78, 5, C('#2b160c'))
        for r, a in ((118, 30), (92, 40)):
            circle(cx, cy, r, C('#ff9d2e'), a)
        ellipse(cx, cy, 62, 78, C('#ff7a2f'))
        ellipse(cx - 14, cy - 16, 40, 56, C('#ffb35c'))
        for k in range(-2, 3):
            bez((cx + k * 24, cy - 72), (cx + k * 34, cy - 24),
                (cx + k * 34, cy + 24), (cx + k * 24, cy + 72), 4, 4, C('#c94f1e'), 170)
        rect(cx - 26, cy - 88, 52, 14, C('#3a1f14'))
        rect(cx - 26, cy + 74, 52, 14, C('#3a1f14'))
        line(cx, cy + 88, cx, cy + 128, 4, C('#e4572e'))
        circle(cx, cy + 134, 8, C('#e4572e'))

    # ---- menu board (left) + shelf of jars (right) -----------------------
    rect(36, 408, 150, 196, C('#4a2a14'))
    rect(46, 418, 130, 176, C('#f3e2c2'))
    for i in range(5):
        yy = 438 + i * 32
        rect(60, yy, 62, 9, C('#7a4a22'))
        rect(136, yy, 26, 9, C('#a62b1f'))
        circle(56, yy + 4, 4, C('#e4572e'))
    rect(806, 452, 196, 14, C('#5a3418'))
    for i, (jx, jc) in enumerate(((838, '#c94f1e'), (892, '#57b34c'), (946, '#e8a33d'))):
        rect(jx - 22, 392, 44, 60, C(jc))
        rect(jx - 24, 382, 48, 12, C('#3a1f14'))
        ellipse(jx - 8, 410, 8, 20, C('#ffffff'), 70)

    # ---- the eight arms (behind body first) ------------------------------
    # 1 upper-left: ladle stirring the big pot
    arm((372, 470), (250, 400), (196, 470), (212, 580))
    # 2 left: strainer of noodles held high, dripping
    arm((356, 540), (214, 520), (138, 446), (176, 372))
    # 3 left-low: cracking an egg over a bowl
    arm((380, 630), (262, 660), (240, 736), (296, 758), 56, 24)
    # 4 bottom-left: little dish of spring onions, sprinkling
    arm((430, 700), (356, 806), (292, 852), (216, 844), 54, 24)
    # 5 upper-right: chopsticks lifting a tall noodle pull
    arm((648, 452), (756, 366), (816, 384), (788, 294))
    # 6 right: serving a bowl out to the customer, tip tucked under it
    arm((664, 548), (806, 556), (888, 646), (876, 748), 58, 26)
    # 7 right-low: ringing the service bell / holding the ticket
    arm((640, 640), (756, 700), (800, 790), (742, 848), 54, 24)
    # 8 bottom-right: wiping the counter with a towel
    arm((470, 736), (404, 812), (386, 856), (398, 884), 52, 24)

    # ---- octopus body ------------------------------------------------------
    ellipse(512, 512, 196, 212, C('#7e2f3e'))                 # outline mass
    ellipse(512, 500, 184, 200, C('#f2765c'))
    ellipse(452, 408, 104, 128, C('#ff9d7e'), 150)            # key light
    for sx, sy, sr in ((404, 360, 15), (610, 340, 12), (646, 430, 10), (382, 470, 9)):
        circle(sx, sy, sr, C('#d9553f'), 160)                 # spots
    # happi coat, following the round body
    poly([(392, 626), (632, 626), (676, 724), (620, 776), (404, 776), (348, 724)],
         C('#1f3a5f'))
    poly([(456, 620), (512, 716), (568, 620), (614, 626), (512, 756), (410, 626)],
         C('#f3e2c2'))
    poly([(456, 620), (512, 716), (568, 620), (590, 624), (512, 736), (434, 624)],
         C('#e4572e'))
    for dx, dy in ((-118, 690), (118, 690), (-96, 742), (96, 742)):
        circle(512 + dx, dy, 13, C('#f3e2c2'), 200)
        circle(512 + dx, dy, 7, C('#1f3a5f'), 200)
    rect(404, 762, 216, 12, C('#e4572e'))                     # belt hem
    # hachimaki: white curved band, red stripes, knot tails flying right
    bez((636, 338), (714, 300), (764, 330), (744, 392), 28, 15, C('#fff6e6'))
    bez((642, 354), (722, 352), (764, 388), (722, 430), 24, 13, C('#e8dcc2'))
    for k in range(30):
        t = k / 29
        circle(340 + 344 * t, 362 - 46 * math.sin(math.pi * t), 26, C('#7e2f3e'))
    for k in range(30):
        t = k / 29
        circle(340 + 344 * t, 358 - 46 * math.sin(math.pi * t), 23, C('#fff6e6'))
    for k in range(96):
        t = k / 95
        circle(340 + 344 * t, 344 - 46 * math.sin(math.pi * t), 5, C('#d92b2b'))
        circle(340 + 344 * t, 372 - 46 * math.sin(math.pi * t), 5, C('#d92b2b'))
    circle(512, 314, 23, C('#d92b2b'))                        # red disc
    circle(505, 307, 7, C('#ff8a7a'))
    # face: focused, glancing at the noodle pull
    for ex in (440, 584):
        ellipse(ex, 448, 46, 52, C('#ffffff'))
        ellipse(ex + 13, 456, 25, 31, C('#2b160c'))
        circle(ex + 21, 443, 9, C('#ffffff'))
        circle(ex + 4, 468, 5, C('#ffffff'), 200)
    line(392, 386, 478, 404, 15, C('#7e2f3e'))                # determined brows
    line(632, 386, 546, 404, 15, C('#7e2f3e'))
    ellipse(386, 528, 34, 20, C('#ff8fab'), 170)              # blush
    ellipse(638, 528, 34, 20, C('#ff8fab'), 170)
    ellipse(512, 540, 30, 24, C('#7e2f3e'))                   # open "o" of effort
    ellipse(512, 550, 19, 13, C('#c94f5e'))
    bez((468, 588), (492, 574), (512, 588), (534, 574), 7, 7, C('#a63a2e'), 200)

    # ---- big pot (left) with ladle + strainer -----------------------------
    steam(214, 596, 190, 30, 58)
    ellipse(214, 640, 128, 40, C('#3d3d46'))
    poly([(92, 640), (336, 640), (316, 792), (112, 792)], C('#565664'))
    poly([(92, 640), (180, 640), (172, 792), (112, 792)], C('#ffffff'), 36)
    rect(104, 724, 220, 16, C('#3d3d46'))
    ellipse(214, 640, 116, 33, C('#e8a33d'))
    ellipse(214, 636, 96, 25, C('#f7c65c'))
    for dx, dy in ((-52, -4), (8, 6), (58, -6), (-14, -12)):
        ellipse(214 + dx, 640 + dy, 26, 8, C('#ffe3a1'))
    line(212, 580, 262, 668, 13, C('#8a5a2b'))                # ladle handle
    ellipse(268, 678, 30, 17, C('#8a5a2b'))
    ellipse(268, 674, 23, 12, C('#f7c65c'))
    circle(212, 580, 21, C('#f2765c')); circle(212, 580, 21, C('#7e2f3e'), 0)
    # strainer with noodles (arm 2 end)
    line(176, 372, 238, 322, 11, C('#8a5a2b'))
    ellipse(282, 306, 60, 32, C('#6e6e7a'))
    ellipse(282, 300, 52, 25, C('#9a9aa6'))
    ellipse(282, 296, 46, 20, C('#ffe3a1'))
    for i in range(6):
        line(244 + i * 15, 282, 250 + i * 13, 322, 3, C('#6e6e7a'), 190)
    for i in range(7):
        nx = 248 + i * 12
        bez((nx, 316), (nx - 6, 348), (nx + 7, 380), (nx, 408), 6, 5, C('#ffe3a1'))
    for dx, dy in ((246, 442), (284, 466), (320, 440)):
        ellipse(dx, dy, 6, 11, C('#ffd98a'), 210)             # drips
    circle(176, 372, 20, C('#f2765c'))

    # ---- noodle pull (arm 5): chopsticks lift strands from the served bowl
    line(788, 294, 872, 196, 10, C('#5a3418'))
    line(802, 310, 892, 226, 10, C('#5a3418'))
    circle(788, 294, 21, C('#f2765c'))
    for i in range(9):
        top = 812 + i * 6
        bot = 822 + i * 14
        sway = (i % 3 - 1) * 18
        bez((top, 258 + (i % 2) * 12), (top + sway + i * 4, 400),
            (bot - sway, 560), (bot, 684), 7, 6, C('#ffe3a1'))

    # ---- counter ------------------------------------------------------------
    rect(0, 806, W, 218, C('#6b3d1c'))
    rect(0, 806, W, 26, C('#8a5a2b'))
    rect(0, 832, W, 8, C('#4a2a14'))
    for gx in range(40, W, 150):
        rect(gx, 852, 5, 172, C('#000000'), 60)
    for i in range(9):
        rect(30 + i * 118, 872 + (i % 3) * 44, 74, 6, C('#000000'), 42)
    ellipse(512, 820, 470, 30, C('#ffb35c'), 60)              # warm sheen
    # arms 3, 4, 8 redrawn in front of pot/coat/counter so all eight read
    arm((392, 648), (282, 672), (252, 724), (296, 758), 52, 23)
    arm((428, 748), (340, 838), (282, 866), (240, 852), 48, 22)
    arm((470, 736), (404, 812), (386, 856), (398, 884), 50, 23)

    # egg-cracking bowl (arm 3) + egg
    bowl(330, 800, 92)
    steam(330, 786, 110, 20, 48)
    ellipse(300, 734, 21, 15, C('#fff6e6'))
    ellipse(346, 738, 21, 15, C('#f3e2c2'))
    poly([(316, 724), (330, 738), (316, 750)], C('#e8cf96'))
    ellipse(322, 772, 13, 17, C('#ff9d2e'))                   # yolk dropping
    ellipse(322, 792, 20, 7, C('#fff6e6'), 200)
    circle(296, 758, 18, C('#f2765c'))
    # spring-onion dish (arm 4)
    ellipse(232, 836, 52, 18, C('#274b73'))
    ellipse(232, 830, 44, 14, C('#57b34c'))
    for dx, dy in ((-24, -4), (0, -8), (22, -3), (-10, 2), (12, 3)):
        circle(232 + dx, 828 + dy, 7, C('#cdeeb0'))
    for dx, dy in ((286, 812), (306, 792), (268, 786)):
        circle(dx, dy, 6, C('#57b34c'))                       # flying onions
    circle(216, 844, 17, C('#f2765c'))

    # served bowl (arm 6) + bell & ticket (arm 7) + towel (arm 8)
    bowl(884, 692, 86, body='#a62b1f')
    steam(884, 676, 120, 22, 52)
    rect(700, 820, 84, 12, C('#3d3d46'))
    ellipse(742, 820, 40, 30, C('#e8b33d'))
    ellipse(728, 806, 16, 12, C('#fff0b0'))
    circle(742, 788, 9, C('#c94f1e'))
    poly([(770, 742), (824, 756), (812, 826), (758, 812)], C('#fff6e6'))
    for i in range(3):
        line(772, 766 + i * 18, 806, 774 + i * 18, 6, C('#9a9aa6'))
    circle(742, 848, 16, C('#f2765c'))
    poly([(612, 884), (716, 884), (730, 946), (598, 946)], C('#f3e2c2'))
    rect(612, 906, 112, 10, C('#57b34c'))
    circle(398, 884, 17, C('#f2765c'))

    # hero bowl centre-front, chopsticks resting, big steam
    bowl(512, 872, 128, body='#1f3a5f')
    steam(512, 852, 170, 30, 56)
    line(560, 838, 700, 742, 9, C('#5a3418'))
    line(578, 852, 716, 766, 9, C('#5a3418'))

    # ---- customers: cat (right) + small bird (left), backs of heads -------
    ellipse(922, 982, 112, 92, C('#2b2b36'))                  # cat customer
    poly([(846, 932), (868, 848), (906, 920)], C('#2b2b36'))
    poly([(954, 920), (994, 848), (1016, 936)], C('#2b2b36'))
    poly([(860, 912), (872, 874), (894, 910)], C('#ff8fab'))
    poly([(966, 910), (990, 874), (1002, 916)], C('#ff8fab'))
    ellipse(922, 950, 64, 46, C('#3d3d4a'))
    ellipse(848, 928, 34, 18, C('#2b2b36'))                   # paw on the counter
    line(848, 958, 794, 948, 5, C('#c9c9d4'), 180)            # whiskers
    line(848, 978, 796, 984, 5, C('#c9c9d4'), 180)
    ellipse(92, 992, 92, 80, C('#274b73'))                    # bird customer
    circle(92, 928, 56, C('#35618f'))
    poly([(136, 928), (192, 944), (138, 962)], C('#ff9d2e'))  # beak toward counter
    ellipse(74, 900, 26, 16, C('#57b34c'))                    # leaf hat
    circle(108, 920, 8, C('#16283f'))
    circle(111, 917, 3, C('#ffffff'))

    for dx, dy, dr in ((322, 420, 11), (706, 452, 9)):        # effort sweat
        poly([(dx, dy - dr * 2), (dx + dr, dy + dr), (dx - dr, dy + dr)], C('#aee3ff'), 220)
        circle(dx, dy + dr, dr, C('#aee3ff'), 220)
    # ---- sparkles + vignette ------------------------------------------------
    for sx, sy, sr in ((300, 210, 9), (724, 196, 8), (660, 640, 7),
                       (512, 240, 8), (880, 470, 7), (140, 640, 6)):
        poly([(sx, sy - sr * 2), (sx + sr // 2, sy - sr // 2), (sx + sr * 2, sy),
              (sx + sr // 2, sy + sr // 2), (sx, sy + sr * 2), (sx - sr // 2, sy + sr // 2),
              (sx - sr * 2, sy), (sx - sr // 2, sy - sr // 2)], C('#ffe9a8'), 220)
    for i in range(46):
        a = int(120 * (i / 46) ** 2)
        rect(0, i, W, 1, C('#140a06'), a)
        rect(0, H - 1 - i, W, 1, C('#140a06'), a)
        rect(i, 0, 1, H, C('#140a06'), a // 2)
        rect(W - 1 - i, 0, 1, H, C('#140a06'), a // 2)

def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = ((y * SS) * IW + x * SS) * 3
            j = (y * W + x) * 3
            for k in range(3):
                out[j + k] = (buf[i + k] + buf[i + 3 + k] +
                              buf[i + IW * 3 + k] + buf[i + IW * 3 + 3 + k] + 2) // 4
    return out

def write_png(path, px):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

if __name__ == "__main__":
    draw()
    path = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    try:
        n = write_png(path, downsample())
    except OSError:
        path = os.path.join(os.getcwd(), "entry.png")
        n = write_png(path, downsample())
    print(f"wrote {path} {W}x{H} {n} bytes")
