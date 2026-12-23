"""Drawings to files: proof sheets, green-screen MP4, transparent MOV, and a check of the result."""
import multiprocessing as mp
import os
import subprocess

import cv2
import numpy as np

from .core import GH, GW, hexcolor
from .env import ffmpeg
from .story import Story

DEFAULTS = {
    "name": None, "story": None, "seed": 1, "wiggle": 1.0, "pace": 1.0, "cell": 8, "about": "",
    "palette": {"ink": "#FFFFFF", "shadow": "#808080", "accent": "#E81C26", "gold": "#FFC21E", "cool": "#2F8CFF", "face": "#141416"},
    "palettes": {}, "props": {}, "faces": {},
    "lettering": {"strokes_file": None, "slant": .27, "tracking": 4.5, "nib": [8.4, 5.4], "underline": False, "max_height": 84, "max_scale": 1.12},
    "outputs": ["screen", "transparent"],
}


def merged(cfg):
    """Defaults plus the story file, with typos caught instead of ignored."""
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    for k, v in cfg.items():
        if k not in out:
            raise SystemExit(f"pixel-tag: unknown setting '{k}'. Known: {', '.join(DEFAULTS)}")
        if k in ("palette", "lettering"):
            bad = set(v) - set(out[k])
            if bad:
                raise SystemExit(f"pixel-tag: unknown setting {k}.{sorted(bad)[0]}. Known: {', '.join(out[k])}")
            out[k].update(v)
        else:
            out[k] = v
    if not out["story"]:
        raise SystemExit("pixel-tag: the file has no \"story\". It is a list of beats; see references/storyboard.md or the examples folder.")
    out["_palette"] = {k: hexcolor(v) for k, v in out["palette"].items()}
    return out


_TAG = None


def _init(cfg):
    global _TAG
    cv2.setNumThreads(1)
    _TAG = Story(cfg)


def _one(i):
    return _TAG.render(i)


def draw(cfg, only=None):
    """All drawings (or the chosen ones) as one array, plus the Story that describes them.

    Workers are spawned, not forked: OpenCV has threads by now and a forked copy of them hangs."""
    tag = Story(cfg)
    idx = list(range(len(tag.T))) if only is None else [i for i in only if 0 <= i < len(tag.T)]
    with mp.get_context("spawn").Pool(max(1, min(8, os.cpu_count() or 1)), _init, (cfg,)) as pool:
        return tag, idx, np.stack(pool.map(_one, idx, chunksize=4))


def recolor(frames, base, new):
    """Swap palettes without redrawing. Each palette role maps straight across."""
    out = frames.copy()
    for k in base:
        if base[k] != new.get(k, base[k]):
            out[(frames[..., :3] == base[k]).all(-1) & (frames[..., 3] > 0)] = (*new[k], 255)
    return out


def sheet(tag, idx, frames, path, columns=8, zoom=1, back=(58, 50, 46)):
    tiles = []
    for i, f in zip(idx, frames):
        t = np.where(f[..., 3:] > 0, f[..., :3], np.uint8(back)).astype(np.uint8)
        t = cv2.resize(t, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
        cv2.putText(t, f"{i} {tag.label(i)}", (3, 10), cv2.FONT_HERSHEY_PLAIN, .8, (120, 220, 160), 1, cv2.LINE_AA)
        tiles.append(cv2.copyMakeBorder(t, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=(20, 20, 20)))
    while len(tiles) % columns:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(path, np.vstack([np.hstack(tiles[i:i + columns]) for i in range(0, len(tiles), columns)]))


def edges(frames):
    a = frames[..., 3] > 0
    return [i for i in range(len(a)) if a[i][0].any() or a[i][-1].any() or a[i][:, 0].any() or a[i][:, -1].any()]


TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
# Without these scaler flags white comes out as 250 instead of 255, which shows on a white-heavy tag.
CONVERT = "format=gbrap,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp"
CODEC = {
    "mp4": ["-vf", CONVERT + ",format=yuv420p", "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", "-movflags", "+faststart"],
    "webm": ["-vf", "format=yuva420p", "-c:v", "libvpx-vp9", "-crf", "18", "-b:v", "0", "-row-mt", "1", "-deadline", "good", "-cpu-used", "5", "-auto-alt-ref", "0"],
    "gif": ["-filter_complex", "[0]fps=25,scale=960:-1:flags=neighbor,split[a][b];[a]palettegen=max_colors=16:reserve_transparent=1[p];[b][p]paletteuse=dither=none:alpha_threshold=128", "-loop", "0"],
    "mov": ["-vf", CONVERT, "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", "-vendor", "apl0"],
}


def key_color(palette):
    """Green screen, unless the tag itself is green; then magenta."""
    for b, g, r in palette.values():
        if g > 110 and g > 1.35 * max(b, r):
            return "magenta", (255, 0, 255)
    return "green", (0, 255, 0)


def encode(path, frames, holds, cell, back=None):
    ext = path.rsplit(".", 1)[1]
    tmp = path[:-len(ext) - 1] + ".part." + ext
    p = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{GW * cell}x{GH * cell}", "-r", "60", "-i", "-",
                          *CODEC[ext], *(TAGS if ext in ("mp4", "mov") else []), tmp], stdin=subprocess.PIPE)
    for x, k in zip(frames, holds):
        if back is not None:
            x = x.copy()
            x[x[..., 3] == 0] = (*back, 255)
        raw = cv2.resize(x, None, fx=cell, fy=cell, interpolation=cv2.INTER_NEAREST).tobytes()
        for _ in range(k):
            p.stdin.write(raw)
    p.stdin.close()
    if p.wait():
        raise SystemExit(f"pixel-tag: ffmpeg could not write {path}")
    os.replace(tmp, path)


def verify(path, frames, holds, cell, back=None):
    """Decode the file and compare every drawing with what was meant. Sampled at full size on
    purpose: scaling first mixes the half-resolution colour channels and reports false errors."""
    W, H = GW * cell, GH * cell
    p = subprocess.Popen([ffmpeg(), "-v", "error", "-i", path, "-vf", "format=rgba", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    starts = np.r_[0, np.cumsum(holds)]
    want = {int(starts[k] + holds[k] // 2): k for k in range(len(holds))}
    n = bad = 0
    while len(b := p.stdout.read(W * H * 4)) == W * H * 4:
        if n in want:
            f = frames[want[n]]
            s = np.frombuffer(b, np.uint8).reshape(H, W, 4)[cell // 2::cell, cell // 2::cell].astype(int)
            on = f[..., 3] > 0
            got = s[..., 3] > 128 if back is None else np.abs(s[..., :3] - np.array(back[::-1])).max(-1) > 60
            bad += bool((got != on).any() or np.abs(s[..., :3][on] - f[..., 2::-1][on]).max(initial=0) > 45)
        n += 1
    return n, bad
