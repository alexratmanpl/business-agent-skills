#!/usr/bin/env python3
"""Check a generated frame against the real photo (or real frame) it was made from.

One job per way a frame can be made from a photo:

  same      the frame should show the same view: relight, clean-up, upscale, grade
  contains  the frame should hold the whole photo with new picture around it: extend
  anchor    the frame is a new view; landmarks from the photo should still be there

Examples
  python3 check_frame.py same real.png relit.jpg --sheet a.jpg
  python3 check_frame.py same real.png cleaned.jpg --edit 0.55,0.45,0.85,0.9
  python3 check_frame.py contains photo.jpg wide.jpg --expect 0.125,0,0.875,1 --composite real_centre.png
  python3 check_frame.py anchor real.png newview.jpg --region giewont=0.55,0.36,0.86,0.56

Boxes are left,top,right,bottom as shares 0..1 of the picture they belong to.

Each job ends in one verdict: pass, look at it, or fail.
  fail        (exit status 1) the outlines, the kept area or a landmark score under the lower limit, or
              more than 3% of the tiles with outlines that no longer agree: the frame no longer shows
              the photo
  look at it  (exit status 0) a score between the two limits; any tile whose outlines changed, up to 3%
              of them, which can be a new shadow or a tower that was added or removed; a frame that was
              zoomed, shifted or stretched; a clean-up that also changed the light; an extend that moved
              the photo. Open the side-by-side sheet, where changed tiles are red, and decide by eye
  pass        (exit status 0) every score at or above its upper limit and no tile changed
A thing a few pixels wide (a spire, a mast, a wire) changes too little of a tile to be seen, and so can a
plain shape with no outlines of its own inside it: a pass does not replace a look at the sheet.
Pictures are compared at 960 pixels across, or at the narrowest of them when that is less. Below 960, as
with an extend checked on previews, compression can read as redrawing: redrawn tiles then ask for a look
and do not fail the frame. The full-size files decide.
Exit status 2 means the check did not run (a file that cannot be read, a wrong argument).
Needs numpy and pillow. Thresholds are in references/verification.md with the runs behind them.
"""
import argparse
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORK = 960            # working width for the comparisons
TILE = 40             # tile size in working pixels for the change map
EDGE_OK, EDGE_DOUBT = 0.80, 0.60      # outline agreement for "same view"
DRIFT_OK = 0.012      # zoom change or shift (share of the frame) still counted as "not reframed"
KEEP_OK, KEEP_DOUBT = 0.80, 0.60      # SSIM of the part that had to stay untouched
ANCHOR_OK, ANCHOR_DOUBT = 0.75, 0.55  # landmark correlation in a new view
TILE_CHANGED = 0.50   # a tile below this outline agreement counts as changed
LIGHT_KEPT = 6.0      # brightness or warmth shift (0..255 scale) still counted as "same light"
TILE_COPY = 0.90      # a tile at or above this SSIM is a copy of the real one; below it the model redrew it
TILES_LOOK, TILES_FAIL = 0.0, 0.03        # share of tiles whose outlines changed: above the first, look; above the second, fail
REDRAWN_LOOK, REDRAWN_FAIL = 0.03, 0.15   # share of redrawn tiles in an area that had to stay a copy


def load(path):
    return Image.open(path).convert("RGB")


def fit(img, w, h=None):
    return img.resize((w, h or round(w * img.height / img.width)), Image.LANCZOS)


def shared_width(*pictures):
    """The width at which pictures are compared: the working width, or the narrowest of them when that is
    less. A picture made larger is soft, and a soft copy next to a sharp one reads as redrawn."""
    return min(WORK, *(p.width for p in pictures))


def lum(img):
    return np.asarray(img.convert("L"), dtype=np.float64)


def _box(a, k):
    c = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def edges(a):
    """Strength of outlines: gradient size of a lightly smoothed luma plane."""
    s = _box(np.pad(a, 1, mode="edge"), 3)
    gy, gx = np.gradient(s)
    return np.hypot(gx, gy)


