"""A single-stroke marker alphabet, drawn by hand for this project.

Units: ascender top y=0, x-height y=20, baseline y=46, descender y=62.
Each glyph is (advance width, "stroke; stroke"). Points are x,y in pen order and a
trailing * marks a hard corner. Stroke order matters: the dot follows it.
"""
G = {
 "a": (24, "19,23 8,25 2,37 7,46 16,37 22,20* 19,46* 27,41"),
 "b": (23, "7,1 6,14 5,28 3,48; 4,32 19,20 24,26 19,38 3,47"),
 "c": (19, "20,25 14,20 5,28 3,40 10,46 21,40"),
 "d": (25, "20,24 9,24 2,36 7,46 16,38 21,24; 26,1 23,22 20,38 21,46 27,42"),
 "e": (20, "4,35 16,31 19,24 11,20 3,31 4,42 12,47 22,40"),
 "f": (16, "20,5 14,1 9,9 7,28 4,48; 0,23 17,21"),
 "g": (23, "20,23 9,23 2,33 7,42 16,35 22,20* 20,46 14,60 4,59 1,52"),
 "h": (22, "7,1 6,20 3,47; 5,34 15,21 21,25 18,46* 25,41"),
 "i": (10, "6,21 4,38 6,46 12,42; 8,9 8.8,10.5"),
 "j": (12, "12,21 10,46 5,59 -3,57; 14,9 14.8,10.5"),
 "k": (21, "7,1 5,24 3,47; 20,21 5,35* 13,36 21,47"),
 "l": (10, "7,1 4,30 5,44 12,44"),
 "m": (30, "4,21 2,47; 3,33 11,21 16,25 13,46; 14,33 23,21 29,25 26,46* 33,41"),
 "n": (22, "4,20 2,47; 3,35 14,20 21,25 18,46* 25,41"),
 "o": (21, "13,20 4,27 2,40 9,47 19,38 20,25 10,20"),
 "p": (22, "6,20 3,42 0,62; 4,30 15,20 22,27 18,41 4,45"),
 "q": (23, "19,23 8,23 2,34 6,44 15,38 21,20* 18,44 15,62* 23,55"),
 "r": (17, "5,19 3,34 1,47; 3,35 12,21 20,24"),
 "s": (18, "18,23 9,20 5,27 15,34 15,43 7,47 0,42"),
 "t": (15, "9,6 6,28 6,43 14,45; 0,21 17,19"),
 "u": (24, "4,20 2,38 8,47 17,37 22,20* 19,46* 27,41"),
 "v": (20, "2,21 8,46* 22,20"),
 "w": (29, "2,21 6,46* 15,26* 19,46* 31,20"),
 "x": (20, "2,21 10,33 19,47; 21,20 10,33 0,47"),
 "y": (22, "3,20 4,34 10,37 19,28 22,20* 18,46 10,61 0,58"),
 "z": (21, "3,22 21,21* 2,45* 22,45"),
 "A": (25, "0,47 8,22 16,1* 23,47; 5,32 22,30"),
 "B": (25, "5,2 3,47; 2,4 17,1 23,9 17,20 5,23* 21,25 25,36 16,46 2,47"),
 "C": (24, "24,9 15,1 5,12 2,32 8,46 23,40"),
 "D": (27, "5,2 3,47; 1,3 17,3 27,18 21,39 2,47"),
 "E": (21, "22,2 4,3* 2,46* 21,45; 4,24 18,22"),
 "F": (19, "22,2 4,3* 2,47; 4,24 18,22"),
 "G": (26, "24,9 15,1 5,12 2,32 9,46 21,42 23,27* 13,28"),
 "H": (26, "4,1 2,47; 24,1 22,47; 3,25 23,23"),
 "I": (9, "6,1 4,47"),
 "J": (20, "19,1 18,34 10,47 1,39"),
 "K": (23, "5,1 3,47; 24,2 5,26* 13,27 24,47"),
 "L": (20, "5,1 3,46* 21,44"),
 "M": (31, "0,47 5,2* 15,31* 27,1* 28,47"),
 "N": (26, "2,47 5,2* 20,46* 26,1"),
 "O": (27, "15,1 4,12 2,33 10,47 22,36 25,14 12,1"),
 "P": (23, "5,2 3,47; 1,4 17,1 24,11 17,24 4,27"),
 "Q": (28, "15,1 4,12 2,33 10,47 22,36 25,14 12,1; 14,33 27,51"),
 "R": (25, "5,2 3,47; 1,4 17,1 23,11 16,22 5,25* 24,47"),
 "S": (22, "22,7 12,1 4,9 9,20 20,29 18,42 8,47 0,40"),
 "T": (22, "0,4 25,1; 13,3 10,47"),
 "U": (26, "4,1 2,32 9,47 20,38 25,1"),
 "V": (24, "1,1 9,46* 26,1"),
 "W": (35, "1,1 7,46* 18,15* 23,46* 37,1"),
 "X": (24, "2,1 12,24 23,47; 25,1 12,24 0,47"),
 "Y": (22, "1,1 11,23* 25,1; 11,23 8,47"),
 "Z": (24, "2,3 24,1* 1,46* 24,45"),
 "0": (21, "12,1 4,12 2,33 8,47 18,36 20,14 10,1"),
 "1": (13, "1,12 10,1* 7,47"),
 "2": (22, "2,11 11,1 20,10 13,26 1,46* 22,45"),
 "3": (21, "2,5 13,1 19,11 8,22* 20,29 17,43 7,47 0,41"),
 "4": (23, "13,1 1,31* 23,30; 17,16 14,47"),
 "5": (21, "20,2 6,2* 3,21* 15,20 20,32 13,45 1,44"),
 "6": (21, "17,3 6,16 2,34 9,47 19,38 15,26 4,31"),
 "7": (20, "1,3 22,1* 7,47"),
 "8": (21, "18,9 10,1 3,11 10,21 19,33 10,47 1,37 9,23 18,12 17,7"),
 "9": (21, "18,12 9,1 2,13 9,23 18,13* 17,34 7,47"),
 "-": (17, "2,30 15,28"), "_": (23, "0,51 22,50"), ".": (8, "3,45 3.9,46.4"), ",": (8, "4,43 2,52"),
 "'": (7, "5,1 3,11"), "!": (10, "7,1 5,31; 3,45 3.9,46.4"), "?": (19, "2,10 10,1 18,9 10,22 8,32; 6,45 6.9,46.4"),
 "+": (20, "10,20 9,42; 1,32 19,30"), "&": (25, "24,46 6,13 11,3 16,11 3,33 8,47 22,30"), "/": (17, "17,1 1,48"),
 "#": (25, "9,8 5,46; 20,8 16,46; 2,20 24,18; 0,34 22,32"),
}


