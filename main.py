import os
import struct
import zlib
from math import cos, pi, sin, sqrt

S = 2
W = 1024 * S
H = 1024 * S
pix = bytearray(W * H * 3)

INK = (43, 34, 38)
WALL = (255, 238, 205)
WALL2 = (248, 220, 171)
TILE = (238, 205, 154)
TABLE = (178, 111, 63)
TABLE_D = (143, 82, 43)
TABLE_L = (205, 139, 82)
CAT = (244, 139, 48)
CAT_L = (255, 190, 92)
CREAM = (255, 230, 184)
STRIPE = (190, 82, 35)
PINK = (244, 128, 145)
TEAL = (0, 151, 161)
TEAL_D = (0, 105, 116)
COFFEE = (82, 44, 24)
COFFEE_L = (126, 76, 42)
GOLD = (245, 190, 45)
BLUE = (112, 190, 235)
WHITE = (255, 255, 255)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def X(v):
    return int(round(v * S))


def span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = clamp(int(x0), 0, W - 1)
    x1 = clamp(int(x1), 0, W - 1)
    if x1 < x0:
        x0, x1 = x1, x0
    r, g, b = color
    base = y * W * 3
    for x in range(x0, x1 + 1):
        i = base + x * 3
        pix[i] = r
        pix[i + 1] = g
        pix[i + 2] = b


def rect(x, y, w, h, color):
    for yy in range(X(y), X(y + h)):
        span(yy, X(x), X(x + w) - 1, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = X(cx), X(cy), max(1, X(rx)), max(1, X(ry))
    for yy in range(cy - ry, cy + ry + 1):
        t = (yy - cy) / ry
        if -1 <= t <= 1:
            dx = int(rx * sqrt(1 - t * t))
            span(yy, cx - dx, cx + dx, color)


def ellipse_outline(cx, cy, rx, ry, width, color):
    cx, cy, rx, ry = X(cx), X(cy), max(1, X(rx)), max(1, X(ry))
    w = max(1, X(width))
    irx, iry = max(1, rx - w), max(1, ry - w)
    for yy in range(cy - ry, cy + ry + 1):
        t = (yy - cy) / ry
        if not -1 <= t <= 1:
            continue
        dx = int(rx * sqrt(1 - t * t))
        ti = (yy - cy) / iry
        if -1 <= ti <= 1:
            idx = int(irx * sqrt(1 - ti * ti))
            span(yy, cx - dx, cx - idx, color)
            span(yy, cx + idx, cx + dx, color)
        else:
            span(yy, cx - dx, cx + dx, color)


def polygon(points, color):
    pts = [(X(x), X(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, nodes[i], nodes[i + 1], color)


def segment(p, q, width, color):
    x1, y1 = X(p[0]), X(p[1])
    x2, y2 = X(q[0]), X(q[1])
    dx, dy = x2 - x1, y2 - y1
    length = sqrt(dx * dx + dy * dy) or 1
    nx, ny = -dy / length, dx / length
    r = X(width) / 2
    polygon([
        ((x1 + nx * r) / S, (y1 + ny * r) / S),
        ((x2 + nx * r) / S, (y2 + ny * r) / S),
        ((x2 - nx * r) / S, (y2 - ny * r) / S),
        ((x1 - nx * r) / S, (y1 - ny * r) / S),
    ], color)
    ellipse(p[0], p[1], width / 2, width / 2, color)
    ellipse(q[0], q[1], width / 2, width / 2, color)


def polyline(points, width, color, closed=False):
    for i in range(len(points) - 1):
        segment(points[i], points[i + 1], width, color)
    if closed and len(points) > 2:
        segment(points[-1], points[0], width, color)


def bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((
            u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
            u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1],
        ))
    return out


def smooth_closed(points, samples=10):
    out = []
    n = len(points)
    for i in range(n):
        p0 = points[(i - 1) % n]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2*p0[0] - 5*p1[0] + 4*p2[0] - p3[0]) * t2 + (-p0[0] + 3*p1[0] - 3*p2[0] + p3[0]) * t3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2*p0[1] - 5*p1[1] + 4*p2[1] - p3[1]) * t2 + (-p0[1] + 3*p1[1] - 3*p2[1] + p3[1]) * t3),
            ))
    return out


