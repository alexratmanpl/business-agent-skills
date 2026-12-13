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
MIDDLE = (0.3, 0.3, 0.7, 0.7)       # this part of the first frame is followed as well: where it goes is the camera move
PLACE = 0.04                        # found this far from where the camera move puts it, in shares of the long side, is in place
STILL = 0.005                       # the camera carried a thing less than this since it was last seen: it stood still
AHEAD = 6.0                         # a near thing may pass this many times faster than the middle of the picture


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
    scales = size * np.append(np.geomspace(0.72, 1.4, 14), 1.0)       # the expected size itself: a still camera keeps it exactly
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
    lost = [s for s in seen if s["score"] < HOLD_DOUBT or s.get("moved")]
    why = ", found away from its place" if lost and lost[0].get("moved") else ""
    if lost and seen[-1]["score"] >= HOLD_OK and not seen[-1].get("moved"):
        return "look at it", (f"not found at {lost[0]['time_s']:g} s{why}, found again by {seen[-1]['time_s']:g} s: "
                              "hidden for a moment, or changed")
    if lost:
        return "changed or lost", f"from {lost[0]['time_s']:g} s{why}"
    unchecked = [s for s in samples if s.get("unchecked")]
    if unchecked:        # what was seen before says nothing about the moment it went missing
        return "look at it", (f"not found at {unchecked[0]['time_s']:g} s, as the camera began to move: "
                              "it passed out of the picture faster than the move, or it was replaced")
    away = [s for s in seen if s.get("away")]
    if away:
        return "look at it", f"at {away[0]['time_s']:g} s it is not where the camera move puts it: check that it is the same thing"
    smallest = min(s["size"] for s in seen)
    if smallest < SHRUNK:
        return "look at it", f"found at x{smallest:.2f} of its size: check that it is still the same thing"
    return ("holds" if min(s["score"] for s in seen) >= HOLD_OK else "look at it"), ""


def in_view(x, y, bw, bh, w, h):
    """Share of a box of size bw x bh, centred on (x, y), that lies inside a picture of size w x h."""
    seen_w = max(0.0, min(x + bw / 2, w) - max(x - bw / 2, 0))
    seen_h = max(0.0, min(y + bh / 2, h) - max(y - bh / 2, 0))
    return seen_w * seen_h / (bw * bh)


def carried(point, move, w, h):
    """Where a camera move (size, dx, dy) since the first frame has carried a point of that frame."""
    size, dx, dy = move
    return w / 2 + size * (point[0] - w / 2) + dx, h / 2 + size * (point[1] - h / 2) + dy


def camera_move(seen, w, h, last):
    """The zoom and slide that carried what was found at this moment to where it is now. seen holds
    (home centre, centre now, size now) for each; with nothing found the last known move stands."""
    if not seen:
        return last
    size = float(np.median([z for _, _, z in seen]))
    dx = float(np.median([now[0] - (w / 2 + size * (home[0] - w / 2)) for home, now, _ in seen]))
    dy = float(np.median([now[1] - (h / 2 + size * (home[1] - h / 2)) for home, now, _ in seen]))
    return size, dx, dy


def expected(thing, move, w, h):
    """Where a thing should be now and how much of it should be in view; how far the camera has carried it
    since it was last seen in place; and how much its lead over the camera move should have grown since then
    (both in shares of the long side). A near thing passes faster than the camera move says: the lead it had
    when last seen grows with the distance the camera has carried it."""
    home, (x1, y1), z1, m1 = thing["home"], thing["around"], thing["size"], thing["move"]
    p1, p = carried(home, m1, w, h), carried(home, move, w, h)
    was, now = np.hypot(p1[0] - home[0], p1[1] - home[1]), np.hypot(p[0] - home[0], p[1] - home[1])
    grow = min(4.0, now / was) if was > 2 else 1.0
    x, y, z = p[0] + (x1 - p1[0]) * grow, p[1] + (y1 - p1[1]) * grow, z1 * move[0] / m1[0]
    tw, th = thing["tpl"].size
    long_side = max(w, h)
    step = np.hypot(p[0] - p1[0], p[1] - p1[1]) / long_side + 0.25 * abs(move[0] / m1[0] - 1)
    lead = np.hypot(x1 - p1[0], y1 - p1[1]) * abs(grow - 1) / long_side
    return (x, y), in_view(x, y, tw * z, th * z, w, h), float(step), float(lead)


