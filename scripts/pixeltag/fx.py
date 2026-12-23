"""Symbols that float around him: anger veins, sweat, hearts, zzz, notes, words."""
import numpy as np

from . import props
from .core import GH, GW, V, blank, cells, drop_shadow, ellipse, line, poly, put, rng, rot, shift, spline

# 3 x 5 pixel capitals, enough for a shout
FONT = {k: v.split("/") for k, v in {
    "A": "010/101/111/101/101", "B": "110/101/110/101/110", "C": "011/100/100/100/011", "D": "110/101/101/101/110", "E": "111/100/110/100/111",
    "F": "111/100/110/100/100", "G": "011/100/101/101/011", "H": "101/101/111/101/101", "I": "111/010/010/010/111", "J": "001/001/001/101/010",
    "K": "101/101/110/101/101", "L": "100/100/100/100/111", "M": "10001/11011/10101/10001/10001", "N": "1001/1101/1011/1001/1001", "O": "010/101/101/101/010",
    "P": "110/101/110/100/100", "Q": "010/101/101/110/011", "R": "110/101/110/101/101", "S": "011/100/010/001/110", "T": "111/010/010/010/010",
    "U": "101/101/101/101/111", "V": "101/101/101/101/010", "W": "10001/10001/10101/11011/10001", "X": "101/101/010/101/101", "Y": "101/101/010/010/010",
    "Z": "111/001/010/100/111", "0": "111/101/101/101/111", "1": "010/110/010/010/111", "2": "110/001/010/100/111", "3": "110/001/010/001/110",
    "4": "101/101/111/001/001", "5": "111/100/110/001/110", "6": "011/100/111/101/111", "7": "111/001/010/010/010", "8": "111/101/111/101/111",
    "9": "111/101/111/001/110", "!": "1/1/1/0/1", "?": "110/001/010/000/010", ".": "0/0/0/0/1", ",": "0/0/0/1/1", "-": "00/00/11/00/00", "'": "1/1/0/0/0",
    ":": "0/1/0/1/0", "+": "000/010/111/010/000", "#": "101/111/101/111/101", "@": "111/101/111/100/011", "%": "101/001/010/100/101", " ": "00/00/00/00/00"}.items()}


def text_mask(s):
    s = s.upper()
    bad = sorted({c for c in s if c not in FONT})
    if bad:
        raise SystemExit(f"pixel-tag: the shout font has no {' '.join(bad)}")
    cols = []
    for c in s:
        cols.append(np.array([[int(x) for x in r] for r in FONT[c]], np.uint8))
        cols.append(np.zeros((5, 1), np.uint8))
    return np.hstack(cols[:-1])


def text(f, s, c, size, pal, tilt=0.0, role="ink"):
    M = np.kron(text_mask(s), np.ones((size, size), np.uint8))
    H, W = M.shape
    w = np.zeros((GH, GW), bool)
    x0 = int(np.clip(c[0] - W / 2, 1, max(1, GW - W - 4)))
    y0 = int(c[1] - H / 2)
    for x in range(W):
        yo = int(np.clip(y0 + round((x - W / 2) * tilt), 1, GH - H - 3))
        if x0 + x < GW:
            w[yo:yo + H, x0 + x] |= M[:, x] > 0
    f[drop_shadow(w, 1 if size < 2 else 2, 1)] = (*pal["shadow"], 255)
    f[w] = (*pal[role], 255)


def _vein(c, h, a):
    """The manga anger vein: four curved corners bending in towards the middle."""
    m = blank()
    for sx in (-1, 1):
        for sy in (-1, 1):
            P = spline([(.30 * sx, sy), (.33 * sx, .55 * sy), (.55 * sx, .33 * sy), (sx, .30 * sy)], 10) * h
            line(m, c + rot(P, a), h * .30)
    return m


# where symbols sit around a head of radius 15, and how big each slot is
RING = [(V(19, -17), 1.0, 12), (V(-20, -15), .82, -14), (V(23, 8), .7, 20), (V(-23, 9), .62, -18), (V(4, -26), .7, 4)]
KINDS = ("anger", "sweat", "hearts", "stars", "sparkle", "notes", "zzz", "exclaim", "question", "steam", "confetti", "idea", "storm")