def ssim_map(x, y, k=8):
    mx, my = _box(x, k), _box(y, k)
    vx, vy = _box(x * x, k) - mx * mx, _box(y * y, k) - my * my
    cxy = _box(x * y, k) - mx * my
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))


def agree(a, b, floor=1.5):
    """Agreement of two outline maps: 1 = same outlines, about 0 = unrelated. Two flat areas agree."""
    a0, b0 = a - a.mean(), b - b.mean()
    eps = floor * floor * a.size
    return float(((a0 * b0).sum() + eps) / (np.sqrt((a0 * a0).sum() * (b0 * b0).sum()) + eps))


def _ncc_map(img, tpl):
    h, w = tpl.shape
    hh, ww = img.shape
    t = tpl - tpl.mean()
    tn = np.sqrt((t * t).sum()) or 1.0
    corr = np.fft.irfft2(np.fft.rfft2(img) * np.fft.rfft2(t[::-1, ::-1], s=(hh, ww)), s=(hh, ww))[h - 1:, w - 1:]
    c1 = np.pad(img, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    c2 = np.pad(img * img, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    s1 = c1[h:, w:] - c1[:-h, w:] - c1[h:, :-w] + c1[:-h, :-w]
    s2 = c2[h:, w:] - c2[:-h, w:] - c2[h:, :-w] + c2[:-h, :-w]
    var = s2 - s1 * s1 / (h * w)
    m = corr / (np.sqrt(np.maximum(var, 1e-6)) * tn)
    m[var < 0.5 * h * w] = -1.0          # a flat patch (sky, still water) matches nothing
    return m


def register(real, gen, w=480, max_shift=0.06):
    """Scale and shift of the generated frame against the real one, found on the outlines."""
    h = round(w * real.height / real.width)
    er = edges(lum(fit(real, w, h)))
    er = er - er.mean()
    g0 = fit(gen, w, h).convert("L")
    m = max(1, int(max_shift * w))
    best = (-2.0, 1.0, 0, 0)
    for s in np.linspace(0.94, 1.06, 25):
        sw, sh = round(w * s), round(h * s)
        gs = np.asarray(g0.resize((sw, sh), Image.LANCZOS), dtype=np.float64)
        py, px = max(0, (h - sh + 1) // 2), max(0, (w - sw + 1) // 2)
        gs = np.pad(gs, ((py, py), (px, px)), mode="edge")
        oy, ox = (gs.shape[0] - h) // 2, (gs.shape[1] - w) // 2
        eg = edges(gs[oy:oy + h, ox:ox + w])
        eg = eg - eg.mean()
        corr = np.fft.irfft2(np.fft.rfft2(er) * np.conj(np.fft.rfft2(eg)), s=er.shape)
        corr /= np.linalg.norm(er) * np.linalg.norm(eg) + 1e-9
        sub = np.roll(np.roll(corr, m, 0), m, 1)[:2 * m + 1, :2 * m + 1]
        iy, ix = np.unravel_index(int(np.argmax(sub)), sub.shape)
        if sub[iy, ix] > best[0]:
            best = (float(sub[iy, ix]), float(s), (ix - m) / w, (iy - m) / h)
    s, dx, dy = best[1], best[2], best[3]
    report = {"zoom": round(1 / s, 3), "moved_x": round(-dx / s, 4), "moved_y": round(-dy / s, 4)}
    return report, (s, dx, dy)


def align(gen, apply, size):
    """The generated frame resampled onto the real frame's grid, and the box both pictures cover."""
    w, h = size
    s, dx, dy = apply[0], apply[1] * w, apply[2] * h
    cx, cy = w / 2, h / 2
    img = fit(gen, w, h).transform((w, h), Image.AFFINE, (1 / s, 0, cx - (dx + cx) / s, 0, 1 / s, cy - (dy + cy) / s),
                                   resample=Image.BICUBIC)
    pad = 0 if (s == 1 and dx == 0 and dy == 0) else 2
    box = (max(0, math.ceil(dx + cx - s * cx) + pad), max(0, math.ceil(dy + cy - s * cy) + pad),
           min(w, math.floor(dx + cx + s * (w - cx)) - pad), min(h, math.floor(dy + cy + s * (h - cy)) - pad))
    return img, box


def compare(real, gen, edit=None, box=None):
    """Numbers for two pictures of the same size that should show the same thing.
    `box` limits the comparison to the pixels both pictures cover; boxes in the result are shares of the whole frame."""
    fw, fh = real.size
    x0, y0, x1, y1 = box or (0, 0, fw, fh)
    real, gen = real.crop((x0, y0, x1, y1)), gen.crop((x0, y0, x1, y1))
    x, y = lum(real), lum(gen)
    h, w = x.shape
    ex, ey = edges(x), edges(y)
    sm = np.pad(ssim_map(x, y), ((0, 7), (0, 7)), mode="edge")
    ny, nx = max(1, round(h / TILE)), max(1, round(w / TILE))
    ys, xs = np.linspace(0, h, ny + 1).astype(int), np.linspace(0, w, nx + 1).astype(int)
    t_edge, t_ssim = np.zeros((ny, nx)), np.zeros((ny, nx))
    for j in range(ny):
        for i in range(nx):
            sl = (slice(ys[j], ys[j + 1]), slice(xs[i], xs[i + 1]))
            t_edge[j, i], t_ssim[j, i] = agree(ex[sl], ey[sl]), sm[sl].mean()
    inside = np.zeros((ny, nx), dtype=bool)
    if edit:
        l, t, r, b = edit
        cyt, cxt = ((ys[:-1] + ys[1:]) / 2 + y0) / fh, ((xs[:-1] + xs[1:]) / 2 + x0) / fw
        inside = ((cyt[:, None] >= t) & (cyt[:, None] <= b)) & ((cxt[None, :] >= l) & (cxt[None, :] <= r))
    keep = ~inside
    changed = (t_edge < TILE_CHANGED) & keep
    a, b_ = np.asarray(real, dtype=np.float64), np.asarray(gen, dtype=np.float64)
    out = {
        "outline_match": round(agree(ex, ey), 3),
        "ssim": round(float(sm.mean()), 3),
        "kept_area_ssim": round(float(t_ssim[keep].mean()), 3),
        "kept_area_outline": round(float(t_edge[keep].mean()), 3),
        "changed_tiles_share": round(float(changed.sum() / max(1, keep.sum())), 3),
        "redrawn_tiles_share": round(float(((t_ssim < TILE_COPY) & keep).sum() / max(1, keep.sum())), 3),
        "brightness_shift": round(float(y.mean() - x.mean()), 1) + 0.0,
        "warmth_shift": round(float((b_[..., 0] - b_[..., 2]).mean() - (a[..., 0] - a[..., 2]).mean()), 1) + 0.0,
    }
    if changed.any():
        jj, ii = np.where(changed)
        out["changed_box"] = [round(float(v), 3) for v in
                              ((xs[ii.min()] + x0) / fw, (ys[jj.min()] + y0) / fh,
                               (xs[ii.max() + 1] + x0) / fw, (ys[jj.max() + 1] + y0) / fh)]
    return out, t_edge, (ys + y0, xs + x0)


def find_inside(photo, frame, s_lo=0.4):
    """Where the whole photo sits inside a wider frame. Box in shares of the frame."""
    fw = 640
    f = lum(fit(frame, fw))
    fh = f.shape[0]
    pa = photo.width / photo.height
    s_hi = min(1.0, fh * pa / fw)
    best = (-2.0, s_hi, 0, 0)
    for step in (0, 1):
        scales = np.linspace(s_lo, s_hi, 40) if step == 0 else np.linspace(max(s_lo, best[1] - 0.02),
                                                                           min(s_hi, best[1] + 0.02), 21)
        for s in scales:
            tw = int(round(fw * s))
            th = min(fh, int(round(tw / pa)))
            m = _ncc_map(f, lum(photo.resize((tw, th), Image.LANCZOS)))
            yy, xx = np.unravel_index(int(np.argmax(m)), m.shape)
            if m[yy, xx] > best[0]:
                best = (float(m[yy, xx]), tw / fw, xx / fw, yy / fh, th / fh)
    ncc, s, x, y, hs = best
    return {"ncc": round(ncc, 4), "box": [round(float(v), 4) for v in (x, y, x + s, y + hs)]}


def composite(photo, frame, box, feather=0.02):
    """Put the real photo back over its place in the frame, with soft edges toward the new picture."""
    fw, fh = frame.size
    l, t, r, b = (round(box[0] * fw), round(box[1] * fh), round(box[2] * fw), round(box[3] * fh))
    ph = photo.resize((r - l, b - t), Image.LANCZOS)
    alpha = np.ones((b - t, r - l))
    n = max(2, round(feather * (r - l)))
    ramp = np.linspace(0, 1, n)
    if l > 0:
        alpha[:, :n] *= ramp
    if r < fw:
        alpha[:, -n:] *= ramp[::-1]
    if t > 0:
        alpha[:n, :] *= ramp[:, None]
    if b < fh:
        alpha[-n:, :] *= ramp[::-1][:, None]
    out = frame.copy()
    out.paste(ph, (l, t), Image.fromarray((alpha * 255).astype(np.uint8)))
    return out


def find_region(real, gen, box, use_edges=False, s_lo=0.6, s_hi=1.6):
    """Look for a landmark of the real frame anywhere in the new view, at any size in a range."""
    fw = 640
    rimg, gimg = fit(real, fw), fit(gen, fw)
    l, t, r, b = box
    reg = rimg.crop((round(l * rimg.width), round(t * rimg.height), round(r * rimg.width), round(b * rimg.height)))
    g = lum(gimg)
    g = edges(g) if use_edges else g
    best = (-2.0, 1.0, 0.0, 0.0)
    for step in (0, 1):
        scales = np.linspace(s_lo, s_hi, 26) if step == 0 else np.linspace(best[1] - 0.04, best[1] + 0.04, 17)
        for s in scales:
            tw, th = int(round(reg.width * s)), int(round(reg.height * s))
            if tw < 16 or th < 16 or tw > g.shape[1] or th > g.shape[0]:
                continue
            tpl = lum(reg.resize((tw, th), Image.LANCZOS))
            tpl = edges(tpl) if use_edges else tpl
            m = _ncc_map(g, tpl)
            yy, xx = np.unravel_index(int(np.argmax(m)), m.shape)
            if m[yy, xx] > best[0]:
                best = (float(m[yy, xx]), float(s), xx / g.shape[1], yy / g.shape[0])
    ncc, s, x, y = best
    found = [x, y, x + (r - l) * s, y + (b - t) * s]
    return {"ncc": round(ncc, 3), "size_ratio": round(s, 3), "found_box": [round(float(v), 4) for v in found],
            "moved_x": round(float((found[0] + found[2]) / 2 - (l + r) / 2), 4),
            "moved_y": round(float((found[1] + found[3]) / 2 - (t + b) / 2), 4)}


def verdict(value, ok, doubt):
    return "pass" if value >= ok else ("look at it" if value >= doubt else "fail")


def worst(*verdicts):
    return max(verdicts, key=["pass", "look at it", "fail"].index)


def tiles_verdict(nums, must_be_copy, width=WORK):
    """A verdict from the tiles. The frame-wide scores are averages, and an average hides one tower that
    was removed or added: such a frame scored 0.94 on its outlines while 2.4% of its tiles had changed.
    A real relit frame and a real cleaned-up frame had no changed tile at all, so one is enough for a look.
    width: how wide the pictures were when compared. Under the working width they were previews, in which a
    sharp picture kept exactly can read as redrawn; redrawn tiles then ask for a look and fail nothing."""
    changed, redrawn = nums["changed_tiles_share"], nums["redrawn_tiles_share"]
    v = "fail" if changed > TILES_FAIL else "look at it" if changed > TILES_LOOK else "pass"
    if must_be_copy:
        v = worst(v, "fail" if redrawn > REDRAWN_FAIL and width >= WORK else "look at it" if redrawn > REDRAWN_LOOK else "pass")
    return v


def pct(v):
    return f"{v * 100 + 0.0:+.1f}%".replace("-0.0%", "+0.0%")


def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def change_map(gen, t_edge, grid):
    """The generated frame with changed tiles tinted red, so the eye goes to what differs."""
    ys, xs = grid
    base = np.asarray(gen.convert("L").convert("RGB"), dtype=np.float64) * 0.55
    for j in range(t_edge.shape[0]):
        for i in range(t_edge.shape[1]):
            k = float(np.clip((0.9 - t_edge[j, i]) / 0.6, 0, 1))
            if k > 0:
                sl = (slice(ys[j], ys[j + 1]), slice(xs[i], xs[i + 1]))
                base[sl] = base[sl] * (1 - 0.75 * k) + np.array([235, 40, 40]) * 0.75 * k
    return Image.fromarray(base.clip(0, 255).astype(np.uint8))


def outline(img, box, color):
    out = img.copy()
    d = ImageDraw.Draw(out)
    w, h = out.size
    d.rectangle([box[0] * w, box[1] * h, box[2] * w, box[3] * h], outline=color, width=max(3, w // 240))
    return out


def sheet(tiles, path, tile_w=800):
    """tiles: list of (label, image, kind) with kind 'real', 'made' or 'map', drawn in one row."""
    colors = {"real": (15, 110, 86), "made": (83, 74, 183), "map": (64, 64, 64)}
    font, strip, gap = _font(22), 36, 6
    th = max(round(tile_w * im.height / im.width) for _, im, _ in tiles)
    out = Image.new("RGB", (len(tiles) * tile_w + (len(tiles) - 1) * gap, strip + th), (22, 22, 22))
    d = ImageDraw.Draw(out)
    for i, (label, im, kind) in enumerate(tiles):
        x = i * (tile_w + gap)
        d.rectangle([x, 0, x + tile_w, strip - 3], fill=colors[kind])
        d.text((x + 8, 5), label, font=font, fill=(255, 255, 255))
        out.paste(fit(im, tile_w), (x, strip))
    out.save(path, quality=92)


def box_arg(text):
    name, _, nums = text.rpartition("=")
    vals = tuple(float(v) for v in nums.split(","))
    if len(vals) != 4 or not (0 <= vals[0] < vals[2] <= 1 and 0 <= vals[1] < vals[3] <= 1):
        raise argparse.ArgumentTypeError("box must be left,top,right,bottom as shares 0..1")
    return (name or "region", vals)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job", choices=["same", "contains", "anchor"])
    ap.add_argument("real", help="the real photo or real frame")
    ap.add_argument("made", help="the generated frame")
    ap.add_argument("--edit", type=box_arg, help="same: the box of the real frame where a change was asked for")
    ap.add_argument("--expect", type=box_arg, help="contains: where the photo was placed on the canvas")
    ap.add_argument("--composite", help="contains: write the frame with the real photo put back in its place")
    ap.add_argument("--region", type=box_arg, action="append", default=[],
                    help="anchor: a landmark box in the real frame, optionally name=l,t,r,b; repeatable")
    ap.add_argument("--sheet", help="write a side-by-side picture here")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args()

    real, made = load(a.real), load(a.made)
    res = {"job": a.job, "real_size": list(real.size), "made_size": list(made.size)}
    tiles = []

    if a.job == "same":
        ra, ma = real.width / real.height, made.width / made.height
        res["aspect_change"] = round(ma / ra - 1, 4)
        reg, apply = register(real, made)
        res["reframing"] = reg
        r = fit(real, shared_width(real, made))
        g, covered = align(made, apply, r.size)
        nums, t_edge, grid = compare(r, g, a.edit[1] if a.edit else None, covered)
        res.update(nums)
        drift = max(abs(reg["zoom"] - 1), abs(reg["moved_x"]), abs(reg["moved_y"]))
        res["reframed"] = bool(drift > DRIFT_OK or abs(res["aspect_change"]) > DRIFT_OK)
        light_kept = max(abs(res["brightness_shift"]), abs(res["warmth_shift"])) <= LIGHT_KEPT
        if a.edit:   # a local edit: everything outside the box must be the same picture, light included
            v = worst(verdict(res["kept_area_outline"], EDGE_OK, EDGE_DOUBT),
                      verdict(res["kept_area_ssim"], KEEP_OK, KEEP_DOUBT), "pass" if light_kept else "look at it",
                      tiles_verdict(res, must_be_copy=True, width=r.width))
        else:        # a whole-frame change such as a relight: only the outlines can be held to account
            v = worst(verdict(res["outline_match"], EDGE_OK, EDGE_DOUBT), tiles_verdict(res, must_be_copy=False))
        res["verdict"] = worst(v, "look at it") if res["reframed"] else v
        print(f"same view: outline match {res['outline_match']:.3f}, SSIM {res['ssim']:.3f}; "
              f"zoom x{reg['zoom']:.3f}, moved {pct(reg['moved_x'])} / {pct(reg['moved_y'])} "
              f"-> {'REFRAMED' if res['reframed'] else 'same framing'}")
        if abs(res["aspect_change"]) > DRIFT_OK:
            print(f"aspect ratio changed by {pct(res['aspect_change'])}: the frame was stretched or cut to another shape")
        print(f"light: brightness {res['brightness_shift']:+.1f}, warmth {res['warmth_shift']:+.1f} "
              f"(0 = unchanged) -> {'same light' if light_kept else 'light changed'}")
        if a.edit:
            print(f"outside the edit box: SSIM {res['kept_area_ssim']:.3f}, outline {res['kept_area_outline']:.3f}, "
                  f"redrawn tiles {res['redrawn_tiles_share'] * 100:.1f}%, clearly changed tiles {res['changed_tiles_share'] * 100:.1f}%")
            if r.width < WORK and res["redrawn_tiles_share"] > REDRAWN_LOOK:
                print(f"note: compared at {r.width} pixels across, where compression can read as redrawing. "
                      "Run the check on the full-size files before deciding")
        else:
            print(f"changed tiles: {res['changed_tiles_share'] * 100:.1f}% of the frame"
                  + (f", inside box {res['changed_box']}: outlines differ there, red on the sheet" if "changed_box" in res else ""))
        print("verdict:", res["verdict"])
        shown = outline(g, a.edit[1], (255, 210, 0)) if a.edit else g
        tiles = [("real", r, "real"), ("generated" + (" (re-aligned)" if res["reframed"] else ""), shown, "made"),
                 ("red = outlines differ", change_map(g, t_edge, grid), "map")]

    elif a.job == "contains":
        hit = find_inside(real, made)
        res.update(hit)
        box = hit["box"]
        err = max(abs(u - v) for u, v in zip(box, a.expect[1])) if a.expect else None
        if err is not None and err <= DRIFT_OK:
            box = list(a.expect[1])     # the search rounds to 1/640 of the frame; where it agrees with the stated place, use that
        fw, fh = made.size
        win = made.crop((round(box[0] * fw), round(box[1] * fh), round(box[2] * fw), round(box[3] * fh)))
        r = fit(real, shared_width(real, win))
        nums, t_edge, grid = compare(r, fit(win, r.width, r.height))
        res["kept"] = nums
        res["new_picture_share"] = round(1 - (box[2] - box[0]) * (box[3] - box[1]), 3)
        res["verdict"] = worst(verdict(nums["outline_match"], EDGE_OK, EDGE_DOUBT), verdict(nums["ssim"], KEEP_OK, KEEP_DOUBT),
                               tiles_verdict(nums, must_be_copy=True, width=r.width))
        print(f"photo found inside the frame at {hit['box']} (correlation {hit['ncc']:.3f}); "
              f"{res['new_picture_share'] * 100:.0f}% of the frame is new picture")
        if a.expect:
            res["placement_error"] = round(err, 4)
            print(f"placement vs expected {list(a.expect[1])}: largest edge error {err * 100:.2f}% of the frame")
            if err > DRIFT_OK:
                res["verdict"] = worst(res["verdict"], "look at it")
        print(f"the photo area as the model returned it: outline match {nums['outline_match']:.3f}, SSIM {nums['ssim']:.3f}, "
              f"redrawn tiles {nums['redrawn_tiles_share'] * 100:.1f}%, "
              f"brightness {nums['brightness_shift']:+.1f}, warmth {nums['warmth_shift']:+.1f}")
        if r.width < WORK and nums["redrawn_tiles_share"] > REDRAWN_LOOK:
            print(f"note: compared at {r.width} pixels across, where compression can read as redrawing. "
                  "Run the check on the full-size files before deciding")
        print("verdict:", res["verdict"])
        if a.composite and res["verdict"] == "fail":
            print("real photo not put back: the frame failed, so there is nothing to restore it into")
        elif a.composite:
            composite(real, made, box).save(a.composite)
            print("real photo put back:", a.composite)
        tiles = [("real photo", real, "real"), ("generated wider frame, photo area boxed", outline(made, box, (255, 210, 0)), "made")]

    else:
        if not a.region:
            ap.error("anchor needs at least one --region")
        res["anchors"] = []
        g_show, r_show = made, real
        low = 1.0
        for name, box in a.region:
            pic, out = find_region(real, made, box), find_region(real, made, box, use_edges=True)
            same_place = max(abs(u - v) for u, v in zip(pic["found_box"], out["found_box"])) <= 0.04
            score = max(pic["ncc"], out["ncc"]) if same_place else min(pic["ncc"], out["ncc"])
            v = verdict(score, ANCHOR_OK, ANCHOR_DOUBT)
            low = min(low, score)
            res["anchors"].append({"name": name, "box": list(box), "picture": pic, "outline": out,
                                   "both_agree": bool(same_place), "verdict": v})
            print(f"{name}: picture match {pic['ncc']:.3f}, outline match {out['ncc']:.3f}, "
                  f"size x{pic['size_ratio']:.2f}, moved {pct(pic['moved_x'])} / {pct(pic['moved_y'])}, "
                  f"the two searches {'agree' if same_place else 'DISAGREE on the place'} -> {v}")
            r_show = outline(r_show, box, (255, 210, 0))
            g_show = outline(g_show, pic["found_box"], (255, 210, 0))
        res["verdict"] = verdict(low, ANCHOR_OK, ANCHOR_DOUBT)
        r = fit(real, shared_width(real, made))
        nums, t_edge, grid = compare(r, fit(made, r.width, r.height))
        res["new_picture_share"], res["redrawn_share"] = nums["changed_tiles_share"], nums["redrawn_tiles_share"]
        print(f"tile by tile against the real frame: {nums['redrawn_tiles_share'] * 100:.0f}% of the frame was redrawn "
              f"(no longer a copy) and {nums['changed_tiles_share'] * 100:.0f}% shows clearly different content"
              + (f", inside box {nums['changed_box']}" if "changed_box" in nums else "")
              + ". The different part is new picture: give it its own real reference or label it.")
        print("verdict on the landmarks:", res["verdict"])
        tiles = [("real, landmarks boxed", r_show, "real"), ("new view, where they were found", g_show, "made"),
                 ("red = not the real frame", change_map(fit(made, r.width, r.height), t_edge, grid), "map")]

    if a.sheet:
        sheet(tiles, a.sheet)
        print("side by side:", a.sheet)
    if a.json:
        print(json.dumps(res))
    return 1 if res["verdict"] == "fail" else 0


def cli():
    """Exit status 1 is kept for a frame that failed. Anything that stops the check itself is status 2."""
    try:
        return main()
    except Exception as err:                # noqa: BLE001  whatever stopped it, the frame was not judged
        print(f"check_frame did not run: {type(err).__name__}: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(cli())
