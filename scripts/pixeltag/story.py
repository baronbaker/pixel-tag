"""The storyboard engine.

A story is a list of beats. The dot is always at some place, in some form (dot, face or a prop),
and every beat starts from where the last one left him, so beats can go in any order. Each beat
is turned into drawings: how long to hold it, how the name looks, and what goes on top.

Timing, at 60 frames a second: ordinary drawings are held 4 or 5 frames (the hand-drawn look),
smears 3, and hits longer than smears, because the pause is what sells the speed.
"""
import cv2
import numpy as np

from . import faces, fx, props
from .core import (GH, GW, SS, V, angle, arclen, blank, blob, canvas, cells, drop_shadow, ellipse, line, poly, put, rng, rot, rough, shift, spline, teardrop)
from .lettering import Lettering

CENTER = V(120, 68)
R0 = 15.2   # radius of the face
DOT = 5.7   # radius of the plain dot

BEATS = {  # verb: allowed settings
    "enter": "at style as", "exit": "style", "write": "seconds with", "title": "style", "move": "to style seconds",
    "face": "look at style seconds shake tint gaze size", "become": "prop seconds face tint at size", "idle": "seconds shake", "wait": "seconds",
    "laugh": "word seconds", "say": "text seconds", "erase": "strokes", "explode": "seconds", "stomp": "", "eat": "", "twirl": "", "paint": "color", "shake_name": "seconds",
}
TOOLS = ("eraser", "pencil", "brush", "hammer", "key")


