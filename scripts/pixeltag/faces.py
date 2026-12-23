"""Expressions. A face is eyes + mouth + optional extras, drawn like a kaomoji on the dot.

Everything is in face units: the eyes sit near x = -6 and 6, y = -2; the mouth near y = 6.
"""
import numpy as np

from .core import V, blank, blob, cells, ellipse, line, poly, put, spline

#          eyes      mouth      extras
FACES = {
    "neutral": ("dot", "flat"), "happy": ("dot", "smile"), "joy": ("arc", "grin"), "laugh": ("shut", "grin"),
    "smug": ("lid", "smirk"), "wink": ("wink", "smile"), "silly": ("wink", "tongue"), "cat": ("dot", "cat"),
    "love": ("heart", "grin"), "starstruck": ("star", "grin"), "cool": ("shades", "smirk"),
    "surprised": ("wide", "o"), "shocked": ("wide", "gasp"), "nervous": ("dot", "wavy"), "suspicious": ("squint", "flat"),
    "sad": ("sad", "frown"), "crying": ("sad", "gasp", "tears"), "tired": ("half", "flat"), "asleep": ("sleep", "o"),
    "dizzy": ("spiral", "wavy"), "dead": ("cross", "flat"), "blush": ("arc", "smile", "blush"),
    "annoyed": ("half", "frown"), "glare": ("sharp", "frown"), "rage": ("sharp", "teeth"), "roar": ("sharp", "fangs"),
    "furious": ("round", "teeth"), "seething": ("shut", "teeth"), "scream": ("round", "fangs"), "evil": ("sharp", "grin"),
}
EYES = ("dot", "arc", "shut", "lid", "wink", "heart", "star", "shades", "wide", "squint", "sad", "half", "sleep", "spiral", "cross", "sharp", "round")
MOUTHS = ("flat", "smile", "grin", "smirk", "tongue", "cat", "o", "gasp", "wavy", "frown", "teeth", "fangs", "none")


def resolve(expr, custom=None):
    """A name from FACES, one from the story's own "faces", or an "eyes+mouth[+extra]" mix."""
    if custom and expr in custom:
        expr = custom[expr]
    if isinstance(expr, str) and expr in FACES:
        return FACES[expr]
    parts = tuple(expr.split("+")) if isinstance(expr, str) else tuple(expr)
    if len(parts) < 2 or parts[0] not in EYES or parts[1] not in MOUTHS:
        raise SystemExit(f"pixel-tag: no face called '{expr}'. Use one of {', '.join(FACES)}, or mix eyes+mouth: eyes {', '.join(EYES)}; mouths {', '.join(MOUTHS)}.")
    return parts


