"""Turns a name (typed or traced) into wobbling, writable strokes on the grid."""
import json

import numpy as np

from . import alphabet
from .core import GH, GW, V, angle, arclen, blank, cells, nib_stroke, rng, rot, rough, spline


class Lettering:
    def __init__(self, cfg, room):
        """room is the set of sides to keep clear for the dot: right, left, above, below."""
        self.cfg = cfg
        L = cfg["lettering"]
        self.strokes = self._load_traced(L) if L.get("strokes_file") else self._from_text(cfg["name"], L)
        self._fit(L, room)
        self._groups()
        self._clockwork()

    # ---- sources ----
    def _from_text(self, text, L):
        text = text.replace("\\n", "\n").strip()
        if "\n" not in text and len(text) > 9 and " " in text:  # two short lines stay readable, one long one does not
            words = text.split(" ")
            cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
            text = " ".join(words[:cut]) + "\n" + " ".join(words[cut:])
        bad = alphabet.missing(text)
        if bad:
            raise SystemExit(f"pixel-tag: the built-in alphabet has no {' '.join(bad)}. Trace that name instead (see references/signature.md).")
        S = alphabet.layout(text, L["slant"], L["tracking"])
        if not S:
            raise SystemExit("pixel-tag: the name is empty.")
        if L["underline"]:
            alphabet.flourish(S, text, L["slant"])
        return [{**s, "path": spline(s["points"]), "nib": 1.0 if not s.get("thin") else .68, "dot": len(s["points"]) == 2 and np.hypot(*(np.subtract(*s["points"]))) < 3} for s in S]

    def _load_traced(self, L):
        data = json.load(open(L["strokes_file"], encoding="utf-8"))
        out = []
        for i, s in enumerate(data["strokes"]):
            P = np.array([p[:2] for p in s["points"]], float)
            t = np.array([p[2] for p in s["points"]], float) if len(s["points"][0]) > 2 else None
            if s.get("smooth", False):
                n = len(P)
                P2 = spline(P, 10)
                t = None if t is None else np.interp(np.linspace(0, n - 1, len(P2)), range(n), t)
                P = P2
            out.append({"group": str(s.get("group", i)), "path": P, "t": t, "nib": float(s.get("nib", 1.0)), "traced": True})
        return out

    # ---- placement ----
    def _fit(self, L, room):
        allp = np.vstack([s["path"] for s in self.strokes])
        lo, hi = allp.min(0), allp.max(0)
        w, h = np.maximum(hi - lo, 1)
        side, stack = 48, 46  # what the dot and the symbols around him take up
        free_w = 210 - side * len(room & {"left", "right"})
        free_h = 121 - stack * len(room & {"above", "below"})
        k = min(free_w / w, min(free_h, L["max_height"]) / h, 9 if self.strokes[0].get("traced") else L["max_scale"])
        x0 = (GW - w * k) / 2 + side / 2 * (("left" in room) - ("right" in room))
        y0 = (GH - h * k) / 2 + stack / 2 * (("above" in room) - ("below" in room))
        x0 = max(12, x0)
        for s in self.strokes:
            s["path"] = (s["path"] - lo) * k + [x0, y0]
        self.k, self.box = k, (x0, y0, x0 + w * k, y0 + h * k)

    # ---- independent wiggle: every letter has its own clock, amplitude and centre ----
    def _groups(self):
        self.G = {}
        for g in dict.fromkeys(s["group"] for s in self.strokes):
            P = np.vstack([s["path"] for s in self.strokes if s["group"] == g])
            size = float(np.max(np.ptp(P, axis=0)))
            r = rng("grp", g, self.cfg["seed"])
            big = np.clip(26 / max(size, 6), .28, 1.35)
            self.G[g] = {"c": P.mean(0), "every": int(r.integers(2, 4)), "phase": int(r.integers(0, 3)), "size": size,
                         "deg": 4.0 * big * self.cfg["wiggle"], "dx": .8 * self.cfg["wiggle"], "dy": 1.05 * self.cfg["wiggle"]}
            if g == "underline":
                self.G[g].update(deg=.45 * self.cfg["wiggle"], dy=.6 * self.cfg["wiggle"])

    def pose(self, g, clock):
        G = self.G[g]
        k = (clock + G["phase"]) // G["every"]
        r = rng("pose", g, k, self.cfg["seed"])
        s = 1 if (k + G["phase"]) % 2 else -1  # swing back and forth, never drift
        return k, s * r.uniform(.45, 1) * G["deg"], V(r.uniform(-1, 1) * G["dx"], -s * r.uniform(.3, 1) * G["dy"]), 1 + r.uniform(-.025, .025)

    def move(self, P, g, clock):
        _, a, d, s = self.pose(g, clock)
        c = self.G[g]["c"]
        return rot(P - c, a) * s + c + d

    # ---- pen timing ----
    def _clockwork(self):
        base = self.cfg["lettering"]["nib"]
        t = 0.0
        for i, s in enumerate(self.strokes):
            P = s["path"]
            if len(P) > 700:
                P = s["path"] = P[np.linspace(0, len(P) - 1, 700).astype(int)]
            al = arclen(P)
            length = float(np.hypot(*np.diff(P, axis=0).T).sum())
            if s.get("traced"):
                size = self.G[s["group"]]["size"]
                lo = np.clip(size * .088, 3.2, 7.4) * s["nib"]
                n0 = np.array([lo, lo * .66])
                n1 = n0 * .74 if size > 50 else n0
                s["w"] = n0 + (n1 - n0) * al[:, None]
                if s.get("t") is not None and np.ptp(s["t"]) > 0 and len(s["t"]) == len(P):
                    real = np.maximum.accumulate((s["t"] - s["t"][0]) / np.ptp(s["t"]))
                    al = .55 * real + .45 * al  # the writer's own rhythm, evened out so fast parts stay readable
            else:
                n = np.maximum(np.array(base) * self.k * s["nib"], [2.9, 2.2])
                taper = .88 + .18 * np.sin(np.pi * np.clip(np.linspace(0, 1.1, len(P)), 0, 1))
                if s["group"] == "underline":
                    n0 = np.maximum(np.array(base) * self.k, [2.9, 2.2])
                    m = np.clip(np.linspace(0, 1, len(P)) / .22, 0, 1)[:, None]
                    s["w"] = n0 * (1 - m) + n * m
                else:
                    s["w"] = n * taper[:, None] * (1.1 if s.get("dot") else 1)
            s["prog"] = al
            hop = 0 if i == 0 else 3 + .22 * np.hypot(*(P[0] - self.strokes[i - 1]["path"][-1]))
            if s.get("from"):
                hop = 0 if np.hypot(*(P[0] - self.strokes[i - 1]["path"][-1])) < 2 else hop
            s["a"] = t + hop
            t = s["b"] = s["a"] + 5 + length * .55 * (.62 if s["group"] == "underline" else 1)
        self.total = t
        self.pen_r = float(np.clip(max(s["w"].max() for s in self.strokes) * .78, 3.6, 6.4))

    def path_at(self, s, clock):
        g = s["group"]
        r = rng("jit", id_of(s, self.strokes), self.pose(g, clock)[0], self.cfg["seed"])
        n = len(s["path"])
        knots = max(3, min(12, n // 8))
        amp = .42 if self.G[g]["size"] > 40 else .26
        J = np.stack([np.interp(np.linspace(0, knots - 1, n), range(knots), r.normal(0, amp, knots)) for _ in "xy"], 1)
        p = self.move(s["path"] + J, g, clock)
        if s.get("from"):  # stays attached to the letter it grew out of
            w = np.clip(np.linspace(0, 1, n) / .3, 0, 1)[:, None]
            p = (1 - w) * self.move(s["path"], s["from"], clock) + w * p
        return p

    def start(self, clock):
        return self.path_at(self.strokes[0], clock)[0]

    def draw(self, u, clock, motion=None):
        """u in 0..1 of the way through writing. Returns (heavy, light, pen, radius, lifted).

        motion(group, centre) may return (shift, degrees, scale) to throw letters about, or None to drop one."""
        t = self.total * min(u, 1) if u < 1 else self.total + 1
        parts, pen, lift, rad = {}, None, False, self.pen_r
        for i, s in enumerate(self.strokes):
            p = self.path_at(s, clock)
            if motion:
                m = motion(s["group"], self.G[s["group"]]["c"])
                if m is None:
                    continue
                c = self.G[s["group"]]["c"]
                p = rot(p - c, m[1]) * m[2] + c + m[0]
            if t < s["a"]:
                prev = self.strokes[i - 1]
                q = np.clip((t - prev["b"]) / max(s["a"] - prev["b"], 1e-6), 0, 1) if i else 1
                pen = p[0] if not i else pen + (p[0] - pen) * q + V(0, -7 * np.sin(np.pi * q))
                lift, rad = True, rad * .85
                break
            f = 1 if t >= s["b"] else (t - s["a"]) / (s["b"] - s["a"])
            n = len(p) if f >= 1 else max(2, int(np.searchsorted(s["prog"], f)))
            nib_stroke(parts.setdefault(s["group"], blank()), p[:n], s["w"])
            pen, lift = p[n - 1], False
            rad = float(np.clip(s["w"][min(n, len(p)) - 1].max() * .82, 3.4, 6.4))
            if f < 1:
                break
        heavy, light = blank(), blank()
        for g, m in parts.items():
            wmax = max(s["w"].max() for s in self.strokes if s["group"] == g)
            m = rough(m, rng("edge", g, self.pose(g, clock)[0]).integers(1 << 30), .45 if wmax > 5 else .2)
            np.maximum(heavy if wmax >= 4.3 else light, m, out=heavy if wmax >= 4.3 else light)
        return heavy, light, pen, rad, lift


def id_of(s, strokes):
    return next(i for i, q in enumerate(strokes) if q is s)