class Story:
    def __init__(self, cfg):
        self.cfg, self.pal, self.custom = cfg, cfg["_palette"], cfg["props"]
        self.beats = [self._check(n, b) for n, b in enumerate(cfg["story"])]
        words = " ".join(str(b.get("at", "")) + " " + str(b.get("to", "")) for b in self.beats)
        room = {s for s in ("right", "left", "above", "below") if s in words}
        self.L = Lettering(cfg, room) if cfg["name"] else None
        self.T, self.clock = [], []           # drawings: (hold, name spec, layers); and the wiggle clock
        self.name, self.fill = None, "ink"    # what is on the page
        self.pos, self.form, self.expr, self.tint, self.size, self.gaze, self.flip = CENTER, None, None, None, 1.0, 0, False
        self.carry = None                     # an expression worn while being a prop
        ages = {}
        for b in self.beats:
            self.pace = float(b.get("pace", cfg["pace"]))
            self.fx = b.get("fx") or []
            self.fx = [self.fx] if isinstance(self.fx, str) else self.fx
            self.fx_age = {k: ages.get(k, 0) for k in self.fx}   # symbols carried over from the last beat do not start again
            getattr(self, "b_" + b["do"])(**{k: v for k, v in b.items() if k not in ("do", "fx", "pace", "note")})
            ages = self.fx_age
        self.pace = 1
        self.add(5, self.me(self.pos))        # whatever is on screen at the end stays there
        t = 0
        for h, *_ in self.T:
            self.clock.append(100 + t // 5)
            t += h
        self.frames = t

    @staticmethod
    def _check(n, b):
        verb = b.get("do")
        if verb not in BEATS:
            raise SystemExit(f"pixel-tag: beat {n + 1} says do: {verb!r}. Beats are {', '.join(BEATS)}.")
        bad = set(b) - {"do", "fx", "pace", "note"} - set(BEATS[verb].split())
        if bad:
            raise SystemExit(f"pixel-tag: beat {n + 1} ({verb}) does not take {sorted(bad)[0]!r}. It takes: {BEATS[verb] or 'nothing'}, plus fx and pace.")
        return b

    # ================================================================== timeline
    def add(self, hold, layers, name="same"):
        self.T.append((max(2, int(round(hold / self.pace))), self.name if name == "same" else name, layers))

    @property
    def holds(self):
        return [h for h, *_ in self.T]

    def label(self, i):
        return self.T[i][2][-1][0] if self.T[i][2] else "-"

    def render(self, i):
        _, name, layers = self.T[i]
        f = canvas()
        if name and self.L:
            self._name(f, self.clock[i], **name)
        for fn, *a in layers:
            getattr(self, "l_" + fn)(f, i, *a)
        return f

    # ================================================================== the name
    def _name(self, f, clock, u=2, before=None, pen=None, off=(0, 0), wipe=None, motion=None, twirl=None, fill="ink", recolor=None):
        mv = (lambda g, c: self._motion(g, c, *motion)) if motion else None
        heavy, light, p, rad, lift = self.L.draw(u, clock, mv)
        if twirl:
            put(f, self._swirl(np.maximum(heavy, light), *twirl), self.pal, (2, 1), fill=self.pal[fill])
            return
        b, s = cells(heavy), cells(light, 105)
        if off != (0, 0):
            b, s = shift(b, *off), shift(s, *off)
        gone = cells(self._path_mask(wipe)) if wipe else None
        if gone is not None:
            b, s = b & ~gone, s & ~gone
        g = shift(b, 2, 1) | shift(b, 1, 1) | shift(b, 1, 0) | shift(s, 1, 1)
        if gone is not None:
            g &= ~gone
        f[g] = (*self.pal["shadow"], 255)
        f[b | s] = (*self.pal[fill], 255)
        if recolor:
            role, path = recolor
            f[(b | s) & cells(self._path_mask(path))] = (*self.pal[role], 255)
        if pen:
            v = p - (self.L.draw(before, clock)[2] if before else self.L.start(clock))
            if pen == "dot":
                st = min(1.42, 1 + np.hypot(*v) * .016)
                put(f, blob(p, rad * st, rad / st ** .8, angle(v), clock, .05 if rad > 4 else .03), self.pal, (4, 3) if lift else (2, 2) if rad > 4 else (1, 1), ring=True)
            else:
                a = props.REST.get(pen, 0) + float(np.clip(v[0] * .5, -9, 9))
                props.draw(f, pen, p + (p - props.tip(pen, p, a, .82)) + V(0, -4 if lift else 0), self.pal, a, .82, custom=self.custom, halo=True)

    def _motion(self, g, c, kind, t, *a):
        order = list(self.L.G).index(g)
        r = rng("motion", g, self.cfg["seed"])
        if kind == "tremble":
            q = rng("tremble", g, t).uniform(-1, 1, 3) * a[0]
            return V(q[0], q[1]), q[2] * 3, 1
        if kind == "pop":
            age = t - order
            return None if age < 0 else (V(0, (-5, 1, 0)[min(age, 2)]), (8, -4, 0)[min(age, 2)] * (1 if order % 2 else -1), (1.35, .92, 1)[min(age, 2)])
        if kind == "burst":
            d = c - V(*a[0])
            d = d / max(np.hypot(*d), 1) + V(r.uniform(-.5, .5), r.uniform(-.7, .2))
            q = V(d[0] * 17 * t, d[1] * 13 * t + .9 * t * t)
            half = self.L.G[g]["size"] * .55
            inside = half + 2 < c[0] + q[0] < GW - half - 5 and half + 1 < c[1] + q[1] < GH - half - 4
            return None if t and (not inside or t > 8 or half > 34) else (q, r.uniform(-34, 34) * t, 1 - .04 * t)
        age = t - int(abs(c[0] - a[0][0]) / 26)  # drop: the shock travels outwards, each letter hops, then falls away
        if age < 0:
            return V(0, 0), 0, 1
        y = -9 * age + 2.6 * age * age
        return None if age > 7 or c[1] + y > GH - 16 else (V(r.uniform(-2, 2) * age, y), r.uniform(-16, 16) * age, 1 - .055 * age)

    def _swirl(self, m, ang, sx, sy, sharp):
        x0, y0, x1, y1 = self.L.box
        cx, cy, rr = (x0 + x1) / 2 * SS, (y0 + y1) / 2 * SS, max(30, (x1 - x0) / 2) * SS
        X, Y = np.meshgrid(np.arange(m.shape[1], dtype=np.float32), np.arange(m.shape[0], dtype=np.float32))
        x, y = X - cx, Y - cy
        t = ang * np.exp(-(np.hypot(x, y) / rr * sharp) ** 2)
        c, s = np.cos(t), np.sin(t)
        return cv2.remap(m, ((c * x - s * y) / sx + cx).astype(np.float32), ((s * x + c * y) / sy + cy).astype(np.float32), cv2.INTER_LINEAR)

    @staticmethod
    def _path_mask(strokes):
        """strokes: [(points, thickness), ...] as one rough-edged brush mark."""
        m = blank()
        for P, th in strokes:
            line(m, P, th)
        return rough(m, 77, .8)

    # ================================================================== layers
    def l_dot(self, f, i, c, rx, ry, a=0, off=(2, 1), tint=None, ring=False):
        put(f, blob(np.asarray(c), rx, ry, a, i, .05 if rx > 2.5 else 0), self.pal, off, ring=ring, fill=self.pal[tint] if tint else None)

    def l_drop(self, f, i, c, tail, rx, ry, off=(3, 2), tint=None):
        put(f, teardrop(np.asarray(c), np.asarray(tail), rx, ry, i), self.pal, off, ring=True, fill=self.pal[tint] if tint else None)

    def l_head(self, f, i, c, rx, ry, expr, gaze=0, tint=None, k=None, beat=None):
        faces.head(f, np.asarray(c), rx, ry, i, self.pal, faces.resolve(expr, self.cfg["faces"]) if expr else None, gaze, k, tint, i if beat is None else beat)

    def l_prop(self, f, i, name, c, ang=None, s=1.0, v=None, st=1.0, off=(3, 2), expr=None, flip=False, tint=None):
        props.draw(f, name, np.asarray(c), self.pal, ang, s, v, st, off, True, self.custom, faces.resolve(expr, self.cfg["faces"]) if expr else None, i // 2, flip, tint)

    def l_fx(self, f, i, kind, c, r, t, grow=1.0):
        fx.around(f, kind, np.asarray(c), r, t, i, self.pal, grow)

    def l_dust(self, f, i, c, v, key, age, amount=6):
        fx.dust(f, np.asarray(c), np.asarray(v), key, age, self.pal, amount)

    def l_crumbs(self, f, i, c, t, role="ink"):
        fx.crumbs(f, np.asarray(c), "eat", t, self.pal, 4, 5, role)

    def l_burst(self, f, i, c, t):
        """Explosion: a star that turns inside out into a ring of smoke."""
        c = np.asarray(c)
        r = rng("burst", t)
        if t < 4:
            big = (16, 34, 46, 40)[t]
            for role, q in (("ink", 1.0), ("gold", .78), ("accent", .52)) if t < 3 else (("gold", 1.0), ("ink", .72)):
                m = blank()
                n = 11
                P = [c + big * q * V(np.cos(a), np.sin(a)) * (1.0 if k % 2 == 0 else .58) * r.uniform(.86, 1.1) for k, a in enumerate(np.linspace(0, 2 * np.pi, 2 * n, endpoint=False) + t * .3)]
                poly(m, np.clip(P, [3, 3], [GW - 7, GH - 7]))
                put(f, m, self.pal, (3, 2) if q == 1 else (0, 0), fill=self.pal[role])
        else:
            m = blank()
            for k in range(11):
                a = k * .571 + rng("smoke", k).uniform(-.2, .2)
                q = c + V(np.cos(a), np.sin(a) * .8) * (26 + 7 * (t - 4))
                rad = max(1.2, 10 - 1.9 * (t - 4)) * rng("puff", k).uniform(.7, 1.15)
                ellipse(m, np.clip(q, [rad + 2, rad + 2], [GW - rad - 5, GH - rad - 5]), rad, rad)
            put(f, m, self.pal, (2, 1), fill=self.pal["shadow" if t > 6 else "ink"])

    def l_smear(self, f, i, P, th, key, ragged=False, roles=("ink", "shadow")):
        """Dry brush: nine lanes with ragged tails, a second colour streaked through, two stray speed lines."""
        P = np.asarray(P)
        r = rng("smear", *key)
        t = np.gradient(P, axis=0)
        t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]
        nn = np.c_[-t[:, 1], t[:, 0]]
        nn = -nn if nn[0, 1] < 0 else nn
        w, g = blank(), blank()
        for j in range(9):
            o = (j - 4) / 9 * th
            s0 = min(22, int(r.uniform(0, .62) * 25 * (1 if ragged else .8)))
            L = P[s0:] + nn[s0:] * o
            for q, tw in zip(range(len(L) - 1), np.linspace(.35, 1.25, len(L))):
                line(w, L[q:q + 2], th / 9 * tw)
            if 1 <= j <= 4:
                line(g, (P + nn * o)[min(24, s0 + 3):], th / 9 * (.9 if j in (2, 3) else .55))
        for o in (-.62, .60):
            a = int(r.integers(0, 8))
            line(w, (P + nn * o * th)[a:a + int(r.integers(7, 14))], 1.3)
        for m in (w, g):  # a big swipe can be taller than the frame; stop short of the edge
            m[:3 * SS] = m[-5 * SS:] = 0
            m[:, :3 * SS] = m[:, -6 * SS:] = 0
        b = put(f, w, self.pal, (2, 1), fill=self.pal[roles[0]])
        f[cells(g) & b] = (*self.pal[roles[1]], 255)

    # ================================================================== state helpers
    def place(self, p):
        if isinstance(p, (list, tuple, np.ndarray)):
            return V(*p)
        box = self.L.box if self.L else (62, 40, 178, 96)
        x0, y0, x1, y1 = box
        xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
        named = {"center": CENTER, "right": V(min(208, x1 + 23), np.clip(yc - 5, 44, 88)), "left": V(max(32, x0 - 23), np.clip(yc - 5, 44, 88)), "name": V(xc, yc),
                 "above": V(xc, max(27, y0 - 21)), "below": V(xc, min(GH - 22, y1 + 21)), "top-left": V(34, 34), "top-right": V(206, 34), "bottom-left": V(34, 104), "bottom-right": V(206, 104)}
        if self.L:
            named["start"] = self.L.start(100)
            named["end"] = self.L.draw(2, 100)[2]
        if p not in named:
            raise SystemExit(f"pixel-tag: no place called {p!r}. Use {', '.join(named)}, or [x, y] on the 240 x 135 grid.")
        return named[p]

    def radius(self):
        return DOT if self.form == "dot" else R0 * self.size

    def me(self, c, v=None, st=1.0, s=1.0, off=None, expr=None, jitter=0.0, key=0):
        """Whatever he currently is, as layers, at c. st stretches along v; s scales."""
        c = np.asarray(c, float)
        if jitter:
            c = c + rng("shake", key, len(self.T)).uniform(-1, 1, 2) * jitter
        if self.form is None:
            return []
        a = angle(v) if v is not None else 0
        if self.form in ("dot", "face"):
            r = self.radius() * s
            if self.form == "dot" or (st > 1.2 and v is not None):
                return [("dot", c, r * st, r / st ** .8, a, off or ((2, 1) if r < 8 else (3, 2)), self.tint, self.form == "dot")]
            vert = abs(np.sin(np.radians(a)))
            rx, ry = r * (st * (1 - vert) + vert / st ** .8), r * (st * vert + (1 - vert) / st ** .8)
            return [("head", c, rx, ry, expr or self.expr, self.gaze, self.tint, r / R0)]
        return [("prop", self.form, c, None, 1.04 * self.size * s, v, st, off or (3, 2), expr or self.carry, self.flip, self.tint)]

    def _main(self, form):
        """The colour a form mostly is, or None for plain ink."""
        if form in (None, "dot", "face"):
            return None
        area = {}
        for role, kind, *d in props.shapes(form, self.custom):
            P = np.ptp(np.array(d[0], float), axis=0) if kind in "pl" else (2 * d[2], 2 * d[3]) if kind == "c" else (d[2] - d[0], d[3] - d[1])
            area[role] = area.get(role, 0) + P[0] * P[1]
        role = max(area, key=area.get)
        return role if role in ("accent", "gold", "cool") else None

    def symbols(self, c, t, grow=1.0):
        out = []
        for k in self.fx:
            out.append(("fx", k, c, self.radius() if self.form != "dot" else 9, self.fx_age.get(k, 0), grow))
            self.fx_age[k] = self.fx_age.get(k, 0) + 1
        return out

    def need(self, what):
        if what == "name" and not (self.L and self.name is not None):
            raise SystemExit("pixel-tag: that beat needs the name on the page. Write it first (do: write, or do: title), and set \"name\" in the story.")
        if what == "me" and self.form is None:
            self.b_enter(at=self.pos, style="pop")

    # ================================================================== coming and going
    def b_enter(self, at=None, style="speck", **kw):
        i = next((n for n, b in enumerate(self.beats) if b["do"] == "enter"), 0)
        nxt = self.beats[i + 1]["do"] if i + 1 < len(self.beats) else ""
        c = self.place(at if at is not None else ("center" if style == "speck" or nxt != "write" or not self.L else "start"))
        form = kw.get("as", "dot")
        self.pos, self.form = c, "dot"
        r = rng("intro", self.cfg["seed"])
        d = lambda h, q, rx, ry, a=0, off=(2, 1): self.add(h, [("dot", q, rx, ry, a, off)])
        if style == "speck":  # a speck that takes its time, a pop, a wiggle
            for rad in (1.15, 1.3, 1.5, 1.8, 2.1, 2.5, 3.1):
                d(4, c + r.uniform(-.8, .8, 2), rad, rad * r.uniform(.88, 1.15), 0, (1, 1))
            d(4, c + V(0, -1), 7.6, 6.9, 20)
            d(4, c + V(0, .6), 4.3, 5.2, -15)
            for n in range(4):
                s = 1 if n % 2 else -1
                d(4, c + V(1.6 * s, r.uniform(-1.5, 1.5)), 5.5 + .5 * s, 5.4 - .5 * s, 25 * s)
        elif style == "pop":
            for rx, ry in ((1.4, 1.3), (2.4, 2.6), (8.2, 7.4), (4.6, 5.6), (6.4, 5.5)):
                d(4, c, rx, ry)
        elif style == "drop":
            for q in (.25, .6, .92):
                self.add(3, [("drop", V(c[0], 12 + (c[1] - 12) * q), V(c[0], 12 + (c[1] - 12) * max(0, q - .3)), 7.4, 4.8)])
            for rx, ry, y in ((10, 3.2, 3), (4.8, 7.2, -5), (6.6, 5, 1)):
                d(4, c + V(0, y), rx, ry)
        elif style == "dash":
            x = 14 if c[0] < 120 else GW - 16
            for q in (.35, .8, 1.06):
                self.add(3, [("drop", V(x + (c[0] - x) * q, c[1]), V(x + (c[0] - x) * max(0, q - .4), c[1]), 8, 4.6)])
            d(4, c, 4.8, 6.6)
        else:
            raise SystemExit("pixel-tag: enter style is speck, pop, drop or dash")
        if form == "face":
            self.b_face("neutral", seconds=.1)
        elif form != "dot":
            self.b_become(form, seconds=.1)

    def b_exit(self, style="speck"):
        c = self.pos
        if self.form is None:
            return
        r = min(self.radius(), 16)
        if style == "speck":
            seq = [(5, 5, r * 1.3, r * .8, 0), (4, -2, r * .7, r * 1.25, 24), (4, 0, r * .75, r * .5, 50), (4, 0, 5.2, 6.2, 0), (5, 0, 3.3, 3, 0), (5, 0, 1.9, 1.7, 0), (6, 0, 1.2, 1.1, 0)]
            for h, y, rx, ry, a in seq[2 if self.form == "dot" else 0:]:
                self.add(h, [("dot", c + V(0, y), rx, ry, a, (3, 2) if rx > 7 else (2, 1) if rx > 2.5 else (1, 1), self.tint if rx > 7 else None)])
        elif style == "pop":
            self.add(4, self.me(c, V(1, 0), 1.15))
            for age in range(3):
                self.add(4, [("dust", c, V(0, -1), 9, age, 9)])
        elif style == "drop":
            for q in (0, .3, .75):
                self.add(3, [("drop", V(c[0], c[1] + (GH - 14 - c[1]) * q), V(c[0], c[1] + (GH - 14 - c[1]) * max(0, q - .35)), 7, 5)])
            for age in range(2):
                self.add(4, [("dust", V(c[0], GH - 24), V(0, -1), 8, age, 6)])
        elif style == "dash":
            x = GW - 18 if c[0] >= 120 else 16
            self.add(5, self.me(c + V(-5 if x > 120 else 5, 0), V(1, 0), .82))
            for q in (.45, .95):
                self.add(3, [("drop", V(c[0] + (x - c[0]) * q, c[1]), V(c[0] + (x - c[0]) * max(0, q - .45), c[1]), 9, 4.6)])
            for age in range(2):
                self.add(4, [("dust", V(x, c[1]) - V(14 if x > 120 else -14, 0), V(-1 if x > 120 else 1, 0), 7, age, 5)])
        else:
            raise SystemExit("pixel-tag: exit style is speck, pop, drop or dash")
        self.form = self.tint = self.carry = None

    # ================================================================== moving
    def b_move(self, to="center", style="hop", seconds=None):
        self.need("me")
        A, B = self.pos, self.place(to)
        D = B - A
        if np.hypot(*D) < 3:
            return
        self.gaze = float(np.clip(D[0] / 20, -3, 3)) if style != "float" else self.gaze
        if style == "hop":
            h = min(24, 9 + np.hypot(*D) * .14, max(6, min(A[1], B[1]) - self.radius() - 6))
            p = lambda u: A + D * u + V(0, -h * np.sin(np.pi * u))
            self.add(4, self.me(A + V(0, 2), V(1, 0), 1.18))
            for u in (.15, .5, .86):
                self.add(4, self.me(p(u), p(u + .05) - p(u - .05), 1.16, off=(4, 3)))
            self.add(4, self.me(B + V(0, 2.5), V(1, 0), 1.24))
        elif style == "arc":  # dip, load, launch at the camera, hang, and fall faster than he rose
            k = 1 if self.form == "dot" else .62
            for y, x, sx in ((1.8, .8, 1.0), (6, 1.8, .86), (11.5, 2.9, .87), (15.8, 3.7, 1.15), (17.8, 4.2, 1.38), (18.3, 4.2, 1.48)):
                self.add(4, self.me(A + V(x * np.sign(-D[0] or 1), y * k), V(1, 0), sx))
            a = A + V(4 * np.sign(-D[0] or 1), 18 * k)
            grown = 2.35 if self.form == "dot" else 1.32
            top = float(np.clip(min(A[1], B[1]) - 32, self.radius() * grown + 5, 60))
            q = lambda u, h: V(a[0] + (B[0] - a[0]) * u, a[1] + (top - a[1]) * h)
            dn = lambda u, h: V(a[0] + (B[0] - a[0]) * u, top + (B[1] - top) * h)
            pts = [(4, q(.05, .34), .2), (4, q(.13, .64), .45), (4, q(.25, .86), .72), (4, q(.38, .96), .9), (4, q(.49, .99), 1), (4, q(.57, 1), 1), (3, dn(.67, .06), .84), (3, dn(.84, .42), .45), (3, dn(.99, .96), .1)]
            prev = a
            for n, (h, c, g) in enumerate(pts):
                fast = n in (0, 1, 7, 8)
                s = 1 + (grown - 1) * g
                if fast and self.form == "dot":
                    self.add(h, [("drop", c, prev + (c - prev) * .2, DOT * s * 1.3, DOT * s * .84, (3, 2), self.tint)])
                else:
                    self.add(h, self.me(c, c - prev, 1.18 if fast else 1.0, s, off=(3 + int(2 * g), 2 + int(g))))
                prev = c
            self.add(2, self.me(B + V(0, 1.6), V(1, 0), 1.35))
        elif style == "dash":
            v = D / np.hypot(*D)
            self.add(5, self.me(A - v * 5, v, .82))
            for u in (.4, .85):
                self.add(3, [("drop", A + D * u, A + D * max(0, u - .4), self.radius() * 1.35, self.radius() * .72, (3, 2), self.tint)] if self.form in ("dot", "face") else
                         [("smear", np.linspace(A + D * max(0, u - .4), A + D * u, 26), self.radius() * 1.5, ("dash", int(u * 10)), True, (self.tint or "ink", "shadow")), *self.me(A + D * u, v, 1.3)])
            self.add(3, self.me(B + v * 4, v, .8))
            self.add(4, self.me(B, v, 1.05))
        elif style == "around":  # round the outside of the name, not through it
            x0, y0, x1, y1 = self.L.box if self.L else (60, 40, 180, 96)
            low = A[1] > (y0 + y1) / 2
            y = min(GH - 12, y1 + 7) if low else max(12, y0 - 7)
            s = 1 if D[0] > 0 else -1
            edge = x1 - 14 if s > 0 else x0 + 14
            P = [A, V((A[0] + B[0]) / 2, min(A[1], B[1]) - 24), B] if abs(D[0]) < 52 else [A, V(A[0] + 18 * s, y), V(edge, y), B + V(-2 * s, 14 if low else -14), B]
            p = spline(P, 16)
            al = arclen(p)
            w = lambda u: np.array([np.interp(u, al, p[:, k]) for k in (0, 1)])
            self.add(5, self.me(A + V(0, 1), V(1, 0), 1.4))
            for u in (.34, .66, .88):
                self.add(4, [("drop", w(u), w(u - .2), self.radius() * 1.4, self.radius() * .84, (3, 2), self.tint)] if self.form in ("dot", "face") else self.me(w(u), w(u) - w(u - .1), 1.25))
            self.add(4, self.me(B + V(0, 2), V(0, 1), .8))
        elif style == "float":
            n = max(6, int(round((seconds or 1.0) * 12)))
            for k in range(n):
                u = (1 - np.cos(np.pi * (k + 1) / n)) / 2
                self.add(5, self.me(A + D * u + V(2.2 * np.sin(k * .9), 1.6 * np.cos(k * .7))) + self.symbols(A + D * u, k))
        else:
            raise SystemExit("pixel-tag: move style is hop, arc, dash, around or float")
        self.pos = B

    # ================================================================== the name arrives
    def b_write(self, seconds=None, **kw):
        if not self.L:
            raise SystemExit("pixel-tag: do: write needs a \"name\" in the story.")
        pen = kw.get("with", "dot")
        if pen != "dot":
            props.shapes(pen, self.custom)
        start = self.place("start")
        if self.form is None:
            self.b_enter("start", "pop")
        if self.form not in ("dot", pen):
            self.b_become("dot")
        if np.hypot(*(self.pos - start)) > 4:
            self.b_move("start", "arc" if np.hypot(*(self.pos - start)) > 34 else "hop")
        if pen != "dot" and self.form != pen:
            self.b_become(pen, seconds=0)
        sec = seconds or float(np.clip(1.1 + self.L.total * .0026, 1.5, 3.2))
        n = max(8, int(round(sec * 20)))
        for k in range(n):
            self.add(3, [], {"u": (k + 1) / n * .999, "before": k / n * .999, "pen": pen, "fill": self.fill})
        self.name, self.pos, self.form, self.tint = {"fill": self.fill}, self.place("end"), pen, None

    def b_title(self, style="pop"):
        """The name turns up by itself, letter by letter, without being written."""
        if not self.L:
            raise SystemExit("pixel-tag: do: title needs a \"name\" in the story.")
        n = len(self.L.G) + 2
        for t in range(n):
            self.add(4, self.me(self.pos), {"motion": ("pop", t), "fill": self.fill})
        self.name = {"fill": self.fill}

    def b_shake_name(self, seconds=.6):
        self.need("name")
        n = max(3, int(round(seconds * 12)))
        for t in range(n):
            self.add(5, self.me(self.pos) + self.symbols(self.pos, t), {**self.name, "motion": ("tremble", t, .6 + 1.6 * t / n)})

    # ================================================================== being someone
    def b_face(self, look="neutral", at=None, style="hop", seconds=1.0, shake=0, tint=None, gaze=None, size=1.0):
        faces.resolve(look, self.cfg["faces"])
        self.need("me")
        if at is not None:
            self.b_move(at, style)
        if tint and tint not in self.pal:
            raise SystemExit(f"pixel-tag: tint must be a palette colour: {', '.join(self.pal)}")
        g = {"left": -3, "right": 3, "ahead": 0, None: None}.get(gaze, None)
        if gaze == "name" or (g is None and self.L and self.name is not None and np.hypot(*(self.pos - self.place("name"))) > 30):
            g = -3 if self.pos[0] > self.place("name")[0] + 20 else 3 if self.pos[0] < self.place("name")[0] - 20 else 0
        was, self.form, self.size = self.form, "face", size
        self.gaze = g if g is not None else 0
        self.expr, self.tint, self.carry = look, tint, None
        r = R0 * size
        if was != "face":  # inflates: tall, wide, settle
            for n, (rx, ry, k) in enumerate(((.66, 1.18, .8), (1.25, .92, 1.1), (.96, 1.05, .98))):
                self.add(5, [("head", self.pos, r * rx, r * ry, look if n else None, self.gaze, tint, k * size)])
        else:               # a blink between two moods
            self.add(4, [("head", self.pos + V(0, 1.5), r * 1.12, r * .86, look, self.gaze, tint, .96 * size)])
        self._stand(seconds, shake)

    def _stand(self, seconds, shake=0):
        n = int(round(seconds * 12))
        for t in range(n):
            breathe = 1 + .034 * (1 if t % 2 else -1) * (1 if shake else (t // 2) % 2)
            bob = V(0, 0 if shake else (0, 0, -1, -1)[t % 4])
            lean = V(self.gaze * 1.1 * min(1, t / 8), 0) if shake else V(0, 0)
            self.add(5, self.me(self.pos + bob + lean, V(1, 0), breathe, jitter=shake * min(1, .4 + t / 8), key=t) + self.symbols(self.pos, t))

    def b_idle(self, seconds=1.0, shake=0):
        self._stand(seconds, shake)

    def b_wait(self, seconds=.5):
        for _ in range(max(1, int(round(seconds * 12)))):
            self.add(5, self.me(self.pos))

    def b_say(self, text="HEY", seconds=1.0):
        self.fx = ["say:" + text, *self.fx]
        self.fx_age["say:" + text] = 0
        self._stand(seconds)

    def b_become(self, prop="heart", seconds=.6, face=None, tint=None, at=None, size=1.0):
        self.need("me")
        if at is not None:
            self.b_move(at)
        c = self.pos
        if prop == "dot":
            r = self.radius()
            if self.form != "dot":
                for rx, ry in ((r * 1.15, r * .62), (r * .5, r * .72), (4.6, 6.6), (6.4, 5.2)):
                    self.add(4, [("dot", c, rx, ry, 0, (2, 1), None)])
            self.form, self.tint, self.carry, self.size = "dot", None, None, 1.0
            return self._stand(seconds if seconds != .6 else 0)
        props.shapes(prop, self.custom)
        if face:
            faces.resolve(face, self.cfg["faces"])
        r = max(8, self.radius())
        old, new = self.tint or self._main(self.form), tint or self._main(prop)   # changes colour on the way, so it never passes through a white egg
        self.add(5, [("dot", c + V(0, 6), r * 1.18, r * .56, 0, (3, 2), old)])          # squash
        self.add(5, [("dot", c + V(0, -6), r * .58, r * 1.0, 0, (3, 2), old)])            # spring
        self.add(4, [("dot", c + V(0, -8), r * .95, r * .64, 42, (3, 2), new)])          # no longer a head, not yet a thing
        self.form, self.size, self.carry, self.tint, self.expr = prop, size, face, tint, None
        self.flip = prop in TOOLS and self.L is not None and self.name is not None and c[0] > self.place("name")[0]  # tools lean towards the name
        for s, st, y in ((.74, .9, -6), (1.18, 1.05, -4), (.93, .95, 0), (1.04, 1.02, 0), (1, 1, 0)):
            self.add(4, self.me(c + V(0, y), V(1, 0), st, s))
        self._stand(seconds)

    def b_laugh(self, word="HA", seconds=1.3):
        self.need("me")
        c = self.pos
        if self.form != "face":
            self.add(5, [("head", c + V(0, 4), 11, 23, None)])
            self.add(5, [("head", c + V(0, 3), 24, 16.5, "laugh", 0, None, 1.2, 0)])
        self.form, self.tint, self.gaze, self.carry = "face", None, 0, None
        extra = [k for k in self.fx]
        for t in range(max(4, int(round(seconds * 12)))):
            rx, ry, dy, dx, open_ = [(20.4, 17.4, 2.5, 0, 1), (18.0, 20.6, -3, .8, 0), (18.4, 19.8, -2, 0, 0), (19.4, 18.4, 1, -.8, 1)][t % 4]
            fxs = ([("fx", "chant:" + word, c, R0, t)] if word else []) + [("fx", k, c, R0, t) for k in extra]
            self.add(5, [("head", c + V(dx, dy), rx, ry, "joy" if t % 8 >= 4 else "laugh", 0, None, 1.22, open_), *fxs])
        self.expr, self.size = "joy", 1.2

    # ================================================================== things to do to a name
    def _swipes(self, n):
        """Swipe paths over the name, starting from whichever side he is on: a Z of n strokes."""
        x0, y0, x1, y1 = self.L.box
        w, h = x1 - x0, y1 - y0
        pad = max(0, (46 - h) / 2)
        y0, h = y0 - pad, h + 2 * pad
        right = self.pos[0] >= (x0 + x1) / 2
        Y = lambda q: y0 + q * h
        far, near = max(24, x0 + 9), min(GW - 44, x1 - 6)
        sx = float(np.clip(max(self.pos[0] + 6, x1 + 12), x1 + 4, GW - 26)) if right else float(np.clip(max((x0 + x1) - self.pos[0] + 6, x1 + 12), x1 + 4, GW - 26))
        if n == 1:
            P, T = [spline([(sx, Y(.5)), (x0 + .5 * w, Y(.52)), (far, Y(.5))], 22)], [h * 1.15]
        elif n == 2:
            P = [spline([(sx, Y(.70)), (x0 + .5 * w, Y(.74)), (far, Y(.78))], 22), spline([(far, Y(.34)), (x0 + .5 * w, Y(.28)), (near, Y(.24))], 22)]
            T = [h * .62, h * .72]
        else:
            P = [spline([(sx, Y(.57)), (x0 + .82 * w, Y(.57)), (x0 + .45 * w, Y(.63)), (x0 + .18 * w, Y(.71)), (far, Y(.79))], 18),
                 spline([(far, Y(.96)), (x0 + .2 * w, Y(.86)), (x0 + .42 * w, Y(.76)), (x0 + .7 * w, Y(.69)), (near, Y(.64))], 18),
                 spline([(near, Y(.37)), (x0 + .7 * w, Y(.34)), (x0 + .4 * w, Y(.28)), (far, Y(.22))], 22)]
            T = [float(np.clip(h * .25, 11, 21)), h * .62, h * .78]   # a streak first, so you see it being erased; then most of it; then the rest
        P = [np.array([np.interp(u, arclen(p), p[:, k]) for u in np.linspace(0, 1, 60) for k in (0, 1)]).reshape(-1, 2) for p in P]
        if not right:
            P = [np.c_[(x0 + x1) - p[:, 0], p[:, 1]] for p in P]
        full = np.zeros((GH, GW), bool)
        for c in range(100, 106):
            a, b, *_ = self.L.draw(2, c)
            full |= cells(a) | cells(b, 105)
        for _ in range(12):  # widen the big ones until nothing is left behind
            left = full & ~cells(self._path_mask(list(zip(P, T))))
            if left.sum() <= 3:
                break
            low = left[int(np.clip(Y(.55), 0, GH - 1)):].sum()
            if n == 1:
                T[0] *= 1.08
            else:
                if low:
                    T[-2 if n > 2 else 0] *= 1.09
                if left.sum() - low:
                    T[-1] *= 1.09
        return P, T

    def b_erase(self, strokes=3):
        self.need("name")
        self.need("me")
        if self.form in ("dot", "face"):
            self.b_become("eraser", seconds=0)
        n = int(np.clip(strokes, 1, 3))
        P, T = self._swipes(n)
        prop, tool = self.form, self.form in TOOLS
        d = [np.sign(p[-1, 0] - p[0, 0]) for p in P]
        lean = lambda k: (-132 if d[k] < 0 else -48) if tool else props.REST.get(prop, 0) + 14 * d[k]   # leans the way it travels, never upside down
        size = [float(np.clip(t / 44, .88, 1.4)) for t in T]
        roles = ("ink", "shadow") if prop in ("eraser", "ghost", "pencil") else (props.shapes(prop, self.custom)[0][0], "ink")
        at = lambda k, u: P[k][int(np.clip(u, 0, 1) * 59)]
        part = lambda k, u0, u1: np.array([at(k, u) for u in np.linspace(u0, u1, 26)])
        gone = lambda k, u: [(P[j], T[j]) for j in range(k)] + ([(P[k][:max(2, int(u * 60))], T[k])] if u > 0 else [])
        page = lambda k, u, off=(0, 0): None if k == n - 1 and u >= 1 else {**self.name, "wipe": gone(k, u), "off": off}
        keep = lambda c, s: np.clip(c, [23 * s + 2, 21 * s + 2], [GW - 23 * s - 5, GH - 21 * s - 5])   # stay in frame, however tall the name
        tl = lambda c, a, s, v, st, off=(3, 2): ("prop", prop, keep(np.asarray(c, float), s), a, s, v, st, off, self.carry, False, self.tint)
        s0, v0 = P[0][0], V(d[0], 0)
        self.add(5, [tl(s0 + V(-6 * d[0] * -1, -8), lean(0) + 10 * -d[0], 1.0, v0, 1, (4, 3))])   # wind up
        self.add(6, [tl(s0 + V(-1 * d[0], -1), lean(0) - 12 * -d[0], 1.0, v0, .8, (4, 3))])
        for k in range(n):
            v = P[k][-1] - P[k][-12]
            for u0, u1 in ([(0, .42), (.18, .80)] if k != 1 else [(0, .55)]):
                self.add(3, [("smear", part(k, u0, u1), T[k] * .92, (k, round(u1 * 100)), False, roles)], page(k, u1, (int(2 * d[k]), 0)))
            self.add(3, [("smear", part(k, .5, .93), T[k] * .92, (k, 93), True, roles), tl(at(k, .97), lean(k), size[k], v, 1.34)], page(k, 1, (int(3 * d[k]), 0)))
            self.add(4, [("dust", P[k][-1], v, k, 0, 6 + 2 * k), tl(P[k][-1] + V(2.5 * d[k], 0), lean(k) - 8 * d[k] * (1 if tool else 0), size[k] * 1.04, v, .74)], page(k, 1, (int(-d[k]), 0)))
            for b in range(2):
                turn = b and k < n - 1  # the mirror flip comes on the last beat before the next stroke
                s = (size[k] + size[k + 1]) / 2 if turn else size[k] * (1 if k < n - 1 else (.9, .84)[b])
                self.add((7, 6, 5)[min(k, 2)], [("dust", P[k][-1], v, k, 1 + b, 6 + 2 * k), tl(P[k][-1] + V(2.5 * d[k] * turn, 0), lean(k + 1) if turn else lean(k), s, v, .9 if b else 1.05)], page(k, 1))
        self.name, self.pos, self.size, self.flip = None, P[-1][-1].copy(), .9, bool(tool and d[-1] < 0)

    def b_explode(self, seconds=.9):
        self.need("me")
        if self.form in ("dot", "face"):
            self.b_become("bomb", seconds=0, face=self.carry)
        c, prop = self.pos, self.form
        n = max(5, int(round(seconds * 12)))
        for t in range(n):  # flashes faster and swells
            q = t / n
            on = (t // (3 if q < .5 else 1)) % 2
            self.add(5, [("prop", prop, c + rng("fuse", t).uniform(-1, 1, 2) * 1.6 * q, None, (1 + .28 * q) * (1.06 if on else .97), None, 1.0, (3, 2), self.carry, False, "accent" if on else None), *self.symbols(c, t)])
        self.add(4, [("prop", prop, c, None, .8, V(1, 0), 1.25)])
        for t in range(9):
            nm = {**self.name, "motion": ("burst", t, tuple(c))} if self.name is not None and t < 8 else None
            self.add(3 if t < 3 else 4, [("burst", c, t)], nm)
        if self.name is not None:
            self.name = None
        self.form = self.tint = self.carry = None

    def b_stomp(self):
        self.need("name")
        self.need("me")
        x0, y0, x1, y1 = self.L.box
        t0 = V((x0 + x1) / 2, max(self.radius() + 4, y0 - 26))
        self.b_move(t0, "hop")
        hit = V(t0[0], (y0 + y1) / 2 - 2)
        self.add(6, self.me(t0 + V(0, -3), V(0, 1), 1.12))
        self.add(3, [("drop", hit - V(0, 8), t0, self.radius() * 1.2, self.radius() * .8, (3, 2), self.tint)] if self.form in ("dot", "face") else self.me(hit - V(0, 8), V(0, 1), 1.3))
        for t in range(12):
            me = self.me(hit + V(0, (5, 4, 2, 0)[min(t, 3)]), V(1, 0), (1.42, 1.3, 1.12, 1.0)[min(t, 3)])
            self.add(4, ([("dust", hit + V(0, 8), V(0, -1), 21, t, 9)] if t < 3 else []) + me, {**self.name, "motion": ("drop", t, tuple(hit))} if t < 11 else None)
        self.name, self.pos = None, hit

    def b_eat(self):
        self.need("name")
        self.need("me")
        x0, y0, x1, y1 = self.L.box
        h, yc = y1 - y0, (y0 + y1) / 2
        r = float(np.clip(h * .5, 17, 33))
        d = -1 if self.pos[0] >= (x0 + x1) / 2 else 1
        a, b = (x1 + r * .7, x0 - 2) if d < 0 else (x0 - r * .7, x1 + 2)
        a, b = np.clip([a, b], r * 1.25 + 3, GW - r * 1.25 - 7)
        for n, s in enumerate((.7, 1.12, 1.0)):
            q = self.pos + (V(a, yc) - self.pos) * (n + 1) / 3
            self.add(4, [("head", q, r * s, r * s * (.92 if n == 1 else 1.05), "evil", 4 * d, None, r / R0 * s)])
        n = max(8, int(round(abs(b - a) / 13)))
        for t in range(n):
            x = a + (b - a) * (t + 1) / n
            shut = t % 2
            edge = x + d * r * (.75 if shut else .45)
            bite = [(np.array([V(a - 60 * d, y), V(edge + 3.5 * np.sin(y * .7 + t), y)]), 9) for y in np.arange(y0 - 10, y1 + 12, 5)]
            self.add(4, [("crumbs", V(x + d * r * .8, yc + 3), t, self.fill), ("head", V(x, yc + (1 if shut else -1)), r * (1.07 if shut else .96), r * (.93 if shut else 1.06), "seething" if shut else "roar", 5 * d, None, r / R0, t)], {**self.name, "wipe": bite})
        self.name, c = None, V(x, yc)
        for s in (1.12, .95, 1.04):
            self.add(4, [("head", c, r * s, r / s, "smug", 0, None, r / R0)])
        self.name, self.pos, self.form, self.expr, self.size, self.gaze, self.tint = None, c, "face", "smug", r / R0, 0, None

    def b_twirl(self):
        self.need("name")
        here = self.form is not None and np.hypot(*(self.pos - self.place("name"))) > (self.L.box[2] - self.L.box[0]) / 2 + 4
        for p in ((-.22, 1.05, .9, 1), (.35, .94, 1.06, 1), (1.8, .72, .9, 1.6), (3.4, .2, .8, 1.4)):
            self.add(5, self.me(self.pos) if here else [], {**self.name, "twirl": p})
        for r in (2.4, 1.2):
            self.add(5, (self.me(self.pos) if here else []) + [("dot", self.place("name"), r, r * .85, 0, (1, 1))], None)
        self.name = None
        if not here:
            self.form = None

    def b_paint(self, color="accent"):
        self.need("name")
        self.need("me")
        if color not in self.pal:
            raise SystemExit(f"pixel-tag: paint color must be one of {', '.join(self.pal)}")
        if self.form in ("dot", "face"):
            self.b_become("brush", seconds=0)
        P, T = self._swipes(2)
        prop = self.form
        for k in range(2):
            v = P[k][-1] - P[k][-12]
            sgn = np.sign(v[0])
            for u in (.3, .62, .92, 1.0):
                done = [(P[j], T[j]) for j in range(k)] + [(P[k][:max(2, int(u * 60))], T[k])]
                c = P[k][min(59, int(u * 60))]
                self.add(4, [("prop", prop, c, (-132 if sgn < 0 else -48) if prop in TOOLS else None, 1.15, v, 1.2 if u < .95 else .85, (3, 2), self.carry, False, None)], {**self.name, "recolor": (color, done)})
        self.flip = prop in TOOLS and P[-1][-1][0] < P[-1][0][0]
        self.fill, self.name, self.pos = color, {"fill": color}, P[-1][-1].copy()
