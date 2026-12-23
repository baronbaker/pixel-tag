#!/usr/bin/env python3
"""Turn handwriting into ordered pen strokes that an animation can redraw.

From a video of the name being written (plain background, either polarity).
This keeps the writer's own stroke order and rhythm:

    trace_handwriting.py clip.mp4 --list
    trace_handwriting.py clip.mp4 --take 2 --out strokes.json

From a photo, scan or PNG. The true stroke order cannot be known from a still,
so check the numbered preview and fix the order by hand if needed
("3r" means stroke 3, drawn backwards; strokes left out are dropped):

    trace_handwriting.py name.png --out strokes.json
    trace_handwriting.py name.png --out strokes.json --order "2,1,3r"

Strokes are grouped into letters automatically; --groups "1,2,2,3" (one label
per stroke, in output order) overrides that.

Output: {"source": "video"|"image",
         "strokes": [{"group": "1", "points": [[x, y, t], ...]}, ...]}
x, y are pixels of the working size (longest side 1280); t is in seconds and is
left out for images. <out>_preview.png shows the result over the real ink.
"""
import argparse
import colorsys
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixeltag import env  # noqa: E402

IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
env.ensure(image_tracing=any(os.path.splitext(a)[1].lower() in IMAGE_TYPES for a in sys.argv[1:]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

SIDE = 1280
NEIGHBOURS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def fail(message):
    raise SystemExit(f"pixel-tag: {message}")


def line_width(ink):
    contours, _ = cv2.findContours(ink.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    perimeter = sum(cv2.arcLength(c, True) for c in contours)
    return max(2.0, 2.0 * ink.sum() / max(perimeter, 1.0))


def length(points):
    return float(np.hypot(*np.diff(points[:, :2], axis=0).T).sum())


# ---------------------------------------------------------------- video input

def decode(path):
    """Return (bit-packed ink masks, (height, width), frames per second)."""
    ffmpeg = env.ffmpeg()
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", path], capture_output=True, text=True, errors="replace").stderr
    video = next((line for line in info.splitlines() if "Video:" in line), None)
    size = video and re.search(r",\s(\d{2,5})x(\d{2,5})", video)
    if not size:
        fail(f"no video stream found in {path}")
    rate = re.search(r"([\d.]+) fps", video) or re.search(r"([\d.]+) tbr", video)
    fps = float(rate.group(1)) if rate else 30.0
    w, h = int(size.group(1)), int(size.group(2))
    if re.search(r"rotat\w*\s*(:|of)\s*-?(90|270)", info):
        w, h = h, w
    scale = SIDE / max(w, h)
    w, h = round(w * scale / 2) * 2, round(h * scale / 2) * 2

    command = [ffmpeg, "-v", "error", "-i", path, "-vf", f"scale={w}:{h},fps={fps}",
               "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    masks, background = [], None
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        while True:
            raw = process.stdout.read(w * h)
            if len(raw) < w * h:
                break
            frame = np.frombuffer(raw, np.uint8).reshape(h, w)
            if background is None:
                background = int(np.median(frame))
                dark_ink = background > 127
                # halfway from the paper to the darkest/brightest possible ink
                threshold = (background if dark_ink else 255 - background) / 2
            difference = background - frame.astype(np.int16) if dark_ink else frame.astype(np.int16) - background
            masks.append(np.packbits(difference > threshold))
    if not masks:
        fail(f"could not decode any frames from {path}")
    return masks, (h, w), fps


def unpack(mask, shape):
    return np.unpackbits(mask, count=shape[0] * shape[1]).reshape(shape).astype(bool)


def find_takes(masks):
    """Frame ranges [start, end) of each attempt: a new one begins when the ink suddenly vanishes."""
    counts = [int(np.unpackbits(m).sum()) for m in masks]
    cuts = [0] + [i for i in range(1, len(counts)) if counts[i] < 0.4 * counts[i - 1]] + [len(counts)]
    enough = 0.1 * max(counts)
    takes = [(a, b) for a, b in zip(cuts, cuts[1:]) if max(counts[a:b]) > max(enough, 50)]
    if not takes:
        fail("no handwriting found. Use light ink on a dark background, or dark on light.")
    return takes


def steady(masks, k, start, end, shape):
    """Frame k without small detached things that move about, such as a pen cursor."""
    ink = unpack(masks[k], shape)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8))
    other = k + 10 if k + 10 < end else max(start, k - 10)
    reference = None
    for i in range(1, n):
        x, y, w, h = stats[i, :4]
        if max(w, h) > 24:
            continue
        if reference is None:
            reference = unpack(masks[other], shape)
        here = labels[y:y + h, x:x + w] == i
        if reference[y:y + h, x:x + w][here].mean() < 0.7:
            ink[y:y + h, x:x + w][here] = False
    return ink


def on_times(masks, take, shape):
    """Final ink of a take, and for each of its pixels the frame from which it stayed lit."""
    start, end = take
    final = steady(masks, end - 1, start, end, shape)
    last_off = np.full(shape, start - 1)
    for k in range(start, end):
        last_off[final & ~steady(masks, k, start, end, shape)] = k
    return final, np.where(final, last_off + 1, -1)


def geodesic(pixels, seed):
    """Walking distance through a blob of pixels from the seed pixel."""
    distance = {seed: 0.0}
    frontier = [seed]
    while frontier:
        reached = []
        for p in frontier:
            for dy, dx in NEIGHBOURS:
                q = (p[0] + dy, p[1] + dx)
                if q in pixels and q not in distance:
                    distance[q] = distance[p] + (1.414 if dy and dx else 1.0)
                    reached.append(q)
        frontier = reached
    return distance


def blob_to_line(yx, pen, far, ahead):
    """Order a blob of newly lit pixels into a short polyline.

    It starts near the pen. For the first blob of a stroke, pen is None and it
    ends towards `ahead`, the pixels that light up next.
    """
    pixels = set(map(tuple, yx.tolist()))
    near = None if pen is None else np.hypot(*(yx[:, ::-1] - pen).T)
    if near is not None and near.min() <= far:
        seed = tuple(yx[near.argmin()].tolist())
    else:  # begin at one of the two extremities
        def farthest(p):
            distance = geodesic(pixels, p)
            return max(distance, key=distance.get)

        one = farthest(tuple(yx[0].tolist()))
        two = farthest(one)
        if pen is not None:
            seed = min((one, two), key=lambda p: np.hypot(p[1] - pen[0], p[0] - pen[1]))
        else:
            seed = max((one, two), key=lambda p: np.hypot(*(ahead - p).T).min())
    distance = geodesic(pixels, seed)
    keys = np.array(list(distance))
    bins = (np.array(list(distance.values())) // 4).astype(int)
    count = np.bincount(bins)
    used = count > 0
    return np.stack([np.bincount(bins, keys[:, 1])[used] / count[used],
                     np.bincount(bins, keys[:, 0])[used] / count[used]], axis=1)


def trace_video(masks, take, shape, fps):
    final, on = on_times(masks, take, shape)
    width = line_width(final)
    far, lift, leap = 3 * width, 5 * width, SIDE / 4
    ys, xs = np.nonzero(final)
    order = np.argsort(on[ys, xs], kind="stable")
    frames = on[ys, xs][order]
    yx = np.stack([ys, xs], axis=1)[order]
    bounds = np.flatnonzero(np.diff(frames)) + 1

    strokes, pen, last_frame = [], None, None
    chunks = np.split(yx, bounds)
    for n, (chunk, frame) in enumerate(zip(chunks, frames[np.r_[0, bounds]])):
        ahead = chunks[min(n + 1, len(chunks) - 1)]
        canvas = np.zeros(shape, np.uint8)
        canvas[chunk[:, 0], chunk[:, 1]] = 1
        _, labels = cv2.connectedComponents(canvas)
        of = labels[chunk[:, 0], chunk[:, 1]]
        blobs = [chunk[of == i] for i in np.unique(of)]
        blobs = [b for b in blobs if len(b) >= width]
        idle = 0 if last_frame is None else max(frame - last_frame - 1, 0)
        drawing = pen is not None and any(np.hypot(*(b[:, ::-1] - pen).T).min() <= far for b in blobs)
        while blobs:
            if pen is None:
                i = max(range(len(blobs)), key=lambda j: len(blobs[j]))
                gap = 0.0
            else:
                gaps = [np.hypot(*(b[:, ::-1] - pen).T).min() for b in blobs]
                i = int(np.argmin(gaps))
                gap = gaps[i]
            blob = blobs.pop(i)
            # Small and far off while the pen is busy elsewhere: a stray (cursor
            # overlap). The line will bridge it. After a pause it is a new stroke.
            if gap > far and len(blob) < 6 * width * width and (drawing or idle < 2):
                continue
            fresh = pen is None or gap > leap or (gap > lift and idle >= 2)
            line = blob_to_line(blob, None if fresh else pen, far, ahead)
            if fresh:
                strokes.append([])
            strokes[-1].extend((x, y, (frame - take[0]) / fps) for x, y in line)
            pen, last_frame, idle = line[-1], frame, 0

    strokes = [np.array(s) for s in strokes]
    strokes = [s for s in strokes if len(s) > 1 and length(s) > 2 * width]
    return add_dots(strokes, final, on, take[0], fps, width), final


def add_dots(strokes, final, on, start, fps, width):
    """Put back ink no stroke went near (the dot of an i, a full stop)."""
    drawn = np.zeros(final.shape, np.uint8)
    for s in strokes:
        cv2.polylines(drawn, [np.round(s[:, :2]).astype(np.int32)], False, 1, int(4 * width) | 1)
    n, labels, stats, centres = cv2.connectedComponentsWithStats((final & (drawn == 0)).astype(np.uint8))
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= 1.5 * width * width:
            t = (np.median(on[labels == i]) - start) / fps
            x, y = centres[i]
            strokes.append(np.array([(x - 1, y, t), (x + 1, y, t + 1 / fps)]))
    return sorted(strokes, key=lambda s: s[0, 2])


# ---------------------------------------------------------------- image input

def binarise(path):
    gray = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        fail(f"could not read image {path}")
    scale = SIDE / max(gray.shape)
    gray = cv2.resize(gray, None, fx=scale, fy=scale,
                      interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    if np.median(gray) > 127:
        gray = 255 - gray  # ink is now always the bright part
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    contrast = float(np.percentile(gray, 99.9) - np.median(gray))
    if contrast < 30:
        fail("the ink barely differs from the background; use a clearer, evenly lit picture")
    ink = cv2.adaptiveThreshold(gray, 1, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 101, -0.3 * contrast)
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(ink)
    keep = stats[:, cv2.CC_STAT_AREA] >= 30
    keep[0] = False
    if not keep.any():
        fail("no handwriting found in the image")
    return keep[labels]


def skeleton_edges(skeleton, width):
    """Split a skeleton into paths between nodes (ends and junctions)."""
    pixels = set(map(tuple, np.argwhere(skeleton).tolist()))

    def around(p):
        out = []
        for dy, dx in NEIGHBOURS:
            q = (p[0] + dy, p[1] + dx)
            # skip a diagonal step when the same place is reachable squarely
            if q in pixels and not (dy and dx and ((p[0] + dy, p[1]) in pixels or (p[0], p[1] + dx) in pixels)):
                out.append(q)
        return out

    links = {p: around(p) for p in pixels}
    node_of, count = {}, 0
    for p in pixels:
        if len(links[p]) == 2 or p in node_of:
            continue
        node_of[p], stack = count, [p]
        while stack and len(links[p]) > 2:
            for q in links[stack.pop()]:
                if len(links[q]) > 2 and q not in node_of:
                    node_of[q] = count
                    stack.append(q)
        count += 1

    edges, seen = [], set()

    def follow(a, b):
        path = [a, b]
        seen.update([(a, b), (b, a)])
        while path[-1] not in node_of:
            here = path[-1]
            step = next((q for q in links[here] if (here, q) not in seen), None)
            if step is None:
                break
            seen.update([(here, step), (step, here)])
            path.append(step)
        u, v = node_of.get(path[0]), node_of.get(path[-1])
        if not (u is not None and u == v and len(path) < 2 * width):
            edges.append({"ends": [u, v], "xy": np.array(path, float)[:, ::-1]})

    for p in sorted(node_of):
        for q in links[p]:
            if (p, q) not in seen:
                follow(p, q)
    for p in sorted(pixels, key=lambda p: (p[1], p[0])):  # closed loops with no node
        for q in links[p]:
            if (p, q) not in seen:
                node_of[p] = count
                count += 1
                follow(p, q)

    # drop short spurs, and join junctions that are really one crossing
    def degrees():
        d = {}
        for e in edges:
            for node in e["ends"]:
                d[node] = d.get(node, 0) + 1
        return d

    degree = degrees()
    edges = [e for e in edges
             if not (length(e["xy"]) < 2.5 * width and sorted(min(degree[n], 3) for n in e["ends"]) == [1, 3])]
    degree = degrees()
    for e in list(edges):
        u, v = e["ends"]
        if u != v and degree.get(u, 0) > 2 and degree.get(v, 0) > 2 and length(e["xy"]) < 2 * width:
            edges.remove(e)
            for other in edges:
                other["ends"] = [u if n == v else n for n in other["ends"]]
    return edges


def heading(path, reach):
    """Unit direction in which a path leaves its first point."""
    travelled = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
    far = path[min(np.searchsorted(travelled, reach), len(path) - 1)] - path[0]
    return far / max(np.linalg.norm(far), 1e-9)


def walk(edges, width):
    """Chain edges into strokes, going as straight as possible through junctions."""
    unused = list(range(len(edges)))
    degree = {}
    for e in edges:
        for node in e["ends"]:
            degree[node] = degree.get(node, 0) + 1

    def leaving(i, node):
        e = edges[i]
        forward = e["ends"][0] == node
        return (e["xy"], e["ends"][1]) if forward else (e["xy"][::-1], e["ends"][0])

    def extend(path, node):
        while True:
            back = heading(path[::-1], 4 * width)
            options = []
            for i in unused:
                if node in edges[i]["ends"]:
                    xy, other = leaving(i, node)
                    options.append((float(np.dot(-back, heading(xy, 4 * width))), i, xy, other))
            if not options:
                return path, node
            cosine, i, xy, other = max(options, key=lambda o: o[0])
            if degree[node] > 2 and cosine < -0.2:
                return path, node
            unused.remove(i)
            path, node = np.vstack([path, xy]), other

    strokes = []
    while unused:
        # start from a free end if there is one, leftmost first
        def rank(i):
            ends = edges[i]["ends"]
            return (all(degree[n] != 1 for n in ends), edges[i]["xy"][:, 0].min())

        first = min(unused, key=rank)
        unused.remove(first)
        u, v = edges[first]["ends"]
        if degree[v] == 1 and degree[u] != 1:
            path, node = leaving(first, v)
            tail = v
        else:
            path, node = leaving(first, u)
            tail = u
        path, _ = extend(path, node)
        path, _ = extend(path[::-1], tail)
        strokes.append(path)
    return strokes


def trace_image(path):
    from skimage.morphology import skeletonize

    ink = binarise(path)
    width = line_width(ink)
    strokes = walk(skeleton_edges(skeletonize(ink), width), width)
    strokes = [s for s in strokes if len(s) > 1]
    # start at the top or left end, then order left to right
    strokes = [s if s[0].sum() <= s[-1].sum() else s[::-1] for s in strokes]
    return sorted(strokes, key=lambda s: s[:, 0].min()), ink


def reorder(strokes, order):
    out = []
    for item in order.split(","):
        match = re.fullmatch(r"\s*(\d+)(r?)\s*", item)
        if not match or not 1 <= int(match.group(1)) <= len(strokes):
            fail(f'bad --order item "{item}": use numbers 1-{len(strokes)}, with r to reverse, e.g. "2,1,3r"')
        stroke = strokes[int(match.group(1)) - 1]
        out.append(stroke[::-1] if match.group(2) else stroke)
    return out


# ---------------------------------------------------------------- shared

def resample(points, step):
    """Evenly spaced points along a polyline, keeping both ends."""
    travelled = np.r_[0, np.cumsum(np.hypot(*np.diff(points[:, :2], axis=0).T))]
    n = max(2, int(np.ceil(travelled[-1] / step)) + 1)
    at = np.linspace(0, travelled[-1], n)
    return np.stack([np.interp(at, travelled, column) for column in points.T], axis=1)


def tidy(stroke):
    """Lightly smooth between corners, leave corners sharp, space points about 5 px apart."""
    p = resample(stroke, 2.0)
    k = 5
    turn = np.zeros(len(p))
    for i in range(2, len(p) - 2):
        a = p[i, :2] - p[max(i - k, 0), :2]
        b = p[min(i + k, len(p) - 1), :2] - p[i, :2]
        turn[i] = np.arccos(np.clip(np.dot(a, b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-9), -1, 1))
    corners = [0]
    for i in np.flatnonzero(turn > np.radians(50)):
        if turn[i] == turn[max(i - k, 0):i + k + 1].max() and i - corners[-1] > k:
            corners.append(int(i))
    corners.append(len(p) - 1)
    step = max(5.0, length(p) / 390)
    pieces = []
    for a, b in zip(corners, corners[1:]):
        piece = p[a:b + 1].copy()
        for _ in range(3):
            piece[1:-1, :2] = 0.25 * piece[:-2, :2] + 0.5 * piece[1:-1, :2] + 0.25 * piece[2:, :2]
        if len(piece) > 1:
            pieces.append(resample(piece, step)[1 if pieces else 0:])
    return np.vstack(pieces)


def group_letters(strokes):
    groups, box = [], None
    for s in strokes:
        low, high = s[:, :2].min(0), s[:, :2].max(0)
        if box is not None:
            overlap = min(high[0], box[1][0]) - max(low[0], box[0][0])
            narrow = max(min(high[0] - low[0], box[1][0] - box[0][0]), 1)
            sizes = sorted([np.linalg.norm(high - low), np.linalg.norm(box[1] - box[0])])
            if overlap > 0.45 * narrow and sizes[1] <= 2.5 * max(sizes[0], 1):
                groups.append(groups[-1])
                box = (np.minimum(low, box[0]), np.maximum(high, box[1]))
                continue
        groups.append(str(len(set(groups)) + 1))
        box = (low, high)
    return groups


def distance_from_ink(strokes, ink):
    field = cv2.distanceTransform((~ink).astype(np.uint8), cv2.DIST_L2, 5)
    points = np.vstack([resample(s[:, :2], 1.0) for s in strokes])
    x, y = np.round(points).astype(int).T
    values = field[np.clip(y, 0, ink.shape[0] - 1), np.clip(x, 0, ink.shape[1] - 1)]
    return values.mean(), np.percentile(values, 95)


def write_preview(path, strokes, ink):
    canvas = np.zeros(ink.shape + (3,), np.uint8)
    canvas[ink] = (75, 75, 75)
    for n, s in enumerate(strokes):
        rgb = colorsys.hsv_to_rgb((n * 0.618) % 1, 0.8, 1.0)
        colour = tuple(int(255 * c) for c in rgb[::-1])
        cv2.polylines(canvas, [np.round(s[:, :2]).astype(np.int32)], False, colour, 1, cv2.LINE_AA)
        x, y = np.round(s[0, :2]).astype(int).tolist()
        cv2.circle(canvas, (x, y), 4, colour, -1, cv2.LINE_AA)
        cv2.putText(canvas, str(n + 1), (x + 5, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, 2, cv2.LINE_AA)
    if not cv2.imwrite(path, canvas):
        fail(f"could not write {path}")


def list_takes(masks, takes, shape, fps, path):
    tiles = []
    for n, (start, end) in enumerate(takes, 1):
        ink = steady(masks, end - 1, start, end, shape)
        ys, xs = np.nonzero(ink)
        print(f"take {n}: {start / fps:6.2f}s - {end / fps:6.2f}s   "
              f"bbox x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}")
        tile = cv2.resize(ink.astype(np.uint8) * 255, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        cv2.putText(tile, f"take {n}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, 255, 2)
        cv2.rectangle(tile, (0, 0), (tile.shape[1] - 1, tile.shape[0] - 1), 80, 1)
        tiles.append(tile)
    tiles += [np.zeros_like(tiles[0])] * (len(tiles) % 2)
    if not cv2.imwrite(path, np.vstack([np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)])):
        fail(f"could not write {path}")
    print(f"preview: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", help="video of the name being written, or a picture of it")
    parser.add_argument("--out", default="strokes.json", help="output JSON (default: %(default)s)")
    parser.add_argument("--take", type=int, help="which attempt in the video to trace (default: 1)")
    parser.add_argument("--list", action="store_true", help="list the takes in a video and stop")
    parser.add_argument("--order", help='images only: reorder strokes, e.g. "2,1,3r"')
    parser.add_argument("--groups", help='letter label per stroke, e.g. "1,2,2,3"')
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        fail(f"no such file: {args.input}")
    stem = os.path.splitext(args.out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    is_image = os.path.splitext(args.input)[1].lower() in IMAGE_TYPES

    if is_image:
        if args.list or args.take is not None:
            fail("--list and --take are for videos only")
        strokes, ink = trace_image(args.input)
        if args.order:
            strokes = reorder(strokes, args.order)
    else:
        if args.order:
            fail("--order is for images only; a video already has the real stroke order")
        masks, shape, fps = decode(args.input)
        takes = find_takes(masks)
        if args.list:
            list_takes(masks, takes, shape, fps, f"{stem}_takes.png")
            return
        take = args.take if args.take is not None else 1
        if not 1 <= take <= len(takes):
            fail(f"--take must be between 1 and {len(takes)}")
        if args.take is None and len(takes) > 1:
            print(f"{len(takes)} takes found; tracing take 1 (see --list and --take)")
        strokes, ink = trace_video(masks, takes[take - 1], shape, fps)

    if not strokes:
        fail("no strokes could be traced")
    strokes = [tidy(s) for s in strokes]
    if not is_image:  # time never runs backwards, within or across strokes
        times = np.maximum.accumulate(np.concatenate([s[:, 2] for s in strokes]))
        for s, t in zip(strokes, np.split(times, np.cumsum([len(s) for s in strokes])[:-1])):
            s[:, 2] = t

    groups = group_letters(strokes)
    if args.groups:
        groups = [g.strip() for g in args.groups.split(",")]
        if len(groups) != len(strokes):
            fail(f"--groups needs {len(strokes)} labels, one per stroke, but got {len(groups)}")

    result = {"source": "image" if is_image else "video", "strokes": [
        {"group": g, "points": [[round(float(v), 1 if i < 2 else 3) for i, v in enumerate(p)] for p in s]}
        for g, s in zip(groups, strokes)]}
    with open(args.out, "w") as handle:
        json.dump(result, handle)
    write_preview(f"{stem}_preview.png", strokes, ink)

    for n, (g, s) in enumerate(zip(groups, strokes), 1):
        seconds = "" if is_image else f"  {s[0, 2]:6.2f}-{s[-1, 2]:.2f}s"
        print(f"stroke {n:2d}  group {g}{seconds}  start ({s[0, 0]:.0f},{s[0, 1]:.0f})"
              f"  end ({s[-1, 0]:.0f},{s[-1, 1]:.0f})")
    mean, p95 = distance_from_ink(strokes, ink)
    print(f"distance from real ink: mean {mean:.2f} px, 95% {p95:.2f} px")
    print(f"wrote {args.out} and {stem}_preview.png")


if __name__ == "__main__":
    main()
