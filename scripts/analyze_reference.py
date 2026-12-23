#!/usr/bin/env python3
"""Measure the style of a reference clip, so a look can be matched by numbers instead of by eye.

  python analyze_reference.py clip.mp4 --out out/ [--start 12 --end 15] [--crop x,y,w,h]

Prints how long each drawing is held, how big a "pixel" is, and the main colours, and writes a
timestamped contact sheet. Crop to the animated part first: a moving background hides the holds.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixeltag import env  # noqa: E402

env.ensure()
import cv2  # noqa: E402
import numpy as np  # noqa: E402


def frames(path, start, end, crop):
    c = cv2.VideoCapture(path)
    if not c.isOpened():
        raise SystemExit(f"pixel-tag: cannot open {path}")
    fps = c.get(cv2.CAP_PROP_FPS) or 30
    n = 0
    while True:
        ok, f = c.read()
        if not ok or (end and n / fps > end):
            return
        if n / fps >= start:
            if crop:
                x, y, w, h = crop
                f = f[y:y + h, x:x + w]
            yield n / fps, f, fps
        n += 1


def grid_size(f):
    """Pixel art changes colour only on multiples of one cell. Find the cell that fits the edges best."""
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(int)
    best = []
    for d in (np.abs(np.diff(g, axis=1)) > 60, np.abs(np.diff(g, axis=0)).T > 60):
        e = d.sum(0).astype(float)
        if e.sum() < 80:
            continue
        x = np.arange(len(e))
        s = {p: abs((e * np.exp(2j * np.pi * x / p)).sum()) / e.sum() for p in np.arange(2.5, 40, .05)}
        top = max(s.values())
        if top > .45:
            best.append(max(p for p, v in s.items() if v > .93 * top))  # the largest that still fits: half a cell fits too
    return float(np.mean(best)) if best else None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("clip")
    p.add_argument("--out", default="out")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float, default=0)
    p.add_argument("--crop")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    crop = [int(v) for v in a.crop.split(",")] if a.crop else None
    prev, changes, keep, sizes, fps, count = None, [], [], [], 30, 0
    for t, f, fps in frames(a.clip, a.start, a.end, crop):
        small = cv2.resize(f, (320, max(2, int(f.shape[0] * 320 / f.shape[1]))), interpolation=cv2.INTER_AREA).astype(int)
        if prev is None or (np.abs(small - prev).max(-1) > 40).mean() > .0004:
            changes.append((count, t))
            keep.append((t, f if len(keep) % 6 == 0 else cv2.resize(f, (320, small.shape[0]), interpolation=cv2.INTER_AREA)))
            if len(changes) % 6 == 1:
                s = grid_size(f)
                if s:
                    sizes.append(s)
        prev = small
        count += 1
    if not count:
        raise SystemExit("pixel-tag: no frames in that range")
    holds = np.diff([c for c, _ in changes])
    print(f"{count} frames at {fps:.2f} fps, {len(changes)} different drawings")
    if len(holds):
        v, n = np.unique(holds, return_counts=True)
        print("frames held: " + ", ".join(f"{a} ({b}x)" for a, b in sorted(zip(v, n), key=lambda q: -q[1])[:6]) + f"; typical {np.median(holds) / fps:.3f} s, about {fps / max(np.median(holds), 1):.0f} drawings a second")
    print(f"pixel size: about {np.median(sizes):.1f} px, so {f.shape[1] / np.median(sizes):.0f} cells across the picture" if sizes else "pixel size: no regular grid found (smooth artwork, or too much compression)")
    big = [f for _, f in keep if f.shape[1] != 320] or [keep[0][1]]
    px = np.vstack([f[::7, ::7].reshape(-1, 3) for f in big[:12]]).astype(int)
    q, n = np.unique(np.minimum((px // 12) * 12 + 6, 255), axis=0, return_counts=True)
    print("main colours: " + ", ".join(f"#{c[2]:02X}{c[1]:02X}{c[0]:02X} {100 * k / n.sum():.0f}%" for k, c in sorted(zip(n, q.tolist()), reverse=True)[:7]))
    pick = [keep[i] for i in np.unique(np.linspace(0, len(keep) - 1, min(48, len(keep))).astype(int))]
    tiles = []
    for t, f in pick:
        s = cv2.resize(f, (240, max(2, int(f.shape[0] * 240 / f.shape[1]))), interpolation=cv2.INTER_AREA)
        cv2.putText(s, f"{t:.2f}", (4, 13), cv2.FONT_HERSHEY_PLAIN, .9, (80, 255, 120), 1, cv2.LINE_AA)
        tiles.append(s)
    while len(tiles) % 8:
        tiles.append(np.zeros_like(tiles[0]))
    out = os.path.join(a.out, os.path.splitext(os.path.basename(a.clip))[0] + "_reference.png")
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + 8]) for i in range(0, len(tiles), 8)]))
    print("wrote", out)


if __name__ == "__main__":
    main()
