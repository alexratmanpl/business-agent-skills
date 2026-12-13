#!/usr/bin/env python3
"""Picture work for check_clip.py: how well two pictures match, where one thing is found again in another
picture, and the sheets a person looks at.

A module for check_clip.py, which needs it next to itself; it has no command line of its own.
  ssim, psnr    how alike two pictures of the same size are
  best_crop     the crop of a photo that a clip frame matches best
  find_thing    one boxed thing of a first frame, looked for in a later frame at any size and place
  hold          every boxed thing followed through the later frames, with a verdict for each
  sheet         a contact sheet of labelled tiles
  look_sheets   frames of a clip, four to a picture, with marked blocks outlined
Needs numpy and pillow.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Rough thresholds, calibrated on a handful of real runs (see references/verification.md).
HOLD_OK, HOLD_DOUBT = 0.75, 0.60   # how well a fixed thing of the first frame is found again later in the clip
SHRUNK = 0.5                        # a fixed thing found at under this share of its size needs a look
WORK = 640                          # working width for that search


def luma(img):
    return np.asarray(img.convert("L"), dtype=np.float64)


def _box(a, k):
    c = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def ssim(a, b, k=8):
    """Mean structural similarity on luma, uniform k x k windows."""
    x, y = luma(a), luma(b)
    mx, my = _box(x, k), _box(y, k)
    vx, vy = _box(x * x, k) - mx * mx, _box(y * y, k) - my * my
    cxy = _box(x * y, k) - mx * my
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    s = ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))
    return float(s.mean())


def psnr(a, b):
    mse = ((luma(a) - luma(b)) ** 2).mean()
    return 99.0 if mse == 0 else float(10 * np.log10(255 ** 2 / mse))


def _prepared(img):
    """What every search in one picture shares: its transform and two running sums. A search tries some twenty
    sizes of the same thing in the same picture, and these were a third of its time when made for each size."""
    return (np.fft.rfft2(img), np.pad(img, ((1, 0), (1, 0))).cumsum(0).cumsum(1),
            np.pad(img * img, ((1, 0), (1, 0))).cumsum(0).cumsum(1))


def _ncc_map(img, tpl, prepared=None):
    h, w = tpl.shape
    hh, ww = img.shape
    spectrum, c1, c2 = prepared or _prepared(img)
    t = tpl - tpl.mean()
    tn = np.sqrt((t * t).sum()) or 1.0
    corr = np.fft.irfft2(spectrum * np.fft.rfft2(t[::-1, ::-1], s=(hh, ww)), s=(hh, ww))[h - 1:, w - 1:]
    s1 = c1[h:, w:] - c1[:-h, w:] - c1[h:, :-w] + c1[:-h, :-w]
    s2 = c2[h:, w:] - c2[:-h, w:] - c2[h:, :-w] + c2[:-h, :-w]
    var = s2 - s1 * s1 / (h * w)
    m = corr / (np.sqrt(np.maximum(var, 1e-6)) * tn)
    m[var < 0.5 * h * w] = -1.0          # flat picture (sky, still water) matches nothing
    return m


def best_crop(frame, region, s_min=0.15):
    """Find the crop of `region` that best matches `frame`. Returns (match info, crop image)."""
    fw, fh = frame.size
    aspect = fw / fh
    rw, rh = region.size
    s_max = min(1.0, rh * aspect / rw)
    gray = region.convert("L")
    best = (-2.0, s_max, 0.0, 0.0)
    for tw in (160, 320):
        th = int(round(tw / aspect))
        tpl = np.asarray(frame.convert("L").resize((tw, th), Image.LANCZOS), dtype=np.float64)
        if tw == 160:
            scales = np.linspace(s_min, s_max, 48)
        else:
            scales = np.linspace(max(s_min, best[1] - 0.02), min(s_max, best[1] + 0.02), 17)
            best = (-2.0,) + best[1:]
        for s in scales:
            iw = max(tw, int(round(tw / s)))
            ih = max(th, int(round(iw * rh / rw)))
            m = _ncc_map(np.asarray(gray.resize((iw, ih), Image.LANCZOS), dtype=np.float64), tpl)
            y, x = np.unravel_index(int(np.argmax(m)), m.shape)
            if m[y, x] > best[0]:
                best = (float(m[y, x]), tw / iw, x / iw, y / ih)
    ncc, s, xr, yr = best
    box = (xr * rw, yr * rh, xr * rw + s * rw, yr * rh + s * rw / aspect)
    crop = region.crop(tuple(int(round(v)) for v in box)).resize((fw, fh), Image.LANCZOS)
    return {"ncc": round(ncc, 4), "width_share": round(s, 4), "x": round(xr, 4), "y": round(yr, 4)}, crop


def edges(a):
    """Strength of outlines: gradient size of a lightly smoothed luma plane."""
    gy, gx = np.gradient(_box(np.pad(a, 1, mode="edge"), 3))
    return np.hypot(gx, gy)


def _find(plane, tpl, scales, use_edges, frame, best=(-2.0, 1.0, 0, 0), prepared=None):
    """Best place and size of the template in a padded plane. frame = (left, top, right, bottom) of the real
    picture inside the plane: a place counts only if at least half of the template lies on the picture."""
    fx0, fy0, fx1, fy1 = frame
    prepared = prepared or _prepared(plane)
    for s in scales:
        tw, th = int(round(tpl.width * s)), int(round(tpl.height * s))
        if tw < 12 or th < 12 or tw > plane.shape[1] or th > plane.shape[0]:
            continue
        t = luma(tpl.resize((tw, th), Image.LANCZOS))
        m = _ncc_map(plane, edges(t) if use_edges else t, prepared)
        xs, ys = np.arange(m.shape[1]), np.arange(m.shape[0])
        ox = np.clip(np.minimum(xs + tw, fx1) - np.maximum(xs, fx0), 0, tw) / tw
        oy = np.clip(np.minimum(ys + th, fy1) - np.maximum(ys, fy0), 0, th) / th
        m[np.outer(oy, ox) < 0.5] = -1.0
        y, x = np.unravel_index(int(np.argmax(m)), m.shape)
        if m[y, x] > best[0]:
            best = (float(m[y, x]), float(s), int(x), int(y))
    return best


def _seen_part(picture, tpl, x, y):
    """Match of a template with the picture at (x, y), over the part of it that lies inside the picture."""
    h, w = picture.shape
    th, tw = tpl.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + tw), min(h, y + th)
    if x1 - x0 < 8 or y1 - y0 < 8:
        return -1.0
    a, b = picture[y0:y1, x0:x1], tpl[y0 - y:y1 - y, x0 - x:x1 - x]
    a, b = a - a.mean(), b - b.mean()
    energy = (a * a).sum()
    if energy < 0.5 * a.size or not (b * b).sum():       # flat picture (sky, still water) matches nothing
        return -1.0
    return float((a * b).sum() / np.sqrt(energy * (b * b).sum()))


def find_thing(tpl, planes, around, size, whole=False):
    """Look for one boxed thing of the first frame in a later frame: near where it was last seen, or in the
    whole frame. It is searched twice, as picture and as outlines; when both land on the same place the better
    score counts, otherwise the worse one. The frame is padded, so a thing that is sliding out of the picture
    is still found; its score is then taken on the part of it that is still in view."""
    gray, edge, px, py = planes
    h, w = gray.shape[0] - 2 * py, gray.shape[1] - 2 * px
    if whole:
        x0, y0, x1, y1 = 0, 0, gray.shape[1], gray.shape[0]
    else:
        reach = 0.2 * w                                   # how far it may have moved, the same in pixels both ways
        rx, ry = tpl.width * size * 0.7 + reach, tpl.height * size * 0.7 + reach
        x0, y0 = int(max(0, around[0] + px - rx)), int(max(0, around[1] + py - ry))
        x1, y1 = int(min(gray.shape[1], around[0] + px + rx)), int(min(gray.shape[0], around[1] + py + ry))
    scales = size * np.geomspace(0.72, 1.4, 14)
    frame = (px - x0, py - y0, px + w - x0, py + h - y0)
    got = []
    for use_edges, plane in ((False, gray), (True, edge)):
        window = plane[y0:y1, x0:x1]
        shared = _prepared(window)
        best = _find(window, tpl, scales, use_edges, frame, prepared=shared)
        ncc, s, x, y = _find(window, tpl, best[1] * np.linspace(0.95, 1.05, 9), use_edges, frame, best, shared)
        l, t = (x0 + x - px) / w, (y0 + y - py) / h
        box = [l, t, l + tpl.width * s / w, t + tpl.height * s / h]
        view = (min(1, box[2]) - max(0, box[0])) * (min(1, box[3]) - max(0, box[1])) / ((box[2] - box[0]) * (box[3] - box[1]))
        if view < 1:                                      # partly past the edge: the padding is no part of the thing
            t = luma(tpl.resize((int(round(tpl.width * s)), int(round(tpl.height * s))), Image.LANCZOS))
            ncc = _seen_part(plane[py:py + h, px:px + w], edges(t) if use_edges else t, x0 + x - px, y0 + y - py)
        got.append((min(1.0, ncc), s, box, view))
    pic, out = got
    agree = max(abs(u - v) for u, v in zip(pic[2], out[2])) <= 0.04
    return {"score": round(float(max(pic[0], out[0]) if agree else min(pic[0], out[0])), 3), "picture": round(float(pic[0]), 3),
            "outline": round(float(out[0]), 3), "size": round(pic[1], 3), "box": [round(float(v), 4) for v in pic[2]],
            "in_view": round(float(pic[3]), 3), "agree": bool(agree)}


def hold_verdict(samples):
    """Verdict and note for one fixed thing from its samples."""
    seen = [s for s in samples if "score" in s]
    if not seen:
        return "left the frame before it could be checked", ""
    lost = [s for s in seen if s["score"] < HOLD_DOUBT]
    if lost and seen[-1]["score"] >= HOLD_OK:
        return "look at it", f"not found at {lost[0]['time_s']:g} s, found again by {seen[-1]['time_s']:g} s: hidden for a moment, or changed"
    if lost:
        return "changed or lost", f"from {lost[0]['time_s']:g} s"
    smallest = min(s["size"] for s in seen)
    if smallest < SHRUNK:
        return "look at it", f"found at x{smallest:.2f} of its size: check that it is still the same thing"
    return ("holds" if min(s["score"] for s in seen) >= HOLD_OK else "look at it"), ""


def in_view(x, y, bw, bh, w, h):
    """Share of a box of size bw x bh, centred on (x, y), that lies inside a picture of size w x h."""
    seen_w = max(0.0, min(x + bw / 2, w) - max(x - bw / 2, 0))
    seen_h = max(0.0, min(y + bh / 2, h) - max(y - bh / 2, 0))
    return seen_w * seen_h / (bw * bh)


def expected_view(thing, time, found_now, w, h):
    """Share of a thing that should still be in the picture at `time`, for a thing that was not found there.
    found_now holds (home centre, centre now, size now) of the things that were found at this moment: if there
    are any, the zoom and slide that carried them say where this one went. Otherwise its own path so far says."""
    tw, th = thing["tpl"].size
    if found_now:
        s = float(np.median([size for _, _, size in found_now]))
        dx = float(np.median([now[0] - (w / 2 + s * (home[0] - w / 2)) for home, now, _ in found_now]))
        dy = float(np.median([now[1] - (h / 2 + s * (home[1] - h / 2)) for home, now, _ in found_now]))
        home = thing["home"]
        return in_view(w / 2 + s * (home[0] - w / 2) + dx, h / 2 + s * (home[1] - h / 2) + dy, tw * s, th * s, w, h)
    t1, x, y, s = thing["track"][-1]
    if len(thing["track"]) > 1:
        t0, x0, y0, s0 = thing["track"][-2]
        k = (time - t1) / max(t1 - t0, 1e-6)
        x, y, s = x + (x - x0) * k, y + (y - y0) * k, s * (s / s0) ** k
    return in_view(x, y, tw * s, th * s, w, h)


def hold(first, later, things):
    """Follow each boxed thing of the first frame through the later frames. first: PIL image; later: list of
    (time in s, PIL frame); things: list of (name, (left, top, right, bottom)).

    A thing that is not found near where it was last seen is searched for in the whole frame once. After
    that it is only looked for near its last place: once lost, a thing cannot earn a better verdict than
    "look at it", and a whole-frame search at every later sample made clips with several lost things take
    minutes.

    A thing counts as out of the picture only when that is believable: it was found, well, with most of it
    past the edge, or it was not found and the camera move leads it out (expected_view). A poor match that
    happens to lie past the edge is a lost thing, not one the camera moved past: a building at the edge
    that the model replaced with sky would otherwise pass."""
    w = min(WORK, first.width)
    h = round(w * first.height / first.width)
    px, py = round(0.3 * w), round(0.3 * h)
    base = first.resize((w, h), Image.LANCZOS)
    state = []
    for name, (l, t, r, b) in things:
        home = ((l + r) / 2 * w, (t + b) / 2 * h)
        state.append({"name": name, "box": [l, t, r, b], "tpl": base.crop((round(l * w), round(t * h), round(r * w), round(b * h))),
                      "home": home, "around": home, "size": 1.0, "track": [(0.0, home[0], home[1], 1.0)],
                      "gone": False, "searched_everywhere": False, "samples": []})
    for time, frame in later:
        g = luma(frame.resize((w, h), Image.LANCZOS))
        planes = (np.pad(g, ((py, py), (px, px)), constant_values=g.mean()), np.pad(edges(g), ((py, py), (px, px))), px, py)
        found_now, not_found = [], []
        for thing in state:
            if thing["gone"]:
                thing["samples"].append({"time_s": time, "left_frame": True})
                continue
            got = find_thing(thing["tpl"], planes, thing["around"], thing["size"])
            if got["score"] < HOLD_DOUBT and not thing["searched_everywhere"]:
                thing["searched_everywhere"] = True
                wide = find_thing(thing["tpl"], planes, thing["around"], thing["size"], whole=True)
                got = wide if wide["score"] > got["score"] else got
            if got["score"] < HOLD_DOUBT:
                not_found.append((thing, got))
            elif got["in_view"] < 0.6:                        # found, and most of it is past the edge: the camera moved past it
                thing["gone"] = True
                thing["samples"].append({"time_s": time, "left_frame": True})
            else:
                x0, y0, x1, y1 = got["box"]
                thing["around"], thing["size"] = ((x0 + x1) / 2 * w, (y0 + y1) / 2 * h), got["size"]
                thing["track"].append((time, thing["around"][0], thing["around"][1], thing["size"]))
                found_now.append((thing["home"], thing["around"], thing["size"]))
                thing["samples"].append(dict(time_s=time, **got))
        for thing, got in not_found:
            if expected_view(thing, time, found_now, w, h) < 0.6:
                thing["gone"] = True
                thing["samples"].append({"time_s": time, "left_frame": True})
            else:
                thing["samples"].append(dict(time_s=time, **got))
    out = []
    for thing in state:
        v, note = hold_verdict(thing["samples"])
        out.append({"name": thing["name"], "box": thing["box"], "samples": thing["samples"], "verdict": v, "note": note})
    return out


def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def boxed(img, boxes, width=None):
    """Draw boxes on a copy of the picture. boxes: list of (name or None, (left, top, right, bottom), good)."""
    out = img.copy()
    d = ImageDraw.Draw(out)
    size = max(12, img.width // 42)
    for name, (l, t, r, b), good in boxes:
        col = (255, 210, 0) if good else (235, 70, 50)
        d.rectangle([l * img.width, t * img.height, r * img.width, b * img.height], outline=col, width=width or max(2, img.width // 250))
        if name:
            d.text((l * img.width + 3, max(0, t * img.height - size - 3)), name, font=_font(size), fill=col)
    return out


def sheet(rows, path, tile_w=480, per_row=4):
    """rows: list of rows, each a list of (label, image, is_photo). The tiles are laid out again, per_row
    to a row, so that the sheet is wide: tools that preview images shrink a tall sheet until it is unreadable.
    A pair (a wired frame or photo crop and the clip frame next to it) is never split across two rows."""
    font, strip, gap = _font(18), 30, 6
    tiles = []
    for row in rows:
        if len(row) == 2 and len(tiles) % per_row == per_row - 1:
            tiles.append(None)
        tiles.extend(row)
    w, h = rows[0][0][1].size
    th = round(tile_w * h / w)
    n_rows = -(-len(tiles) // per_row)
    out = Image.new("RGB", (per_row * tile_w + (per_row - 1) * gap, n_rows * (strip + th + gap) - gap), (22, 22, 22))
    d = ImageDraw.Draw(out)
    for k, tile in enumerate(tiles):
        if tile is None:
            continue
        label, img, is_photo = tile
        x, y = (k % per_row) * (tile_w + gap), (k // per_row) * (strip + th + gap)
        d.rectangle([x, y, x + tile_w, y + strip - 3], fill=(15, 110, 86) if is_photo else (64, 64, 64))
        d.text((x + 8, y + 4), label, font=font, fill=(255, 255, 255))
        out.paste(img.resize((tile_w, th), Image.LANCZOS), (x, y + strip))
    out.save(path, quality=92)


def block_boxes(mask, width, height, work):
    """The marked blocks of a working picture as boxes on the full frame (shares 0..1). work is the working
    picture's (width, height, block size); it is the clip scaled to cover that size and cut to it, so a block
    maps back through that scale and that offset."""
    ww, wh, block = work
    f = max(ww / width, wh / height)
    ox, oy = (width * f - ww) / 2, (height * f - wh) / 2
    bw, bh = block / f / width, block / f / height
    return [((bx * block + ox) / f / width, (by * block + oy) / f / height,
             (bx * block + ox) / f / width + bw, (by * block + oy) / f / height + bh)
            for by, bx in zip(*np.nonzero(mask))]


def look_sheets(frames, numbers, fps, flagged, prefix):
    """Write the given frames of a clip four to a picture, large enough to judge by eye. flagged maps a frame
    number to (share of the picture covered, boxes to outline in red). A landscape clip is laid out two by two
    at 960 pixels a frame, a portrait clip four in a row at 480, so that each picture stays wide and each frame
    stays large when a tool shrinks it for a preview."""
    w, h = frames[numbers[0]].size
    tile_w, per_row = (960, 2) if w >= h else (480, 4)

    def secs(number):
        return f"{number / fps:.2f}".rstrip("0").rstrip(".")

    paths = []
    for k in range(0, len(numbers), 4):
        tiles = []
        for n in numbers[k:k + 4]:
            near = min(flagged, key=lambda m: abs(m - n)) if flagged else None
            if near is not None and abs(near - n) <= 0.13 * fps:
                share, boxes = flagged[near]
                img = boxed(frames[n], [(None, box, False) for box in boxes], width=max(2, w // 400))
                tiles.append([(f"{n / fps:.2f} s - red: covered for a moment ({share:.0f}% of the picture)", img, False)])
            else:
                tiles.append([(f"{n / fps:.2f} s", frames[n], False)])
        path = f"{prefix}_{secs(numbers[k])}-{secs(numbers[min(k + 3, len(numbers) - 1)])}s.jpg"
        sheet(tiles, path, tile_w=tile_w, per_row=per_row)
        paths.append(path)
    return paths