def hold(first, later, things):
    """Follow each boxed thing of the first frame through the later frames. first: PIL image; later: list of
    (time in s, PIL frame); things: list of (name, (left, top, right, bottom)).

    Each thing is looked for where the camera move puts it, then where its own pace since the last two
    sightings would have taken it, and the first time it is not found, once in the whole frame. A whole-frame
    search at every later sample made clips with several lost things take minutes, and once lost a thing
    cannot earn a better verdict than "look at it".

    The middle of the first frame is followed too, and where it goes is taken as the camera move; when it is
    not found well, the boxed things that were found well stand in for it, and with none of them the last
    known move. A thing that is not found counts as out of the picture only when that move has carried it
    there; otherwise it is lost. A building that the model replaced with sky after the camera had stopped
    would else pass as one the camera moved past.

    One case stays open. A thing that is not found the first time it is looked for under a moving camera may
    be a near one that passed faster than the middle of the picture: if a pace of AHEAD times the camera move
    would have carried it out, it is not called lost. It was not checked either: whatever was seen of it
    before, its verdict is a look.

    A thing that is found, but not in its place, is judged by what the camera did since it was last seen in
    place. If the camera stood still, nothing can have moved it: it is treated as lost (a building drawn
    again nearer the edge). If the camera moved, a near thing may rightly have run ahead of the move, and how
    far is only known once it has been seen under a moving camera. From then on a jump that neither the move
    nor its lead explains asks for a look, and is never a fail: depth cannot be told from one picture."""
    w = min(WORK, first.width)
    h = round(w * first.height / first.width)
    px, py = round(0.3 * w), round(0.3 * h)
    base = first.resize((w, h), Image.LANCZOS)
    still = (1.0, 0.0, 0.0)
    state = []
    for name, (l, t, r, b) in things:
        home = ((l + r) / 2 * w, (t + b) / 2 * h)
        state.append({"name": name, "box": [l, t, r, b], "tpl": base.crop((round(l * w), round(t * h), round(r * w), round(b * h))),
                      "home": home, "around": home, "size": 1.0, "move": still, "when": 0.0, "before": None,
                      "lead_known": False, "gone": False, "searched_everywhere": False, "samples": []})
    ml, mt, mr, mb = MIDDLE
    middle = {"tpl": base.crop((round(ml * w), round(mt * h), round(mr * w), round(mb * h))), "home": (w / 2, h / 2),
              "around": (w / 2, h / 2), "size": 1.0}
    move = still

    def centre(got):
        x0, y0, x1, y1 = got["box"]
        return (x0 + x1) / 2 * w, (y0 + y1) / 2 * h

    for time, frame in later:
        g = luma(frame.resize((w, h), Image.LANCZOS))
        planes = (np.pad(g, ((py, py), (px, px)), constant_values=g.mean()), np.pad(edges(g), ((py, py), (px, px))), px, py)
        mid = find_thing(middle["tpl"], planes, middle["around"], middle["size"])
        witness = []
        if mid["score"] >= HOLD_OK and mid["in_view"] >= 0.6:
            middle["around"], middle["size"] = centre(mid), mid["size"]
            witness = [(middle["home"], middle["around"], mid["size"])]
        guess = camera_move(witness, w, h, move)              # where to look: each thing where this move puts it
        finds = []
        for thing in state:
            if thing["gone"]:
                finds.append(None)
                continue
            place, _, _, _ = expected(thing, guess, w, h)
            size = thing["size"] * guess[0] / thing["move"][0]
            got = find_thing(thing["tpl"], planes, place, size)
            if got["score"] < HOLD_DOUBT and thing["before"]:          # not there: look where its own pace would have taken it
                (t0, (x0, y0)), t1, (x1, y1) = thing["before"], thing["when"], thing["around"]
                k = (time - t1) / max(t1 - t0, 1e-6)
                paced = find_thing(thing["tpl"], planes, (x1 + (x1 - x0) * k, y1 + (y1 - y0) * k), thing["size"])
                got = paced if paced["score"] > got["score"] else got
            if got["score"] < HOLD_DOUBT and not thing["searched_everywhere"]:
                thing["searched_everywhere"] = True
                wide = find_thing(thing["tpl"], planes, place, size, whole=True)
                got = wide if wide["score"] > got["score"] else got
            finds.append(got)
        well = [(thing, centre(got), got["size"]) for thing, got in zip(state, finds)
                if got and got["score"] >= HOLD_OK and got["in_view"] >= 0.6]
        for thing, got in zip(state, finds):
            if got is None:
                thing["samples"].append({"time_s": time, "left_frame": True})
                continue
            others = witness or [(t["home"], c, z) for t, c, z in well if t is not thing]
            here = camera_move(others, w, h, move)
            (ex, ey), view, step, lead = expected(thing, here, w, h)
            cx, cy = centre(got)
            off = float(np.hypot(cx - ex, cy - ey) / max(w, h))
            found = got["score"] >= HOLD_DOUBT
            well_in_view = got["score"] >= HOLD_OK and got["in_view"] >= 0.6
            if view < 0.6 and not well_in_view:                # the camera move has carried most of it past the edge
                thing["gone"] = True
                thing["samples"].append({"time_s": time, "left_frame": True})
            elif not found:                                    # it should be in view and is not there
                hx, hy = thing["home"]
                tw, th = thing["tpl"].size
                far = in_view(hx + AHEAD * (ex - hx), hy + AHEAD * (ey - hy), tw * here[0], th * here[0], w, h)
                if others and step >= STILL and not thing["lead_known"] and far < 0.6:
                    thing["gone"] = True                       # never seen under this moving camera, and a near thing
                    thing["samples"].append({"time_s": time, "left_frame": True, "unchecked": True})   # would have left by now
                else:
                    thing["samples"].append(dict(time_s=time, **got))
            elif others and step < STILL and off > PLACE:      # the camera stood still, and it is not where it stood
                thing["samples"].append(dict(time_s=time, moved=True, **got))
            else:
                # a jump can only be told from a lead once the lead was measured against the same witness
                jumped = bool(witness) and thing["lead_known"] and off > PLACE + 0.5 * (step + lead)
                if got["in_view"] < 0.6:                       # found, with most of it past the edge
                    thing["gone"] = True
                    thing["samples"].append(dict(time_s=time, away=True, **got) if jumped else {"time_s": time, "left_frame": True})
                    continue
                thing["before"], thing["when"] = (thing["when"], thing["around"]), time
                thing["around"], thing["size"], thing["move"] = (cx, cy), got["size"], here
                thing["lead_known"] = bool(witness) and (abs(here[0] - 1) > 0.01 or np.hypot(here[1], here[2]) > 2)
                thing["samples"].append(dict(time_s=time, away=True, **got) if jumped else dict(time_s=time, **got))
        move = camera_move(witness or [(t["home"], c, z) for t, c, z in well], w, h, move)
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