def rotated_ellipse_points(cx, cy, rx, ry, deg, n=72):
    a = deg * pi / 180
    ca, sa = cos(a), sin(a)
    return [
        (cx + rx * cos(t) * ca - ry * sin(t) * sa,
         cy + rx * cos(t) * sa + ry * sin(t) * ca)
        for t in [2 * pi * i / n for i in range(n)]
    ]


def paw_print(cx, cy, scale, color):
    ellipse(cx, cy, 18 * scale, 13 * scale, color)
    for dx, dy in [(-20, -13), (-7, -19), (7, -19), (20, -13)]:
        ellipse(cx + dx * scale, cy + dy * scale, 6 * scale, 8 * scale, color)


def draw():
    # Kitchen wall and table.
    rect(0, 0, 1024, 625, WALL)
    for y in range(0, 625, 92):
        rect(0, y, 1024, 5, TILE)
    for x in range(40, 1024, 128):
        rect(x, 0, 5, 625, TILE)
    rect(0, 0, 1024, 46, WALL2)
    polygon([(0, 612), (1024, 586), (1024, 1024), (0, 1024)], TABLE)
    polygon([(0, 612), (1024, 586), (1024, 640), (0, 668)], TABLE_L)
    for x0, y0, x1, y1 in [(30, 730, 990, 700), (20, 815, 1010, 782), (10, 910, 1020, 875)]:
        polyline([(x0, y0), (x1, y1)], 7, TABLE_D)
    ellipse(500, 858, 330, 42, (151, 95, 55))

    # Coffee spill, with a betraying trail of paw prints.
    spill = smooth_closed([(560, 845), (650, 800), (790, 798), (910, 825), (945, 868), (845, 908), (680, 912), (585, 890)], 12)
    polygon(spill, INK)
    polygon([(x, y - 5) for x, y in spill], COFFEE)
    polygon(smooth_closed([(625, 848), (735, 822), (860, 838), (895, 865), (790, 890), (665, 884)], 10), COFFEE_L)
    ellipse(745, 848, 82, 13, (190, 128, 83))
    ellipse(850, 865, 48, 9, (190, 128, 83))
    for x, y, r in [(540, 885, 13), (960, 888, 16), (930, 808, 10), (560, 932, 11), (800, 930, 9)]:
        ellipse(x, y, r, r * 0.62, COFFEE)
    paw_print(500, 918, 0.9, COFFEE)
    paw_print(415, 945, 1.0, COFFEE)
    paw_print(330, 965, 1.1, COFFEE)

    # Cat body.
    body = smooth_closed([(292, 765), (302, 575), (365, 438), (505, 425), (588, 548), (612, 765), (540, 852), (355, 852)], 12)
    polygon(body, INK)
    polygon([(450 + (x - 450) * 0.955, 645 + (y - 645) * 0.955) for x, y in body], CAT)
    ellipse(450, 690, 105, 150, CREAM)
    ellipse(315, 790, 82, 62, CAT_L)
    ellipse(590, 790, 82, 62, CAT_L)
    for x in [335, 365, 535, 565]:
        polyline([(x, 560), (x - 8, 640)], 13, STRIPE)
    ellipse(305, 850, 78, 38, INK)
    ellipse(305, 846, 68, 30, CAT_L)
    ellipse(600, 850, 78, 38, INK)
    ellipse(600, 846, 68, 30, CAT_L)
    for x in [275, 305, 335, 570, 600, 630]:
        polyline([(x, 828), (x, 852)], 5, INK)

    # Tail curls around the left side, clear of the mug and spill.
    tail = bezier((318, 768), (205, 792), (198, 884), (322, 908), 30)
    polyline(tail, 54, INK)
    polyline(tail, 40, CAT)
    for p in [(232, 822), (228, 864), (268, 894)]:
        ellipse(p[0], p[1], 11, 20, STRIPE)

    # Ears, flattened in alarm.
    polygon([(305, 292), (198, 224), (340, 184)], INK)
    polygon([(300, 278), (230, 232), (330, 205)], CAT)
    polygon([(292, 262), (252, 236), (318, 220)], PINK)
    polygon([(555, 292), (662, 224), (520, 184)], INK)
    polygon([(560, 278), (630, 232), (530, 205)], CAT)
    polygon([(568, 262), (608, 236), (542, 220)], PINK)

    # Head and guilty face.
    ellipse(430, 355, 207, 172, INK)
    ellipse(430, 355, 194, 159, CAT)
    ellipse(430, 438, 118, 73, CREAM)
    for x in [390, 430, 470]:
        polyline([(x, 218), (x - 6, 260)], 13, STRIPE)
    ellipse(355, 352, 50, 60, INK)
    ellipse(355, 352, 43, 53, WHITE)
    ellipse(505, 352, 50, 60, INK)
    ellipse(505, 352, 43, 53, WHITE)
    ellipse(376, 368, 21, 30, INK)
    ellipse(526, 368, 21, 30, INK)
    ellipse(383, 356, 7, 10, WHITE)
    ellipse(533, 356, 7, 10, WHITE)
    polyline([(312, 292), (388, 272)], 13, INK)
    polyline([(472, 272), (548, 292)], 13, INK)
    polygon([(408, 405), (452, 405), (430, 430)], INK)
    polygon([(415, 408), (445, 408), (430, 424)], PINK)
    polyline(bezier((430, 438), (458, 450), (486, 446), (505, 430), 18), 7, INK)
    polyline(bezier((430, 438), (405, 448), (388, 446), (378, 436), 14), 7, INK)
    polygon([(486, 443), (499, 443), (491, 462)], WHITE)
    for y in [405, 430, 455]:
        polyline([(300, y), (180, y - 18)], 5, INK)
        polyline([(560, y), (680, y - 18)], 5, INK)

    # Crooked halo and a bead of sweat: innocence, attempted.
    halo = rotated_ellipse_points(442, 142, 128, 30, -14)
    polyline(halo, 17, INK, closed=True)
    polyline(halo, 10, GOLD, closed=True)
    polygon([(656, 232), (640, 272), (672, 272)], INK)
    ellipse(656, 288, 22, 27, INK)
    polygon([(656, 244), (646, 272), (666, 272)], BLUE)
    ellipse(656, 288, 15, 20, BLUE)
    ellipse(649, 282, 5, 9, WHITE)

    # Knocked-over mug, shifted right so its rim and spill stay readable.
    handle = bezier((872, 610), (978, 622), (972, 745), (888, 735), 28)
    polyline(handle, 42, INK)
    polyline(handle, 27, TEAL)
    polygon([(705, 603), (890, 584), (914, 762), (726, 792)], INK)
    polygon([(714, 613), (880, 596), (900, 750), (732, 778)], TEAL)
    polygon([(750, 620), (790, 614), (800, 760), (765, 766)], (94, 205, 205))
    rim = rotated_ellipse_points(712, 696, 50, 100, -7)
    polygon(rim, INK)
    polygon(rotated_ellipse_points(712, 696, 41, 90, -7), TEAL_D)
    polygon(rotated_ellipse_points(712, 696, 31, 76, -7), CREAM)
    polygon(rotated_ellipse_points(706, 714, 23, 59, -7), COFFEE)
    stream = smooth_closed([(712, 772), (738, 796), (732, 836), (706, 854), (692, 816), (700, 790)], 8)
    polygon(stream, COFFEE)
    for a, b in [((670, 610), (640, 575)), ((705, 600), (695, 555)), ((740, 610), (765, 570))]:
        polyline([a, b], 8, INK)
    for p0, p1, p2, p3 in [((748, 612), (728, 568), (758, 540), (742, 498)), ((828, 600), (808, 558), (838, 532), (824, 492))]:
        polyline(bezier(p0, p1, p2, p3, 24), 8, (205, 222, 224))

    # Raised paw in a shrug.
    arm = bezier((335, 625), (255, 578), (228, 518), (236, 468), 24)
    polyline(arm, 64, INK)
    polyline(arm, 50, CAT)
    ellipse(236, 448, 52, 62, INK)
    ellipse(236, 448, 43, 53, CAT_L)
    ellipse(236, 466, 20, 16, PINK)
    for x, y in [(210, 430), (236, 422), (262, 430)]:
        ellipse(x, y, 9, 12, PINK)

    # Other paw, caught beside the rim and dripping coffee.
    arm_shape = smooth_closed([(545, 622), (602, 648), (650, 688), (674, 718), (640, 740), (566, 700), (536, 660)], 8)
    polygon(arm_shape, INK)
    polygon(smooth_closed([(554, 634), (604, 659), (645, 694), (660, 714), (638, 726), (568, 690), (546, 660)], 8), CAT)
    paw = rotated_ellipse_points(662, 720, 60, 37, 18)
    polygon(paw, INK)
    polygon(rotated_ellipse_points(662, 720, 51, 29, 18), CAT_L)
    polygon(rotated_ellipse_points(678, 734, 36, 17, 18), COFFEE)
    for x in [638, 662, 686]:
        polyline([(x, 706), (x + 7, 726)], 5, INK)
    for x, y in [(642, 760), (666, 770)]:
        polygon([(x, y), (x - 6, y + 14), (x + 6, y + 14)], COFFEE)
        ellipse(x, y + 18, 7, 9, COFFEE)

    # Coffee beans for the final clue.
    for cx, cy, deg in [(150, 875, 25), (190, 905, -20), (950, 790, 35), (120, 790, -35)]:
        polygon(rotated_ellipse_points(cx, cy, 22, 15, deg), COFFEE)
        polyline([(cx - 12, cy), (cx + 12, cy)], 4, COFFEE_L)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            oi = (y * 1024 + x) * 3
            si = ((y * 2) * W + x * 2) * 3
            for c in range(3):
                out[oi + c] = (pix[si + c] + pix[si + 3 + c] + pix[si + W * 3 + c] + pix[si + W * 3 + 3 + c] + 2) // 4
    return out


