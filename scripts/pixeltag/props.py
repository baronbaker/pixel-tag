"""Things the dot can turn into.

A prop is a list of shapes in local units (about 28 across, y down), painted in order:
    (role, "p", [(x, y), ...])            polygon
    (role, "c", cx, cy, rx, ry)           ellipse
    (role, "r", x0, y0, x1, y1, radius)   rounded box
    (role, "l", [(x, y), ...], width)     line, smoothed if it has more than two points
Roles are palette names: ink, shadow, accent, gold, cool, face. Being plain shapes, props can
turn, squash and stretch without going blurry, and a story can define its own (see "props").
"""
import numpy as np

from .core import SS, V, angle, blank, cells, drop_shadow, line, poly, rot, spline
from .faces import heart, paint, star

I, S, A, G, C, D = "ink", "shadow", "accent", "gold", "cool", "face"

PROPS = {
    "eraser": [(I, "r", -17, -9.5, 17, 9.5, 4), (S, "r", -3.4, -7.2, 14.7, 7.2, 1.6)],
    "pencil": [(I, "p", [(-19, 0), (-10, -5.5), (17, -5.5), (17, 5.5), (-10, 5.5)]), (S, "r", -8, -3.2, 9.5, 3.2, .5), (D, "p", [(-19, 0), (-14.6, -2.8), (-14.6, 2.8)]), (A, "r", 11.5, -5.5, 18, 5.5, 2)],
    "brush": [(I, "r", -2, -2.6, 19, 2.6, 2.4), (S, "r", -5, -4, 0, 4, 1), (A, "p", [(-19, 2), (-13, -4), (-5, -4.6), (-5, 4.6), (-12, 5)])],
    "bucket": [(I, "p", [(-10, -7), (10, -7), (8, 13), (-8, 13)]), (S, "p", [(-7.6, -1), (7.6, -1), (6.4, 10.6), (-6.4, 10.6)]), (I, "c", 0, -7, 10.6, 3.6), (A, "c", 0, -7, 8, 2.2), (A, "l", [(6, -6), (8.5, -1), (8.3, 5)], 3), (I, "l", [(-10, -8), (0, -18), (10, -8)], 1.8)],
    "bomb": [(I, "c", 0, 4, 13, 13), (D, "c", 0, 4, 11, 11), (I, "c", -4.4, -.4, 2.6, 2), (I, "r", -4, -12, 4, -7, 1), (S, "l", [(0, -12), (2, -17), (8, -18)], 2), (G, "c", 10, -18, 3.4, 3.4)],
    "hammer": [(S, "r", -2.6, -6, 2.6, 18, 2), (I, "r", -13, -16, 11, -4, 2), (S, "r", 6.5, -14, 9, -6, .5)],
    "magnet": [(A, "l", [(-9, 12), (-9, -3), (-6, -11), (0, -13), (6, -11), (9, -3), (9, 12)], 7.4), (I, "r", -12.8, 7, -5.2, 13.5, .4), (I, "r", 5.2, 7, 12.8, 13.5, .4)],
    "rocket": [(A, "p", [(-8, 6), (-14, 14), (-5, 12)]), (A, "p", [(8, 6), (14, 14), (5, 12)]), (I, "p", [(0, -19), (5.5, -12), (8, -2), (7, 12), (-7, 12), (-8, -2), (-5.5, -12)]), (C, "c", 0, -4, 3.4, 3.4), (G, "p", [(-4, 13), (4, 13), (0, 20)])],
    "bolt": [(G, "p", [(4, -18), (-10, 2), (-1, 2), (-5, 18), (11, -4), (2, -4), (8, -18)])],
    "flame": [(A, "p", [(0, -18), (6, -9), (11, -2), (11, 8), (6, 15), (-6, 15), (-11, 8), (-10, -1), (-5, -4), (-4, -11)]), (G, "p", [(1, -5), (6, 3), (5, 11), (0, 14), (-5, 11), (-5, 4), (-1, 2)])],
    "heart": [(A, "p", heart(0, 1, 15)), (I, "l", [(-7.5, -5.5), (-9, -2)], 2.4)],
    "star": [(G, "p", star(0, 1, 17, 7.4)), (I, "l", [(-2, -6), (-4, -2)], 1.8)],
    "gem": [(C, "p", [(-14, -4), (-8, -12), (8, -12), (14, -4), (0, 14)]), (I, "p", [(-8, -10.5), (-2, -10.5), (-5, -5), (-11, -5)]), (I, "l", [(-13, -4), (13, -4)], 1.2)],
    "crown": [(G, "p", [(-14, 11), (-15, -8), (-7, 0), (0, -13), (7, 0), (15, -8), (14, 11)]), (A, "c", 0, 5, 2.4, 2.4), (I, "c", -8, 5.4, 1.7, 1.7), (I, "c", 8, 5.4, 1.7, 1.7)],
    "trophy": [(G, "l", [(-9, -9), (-15, -8), (-13, 0), (-7, 2)], 2.4), (G, "l", [(9, -9), (15, -8), (13, 0), (7, 2)], 2.4), (G, "p", [(-10, -13), (10, -13), (8, 0), (3, 5), (-3, 5), (-8, 0)]), (G, "r", -2, 4, 2, 11, .4), (I, "r", -8, 10, 8, 15, 1), (I, "l", [(-5, -9), (-4, -2)], 2)],
    "coin": [(G, "c", 0, 0, 14, 14), (I, "c", 0, 0, 10.6, 10.6), (G, "c", 0, 0, 8.8, 8.8), (I, "r", -1.6, -5.4, 1.6, 5.4, .6)],
    "bulb": [(G, "c", 0, -4, 11.5, 11.5), (G, "p", [(-7, 3), (7, 3), (4.6, 10), (-4.6, 10)]), (S, "r", -4.8, 9.4, 4.8, 15, 1.6), (I, "l", [(-6, -8), (-7.4, -4)], 2.2)],
    "bell": [(G, "p", [(0, -15), (6, -12), (8.5, -4), (9.5, 5), (13, 10), (-13, 10), (-9.5, 5), (-8.5, -4), (-6, -12)]), (I, "c", 0, 12, 3.6, 3), (I, "l", [(-4.4, -7), (-5.4, 0)], 2)],
    "note": [(I, "c", -7, 11, 5.4, 4.2), (I, "c", 9, 8, 5.4, 4.2), (I, "l", [(-2.6, 11), (-2.6, -13)], 2.6), (I, "l", [(13.4, 8), (13.4, -16)], 2.6), (I, "p", [(-3.8, -14), (14.6, -17.4), (14.6, -11), (-3.8, -7.6)])],
    "bubble": [(I, "r", -17, -13, 17, 8, 5), (I, "p", [(-9, 6), (-1, 6), (-11, 15)]), (D, "c", -8, -2.4, 2, 2), (D, "c", 0, -2.4, 2, 2), (D, "c", 8, -2.4, 2, 2)],
    "camera": [(I, "r", -16, -9, 16, 12, 3), (I, "r", -7, -13.5, 5, -7, 1.6), (S, "c", 0, 1.6, 8, 8), (D, "c", 0, 1.6, 5.6, 5.6), (I, "c", -1.8, -.4, 1.6, 1.6), (A, "c", 12, -5, 1.7, 1.7)],
    "gamepad": [(I, "p", [(-15, -7), (-6, -9), (6, -9), (15, -7), (18, 7), (14, 11), (7, 5), (-7, 5), (-14, 11), (-18, 7)]), (D, "r", -12, -3, -4, -.4, .2), (D, "r", -9.3, -5.7, -6.7, 2.3, .2), (A, "c", 11, -3.6, 1.9, 1.9), (C, "c", 7, -.4, 1.9, 1.9)],
    "ghost": [(I, "p", [(0, -16), (7, -14), (12, -7), (12, 14), (8, 10), (4, 14), (0, 10), (-4, 14), (-8, 10), (-12, 14), (-12, -7), (-7, -14)]), (D, "c", -4.6, -4, 2, 3), (D, "c", 4.6, -4, 2, 3)],
    "skull": [(I, "c", 0, -4, 13.5, 12), (I, "r", -7.6, 3, 7.6, 14, 2), (D, "c", -5.4, -3, 3.5, 3.8), (D, "c", 5.4, -3, 3.5, 3.8), (D, "p", [(0, 2), (-1.8, 5.4), (1.8, 5.4)]), (D, "l", [(-2.6, 9), (-2.6, 14)], 1.2), (D, "l", [(2.6, 9), (2.6, 14)], 1.2)],
    "check": [(G, "l", [(-13, 1), (-4, 10)], 6.4), (G, "l", [(-4, 10), (14, -11)], 6.4)],
    "cross": [(A, "l", [(-11, -11), (11, 11)], 6.8), (A, "l", [(11, -11), (-11, 11)], 6.8)],
    "play": [(I, "c", 0, 0, 15, 15), (C, "c", 0, 0, 12.6, 12.6), (I, "p", [(-4.4, -7.4), (8, 0), (-4.4, 7.4)])],
    "cursor": [(I, "p", [(-8, -16), (-8, 10), (-2, 5), (2, 14), (6.4, 12), (2.6, 3.6), (10, 3)]), (D, "p", [(-5.8, -10.6), (-5.8, 5.2), (-1.4, 1.6), (4.6, 1.4)])],
    "gift": [(A, "r", -13, -4, 13, 14, 1), (I, "r", -15, -9, 15, -2, 1), (I, "r", -2.6, -9, 2.6, 14, .2), (G, "l", [(0, -9), (-8, -17), (-9, -10), (0, -9)], 2.6), (G, "l", [(0, -9), (8, -17), (9, -10), (0, -9)], 2.6)],
    "mug": [(I, "l", [(9, -5), (16, -3), (15, 6), (8, 7)], 3), (I, "r", -11, -9, 10, 13, 3), (S, "r", -8.4, -6.6, 7.4, -3, .8), (S, "l", [(-4, -13), (-6, -16), (-3, -19)], 1.8), (S, "l", [(3, -13), (1, -16), (4, -19)], 1.8)],
    "key": [(G, "c", -9, 0, 8.4, 8.4), (D, "c", -9, 0, 3.6, 3.6), (G, "r", -2, -2.4, 18, 2.4, .6), (G, "r", 9, 0, 12, 7.4, .4), (G, "r", 14.6, 0, 17.6, 6, .4)],
}
REST = {"eraser": -47, "pencil": -50, "brush": -50, "rocket": 0, "key": -30}   # the angle each one naturally sits at
FACE_AT = {"heart": (0, -2, .78), "star": (0, 2, .62), "ghost": (0, -3, .78), "bomb": (0, 5, .74), "coin": (0, -1, .72), "bulb": (0, -5, .72), "flame": (0, 5, .62),
           "bucket": (0, 5, .55), "gift": (0, 5, .6), "mug": (-1, 3, .66), "bell": (0, 0, .6), "gem": (0, -2, .66), "rocket": (0, 3, .5), "bubble": (0, -4, .7), "crown": (0, 5, .55), "camera": (0, 1, .5)}