def parse(spec):
    out = []
    for stroke in spec.split(";"):
        pts = []
        for tok in stroke.split():
            x, y = (float(v) for v in tok.rstrip("*").split(","))
            pts.append((x, y))
            if tok.endswith("*"):
                pts.append((x, y))
        out.append(pts)
    return out


def missing(text):
    return sorted({c for c in text if c not in G and not c.isspace()})


def layout(text, slant=.27, tracking=4.5, line_gap=62):
    """Text to a list of strokes: dict(group, points, end). Lines are split on newlines."""
    strokes, lines = [], [ln.strip() for ln in text.split("\n")]
    width = lambda ln: sum(13 if c.isspace() else G[c][0] + tracking for c in ln)
    widest = max(map(width, lines))
    for li, ln in enumerate(lines):
        x = (widest - width(ln)) / 2
        y0 = li * line_gap
        for ci, ch in enumerate(ln):
            if ch.isspace():
                x += 13
                continue
            w, spec = G[ch]
            for pts in parse(spec):
                P = [(px + x + (46 - py) * slant, py + y0) for px, py in pts]
                strokes.append({"group": f"{li}.{ci}{ch}", "points": P})
            x += w + tracking
    return strokes


def flourish(strokes, text, slant=.27):
    """Carry the last stroke round into an underline, the way a tag is signed off."""
    lines = text.split("\n")
    allp = np.vstack([np.array(s["points"]) for s in strokes if s["group"].startswith(f"{len(lines) - 1}.")])
    x0, x1 = allp[:, 0].min(), allp[:, 0].max()
    last = lines[-1]
    base = (len(lines) - 1) * 62 + 46
    low = base + (22 if any(c in "gjpqyQ" for c in last) else 13)
    w = x1 - x0
    if w < 36:  # one narrow letter: an underline would only look like a stray mark
        return strokes
    end = np.array(strokes[-1]["points"][-1])
    back = [(x0 + .16 * w, low + 3), (x0 + .16 * w, low + 3), (x0 + .46 * w, low + 8)]
    if end[1] > base - 11 and end[0] > x1 - 18:  # exits low and to the right: loop out of it. From anywhere else the loop reads as another letter
        pts = [tuple(end), (end[0] + 9, end[1] - 6), (end[0] + 17, end[1] - 5), (end[0] + 18, end[1] + 3),
               (end[0] + 6, low - 4), (x0 + .72 * w, low), (x0 + .42 * w, low + 1)] + back
    else:
        pts = [(x1 + 2, low - 3), (x0 + .72 * w, low), (x0 + .42 * w, low + 1)] + back
    strokes.append({"group": "underline", "points": pts, "thin": True, "from": strokes[-1]["group"]})
    return strokes


import numpy as np  # noqa: E402  (kept last so the glyph table is the first thing you read)
