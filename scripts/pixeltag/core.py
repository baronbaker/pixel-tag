"""Grid, drawing primitives and compositing.

Everything is drawn as an antialiased mask at SS times the pixel grid, then averaged
down and thresholded. That is what makes the pixels look placed rather than scaled.
A finished drawing is a GH x GW x 4 uint8 array in BGRA with alpha 0 or 255.
"""
import zlib

import cv2
import numpy as np

GW, GH, SS = 240, 135, 8  # 240 x 135 cells; 8 output pixels per cell is 1920 x 1080


def V(x, y):
    return np.array([float(x), float(y)])


def rng(*key):
    """Deterministic randomness: the same key always gives the same wobble."""
    return np.random.default_rng(zlib.crc32(repr(key).encode()))


def blank():
    return np.zeros((GH * SS, GW * SS), np.uint8)


def canvas():
    return np.zeros((GH, GW, 4), np.uint8)


def cells(mask, threshold=118):
    return cv2.resize(mask, (GW, GH), interpolation=cv2.INTER_AREA) > threshold


def rot(points, degrees):
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    return np.asarray(points, float) @ np.array([[c, s], [-s, c]])


def angle(v):
    return float(np.degrees(np.arctan2(v[1], v[0])))


def spline(points, per=14):
    """Catmull-Rom through the points. A repeated point makes a hard corner."""
    P = np.asarray(points, float)
    if len(P) < 3:
        return np.linspace(P[0], P[-1], max(2, per))
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, per, endpoint=False)[:, None]
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        if (b == c).all():
            continue
        if (a == b).all():
            a = 2 * b - c
        if (c == d).all():
            d = 2 * c - b
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [P[-1:]])


def arclen(p):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return d / max(d[-1], 1e-9)


def poly(mask, points):
    cv2.fillPoly(mask, [np.round(np.asarray(points) * SS).astype(np.int32)], 255)


def line(mask, points, width, closed=False):
    cv2.polylines(mask, [np.round(np.asarray(points, float) * SS).astype(np.int32)], closed, 255, max(1, int(width * SS)))


def ellipse(mask, c, rx, ry, width=None, start=0, end=360):
    t = np.radians(np.linspace(start, end, 40))
    P = np.c_[c[0] + rx * np.cos(t), c[1] + ry * np.sin(t)]
    poly(mask, P) if width is None else line(mask, P, width)


def nib_stroke(mask, path, widths, tilt=-38):
    """Drag a chisel nib along a path. widths is an (n, 2) array of long and short axes."""
    q = path * SS
    for i in range(len(q) - 1):
        lo, sh = widths[i]
        e = cv2.ellipse2Poly((0, 0), (max(1, int(lo * SS / 2)), max(1, int(sh * SS / 2))), tilt, 0, 360, 15)
        cv2.fillConvexPoly(mask, cv2.convexHull(np.vstack([e + q[i], e + q[i + 1]]).astype(np.int32)), 255)


def rough(mask, seed, amount):
    """Push the edges around with smooth noise so no two drawings match."""
    r = np.random.default_rng(seed)
    h, w = mask.shape
    n = [cv2.resize(r.normal(0, 1, (GH // 5, GW // 5)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * amount * SS for _ in "xy"]
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(mask, X + n[0], Y + n[1], cv2.INTER_LINEAR)


def blob(c, rx, ry, a, seed, wobble=.05):
    r = rng("blob", seed)
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    w = 1 + sum(r.uniform(.3, 1) * wobble * np.sin(k * t + r.uniform(0, 6.3)) for k in (2, 3, 4))
    m = blank()
    poly(m, c + rot(np.c_[rx * w * np.cos(t), ry * w * np.sin(t)], a))
    return m


def teardrop(head, tail, rx, ry, seed):
    """A dot stretched along its motion, with a tapered tail: the basic smear frame."""
    a = angle(head - tail)
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    e = rot(np.c_[rx * np.cos(t), ry * np.sin(t)], a)
    m = blank()
    poly(m, cv2.convexHull(np.vstack([head + e, tail + e * .22]).astype(np.float32))[:, 0])
    return rough(m, 500 + seed, .3)


def shift(m, dx, dy):
    o = np.zeros_like(m)
    H, W = m.shape
    o[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = m[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
    return o


def drop_shadow(b, dx, dy):
    g = shift(b, 1, 0)
    for k in range(1, dx + 1):
        g |= shift(b, k, int(round(dy * k / dx)))
    return g


def put(f, mask, pal, off=(2, 1), inset=None, halo=False, ring=False, fill=None):
    """Composite one object: optional knock-out, hard shadow, fill, tinted inset."""
    b = cells(mask) if mask.dtype == np.uint8 else mask
    if ring:  # thin outline, only where it sits on ink, so the dot does not melt into the line
        h = cv2.dilate(b.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        f[h & (f[:, :, 3] > 0)] = (*pal["shadow"], 255)
    if halo:
        f[cv2.dilate(b.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
    f[drop_shadow(b, *off)] = (*pal["shadow"], 255)
    f[b] = (*(pal["ink"] if fill is None else fill), 255)
    if inset is not None:
        f[cells(inset) & b] = (*pal["shadow"], 255)
    return b


def hexcolor(s):
    s = s.lstrip("#")
    return int(s[4:6], 16), int(s[2:4], 16), int(s[0:2], 16)  # BGR
