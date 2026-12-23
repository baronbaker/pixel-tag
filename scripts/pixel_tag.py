#!/usr/bin/env python3
"""pixel-tag: direct a small pixel dot. He writes names, pulls faces and turns into things.

  python pixel_tag.py menu   --out out/                      every face, prop and effect, as pictures
  python pixel_tag.py proof  story.json --out out/           contact sheet and stills (seconds, no video)
  python pixel_tag.py render story.json --out out/           the videos, each one checked after encoding

Options: --name Nova  --strokes strokes.json  --outputs screen,transparent,webm,gif,preview,black  --still 40,72
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixeltag import env  # noqa: E402

env.ensure()
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from pixeltag import faces, fx, props  # noqa: E402
from pixeltag import render as R  # noqa: E402
from pixeltag.core import V, canvas  # noqa: E402

KINDS = {"screen": "mp4", "black": "mp4", "transparent": "mov", "webm": "webm", "gif": "gif", "preview": "gif"}
BACK = np.uint8([58, 50, 46])


def flat(f):
    return np.where(f[..., 3:] > 0, f[..., :3], BACK).astype(np.uint8)


def settings(a):
    if not a.story:
        raise SystemExit("pixel-tag: which story? Give a .json file. The examples folder has a few to start from.")
    cfg = json.load(open(a.story, encoding="utf-8"))
    sf = cfg.get("lettering", {}).get("strokes_file")
    if sf and not os.path.isabs(sf):
        cfg["lettering"]["strokes_file"] = os.path.join(os.path.dirname(os.path.abspath(a.story)), sf)
    if a.name:
        cfg["name"] = a.name
    if a.strokes:
        cfg.setdefault("lettering", {})["strokes_file"] = os.path.abspath(a.strokes)
        cfg.setdefault("name", None)
        cfg["name"] = cfg["name"] or "signature"
    if a.outputs:
        cfg["outputs"] = a.outputs.split(",")
    cfg = R.merged(cfg)
    bad = [o for o in cfg["outputs"] if o not in KINDS]
    if bad:
        raise SystemExit(f"pixel-tag: unknown output {bad[0]!r}. Use {', '.join(KINDS)}.")
    return cfg


def menu(a):
    """Contact sheets of everything he can be, for choosing from."""
    pal = R.merged({"story": [{"do": "wait"}]})["_palette"]

    def board(items, draw, cols, path, w=60, h=62, z=4):
        tiles = []
        for n, name in enumerate(items):
            f = canvas()
            draw(f, name)
            t = flat(f)[68 - h // 2 - 4:68 + h // 2 - 4, 120 - w // 2:120 + w // 2]
            t = cv2.resize(t, None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST)
            cv2.putText(t, name, (6, h * z - 7), cv2.FONT_HERSHEY_DUPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(cv2.copyMakeBorder(t, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(30, 26, 24)))
        while len(tiles) % cols:
            tiles.append(np.full_like(tiles[0], 30))
        cv2.imwrite(os.path.join(a.out, path), np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]))
    c = V(120, 64)
    board(faces.FACES, lambda f, n: faces.head(f, c, 15.4, 15.2, 4, pal, faces.FACES[n]), 7, "menu_faces.png", 44, 46)
    board(props.PROPS, lambda f, n: props.draw(f, n, c, pal), 8, "menu_props.png", 50, 54)

    def show(f, n):
        faces.head(f, V(120, 72), 13, 12.8, 4, pal, faces.FACES["neutral"])
        fx.around(f, n, V(120, 72), 13, 7, 7, pal)
    board([*fx.KINDS, "say:NOPE", "chant:HA"], show, 5, "menu_effects.png", 92, 92, 3)
    print(f"wrote menu_faces.png, menu_props.png and menu_effects.png in {a.out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["menu", "proof", "render"])
    p.add_argument("story", nargs="?")
    p.add_argument("--name", help="write this name instead of the one in the story")
    p.add_argument("--strokes", help="strokes traced from real handwriting (trace_handwriting.py)")
    p.add_argument("--outputs")
    p.add_argument("--still", help="drawing numbers to save large, comma separated")
    p.add_argument("--out", default="out")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.command == "menu":
        return menu(a)
    cfg = settings(a)
    base = re.sub(r"[^\w-]+", "_", os.path.splitext(os.path.basename(a.story))[0]).strip("_")
    tag, idx, fr = R.draw(cfg)
    e = R.edges(fr)
    print(f"{tag.frames / 60:.1f} seconds, {len(tag.T)} drawings. Touches the frame edge: {', '.join(map(str, e)) if e else 'never'}")
    for n in [int(x) for x in (a.still or "").split(",") if x]:
        cv2.imwrite(os.path.join(a.out, f"{base}_still{n}.png"), cv2.resize(flat(fr[n]), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST))
    if a.command == "proof":
        path = os.path.join(a.out, f"{base}_sheet.png")
        R.sheet(tag, idx, fr, path)
        print("wrote", path)
        return
    looks = {"": cfg["_palette"], **{"_" + n: {**cfg["_palette"], **{k: R.hexcolor(v) for k, v in q.items()}} for n, q in cfg["palettes"].items()}}
    failed = False
    for suffix, pal in looks.items():
        frames = R.recolor(fr, cfg["_palette"], pal) if suffix else fr
        kname, key = R.key_color(pal)
        for o in cfg["outputs"]:
            back = {"screen": key, "black": (0, 0, 0), "preview": tuple(int(v) for v in BACK)}.get(o)
            path = os.path.join(a.out, f"{base}{suffix}_{kname + 'screen' if o == 'screen' else o}.{KINDS[o]}")
            R.encode(path, frames, tag.holds, cfg["cell"], back)
            if o in ("webm", "gif", "preview"):  # these re-time or re-colour on purpose, so only their existence is checked
                print(f"{path}: written", flush=True)
                continue
            n, bad = R.verify(path, frames, tag.holds, cfg["cell"], back)
            ok = n == tag.frames and not bad
            failed |= not ok
            print(f"{path}: {n} frames, {'every drawing matches' if ok else f'{bad} drawings differ'}", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
