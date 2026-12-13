#!/usr/bin/env python3
"""Check one generated clip before it is used: did it start on its frame, is the place still the place,
is it alive, and does anything cross the picture?

Examples
  python3 check_clip.py shot1.mp4 --first s1_first.png --shot live --sheet s1_check.jpg --look s1_look \\
          --hold palace=0.29,0.06,0.40,0.23 --hold hotel=0.30,0.29,0.46,0.47
  python3 check_clip.py shot2.mp4 --first s2_first.png --last s2_last.png --shot still \\
          --source photo.jpg --region 0.33,0,0.886,1 --sheet s2_check.jpg
  python3 check_clip.py film.mp4 --samples 8 --sheet film.jpg     # a finished film: frames to look at, nothing judged

--shot says what the clip was planned as. "live": things in the scene move and only the first frame is
pinned. "still": a zoom, slide or change of light pinned at both ends, in which nothing should move on its
own. With --shot the movement is measured and the clip is searched for things that cross the picture.

--hold names one fixed thing (a building, a peak, a bridge) by its box on the first frame, as
left,top,right,bottom shares 0..1; give it once per thing. Each one is looked for again every second.

--region is the part of the source photo that the widest frame of the shot covers. With --source, every
sampled frame is matched to the best-fitting crop of that region: a high match means real photo content.

--sheet writes a contact sheet. --look PREFIX writes the clip every half second, four frames to a picture
(PREFIX_0-1.5s.jpg, ...), large enough to judge by eye. The strongest moment of each crossing is added,
with the covered blocks outlined in red.

What fails a clip (exit status 1), and what only asks for a look (a LOOK line, exit status 0):
  FAIL  the first or last frame does not match the image it was pinned to
  FAIL  a fixed thing given with --hold changed or was lost
  FAIL  --shot live, and nothing in the picture moves on its own
  LOOK  a pin or a fixed thing scores between its two limits; a fixed thing was not found for a moment
        and came back, or was found at under half its size
  LOOK  --shot live with only a little life, with no --first, or with no --hold
  LOOK  --shot still, and a good part of the picture moves on its own
  LOOK  something covers part of the picture for under a second; the moments are named
  LOOK  with --source, a sampled frame that is not a plain crop of the photo
The script cannot see what a LOOK line is about: a pylon that the photo shows and a streak that the model
invented look the same to it, and it misses thin things. Open the sheets and judge against the first frame.

Needs ffmpeg and ffprobe on PATH, plus numpy and pillow. motion_profile.py and picture_match.py must sit
next to this file.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # the two modules that sit next to this file
import motion_profile as mp                                         # noqa: E402  movement and crossings
from picture_match import best_crop, edges, find_thing, luma, psnr, ssim   # noqa: E402  picture comparisons

# Rough thresholds, calibrated on a handful of real runs (see references/verification.md).
PIN_OK, PIN_DOUBT = 0.80, 0.55
CROP_OK = 0.98
HOLD_OK, HOLD_DOUBT = 0.75, 0.60   # how well a fixed thing of the first frame is found again later in the clip
SHRUNK = 0.5                        # a fixed thing found at under this share of its size needs a look
WORK = 640                          # working width for that search


def probe(clip):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,nb_read_frames,avg_frame_rate",
         "-show_entries", "format=duration", "-of", "json", clip],
        capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    num, den = s["avg_frame_rate"].split("/")
    audio = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", clip], capture_output=True, text=True).stdout.strip()
    return {"width": int(s["width"]), "height": int(s["height"]), "frames": int(s["nb_read_frames"]),
            "fps": round(float(num) / float(den), 3), "duration": round(float(j["format"]["duration"]), 3),
            "audio": bool(audio)}


def grab_many(clip, numbers, folder):
    """Frames of the clip by number, decoded in one pass. Returns {number: image}."""
    numbers = sorted(set(numbers))
    pick = "+".join(f"eq(n\\,{n})" for n in numbers)
    # setpts makes the kept frames follow each other, so that exactly one picture is written for each
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-vf", f"select={pick},setpts=N/FRAME_RATE/TB",
                    "-frames:v", str(len(numbers)), os.path.join(folder, "f%04d.png")], check=True)
    return {n: Image.open(os.path.join(folder, f"f{k + 1:04d}.png")).convert("RGB") for k, n in enumerate(numbers)}


def every(n, fps, seconds, first=None):
    """Frame numbers `seconds` apart, ending on the last frame of the clip."""
    step = max(1, int(round(seconds * fps)))
    at = list(range(step if first is None else first, n, step))
    if not at or n - 1 - at[-1] > step * 0.3:
        at.append(n - 1)
    return at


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


def hold(first, later, things):
    """Follow each boxed thing of the first frame through the later frames. first: PIL image; later: list of
    (time in s, PIL frame); things: list of (name, (left, top, right, bottom)).

    A thing that is not found near where it was last seen is searched for in the whole frame once. After
    that it is only looked for near its last place: once lost, a thing cannot earn a better verdict than
    "look at it", and a whole-frame search at every later sample made clips with several lost things take
    minutes."""
    w = min(WORK, first.width)
    h = round(w * first.height / first.width)
    px, py = round(0.3 * w), round(0.3 * h)
    base = first.resize((w, h), Image.LANCZOS)
    planes = []
    for _, frame in later:
        g = luma(frame.resize((w, h), Image.LANCZOS))
        planes.append((np.pad(g, ((py, py), (px, px)), constant_values=g.mean()), np.pad(edges(g), ((py, py), (px, px))), px, py))
    out = []
    for name, (l, t, r, b) in things:
        tpl = base.crop((round(l * w), round(t * h), round(r * w), round(b * h)))
        around, size, gone, searched_everywhere, samples = ((l + r) / 2 * w, (t + b) / 2 * h), 1.0, False, False, []
        for (time, _), pl in zip(later, planes):
            if gone:
                samples.append({"time_s": time, "left_frame": True})
                continue
            got = find_thing(tpl, pl, around, size)
            if got["score"] < HOLD_DOUBT and not searched_everywhere:
                searched_everywhere = True
                wide = find_thing(tpl, pl, around, size, whole=True)
                got = wide if wide["score"] > got["score"] else got
            if got["in_view"] < 0.6:
                gone = True                                   # most of it is outside the picture: the camera moved past it
                samples.append({"time_s": time, "left_frame": True})
                continue
            if got["score"] >= HOLD_DOUBT:
                x0, y0, x1, y1 = got["box"]
                around, size = ((x0 + x1) / 2 * w, (y0 + y1) / 2 * h), got["size"]
            samples.append(dict(time_s=time, **got))
        v, note = hold_verdict(samples)
        out.append({"name": name, "box": [l, t, r, b], "samples": samples, "verdict": v, "note": note})
    return out


def verdict(value, ok, doubt=None):
    if value >= ok:
        return "match"
    if doubt is not None and value >= doubt:
        return "look at it"
    return "no match"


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


def block_boxes(mask, width, height):
    """The marked blocks of the working picture as boxes on the full frame (shares 0..1). The working picture
    is the clip scaled to cover it and cut to it, so a block maps back through that scale and that offset."""
    f = max(mp.W / width, mp.H / height)
    ox, oy = (width * f - mp.W) / 2, (height * f - mp.H) / 2
    bw, bh = mp.BLOCK / f / width, mp.BLOCK / f / height
    return [((bx * mp.BLOCK + ox) / f / width, (by * mp.BLOCK + oy) / f / height,
             (bx * mp.BLOCK + ox) / f / width + bw, (by * mp.BLOCK + oy) / f / height + bh)
            for by, bx in zip(*np.nonzero(mask))]


def look_sheets(frames, numbers, fps, crossings, prefix):
    """Write the clip every half second, four frames to a picture, with the blocks of a crossing outlined in
    red. A landscape clip is laid out two by two at 960 pixels a frame, a portrait clip four in a row at 480,
    so that each picture stays wide and each frame stays large when a tool shrinks it for a preview."""
    w, h = frames[numbers[0]].size
    tile_w, per_row = (960, 2) if w >= h else (480, 4)
    flagged = {round(time * fps): (share, mask) for time, share, mask in crossings
               if share is not None and share >= mp.CROSS_LOOK}
    paths = []
    for k in range(0, len(numbers), 4):
        tiles = []
        for n in numbers[k:k + 4]:
            near = min(flagged, key=lambda m: abs(m - n)) if flagged else None
            if near is not None and abs(near - n) <= 0.13 * fps:
                share, mask = flagged[near]
                img = boxed(frames[n], [(None, box, False) for box in block_boxes(mask, w, h)], width=max(2, w // 400))
                tiles.append([(f"{n / fps:.2f} s - red: covered for a moment ({share:.0f}% of the picture)", img, False)])
            else:
                tiles.append([(f"{n / fps:.2f} s", frames[n], False)])
        def secs(number):
            return f"{number / fps:.2f}".rstrip("0").rstrip(".")

        path = f"{prefix}_{secs(numbers[k])}-{secs(numbers[min(k + 3, len(numbers) - 1)])}s.jpg"
        sheet(tiles, path, tile_w=tile_w, per_row=per_row)
        paths.append(path)
    return paths


def hold_arg(text):
    name, _, box = text.partition("=")
    try:
        v = [float(x) for x in box.split(",")]
        if not (name and len(v) == 4 and 0 <= v[0] < v[2] <= 1 and 0 <= v[1] < v[3] <= 1):
            raise ValueError
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not name=left,top,right,bottom with shares between 0 and 1")
    return name, v


def region_arg(text):
    try:
        v = [float(x) for x in text.split(",")]
        if not (len(v) == 4 and 0 <= v[0] < v[2] <= 1 and 0 <= v[1] < v[3] <= 1):
            raise ValueError
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not left,top,right,bottom with shares between 0 and 1")
    return v


def check_pins(a, frames, idx, size, t, result, lines, rows):
    for name, path, i in (("first", a.first, idx[0]), ("last", a.last, idx[-1])):
        if not path:
            continue
        want = Image.open(path).convert("RGB").resize(size, Image.LANCZOS)
        s, p = ssim(frames[i], want), psnr(frames[i], want)
        v = verdict(s, PIN_OK, PIN_DOUBT)
        result["pins"][name] = {"ssim": round(s, 3), "psnr_db": round(p, 1), "verdict": v}
        print(f"{name} frame vs the image you wired: SSIM {s:.3f}, PSNR {p:.1f} dB -> {v}")
        level = {"match": "ok", "look at it": "LOOK", "no match": "FAIL"}[v]
        lines.append((level, f"the {name} frame {'matches' if v == 'match' else 'does not clearly match' if v == 'look at it' else 'does not match'} "
                             f"the image it was pinned to (SSIM {s:.2f})"))
        rows.append([(f"wired {name} frame", want, True), (f"clip at {t(i)}", frames[i], False)])


def check_source(a, frames, idx, t, fps, result, lines, rows):
    l, tp, r, b = a.region
    src = Image.open(a.source).convert("RGB")
    region = src.crop((round(l * src.width), round(tp * src.height), round(r * src.width), round(b * src.height)))
    mid_rows = []
    for i in idx:
        m, crop = best_crop(frames[i], region)
        m.update(time_s=round(i / fps, 2), ssim=round(ssim(frames[i], crop), 3), verdict=verdict(m["ncc"], CROP_OK))
        result["source_match"].append(m)
        print(f"  {t(i)}: best photo crop covers {m['width_share'] * 100:.1f}% of the region width at "
              f"x {m['x'] * 100:.1f}%, y {m['y'] * 100:.1f}%; correlation {m['ncc']:.3f}, "
              f"SSIM {m['ssim']:.3f} -> {m['verdict']}")
        mid_rows.append([(f"photo: best crop for {t(i)}", crop, True), (f"clip at {t(i)}", frames[i], False)])
    real = sum(m["verdict"] == "match" for m in result["source_match"])
    print(f"{real} of {len(idx)} sampled frames are plain crops of the source photo")
    lines.append(("ok", f"all {len(idx)} sampled frames are plain crops of the source photo") if real == len(idx) else
                 ("LOOK", f"{len(idx) - real} of {len(idx)} sampled frames are not plain crops of the source photo"))
    rows[1:1] = mid_rows[1:-1] if a.first and a.last else mid_rows


def check_hold(a, frames, later_idx, first, fps, result, lines, rows):
    later = [(round(i / fps, 2), frames[i]) for i in later_idx]
    result["hold"] = hold(first, later, a.hold)
    print(f"fixed things, looked for every {a.every:g} s (cut from the {'image wired as first frame' if a.first else 'first frame of the clip'}):")
    for th in result["hold"]:
        seen = [s for s in th["samples"] if "score" in s]
        line = ", ".join(f"{s['time_s']:g} s {s['score']:.2f}" + (f" ({s['in_view'] * 100:.0f}% in view)" if s["in_view"] < 0.95 else "")
                         for s in seen)
        if len(seen) < len(th["samples"]):
            line += (", then " if seen else "") + "out of the picture: the camera moved past it"
        if seen:
            line += f"; size x{seen[-1]['size']:.2f} at the end"
        print(f"  {th['name']}: {line} -> {th['verdict']}" + (f" ({th['note']})" if th["note"] else ""))
        if th["verdict"] != "holds":
            level = "FAIL" if th["verdict"] == "changed or lost" else "LOOK"
            lines.append((level, f"fixed thing '{th['name']}': {th['verdict']}" + (f" ({th['note']})" if th["note"] else "")))
    order = ["holds", "look at it", "changed or lost"]
    checked = [th["verdict"] for th in result["hold"] if th["verdict"] in order]
    result["hold_verdict"] = max(checked, key=order.index) if checked else "nothing could be checked"
    print("verdict on the fixed things:", result["hold_verdict"])
    held = sum(v == "holds" for v in checked)
    if held:
        lines.append(("ok", f"{held} of {len(a.hold)} fixed things hold through the clip"))
    if not checked:
        lines.append(("LOOK", "no fixed thing stayed in view long enough to be checked: box things nearer the middle of the picture"))
    tiles = [("first frame, fixed things boxed", boxed(first, [(nm, bx, True) for nm, bx in a.hold]), True)]
    for k, (time, frame) in enumerate(later):
        found = [(th["name"], th["samples"][k]["box"], th["samples"][k]["score"] >= HOLD_OK)
                 for th in result["hold"] if "box" in th["samples"][k]]
        tiles.append((f"clip at {time:.2f} s, where they were found", boxed(frame, found), False))
    rows.extend([tiles[k:k + 2] for k in range(0, len(tiles), 2)])


def measure_movement(clip):
    """Movement and crossings of the whole clip, from motion_profile: (length in s, profile rows, crossing rows)."""
    rgb = mp.frames(clip)
    return len(rgb) / mp.FPS, mp.profile(rgb), mp.crossing(rgb.astype(np.float32).mean(axis=3))


def crossing_peaks(crossings):
    """The moment of the largest share in each run of flagged moments."""
    peaks = []
    for start, end, _ in mp.crossing_spans(crossings):
        inside = [(share, time) for time, share, _ in crossings if share is not None and start <= time <= end]
        peaks.append(max(inside)[1])
    return peaks


def report_movement(a, measured, result, lines):
    """Print what measure_movement found and add its lines to the verdict."""
    length, rows, crossings = measured
    whole = mp.part(rows, 0.0, length)
    result["crossing"] = [{"time_s": round(time, 2), "share_pct": None if share is None else round(share, 1)}
                          for time, share, _ in crossings]
    spans = mp.crossing_spans(crossings)
    print("crossing:", mp.crossing_line(crossings))
    if spans:
        where = "; ".join(f"{s:g} s" + (f" to {e:g} s" if e > s else "") + f" (up to {p:.0f}% of the picture)" for s, e, p in spans)
        lines.append(("LOOK", f"something covers part of the picture for a moment at {where}. "
                              "If the first frame does not show it, the shot fails"))
    else:
        lines.append(("ok", "nothing was found crossing the picture; thin things are not seen by this check"))
    if whole is None:
        print("movement: could not be measured (too little texture, or the clip is too short)")
        if a.shot:
            lines.append(("LOOK", "the movement could not be measured"))
        return
    travel, zoom, own, _ = whole
    words = mp.reads_as(travel, zoom, own)
    by_second = [(s, mp.part(rows, s, min(s + 1, length))) for s in range(int(np.ceil(length)))]
    result["movement_profile"] = {"travel_pct_w_per_s": round(travel, 1), "zoom_pct_per_s": round(zoom, 1),
                                  "own_motion_pct": round(own, 1), "reads_as": words,
                                  "own_motion_by_second": [None if p is None else round(p[2], 1) for _, p in by_second]}
    print(f"movement: travel {travel:.1f}% of the width a second, zoom {zoom:+.1f}% a second, "
          f"{own:.0f}% of the picture moves on its own -> {words}")
    print("  by second: " + ", ".join(f"{s}-{s + 1} s {p[2]:.0f}%" for s, p in by_second if p))
    if a.shot == "live":
        level = "ok" if own >= mp.ALIVE else "LOOK" if own >= mp.SOME_LIFE else "FAIL"
        lines.append((level, f"planned as a live shot: {own:.0f}% of the picture moves on its own ({words})"
                      + ("" if level == "ok" else ". Look at the frame before another prompt: is anything in it near and large enough to move?")))
    elif a.shot == "still" and own >= mp.ALIVE:
        lines.append(("LOOK", f"planned as a still move, but {own:.0f}% of the picture moves on its own: both pins show one instant, so what moves was invented"))
    elif a.shot == "still":
        lines.append(("ok", f"a still move: {own:.0f}% of the picture moves on its own"))


def print_verdict(lines):
    fails, looks = [x for x in lines if x[0] == "FAIL"], [x for x in lines if x[0] == "LOOK"]
    if fails:
        head = f"FAIL ({len(fails)} failed" + (f", {len(looks)} to look at)" if looks else ")")
    elif looks:
        head = f"LOOK ({len(looks)} to judge by eye before the clip is used)"
    elif lines:
        head = "PASS"
    else:
        head = "nothing was judged (give --first, --last, --hold, --source or --shot)"
    print("verdict:", head)
    for level in ("FAIL", "LOOK", "ok"):
        for lv, text in lines:
            if lv == level:
                print(f"  {level:<4}  {text}")
    return {"verdict": head.split(" ")[0] if lines else "none", "lines": [{"level": lv, "text": text} for lv, text in lines]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip")
    ap.add_argument("--first", help="the image wired as the clip's first frame")
    ap.add_argument("--last", help="the image wired as the clip's last frame")
    ap.add_argument("--shot", choices=["live", "still"], help="what the clip was planned as; turns on the movement and crossing checks")
    ap.add_argument("--source", help="the real photo the frames were cut from")
    ap.add_argument("--region", default="0,0,1,1", type=region_arg, help="left,top,right,bottom shares of the source to search")
    ap.add_argument("--samples", type=int, default=7, help="frames to sample across the clip")
    ap.add_argument("--hold", action="append", default=[], type=hold_arg, metavar="NAME=L,T,R,B",
                    help="a fixed thing boxed on the first frame; it is looked for every second of the clip")
    ap.add_argument("--every", type=float, default=1.0, help="seconds between the frames looked at for --hold")
    ap.add_argument("--sheet", help="write a contact sheet image here")
    ap.add_argument("--look", metavar="PREFIX", help="write the clip every half second, four frames to a picture, as PREFIX_<from>-<to>s.jpg")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args()
    if a.samples < 2:
        ap.error("--samples must be 2 or more")
    if a.every <= 0:
        ap.error("--every must be more than 0")

    info = probe(a.clip)
    n, fps = info["frames"], info["fps"]
    idx = sorted({int(round(i * (n - 1) / max(1, a.samples - 1))) for i in range(a.samples)})
    hold_idx = every(n, fps, a.every) if a.hold else []
    measured = measure_movement(a.clip) if a.shot or a.look else None
    look_idx = every(n, fps, 0.5, first=0) if a.look else []
    if a.look:                               # a crossing can be over in under half a second: show its strongest moment too
        for time in crossing_peaks(measured[2]):
            number = min(n - 1, int(round(time * fps)))
            if all(abs(number - other) > 0.13 * fps for other in look_idx):
                look_idx = sorted(look_idx + [number])
    with tempfile.TemporaryDirectory(prefix="check_clip_") as tmp:
        frames = grab_many(a.clip, idx + hold_idx + look_idx, tmp)
    size = frames[idx[0]].size

    def t(i):
        return f"{i / fps:.2f} s"

    result = {"clip": info, "pins": {}, "movement": [], "source_match": []}
    lines, rows = [], []          # lines: (FAIL / LOOK / ok, text) for the verdict; rows: tiles for the contact sheet
    print(f"clip: {info['width']}x{info['height']}, {n} frames at {fps} fps, "
          f"{info['duration']} s, audio {'yes' if info['audio'] else 'NO'}")
    if info["width"] < 700 and (a.first or a.last):
        print("note: this is a small clip. Soft detail lowers SSIM, so a draft at this size can score near 0.65 "
              "on its pins while following them; judge it on the contact sheet as well.")

    check_pins(a, frames, idx, size, t, result, lines, rows)
    for i in idx[1:]:
        result["movement"].append({"time_s": round(i / fps, 2), "ssim_to_first": round(ssim(frames[i], frames[idx[0]]), 3)})
    print("picture change over time (SSIM to the clip's first frame): "
          + ", ".join(f"{m['time_s']}s {m['ssim_to_first']}" for m in result["movement"]))

    if a.source:
        check_source(a, frames, idx, t, fps, result, lines, rows)
    else:
        mids = ([] if a.first else idx[:1]) + idx[1:-1] + ([] if a.last else idx[-1:])
        for k in range(0, len(mids), 2):
            rows.insert(len(rows) - (1 if a.last else 0), [(f"clip at {t(i)}", frames[i], False) for i in mids[k:k + 2]])

    if a.hold:
        first = Image.open(a.first).convert("RGB").resize(size, Image.LANCZOS) if a.first else frames[idx[0]]
        check_hold(a, frames, hold_idx, first, fps, result, lines, rows)

    if measured:
        report_movement(a, measured, result, lines)
    if a.shot == "live" and not a.first:
        lines.append(("LOOK", "the start was not compared with a frame: give --first"))
    if a.shot == "live" and not a.hold:
        lines.append(("LOOK", "no fixed things were followed: box three to six with --hold, or the place is unchecked"))

    if a.sheet and rows:
        sheet(rows, a.sheet)
        print("contact sheet:", a.sheet)
    if a.look:
        for path in look_sheets(frames, look_idx, fps, measured[2], a.look):
            print("look sheet:", path)
    result["verdict"] = print_verdict(lines)
    if a.json:
        print(json.dumps(result))
    return 1 if any(level == "FAIL" for level, _ in lines) else 0


if __name__ == "__main__":
    sys.exit(main())