def features(c, k, parts, beat=0):
    """Returns masks: ink, punched-out highlights, accent, cool."""
    ink, hi, acc, cool = blank(), blank(), blank(), blank()
    eyes, mouth, extra = parts[0], parts[1], set(parts[2:])
    q = lambda x, y: (c[0] + x * k, c[1] + y * k)
    P = lambda *pts: np.array([q(*p) for p in pts])
    L = lambda pts, w, m=ink: line(m, P(*pts), w * k)
    E = lambda x, y, rx, ry, w=None, a=0, b=360, m=ink: ellipse(m, q(x, y), rx * k, ry * k, None if w is None else w * k, a, b)
    curve = lambda pts, w, m=ink: line(m, spline(P(*pts), 8), w * k)
    for s in (-1, 1):
        x = 6 * s
        kind = eyes
        if kind == "wink":
            kind = "dot" if s < 0 else "shut"
        if kind == "dot":
            E(x, -2, 1.9, 2.8)
        elif kind == "round":
            E(x, -1, 2.7, 2.7, 1.7)
            L([(s * 10.5, -9.5), (s * 2.2, -4.6)], 2.1)
        elif kind == "wide":
            E(x, -2.4, 4.0, 4.6, 1.5)
            E(x, -2.0, 1.7, 1.7)
        elif kind == "arc":
            L([(s * 10, -.6), (x, -5.4), (s * 2.4, -.6)], 2.3)
        elif kind == "shut":
            L([(s * 10, -6.4), (s * 3, -2.4), (s * 10, 1.6)], 2.3)
        elif kind == "lid":
            L([(s * 10, -4), (s * 2.4, -4)], 2.4)
            E(x + 1.2, -2, 1.9, 2.0)
        elif kind == "half":
            L([(s * 10, -3), (s * 2.4, -3)], 2.0)
            E(x, -2.2, 2.2, 2.6, None, 0, 180)
        elif kind == "squint":
            L([(s * 10, -2.6), (s * 2.6, -1.4)], 2.2)
            E(x + 1.4, -.4, 1.6, 1.5)
            if s > 0:
                L([(10.4, -9.4), (3, -7.4)], 1.9)
        elif kind == "sad":
            L([(s * 10.4, -5.0), (s * 3.2, -8.6)], 1.9)
            E(x, -1.6, 1.9, 2.4)
        elif kind == "sleep":
            curve([(s * 10, -2.4), (x, .6), (s * 2.4, -2.4)], 2.0)
        elif kind == "cross":
            L([(x - 3, -5), (x + 3, 1)], 2.1)
            L([(x + 3, -5), (x - 3, 1)], 2.1)
        elif kind == "spiral":
            t = np.linspace(0, 3.1 * np.pi, 40)
            line(ink, P(*[(x + s * .5 * a * np.cos(a + beat), -2 + .5 * a * np.sin(a + beat)) for a in t]), 1.25 * k)
        elif kind == "heart":
            poly(acc, P(*heart(x, -1.8, 4.4 + .5 * (beat % 2))))
        elif kind == "star":
            poly(ink, P(*star(x, -2, 5.0 + .4 * (beat % 2), 2.1)))
        elif kind == "sharp":
            poly(ink, P((s * 11, -8.6), (s * 1.8, -1.2), (s * 10.2, 1.2)))
            poly(hi, P((s * 8.6, -3.7), (s * 6.2, -1.9), (s * 8.6, -1.6)))
    if eyes == "shades":
        L([(-11.5, -5), (11.5, -5)], 2.0)
        for s in (-1, 1):
            poly(ink, P((s * 10.8, -5), (s * 1.6, -5), (s * 2.6, .4), (s * 8.6, 1.2)))
            L([(s * 8.6, -3.6), (s * 6.8, -1.8)], 1.2, hi)
    if mouth == "flat":
        L([(-4, 6.4), (4, 6.4)], 2.0)
    elif mouth == "smile":
        curve([(-5.4, 4.4), (0, 8), (5.4, 4.4)], 2.0)
    elif mouth == "frown":
        L([(-4.4, 7.2), (0, 5.4), (4.4, 7.2)], 2.1)
    elif mouth == "smirk":
        curve([(-4.4, 6.6), (1, 7.2), (6, 3.8)], 2.0)
    elif mouth == "wavy":
        L([(-6, 6.6), (-3, 5), (0, 7), (3, 5), (6, 6.6)], 1.7)
    elif mouth == "cat":
        curve([(-5.4, 4.6), (-2.7, 7.4), (0, 4.8)], 1.8)
        curve([(0, 4.8), (2.7, 7.4), (5.4, 4.6)], 1.8)
    elif mouth == "o":
        E(0, 6.4, 2.2, 2.6, 1.6)
    elif mouth == "gasp":
        E(0, 7, 3.6, 4.6)
        E(0, 9.6, 2.2, 1.3, m=acc)
    elif mouth == "tongue":
        curve([(-5.4, 4.6), (0, 6.6), (5.4, 4.6)], 2.0)
        E(2, 8, 2.4, 2.8, m=acc)
    elif mouth == "grin":
        h = 9.2 - 2.6 * (beat % 2)
        poly(ink, P((-8, 3), (8, 3), (7, 3 + h * .55), (3.8, 3 + h * .95), (-3.8, 3 + h * .95), (-7, 3 + h * .55)))
        poly(hi, P((-6.4, 4.1), (6.4, 4.1), (6.2, 5.8), (-6.2, 5.8)))
        if h > 8:
            E(0, 3 + h * .78, 3.4, 1.4, m=acc)
    elif mouth == "teeth":
        poly(ink, P((-8.4, 3.6), (8.4, 3.6), (8.4, 10), (-8.4, 10)))
        for x in (-6, -2, 2, 6):
            for a, b in ((4.9, 6.3), (7.6, 9.0)):
                poly(hi, P((x - 1.4, a), (x + 1.4, a), (x + 1.4, b), (x - 1.4, b)))
    elif mouth == "fangs":
        poly(ink, P((-8.2, 2.8), (8.2, 2.8), (6.8, 9.5), (3.5, 12), (-3.5, 12), (-6.8, 9.5)))
        for x in (-4.4, 4.4):
            poly(hi, P((x - 2.1, 4), (x + 2.1, 4), (x, 8.6)))
    if "tears" in extra:
        for s in (-1, 1):
            y = 2.5 + 2.2 * ((beat + (s > 0)) % 3)
            poly(cool, P((s * 7.6, y - 2.6), (s * 7.6 + 1.9, y + 1.2), (s * 7.6, y + 2.8), (s * 7.6 - 1.9, y + 1.2)))
    if "blush" in extra:
        for s in (-1, 1):
            E(s * 10, 3.4, 2.3, 1.3, m=acc)
    return ink, hi, acc, cool


def heart(x, y, r):
    t = np.linspace(0, 2 * np.pi, 40)
    return [(x + r * .062 * 16 * np.sin(a) ** 3, y - r * .066 * (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a))) for a in t]


def star(x, y, r, r2, n=5):
    return [(x + (r if i % 2 == 0 else r2) * np.sin(i * np.pi / n), y - (r if i % 2 == 0 else r2) * np.cos(i * np.pi / n)) for i in range(2 * n)]


def paint(f, area, c, k, parts, pal, tinted=False, beat=0):
    """Put a face on anything already drawn. area limits it to the body underneath."""
    c = np.round(c) + V(-.4, .4)  # snapping to the grid keeps teeth and pupils crisp while he shakes
    ink, hi, acc, cool = (cells(m, 108) for m in features(c, k, parts, beat))
    f[ink & area] = (*(pal["ink"] if tinted else pal["face"]), 255)
    f[hi & ink & area] = (*(pal["accent"] if tinted else pal["ink"]), 255)
    f[acc & area] = (*(pal["ink"] if tinted else pal["accent"]), 255)
    f[cool & area] = (*pal["cool"], 255)


def head(f, c, rx, ry, seed, pal, parts=None, look=0, k=None, tint=None, beat=0, ring=False):
    b = put(f, blob(c, rx, ry, 0, seed, .022), pal, (3, 2) if rx > 9 else (2, 1), ring=ring, fill=pal[tint] if tint else None)
    if parts:
        paint(f, b, c + V(look, 0), (min(rx, ry) / 15.2) if k is None else k, parts, pal, bool(tint), beat)
    return b
