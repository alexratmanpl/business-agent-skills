#!/usr/bin/env python3
"""How much does a clip move, what moves (the camera, or things in the scene), and does anything pass in
front of the camera?

  python3 motion_profile.py clip.mp4                       # one line for the whole clip
  python3 motion_profile.py film.mp4 --cuts 2,4,6,7.5,9.5  # one line per shot
  python3 motion_profile.py clip.mp4 --map map.jpg         # also draw where it moves on its own

For pairs of frames a quarter of a second apart it finds the camera move that explains most of the
picture (a slide plus a zoom), lines the two frames up with it, and looks at what still moves:
  travel   how fast the picture slides, in % of the frame width per second
  zoom     how fast the picture grows (+) or shrinks (-), in % per second
  own      share of the textured picture that moves differently from the camera move: people, traffic,
           water, and near things passing faster than far ones. A zoom or slide over a still scores 0.
  change   mean brightness change between the two frames (0 to 255); a change of light shows up here
The picture is looked at in blocks of 16 pixels on a working copy 320 pixels long (a twentieth of the width
of a 16:9 clip). A moving thing much smaller than a block (a car seen from far above) does not count: specks
do not make a shot feel alive either.

The crossing line compares every moment with the picture half a second earlier and half a second later,
both lined up with the camera move. A block that differs from both in the same direction was covered for
less than a second: something passed in front of the camera, or appeared and vanished. The line is a
pointer to the moments worth looking at. It cannot tell a pylon the photo shows from a streak the model
invented, it also fires on things that move fast through the scene, and it misses anything much thinner
than a block.

The first and the last half second of a clip have no such neighbours and are not compared. Nor is a moment
at which the camera moves too fast to line the pictures up; the line says how many those were.

--map writes four moments of the clip with the blocks that move on their own tinted red.
Needs ffmpeg and ffprobe on PATH and numpy; --map also needs pillow. It measures and does not judge: the
exit status is 0 whenever the clip could be read, and 2 when it could not. check_clip.py is the check that
passes or fails a clip.
"""
import argparse
import os
import subprocess
import sys

import numpy as np

W, H, FPS, STEP = 320, 176, 24, 6   # working size (set per clip by set_shape), frames a second, frames between a pair
BLOCK = 16
OWN = 0.45          # a block counts as moving on its own above this (0 = identical, about 0.7 = unrelated)
ALIVE, SOME_LIFE = 12, 3            # % of the picture moving on its own: "alive", "a little life"
CROSS = 14.0        # a block counts as covered when its average brightness is this far (0 to 255) from both neighbours
CROSS_LOOK = 3.0    # % of the picture covered at one moment that is worth a look
LINED_UP = 0.25     # share of the textured picture that must follow the camera move for two pictures to count as lined up
LAST = {}           # the blocks found moving in the latest pair, for drawing a map


def set_shape(width, height):
    """Choose the working size for a clip of this size: 320 pixels on the long side and the nearest
    multiple of 16 on the other, never under 176. A 16:9 clip works at 320x176, a 9:16 clip at 176x320."""
    global W, H
    short = lambda ratio: int(min(320, max(176, round(320 * ratio / BLOCK) * BLOCK)))
    W, H = (320, short(height / width)) if width >= height else (short(width / height), 320)
    return W, H


def size_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0:s=x", "-i", os.path.abspath(path)], capture_output=True, text=True, check=True).stdout
    width, height = out.strip().splitlines()[0].split("x")[:2]
    return int(width), int(height)