def around(f, kind, c, R, t, i, pal, grow=1.0):
    """kind may also be words, e.g. "say:NOPE" or "chant:HA". t counts drawings since it started."""
    scale = R / 15.2
    at = lambda k: c + RING[k][0] * scale
    bob = lambda k: V(0, -1 if (i + k) % 4 < 2 else 1)
    pop = lambda age: 1.3 if age == 0 else 1.0
    if kind.startswith("say:"):
        s = kind[4:]
        size = 3 if len(s) <= 4 and t < 2 else 2
        text(f, s, c + V(0, -R - 10) + bob(0), size, pal, -.04)
    elif kind.startswith("chant:"):
        s = kind[6:]
        for k, (x, y, size, tilt, t0) in enumerate(((35, -17, 2, -.12, 1), (-36, -12, 2, .12, 4), (38, 9, 1, -.1, 7), (-37, 14, 1, .1, 9), (24, -31, 1, -.1, 10))):
            if t >= t0:
                text(f, s, c + V(x, y) * scale * pop(t - t0) ** .2 + bob(k), size, pal, tilt)
    elif kind == "anger":
        for k in range(3):
            age = t - 2 * k
            if age >= 0:
                h = 7.4 * RING[k][1] * grow * pop(age) * (1.08 if (i + k) % 2 else .9)
                w = cells(_vein(at(k), h, RING[k][2] + (6 if (i + k) % 2 else -6)))
                f[shift(w, 1, 1) & ~w] = (*pal["shadow"], 255)
                f[w] = (*pal["accent"], 255)
    elif kind in ("hearts", "stars", "notes", "sparkle"):
        for k in range(5 if kind == "sparkle" else 4):
            age = t - 2 * k
            if age < 0:
                continue
            rise = 0 if kind == "sparkle" else -((age * 1.3) % 12)
            p, s = at(k % 5) + V(1.2 * np.sin(age * .8 + k), rise * .7), RING[k][1] * pop(age)
            if kind == "sparkle":
                r = 5.4 * s * (1 if (i + k) % 3 else .55)
                m = blank()
                poly(m, [p + rot(np.array([[r if j % 2 == 0 else r * .26, 0]]), j * 45)[0] for j in range(8)])
                put(f, m, pal, (1, 1), fill=pal["gold"])
            else:
                props.draw(f, {"hearts": "heart", "stars": "star", "notes": "note"}[kind], np.clip(p, [8, 8], [GW - 10, GH - 10]), pal, 10 * np.sin(age + k), .42 * s, off=(1, 1), halo=False)
    elif kind == "sweat":
        m = blank()
        for k, (x, y) in enumerate(((13, -13), (-15, -10))):
            if t >= 3 * k:
                d = ((t - 3 * k) * 1.1) % 8
                p = c + V(x * scale, y * scale + d)
                poly(m, [p + V(0, -5), p + V(2.6, 0), p + V(1.8, 2.6), p + V(-1.8, 2.6), p + V(-2.6, 0)])
        put(f, m, pal, (1, 1), fill=pal["cool"])
    elif kind == "zzz":
        for k in range(3):
            age = t - 3 * k
            if age >= 0:
                text(f, "Z", c + V(13 + 7 * k, -13 - 8 * k) * scale + V(1.4 * np.sin(age * .7), -((age * .6) % 5)), (2, 2, 3)[k] if k else 1, pal, -.1)
    elif kind in ("exclaim", "question"):
        text(f, {"exclaim": "!", "question": "?"}[kind], c + V(0, -R - 13) + bob(0) * (t > 2), 4 if t == 0 else 3, pal, 0, "accent" if kind == "exclaim" else "ink")
    elif kind == "steam":
        m = blank()
        for sgn in (-1, 1):
            for k in range(3):
                a = (t + k * 2) % 6
                ellipse(m, c + V(sgn * (R + 2 + a * 2.4), -6 - a * 1.5), 1.6 + a * .5, 1.4 + a * .4)
        put(f, m, pal, (1, 1))
    elif kind == "confetti":
        r = rng("confetti", 5)
        for k in range(26):
            a, sp, sz = r.uniform(-np.pi, 0), r.uniform(6, 15), int(r.integers(1, 4))
            role = ("accent", "gold", "cool", "ink")[k % 4]
            p = c + V(np.cos(a) * sp, np.sin(a) * sp) * min(t + 1, 9) * .62 + V(0, .34 * t * t)
            x, y = int(p[0]), int(p[1])
            if 1 < x < GW - 6 and 1 < y < GH - 6:
                f[y:y + (sz if (t + k) % 3 else 1), x:x + sz] = (*pal[role], 255)
    elif kind == "idea":
        props.draw(f, "bulb", c + V(0, -R - 15) + bob(0), pal, 0, .72 * pop(t), off=(2, 1), halo=False)
    elif kind == "storm":
        m = blank()
        p = c + V(0, -R - 12)
        for x, y, rx, ry in ((-9, 1, 7, 5), (0, -3, 9, 7), (9, 1, 7, 5), (0, 3, 14, 4)):
            ellipse(m, p + V(x, y), rx, ry)
        put(f, m, pal, (2, 1), fill=pal["shadow"])
        m = blank()
        for k in range(5):
            y = (i * 3 + k * 5) % 12
            line(m, [p + V(-11 + 5.5 * k, 8 + y), p + V(-12 + 5.5 * k, 11 + y)], 1.3)
        put(f, m, pal, (0, 0), fill=pal["cool"])
    else:
        raise SystemExit(f"pixel-tag: no effect called '{kind}'. Use {', '.join(KINDS)}, say:WORDS or chant:WORDS.")


def dust(f, c, v, seed, age, pal, amount=6):
    r = rng("dust", seed)
    m = blank()
    for _ in range(amount):
        a = np.arctan2(v[1], v[0]) + r.uniform(-1.25, 1.25)
        q = c + V(np.cos(a) * .62, np.sin(a) * 1.1) * (12 + r.uniform(10, 22) * [.25, .75, 1.0][age])
        rad = r.uniform(2.6, 4.6) * [1, .72, .36][age]
        ellipse(m, np.clip(q, [4, 4], [GW - 7, GH - 7]), rad, rad)
    put(f, m, pal, (1, 1))


def crumbs(f, c, seed, t, pal, amount=3, life=5, role="ink"):
    """Bits that fly off and fall, one batch per drawing."""
    for back in range(life):
        if t - back < 0:
            continue
        r = rng("crumb", seed, t - back)
        for _ in range(amount):
            x = int(c[0] + r.uniform(-9, 9) + r.uniform(-1.6, 1.6) * back)
            y = int(c[1] + r.uniform(-5, 6) + .55 * back * back + back)
            w = int(r.integers(1, 3))
            if 2 < x < GW - 5 and 2 < y < GH - 5 and back:
                f[y + 1:y + 1 + w, x + 1:x + 1 + w] = (*pal["shadow"], 255)
                f[y:y + w, x:x + w] = (*pal[role], 255)
