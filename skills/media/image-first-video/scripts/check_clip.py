#!/usr/bin/env python3
"""Check one generated clip before it is used: did it start on its frame, is the place still the place,
is it alive, and does anything cross the picture?

Examples
  python3 check_clip.py shot1.mp4 --shot live --first s1_first.png --sheet s1_check.jpg --look s1_look \\
          --hold palace=0.29,0.06,0.40,0.23 --hold hotel=0.30,0.29,0.46,0.47
  python3 check_clip.py shot2.mp4 --shot still --first s2_first.png --last s2_last.png \\
          --source photo.jpg --region 0.33,0,0.886,1 --sheet s2_check.jpg
  python3 check_clip.py film.mp4 --shot film --samples 8 --sheet film.jpg

--shot says what the clip is. "live": something in the picture is meant to move. Its first frame is pinned,
and its last frame only when that shows another view (a reveal, two viewpoints). "still": one instant from
start to end (a zoom or slide over one photo, a change of light), pinned at both ends, in which nothing
should move on its own. For both, the movement is measured and the clip is searched for things that cross
the picture. "film": a finished edit; frames to look at, and nothing about movement is judged.

--hold names one fixed thing (a building, a peak, a bridge) by its box on the first frame, as
left,top,right,bottom shares 0..1; give it once per thing. Each one is looked for again every second, and
so is the middle of the picture, which tells how the camera moved and so where each thing should be.

--region is the part of the source photo that the widest frame of the shot covers. With --source, every
sampled frame is matched to the best-fitting crop of that region: a high match means real photo content.

--sheet writes a contact sheet. --look PREFIX writes the clip every half second, four frames to a picture
(PREFIX_0-1.5s.jpg, ...), large enough to judge by eye. The strongest moment of each crossing is added,
with the covered blocks outlined in red.

What fails a clip (exit status 1), and what only asks for a look (a LOOK line, exit status 0):
  FAIL  the first or last frame does not match the image it was pinned to
  FAIL  a fixed thing given with --hold changed, was lost, or moved while the camera stood still
  FAIL  --shot live, and nothing in the picture moves on its own
  LOOK  a pin or a fixed thing scores between its two limits; a fixed thing was not found for a moment
        and came back, was found at under half its size, or jumped further than the camera move
        explains
  LOOK  --shot live with only a little life, with no --first, no --hold or no --look, or with no fixed
        thing followed to the end
  LOOK  --shot still, and a good part of the picture moves on its own
  LOOK  something covers part of the picture for under a second; the moments are named
  LOOK  moments at which the crossing check could not compare pictures (a very fast camera, a clip of
        about a second): nothing was measured there
  LOOK  with --source, a sampled frame that is not a plain crop of the photo
The script cannot see what a LOOK line is about: a pylon that the photo shows and a streak that the model
invented look the same to it, and it misses thin things. Open the sheets and judge against the first frame.
The search for a fixed thing knows a zoom and a slide. A camera that rolls or orbits by a few degrees turns
the thing, its score slides down, and an untouched building can read as lost: look before you believe it.
Exit status 2 means the check did not run (a file that cannot be read, a wrong argument): nothing was judged.

Needs ffmpeg and ffprobe on PATH, plus numpy and pillow. motion_profile.py and clip_pictures.py must sit
next to this file.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # the two modules that sit next to this file
import motion_profile as mp                                         # noqa: E402  movement and crossings
from clip_pictures import HOLD_OK, best_crop, block_boxes, boxed, hold, look_sheets, psnr, sheet, ssim   # noqa: E402

# Rough thresholds, calibrated on a handful of real runs (see references/verification.md).
PIN_OK, PIN_DOUBT = 0.80, 0.55
CROP_OK = 0.98


def probe(clip):
    clip = os.path.abspath(clip)      # an absolute path after -i can never be read as an option
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,nb_read_frames,avg_frame_rate",
         "-show_entries", "format=duration", "-of", "json", "-i", clip],
        capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    num, den = s["avg_frame_rate"].split("/")
    audio = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", "-i", clip], capture_output=True, text=True).stdout.strip()
    return {"width": int(s["width"]), "height": int(s["height"]), "frames": int(s["nb_read_frames"]),
            "fps": round(float(num) / float(den), 3), "duration": round(float(j["format"]["duration"]), 3),
            "audio": bool(audio)}


def grab_many(clip, numbers, folder):
    """Frames of the clip by number, decoded in one pass. Returns {number: image}."""
    numbers = sorted(set(numbers))
    pick = "+".join(f"eq(n\\,{n})" for n in numbers)
    # setpts makes the kept frames follow each other, so that exactly one picture is written for each
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.abspath(clip), "-vf", f"select={pick},setpts=N/FRAME_RATE/TB",
                    "-frames:v", str(len(numbers)), os.path.join(folder, "f%04d.png")], check=True)
    return {n: Image.open(os.path.join(folder, f"f{k + 1:04d}.png")).convert("RGB") for k, n in enumerate(numbers)}


def every(n, fps, seconds, first=None):
    """Frame numbers `seconds` apart, ending on the last frame of the clip."""
    step = max(1, int(round(seconds * fps)))
    at = list(range(step if first is None else first, n, step))
    if not at or n - 1 - at[-1] > step * 0.3:
        at.append(n - 1)
    return at


def verdict(value, ok, doubt=None):
    if value >= ok:
        return "match"
    if doubt is not None and value >= doubt:
        return "look at it"
    return "no match"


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
                         + (" (not in its place)" if s.get("moved") or s.get("away") else "") for s in seen)
        if any(s.get("unchecked") for s in th["samples"]):
            line += (", then " if seen else "") + "not found as the camera began to move: not checked"
        elif len(seen) < len(th["samples"]):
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
    elif not any("score" in th["samples"][-1] for th in result["hold"]):
        lines.append(("LOOK", "no fixed thing was followed to the end of the clip: the place is unchecked after they left the picture"))
    tiles = [("first frame, fixed things boxed", boxed(first, [(nm, bx, True) for nm, bx in a.hold]), True)]
    for k, (time, frame) in enumerate(later):
        found = [(th["name"], th["samples"][k]["box"], th["samples"][k]["score"] >= HOLD_OK and not th["samples"][k].get("moved"))
                 for th in result["hold"] if "box" in th["samples"][k]]
        tiles.append((f"clip at {time:.2f} s, where they were found", boxed(frame, found), False))
    rows.extend([tiles[k:k + 2] for k in range(0, len(tiles), 2)])


def measure_movement(clip):
    """Movement and crossings of the whole clip, from motion_profile: (length in s, profile rows, crossing rows)."""
    gray = mp.gray_of(mp.frames(clip))
    return len(gray) / mp.FPS, mp.profile(gray), mp.crossing(gray)


def unmeasured_moments(crossings):
    return [time for time, share, _ in crossings if share is None]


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
    spans, gap = mp.crossing_spans(crossings), mp.unmeasured(crossings)
    print("crossing:", mp.crossing_line(crossings))
    if spans:
        where = "; ".join(f"{s:g} s" + (f" to {e:g} s" if e > s else "") + f" (up to {p:.0f}% of the picture)" for s, e, p in spans)
        lines.append(("LOOK", f"something covers part of the picture for a moment at {where}. "
                              "If the first frame does not show it, the shot fails"))
    if gap:
        lines.append(("LOOK", f"the crossing check measured nothing where it could not compare pictures: {gap}. "
                              "Go through those moments in the sheets"))
    if not spans and not gap:
        lines.append(("ok", "nothing was found crossing the picture; thin things are not seen by this check"))
    if whole is None:
        print("movement: could not be measured (too little texture, or the clip is too short)")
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
        head = "nothing was judged (no pins, no fixed things, no source photo, and --shot film)"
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
    ap.add_argument("--shot", choices=["live", "still", "film"], required=True,
                    help="what the clip is: a live shot, a still move, or a finished film (nothing judged about movement)")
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
    for path in (a.clip, a.first, a.last, a.source):          # before any work: a late crash would cost a whole pass
        if path and not os.path.isfile(path):
            ap.error(f"{path}: no such file")
    if a.sheet and not a.sheet.lower().endswith((".jpg", ".jpeg", ".png")):
        ap.error("--sheet must end in .jpg or .png")
    for path in (a.sheet, a.look):
        if path and not os.path.isdir(os.path.dirname(os.path.abspath(path))):
            ap.error(f"{path}: the folder does not exist")

    info = probe(a.clip)
    n, fps = info["frames"], info["fps"]
    idx = sorted({int(round(i * (n - 1) / max(1, a.samples - 1))) for i in range(a.samples)})
    hold_idx = every(n, fps, a.every) if a.hold else []
    measured = measure_movement(a.clip) if a.shot != "film" else None       # the cuts of a film would read as crossings
    look_idx = every(n, fps, 0.5, first=0) if a.look else []
    if a.look and measured:   # a crossing can be over in under half a second: add its strongest moment, and every moment not measured
        for time in crossing_peaks(measured[2]) + unmeasured_moments(measured[2])[:24]:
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
    if max(info["width"], info["height"]) < 700 and (a.first or a.last):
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
    if a.shot == "live" and not a.look:
        lines.append(("LOOK", "no half-second sheets were written: give --look PREFIX and look through them"))

    if a.sheet and rows:
        sheet(rows, a.sheet)
        print("contact sheet:", a.sheet)
    if a.look:
        work = (mp.W, mp.H, mp.BLOCK)
        flagged = {round(time * fps): (share, block_boxes(mask, size[0], size[1], work))
                   for time, share, mask in (measured[2] if measured else []) if share is not None and share >= mp.CROSS_LOOK}
        for path in look_sheets(frames, look_idx, fps, flagged, a.look):
            print("look sheet:", path)
    result["verdict"] = print_verdict(lines)
    if a.json:
        print(json.dumps(result))
    return 1 if any(level == "FAIL" for level, _ in lines) else 0


def cli():
    """Exit status 1 is kept for a clip that failed. Anything that stops the check itself is status 2."""
    try:
        return main()
    except Exception as err:                # noqa: BLE001  whatever stopped it, the clip was not judged
        print(f"check_clip did not run: {type(err).__name__}: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(cli())