def frames(path):
    """The whole clip at the working size, as rgb. The clip is scaled to cover the working size and cut to it."""
    set_shape(*size_of(path))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.abspath(path), "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def blocks_of(a):
    """View a working-size picture as its 16-pixel blocks: axes (row, y in block, column, x in block)."""
    return a.reshape(H // BLOCK, BLOCK, W // BLOCK, BLOCK)


def detail(g, k=4):
    """The picture minus its local average, so that a change of light does not look like motion."""
    p = np.pad(g, k, mode="edge")
    c = np.cumsum(np.cumsum(p, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    n = 2 * k + 1
    box = (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)
    return g - box


def vectors(a, b, block, radius):
    """Best shift of every block of a inside b. Returns dx, dy, the cost of that shift, and the cost of staying
    put (give or take one pixel)."""
    h, w = a.shape[0] // block * block, a.shape[1] // block * block
    a = a[:h, :w]
    pad = np.pad(b, radius, mode="edge")
    best = np.full((h // block, w // block), np.inf, np.float32)
    dx = np.zeros_like(best)
    dy = np.zeros_like(best)
    near = np.full_like(best, np.inf)
    for sy in range(-radius, radius + 1):
        for sx in range(-radius, radius + 1):
            d = np.abs(a - pad[radius + sy:radius + sy + h, radius + sx:radius + sx + w])
            cost = d.reshape(h // block, block, w // block, block).sum(axis=(1, 3))
            if abs(sx) <= 1 and abs(sy) <= 1:
                near = np.minimum(near, cost)
            cost = cost * (1 + 0.01 * (abs(sx) + abs(sy)))
            better = cost < best
            best[better], dx[better], dy[better] = cost[better], sx, sy
    return dx, dy, best, near


def camera_fit(dx, dy, ok, block, w, h):
    """One slide plus zoom that explains most blocks: shift = (ax, ay) + s * (position - centre)."""
    ys, xs = np.mgrid[0:dx.shape[0], 0:dx.shape[1]]
    x = (xs + 0.5) * block - w / 2
    y = (ys + 0.5) * block - h / 2
    use = ok.copy()
    ax = ay = s = 0.0
    for _ in range(5):
        n = int(use.sum())
        if n < 6:
            break
        A = np.zeros((2 * n, 3))
        A[:n, 0], A[:n, 2] = 1, x[use]
        A[n:, 1], A[n:, 2] = 1, y[use]
        ax, ay, s = np.linalg.lstsq(A, np.concatenate([dx[use], dy[use]]), rcond=None)[0]
        res = np.hypot(dx - (ax + s * x), dy - (ay + s * y))
        use = ok & (res <= max(1.5, np.median(res[ok])))
    return ax, ay, s, np.hypot(dx - (ax + s * x), dy - (ay + s * y))


def warp(b, ax, ay, s):
    """Sample b where the camera move says each pixel of a has gone. Also says which pixels stayed in the frame."""
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xs + ax + s * (xs - W / 2)
    v = ys + ay + s * (ys - H / 2)
    inside = (u >= 0) & (u <= W - 1) & (v >= 0) & (v <= H - 1)
    u, v = np.clip(u, 0, W - 1.001), np.clip(v, 0, H - 1.001)
    x0, y0 = u.astype(int), v.astype(int)
    fx, fy = u - x0, v - y0
    out = (b[y0, x0] * (1 - fx) * (1 - fy) + b[y0, x0 + 1] * fx * (1 - fy)
           + b[y0 + 1, x0] * (1 - fx) * fy + b[y0 + 1, x0 + 1] * fx * fy)
    return out, inside


def coarse(a, b):
    """Rough camera move from quarter-size pictures (reaches 40 pixels either way) and how well it fits."""
    small_a = detail(a.reshape(H // 4, 4, W // 4, 4).mean(axis=(1, 3)), 3)
    small_b = detail(b.reshape(H // 4, 4, W // 4, 4).mean(axis=(1, 3)), 3)
    dx, dy, _, _ = vectors(small_a, small_b, 8, 10)
    rows, cols = small_a.shape[0] // 8, small_a.shape[1] // 8
    ok = small_a[:rows * 8, :cols * 8].reshape(rows, 8, cols, 8).std(axis=(1, 3)) > 1.0
    if ok.sum() < 6:
        return None
    ax, ay, s, res = camera_fit(dx * 4, dy * 4, ok, 32, cols * 32, rows * 32)
    return ax, ay, s, float((res[ok] <= 6).mean())


def refine(a, b, ax, ay, s):
    """Improve a rough camera move on the textured 16-pixel blocks. Returns the move, the detail pictures of a
    and of b lined up with it, and the blocks that can be judged; None when too little texture is in view."""
    da, db = detail(a), detail(b)
    textured = blocks_of(da).std(axis=(1, 3)) > 2.5
    lined_up, inside = warp(db, ax, ay, s)
    dx, dy, _, _ = vectors(da, lined_up, BLOCK, 4)
    ok = textured & blocks_of(inside).all(axis=(1, 3))
    if ok.sum() < 12:
        return None
    bx, by, t, _ = camera_fit(dx, dy, ok, BLOCK, W, H)
    ax, ay, s = ax + bx, ay + by, s + t
    lined_up, inside = warp(db, ax, ay, s)                                # line up again with the refined move
    ok = textured & blocks_of(inside).all(axis=(1, 3))
    return (ax, ay, s), da, lined_up, ok


def pair(gray, i):
    """Camera move per second from frame i on, and the share of the picture that moves on its own."""
    move = None
    for step in (STEP, 2, 1):                                              # a fast move needs closer frames
        if i + step >= len(gray):
            continue
        move = coarse(gray[i], gray[i + step])
        if move and move[3] >= 0.6 and (step == 1 or np.hypot(move[0], move[1]) + abs(move[2]) * W / 2 <= 14 * (1 if step == STEP else 2)):
            break
    if move is None:
        return None
    fine = refine(gray[i], gray[i + step], *move[:3])
    if fine is None or fine[3].sum() < 12:
        return None
    (ax, ay, s), a, lined_up, ok = fine
    _, _, _, stay = vectors(a, lined_up, BLOCK, 1)
    # a block moves on its own when, with the camera move taken out, its content is no longer there:
    # the difference is then as large as between two unrelated pieces of picture (about 0.7 on this scale)
    energy = np.abs(blocks_of(a)).sum(axis=(1, 3)) + np.abs(blocks_of(lined_up)).sum(axis=(1, 3))
    ratio = stay / np.maximum(energy, 1)
    own = ok & (ratio > OWN)
    LAST["own"], LAST["ok"] = own, ok
    per_s = FPS / step
    return (np.hypot(ax, ay) * per_s / W * 100, s * per_s * 100, float(own.sum() / ok.sum() * 100),
            float(np.abs(gray[i + step] - gray[i]).mean()))


def gray_of(rgb):
    """The clip as grey pictures, made frame by frame so that no float copy of the whole clip is held."""
    return np.stack([frame.mean(axis=2, dtype=np.float32) for frame in rgb]) if len(rgb) else np.zeros((0, H, W), np.float32)


def profile(gray):
    """One row per quarter second: time, travel, zoom, own motion, change."""
    rows = []
    for i in range(0, len(gray) - STEP, STEP):
        got = pair(gray, i)
        if got:
            rows.append((i / FPS,) + got)
    return np.array(rows).reshape(-1, 5)


def part(rows, start, end):
    """Travel, zoom, own motion and change between two times of a clip, or None when nothing was measured there."""
    r = rows[(rows[:, 0] >= start - 0.01) & (rows[:, 0] + STEP / FPS <= end + 0.01)]
    if not len(r):
        return None
    return float(np.median(r[:, 1])), float(np.median(r[:, 2])), float(r[:, 3].mean()), float(r[:, 4].mean())


def lined_up_with(a, b):
    """Picture b lined up with picture a by the camera move between them, and the pixels of a that b still shows.
    None when no camera move explains the pair: too little texture, or the camera went too far between the two
    (a whip-pan). Comparing such a pair would report the whole picture as covered."""
    move = coarse(a, b)
    if move is None or move[3] < LINED_UP:
        return None
    fine = refine(a, b, *move[:3])
    return warp(b, *(fine[0] if fine else move[:3]))


def crossing(gray, reach=0.5, every=0.25):
    """For moments `every` seconds apart: the share of the picture that differs from the picture `reach` seconds
    earlier and later, both lined up with the camera move, in the same direction. Returns a list of
    (time, % of the comparable picture, the covered blocks), with None in place of the last two where the
    pictures could not be lined up."""
    k, e = int(round(reach * FPS)), int(round(every * FPS))
    rows = []
    for i in range(k, len(gray) - k, e):
        near = [lined_up_with(gray[i], gray[j]) for j in (i - k, i + k)]
        if any(lined is None for lined in near):
            rows.append((i / FPS, None, None))
            continue
        here = blocks_of(gray[i]).mean(axis=(1, 3))
        d = [here - blocks_of(lined).mean(axis=(1, 3)) for lined, _ in near]
        both = blocks_of(near[0][1]).all(axis=(1, 3)) & blocks_of(near[1][1]).all(axis=(1, 3))
        covered = both & (np.abs(d[0]) > CROSS) & (np.abs(d[1]) > CROSS) & (np.sign(d[0]) == np.sign(d[1]))
        rows.append((i / FPS, 100.0 * covered.sum() / max(1, both.sum()), covered))
    return rows


def crossing_spans(rows, limit=CROSS_LOOK):
    """Runs of moments at or above the limit, as (first time, last time, largest share)."""
    spans = []
    for time, share, _ in rows:
        if share is None or share < limit:
            continue
        if spans and time - spans[-1][1] <= 0.26:
            spans[-1] = (spans[-1][0], time, max(spans[-1][2], share))
        else:
            spans.append((time, time, share))
    return spans


def unmeasured(rows):
    """How many of the moments could not be compared with their neighbours, as text for a report ("" when none)."""
    missing = sum(share is None for _, share, _ in rows)
    if not rows:
        return "the clip is too short to compare moments half a second apart"
    if missing == len(rows):
        return "no moment could be compared: too little texture, or the camera moves too fast"
    return f"{missing} of {len(rows)} moments could not be compared (the camera moves too fast there)" if missing else ""


def crossing_line(rows):
    spans, gap = crossing_spans(rows), unmeasured(rows)
    measured = [share for _, share, _ in rows if share is not None]
    if spans:
        line = ("; ".join(f"{a:g} s" + (f" to {b:g} s" if b > a else "") + f", up to {p:.0f}% of the picture" for a, b, p in spans)
                + " -> look at those moments")
    elif measured:
        line = f"nothing passes in front of the camera (largest share {max(measured):.0f}% of the picture)"
    else:
        return "not measured: " + gap
    return line + (f"; {gap}" if gap else "")


def colour(rgb):
    f = rgb[::6].astype(np.float32)
    mx, mn = f.max(axis=3), f.min(axis=3)
    return float(((mx - mn) / np.maximum(mx, 1)).mean() * 100), float(f.mean(axis=3).std())


def reads_as(travel, zoom, own):
    """Plain words for one line. The limits are rough: they come from a dozen clips of two projects."""
    moving = travel >= 1.0 or abs(zoom) >= 1.0
    if own >= ALIVE:
        return "alive" + (", camera moving" if moving else ", camera still")
    if own >= SOME_LIFE:
        return "a little life" + (", camera moving" if moving else ", camera still")
    return "a still picture with a camera move" if moving else "a still picture"


def draw_map(rgb, gray, path):
    """Four moments of the clip with the blocks that move on their own tinted red."""
    from PIL import Image, ImageDraw
    n = len(gray)
    sheet = Image.new("RGB", (W * 4 + 6, H * 4 + 6), (20, 20, 20))
    for k, share in enumerate((0.12, 0.37, 0.62, 0.85)):
        i = max(0, min(int(n * share), n - STEP - 1))
        got = pair(gray, i)
        img = Image.fromarray(rgb[i]).resize((W * 2, H * 2), Image.LANCZOS).convert("RGBA")
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        if got:
            for by, bx in zip(*np.nonzero(LAST["own"])):
                d.rectangle([bx * 32, by * 32, bx * 32 + 31, by * 32 + 31], fill=(230, 40, 40, 110))
        img = Image.alpha_composite(img, layer).convert("RGB")
        ImageDraw.Draw(img).text((8, 6), f"{i / FPS:.1f} s   own motion {got[2]:.0f}%" if got else f"{i / FPS:.1f} s",
                                 fill=(255, 255, 255))
        sheet.paste(img, ((k % 2) * (W * 2 + 6), (k // 2) * (H * 2 + 6)))
    sheet.save(path, quality=90)
    print("map:", path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip")
    ap.add_argument("--cuts", default="", help="cut times in seconds, comma separated")
    ap.add_argument("--map", help="write a picture here that shows where the clip moves on its own")
    a = ap.parse_args()
    rgb = frames(a.clip)
    gray = gray_of(rgb)
    rows = profile(gray)
    sat, contrast = colour(rgb)
    length = len(rgb) / FPS
    cuts = sorted({float(c) for c in a.cuts.split(",") if c.strip()})
    if any(not 0 < c < length for c in cuts):
        ap.error(f"--cuts must lie inside the clip, which is {length:.2f} s long")
    edges = [0.0] + cuts + [length]
    print(f"{a.clip}: {length:.1f} s, saturation {sat:.0f}/100, contrast {contrast:.0f}")
    print("  part          travel %w/s  zoom %/s  own motion %  change  reads as")
    for k in range(len(edges) - 1):
        got = part(rows, edges[k], edges[k + 1])
        if got:
            travel, zoom, own, change = got
            print(f"  {edges[k]:4.1f}-{edges[k + 1]:4.1f} s  {travel:9.1f}  {zoom:+8.1f}  {own:11.0f}  {change:6.1f}  "
                  f"{reads_as(travel, zoom, own)}")
    print("  crossing:", crossing_line(crossing(gray)))
    if a.map:
        draw_map(rgb, gray, a.map)


def cli():
    """Nothing is judged here, so there is no status 1: 0 when the clip was measured, 2 when it could not be."""
    try:
        main()
        return 0
    except Exception as err:                # noqa: BLE001  whatever stopped it, nothing was measured
        print(f"motion_profile did not run: {type(err).__name__}: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(cli())