TIP = {"pencil": (-19, 0), "brush": (-19, 2), "eraser": (-17, 0), "cursor": (-8, -16), "key": (18, 0)}      # the end that touches the page


def shapes(name, custom=None):
    if custom and name in custom:
        spec = custom[name]
        return [tuple(s) for s in (spec["shapes"] if isinstance(spec, dict) else spec)]
    if name not in PROPS:
        raise SystemExit(f"pixel-tag: no prop called '{name}'. Built in: {', '.join(PROPS)}. Or define it under \"props\" in the story.")
    return PROPS[name]


def _outline(kind, d):
    if kind == "p":
        return np.array(d[0], float)
    if kind == "c":
        t = np.linspace(0, 2 * np.pi, 48)
        return np.c_[d[0] + d[2] * np.cos(t), d[1] + d[3] * np.sin(t)]
    x0, y0, x1, y1, r = d
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    t = np.linspace(0, np.pi / 2, 8)
    return np.vstack([np.c_[cx + r * np.cos(t + q * np.pi / 2), cy + r * np.sin(t + q * np.pi / 2)] for cx, cy, q in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 1), (x0 + r, y0 + r, 2), (x1 - r, y0 + r, 3))])


def draw(f, name, c, pal, ang=None, s=1.0, v=None, stretch=1.0, off=(3, 2), halo=True, custom=None, face=None, beat=0, flip=False, fill=None):
    """Draw a prop centred on c. v and stretch squash or stretch it along its motion."""
    import cv2
    spec = shapes(name, custom)
    ang = REST.get(name, 0) if ang is None else ang
    ang = -ang if flip else ang  # a true mirror image: the working end stays at the bottom

    def T(P):
        P = np.asarray(P, float) * [(-1 if flip else 1) * s, s]
        P = rot(P, ang)
        if v is not None and stretch != 1:
            a = angle(v)
            P = rot(rot(P, -a) * [stretch, 1 / stretch ** .7], a)
        return P + c
    layers, body = [], None
    for role, kind, *d in spec:
        m = blank()
        if kind == "l":
            P = np.array(d[0], float)
            line(m, T(spline(P, 8) if len(P) > 2 else P), d[1] * s)
            for e in (P[0], P[-1]):  # round caps
                t = np.linspace(0, 2 * np.pi, 16)
                poly(m, T(e + np.c_[np.cos(t), np.sin(t)] * d[1] / 2))
        else:
            poly(m, T(_outline(kind, d)))
        b = cells(m, 112)
        layers.append((role, b))
        body = b if body is None else body | b
    if halo:
        f[cv2.dilate(body.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
    f[drop_shadow(body, *off)] = (*pal["shadow"], 255)
    for role, b in layers:
        f[b] = (*pal[fill or role], 255)
    if face:
        x, y, k = FACE_AT.get(name, (0, 0, .6))
        if name in ("ghost", "bubble"):  # these have eyes or dots of their own
            f[body] = (*pal["ink"], 255)
        dark = name in ("bomb",)
        paint(f, body, c + rot(np.array([[x * s, y * s]]), ang)[0], k * s, face, pal, dark, beat)
    return body


def tip(name, c, ang=None, s=1.0):
    """Where the working end of a tool lands when its centre is at c."""
    p = np.array(TIP.get(name, (0, 0)), float) * s
    return c + rot(p[None], REST.get(name, 0) if ang is None else ang)[0]