def quantize(rgb, colors=192):
    hist = {}
    for i in range(0, len(rgb), 3):
        key = (rgb[i], rgb[i + 1], rgb[i + 2])
        hist[key] = hist.get(key, 0) + 1
    boxes = [list(hist.items())]
    while len(boxes) < colors:
        best = None
        best_score = -1
        for idx, box in enumerate(boxes):
            if len(box) < 2:
                continue
            ranges = []
            for c in range(3):
                vals = [item[0][c] for item in box]
                ranges.append(max(vals) - min(vals))
            score = max(ranges) * sum(item[1] for item in box)
            if score > best_score:
                best_score = score
                best = (idx, ranges.index(max(ranges)))
        if best is None:
            break
        idx, channel = best
        box = sorted(boxes.pop(idx), key=lambda item: item[0][channel])
        total = sum(item[1] for item in box)
        acc = 0
        cut = 1
        for j, item in enumerate(box):
            acc += item[1]
            if acc >= total / 2:
                cut = max(1, min(j + 1, len(box) - 1))
                break
        boxes.append(box[:cut])
        boxes.append(box[cut:])
    palette = []
    for box in boxes:
        total = sum(item[1] for item in box)
        palette.append(tuple(sum(item[0][c] * item[1] for item in box) // total for c in range(3)))
    cache = {}
    indexed = bytearray(1024 * 1024)
    for p in range(1024 * 1024):
        i = p * 3
        key = (rgb[i], rgb[i + 1], rgb[i + 2])
        found = cache.get(key)
        if found is None:
            found = min(range(len(palette)), key=lambda j: (key[0]-palette[j][0])**2 + (key[1]-palette[j][1])**2 + (key[2]-palette[j][2])**2)
            cache[key] = found
        indexed[p] = found
    return palette, indexed


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def filtered(indexed):
    rows = []
    prev = bytes(1024)
    for y in range(1024):
        row = bytes(indexed[y * 1024:(y + 1) * 1024])
        candidates = []
        candidates.append((0, row))
        candidates.append((1, bytes((row[i] - (row[i - 1] if i else 0)) & 255 for i in range(1024))))
        candidates.append((2, bytes((row[i] - prev[i]) & 255 for i in range(1024))))
        candidates.append((3, bytes((row[i] - (((row[i - 1] if i else 0) + prev[i]) // 2)) & 255 for i in range(1024))))
        candidates.append((4, bytes((row[i] - paeth(row[i - 1] if i else 0, prev[i], prev[i - 1] if i else 0)) & 255 for i in range(1024))))
        kind, data = min(candidates, key=lambda item: sum(v if v < 128 else 256 - v for v in item[1]))
        rows.append(bytes([kind]) + data)
        prev = row
    return b"".join(rows)


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def png_bytes(palette, indexed):
    plte = b"".join(bytes(color) for color in palette)
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 3, 0, 0, 0)
    idat = zlib.compress(filtered(indexed), 9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"PLTE", plte) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def main():
    draw()
    palette, indexed = quantize(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png_bytes(palette, indexed))


if __name__ == "__main__":
    main()
