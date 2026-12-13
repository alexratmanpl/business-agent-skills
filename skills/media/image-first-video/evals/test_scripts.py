#!/usr/bin/env python3
"""Cases for the bundled scripts of image-first-video.

    python3 -I skills/media/image-first-video/evals/test_scripts.py

Each case builds a small synthetic clip (a painted skyline over a river, under a slow zoom) and runs a script
on it the way the skill does. The clips show that each check fires on the defect it is for; they say nothing
about how often a real model produces that defect. The limits the scripts use were set on real clips, and
references/verification.md says which.

The cases need ffmpeg, ffprobe, numpy and pillow, and are skipped without them. The checksum case needs nothing.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")

try:
    import numpy as np
    from PIL import Image, ImageDraw
    READY = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
except ImportError:
    READY = False

W, H, FPS = 640, 360, 24
MID, EDGE = (0.42, 0.22, 0.58, 0.60), (0.01, 0.2, 0.17, 0.6)
EDGE_R, NEAR_L, NEAR_R = (0.83, 0.2, 0.99, 0.6), (0.08, 0.2, 0.26, 0.6), (0.74, 0.2, 0.94, 0.6)
HOLDS = ["--hold", "left=0.02,0.2,0.2,0.6", "--hold", "mid=0.42,0.22,0.58,0.60", "--hold", "right=0.74,0.2,0.94,0.6"]


def city(seed=7, w=1280, h=720):
    """A stand-in for an aerial photo of a city: sky, a skyline of buildings with windows, a river."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=(int(120 + 80 * y / h), int(150 + 50 * y / h), int(200 - 60 * y / h)))
    x, ground = 0, int(h * 0.62)
    while x < w:
        bw, bh = int(rng.integers(50, 130)), int(rng.integers(120, 330))
        top, base = ground - bh, int(rng.integers(60, 190))
        d.rectangle([x, top, x + bw, ground], fill=(base, base - 10, base - 25))
        for wy in range(top + 8, ground - 6, 14):
            for wx in range(x + 6, x + bw - 6, 12):
                c = int(rng.integers(20, 255))
                d.rectangle([wx, wy, wx + 6, wy + 8], fill=(c, c, int(c * 0.8)))
        x += bw + int(rng.integers(2, 14))
    a = np.asarray(img).copy()
    a[ground:] = (rng.integers(40, 110, (h - ground, w, 1)) + np.array([0, 20, 60])).clip(0, 255)
    return Image.fromarray(a.astype(np.uint8))


def encode(frames, path, size=(W, H)):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", path],
                         stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(np.asarray(f, dtype=np.uint8).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f"ffmpeg could not write {path}")


def make_clip(path, seconds=4, zoom=0.03, slide=0.0, alive=False, streak=None, repaint=None, to_sky=None, hide=None,
              seed=7, portrait=False, stop=None, shifted=None, other=None, wait=0.0):
    """Write a clip and return its first frame.
    zoom: growth of the picture per second; wait: the camera holds that long before the zoom begins; stop: the
    second at which the zoom ends and the camera stands still.
    shifted=(t, box): from that time the buildings half a box nearer the middle stand in that box, as if the
    building had been drawn again nearer the edge. other=(t, boxes): from that time each box shows another city.
    slide: sideways travel, in shares of the frame width per second.
    alive: a tram a seventh of the frame wide crosses the lower middle and the river changes every frame.
    streak=(t0, t1): a broad bright band sweeps across the lens between those times.
    repaint=(t, box): from that time the building in that box is painted over. to_sky=(t, box): from that time
    it is replaced by sky. hide=(t0, t1): the middle building is covered between those times.
    portrait: the same scene turned on its side, for a 9:16 clip."""
    base, rng = city(seed, w=2560 if slide else 1280), np.random.default_rng(seed + 1)
    bw, bh = (1280, 720)
    ground, out = int(bh * 0.62), []
    for i in range(int(seconds * FPS)):
        t = i / FPS
        img = base.copy()
        if alive:
            a = np.asarray(img).copy()
            a[ground:] = (rng.integers(40, 110, (bh - ground, bw, 1)) + np.array([0, 20, 60])).clip(0, 255)
            img = Image.fromarray(a.astype(np.uint8))
        d = ImageDraw.Draw(img)
        if alive:
            x = int(bw * (0.25 + 0.45 * t / seconds))
            d.rectangle([x, int(bh * 0.66), x + bw // 7, int(bh * 0.66) + bh // 12], fill=(220, 40, 40))
            d.rectangle([x + 8, int(bh * 0.67), x + bw // 7 - 8, int(bh * 0.67) + bh // 40], fill=(240, 240, 200))
        if repaint is not None and t >= repaint[0]:
            l, top, r, b = repaint[1]
            d.rectangle([int(bw * l), int(bh * top), int(bw * r), int(bh * b)], fill=(30, 120, 60))
            for k in range(12):
                d.line([(int(bw * l), int(bh * (top + 0.02 + 0.03 * k))), (int(bw * r), int(bh * (top + 0.03 * k)))],
                       fill=(200, 230, 90), width=3)
        if to_sky is not None and t >= to_sky[0]:
            l, top, r, b = to_sky[1]
            for y in range(int(bh * top), int(bh * b)):
                d.line([(int(bw * l), y), (int(bw * r), y)], fill=(int(120 + 80 * y / bh), int(150 + 50 * y / bh), int(200 - 60 * y / bh)))
        if shifted is not None and t >= shifted[0]:
            l, top, r, b = shifted[1]
            half = (r - l) / 2 * (-1 if l > 0.5 else 1)
            img.paste(base.crop((int(bw * (l + half)), int(bh * top), int(bw * (r + half)), int(bh * b))), (int(bw * l), int(bh * top)))
        if other is not None and t >= other[0]:
            for l, top, r, b in other[1]:
                region = (int(bw * l), int(bh * top), int(bw * r), int(bh * b))
                img.paste(city(seed=1234).crop(region), region[:2])
        if hide and hide[0] <= t < hide[1]:
            d.rectangle([int(bw * 0.40), int(bh * 0.18), int(bw * 0.60), int(bh * 0.62)], fill=(128, 128, 128))
        s = 1 / (1 + zoom * max(0.0, (t if stop is None else min(t, stop)) - wait))
        cw, ch, x0 = bw * s, bh * s, bw * slide * t
        f = img.crop((x0 + (bw - cw) / 2, (bh - ch) / 2, x0 + (bw + cw) / 2, (bh + ch) / 2)).resize((W, H), Image.BILINEAR)
        if streak and streak[0] <= t < streak[1]:
            fa = np.asarray(f).astype(np.float32)
            across = np.arange(W)[None, :] + 0.6 * np.arange(H)[:, None]
            band = np.exp(-((across - (W + 0.6 * H) * (t - streak[0]) / (streak[1] - streak[0])) / 60.0) ** 2)[..., None]
            f = Image.fromarray((fa * (1 - 0.75 * band) + 235 * 0.75 * band).clip(0, 255).astype(np.uint8))
        out.append(f.transpose(Image.ROTATE_90) if portrait else f)
    encode(out, path, size=(H, W) if portrait else (W, H))
    return out[0]


def make_layers(path, seconds=3, far=0.06, near=0.30):
    """A clip with depth: a far skyline in the upper part and a near one below it, both sliding left as the
    camera travels right, the near one five times as fast. Speeds are shares of the width per second."""
    back, front = city(7, w=2560), city(99, w=3840)
    out = []
    for i in range(int(seconds * FPS)):
        t = i / FPS
        f = Image.new("RGB", (1280, 720))
        f.paste(back.crop((int(1280 * far * t), 0, int(1280 * far * t) + 1280, 418)), (0, 0))
        f.paste(front.crop((int(1280 * near * t), 144, int(1280 * near * t) + 1280, 446)), (0, 418))
        out.append(f.resize((W, H), Image.BILINEAR))
    encode(out, path)
    return out[0]


def run(script, *args, both=True, cwd=None):
    """Run one bundled script in isolated mode. Returns (exit status, what it printed); both=False leaves out
    what it printed as errors, for a result that is read as JSON."""
    done = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], capture_output=True, text=True, cwd=cwd)
    return done.returncode, done.stdout + (done.stderr if both else "")


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


class Checksums(unittest.TestCase):
    """The provider notes tell the agent to compare a pasted script with MD5SUMS, so the list must be current."""

    def test_md5sums_lists_every_script_as_it_is(self):
        with open(os.path.join(SCRIPTS, "MD5SUMS"), encoding="utf-8") as f:
            listed = dict(reversed(line.split()) for line in f if line.strip())
        scripts = sorted(f for f in os.listdir(SCRIPTS) if f.endswith(".py"))
        self.assertEqual(sorted(listed), scripts)
        for name in scripts:
            with open(os.path.join(SCRIPTS, name), "rb") as f:
                self.assertEqual(listed[name], hashlib.md5(f.read()).hexdigest(), f"MD5SUMS is stale for {name}")

    def test_every_script_fits_one_sandbox_command(self):
        """The provider notes paste one script per command, and a command holds 30,000 characters."""
        for name in sorted(f for f in os.listdir(SCRIPTS) if f.endswith(".py")):
            with open(os.path.join(SCRIPTS, name), encoding="utf-8") as f:
                self.assertLessEqual(len(f.read()), 28000, f"{name} no longer fits one command with its wrapper")


@unittest.skipUnless(READY, "needs ffmpeg, ffprobe, numpy and pillow")
class ClipCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ifv_cases_")
        cls.p = staticmethod(lambda name: os.path.join(cls.tmp, name))
        city().save(cls.p("photo.png"))
        make_clip(cls.p("still.mp4")).save(cls.p("still_first.png"))
        make_clip(cls.p("alive.mp4"), alive=True).save(cls.p("alive_first.png"))
        make_clip(cls.p("streak.mp4"), alive=True, streak=(1.5, 2.0))
        make_clip(cls.p("repaint.mp4"), alive=True, repaint=(2.0, MID))
        make_clip(cls.p("hidden.mp4"), alive=True, hide=(1.7, 2.3))
        make_clip(cls.p("other.mp4"), seed=99, seconds=1).save(cls.p("other_first.png"))
        make_clip(cls.p("edge_locked.mp4"), zoom=0, to_sky=(2.0, EDGE))
        make_clip(cls.p("edge_zoom.mp4"), zoom=0.08, to_sky=(2.0, EDGE))
        make_clip(cls.p("edge_leaves.mp4"), zoom=0.3)
        make_clip(cls.p("edge_slides_out.mp4"), zoom=0.08, seed=41, repaint=(2.0, MID))
        make_clip(cls.p("drawn_again.mp4"), zoom=0, seed=42, shifted=(2.0, EDGE_R))
        make_layers(cls.p("depth.mp4"))
        make_clip(cls.p("eased_in.mp4"), zoom=0.05, wait=1.2, to_sky=(2.0, EDGE_R))
        make_clip(cls.p("stops_then_sky.mp4"), zoom=0.25, stop=1.0, to_sky=(2.0, NEAR_R))
        make_clip(cls.p("stops_then_other.mp4"), zoom=0.25, stop=1.0, other=(2.0, (NEAR_L, NEAR_R, EDGE_R)))
        make_clip(cls.p("fast_slide.mp4"), zoom=0, slide=0.35, streak=(1.5, 2.0))
        shutil.copy(cls.p("alive.mp4"), cls.p("-dash.mp4"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def check(self, clip, *args):
        code, out = run("check_clip.py", self.p(clip), *args, "--json", both=False)
        self.assertIn(code, (0, 1), out)
        return code, out, json.loads(out.strip().splitlines()[-1])

    def levels(self, result, level):
        return [line["text"] for line in result["verdict"]["lines"] if line["level"] == level]

    def test_a_lively_clip_that_keeps_its_buildings_passes(self):
        code, out, result = self.check("alive.mp4", "--first", self.p("alive_first.png"), "--shot", "live", *HOLDS,
                                       "--look", self.p("alive_look"))
        self.assertEqual(code, 0, out)
        self.assertEqual(result["verdict"]["verdict"], "PASS", out)
        self.assertGreaterEqual(result["movement_profile"]["own_motion_pct"], 12)
        self.assertEqual([thing["verdict"] for thing in result["hold"]], ["holds"] * 3)

    def test_a_zoom_over_a_still_fails_as_a_live_shot(self):
        code, out, result = self.check("still.mp4", "--first", self.p("still_first.png"), "--shot", "live", *HOLDS)
        self.assertEqual(code, 1, out)
        self.assertLess(result["movement_profile"]["own_motion_pct"], 3)
        self.assertTrue(any("live shot" in text for text in self.levels(result, "FAIL")), out)

    def test_the_same_zoom_passes_as_a_still_move(self):
        code, out, result = self.check("still.mp4", "--first", self.p("still_first.png"), "--shot", "still")
        self.assertEqual(code, 0, out)
        self.assertEqual(result["verdict"]["verdict"], "PASS", out)

    def test_a_still_move_is_matched_to_its_last_frame_and_to_the_photo(self):
        with Image.open(self.p("photo.png")) as photo:                    # where the zoom of the fixture ends
            s = 1 / (1 + 0.03 * 95 / FPS)
            w, h = photo.size
            photo.crop(((w - w * s) / 2, (h - h * s) / 2, (w + w * s) / 2, (h + h * s) / 2)).resize((W, H), Image.BILINEAR).save(self.p("still_last.png"))
        code, out, result = self.check("still.mp4", "--shot", "still", "--first", self.p("still_first.png"),
                                       "--last", self.p("still_last.png"), "--source", self.p("photo.png"), "--region", "0,0,1,1")
        self.assertEqual(code, 0, out)
        self.assertEqual((result["pins"]["first"]["verdict"], result["pins"]["last"]["verdict"]), ("match", "match"), out)
        # the fixture's window grids are finer than a real photo's detail, so the strict limit for "a plain crop"
        # is not asserted here; that every frame is found in the photo, at the size the zoom gives it, is
        self.assertTrue(all(m["ncc"] > 0.95 for m in result["source_match"]), out)
        widths = [m["width_share"] for m in result["source_match"]]
        self.assertEqual(widths, sorted(widths, reverse=True), out)
        self.assertAlmostEqual(widths[-1], 1 / (1 + 0.03 * 95 / FPS), delta=0.01)

    def test_a_lively_clip_does_not_pass_as_a_still_move(self):
        code, out, result = self.check("alive.mp4", "--first", self.p("alive_first.png"), "--shot", "still")
        self.assertEqual(code, 0, out)
        self.assertTrue(any("planned as a still move" in text for text in self.levels(result, "LOOK")), out)

    def test_a_building_at_the_edge_replaced_by_sky_fails(self):
        for clip in ("edge_locked.mp4", "edge_zoom.mp4"):
            code, out, result = self.check(clip, "--shot", "still", "--hold", "edge=0.01,0.2,0.17,0.6")
            self.assertEqual(code, 1, f"{clip}\n{out}")
            self.assertEqual(result["hold"][0]["verdict"], "changed or lost", f"{clip}\n{out}")

    def test_a_building_the_camera_moves_past_does_not_fail(self):
        code, out, result = self.check("edge_leaves.mp4", "--shot", "still", "--hold", "edge=0.01,0.2,0.17,0.6", *HOLDS[2:4])
        self.assertEqual(code, 0, out)
        self.assertNotEqual(result["hold"][0]["verdict"], "changed or lost", out)
        self.assertTrue(result["hold"][0]["samples"][-1].get("left_frame"), out)

    def test_a_building_sliding_out_at_the_edge_is_scored_on_what_is_still_in_view(self):
        # the middle building is painted over, which also changes the brightness of the whole picture
        code, out, result = self.check("edge_slides_out.mp4", "--shot", "still", "--hold", "edge=0.01,0.2,0.17,0.6",
                                       "--hold", "mid=0.42,0.22,0.58,0.60")
        edge, mid = result["hold"]
        self.assertEqual((code, mid["verdict"]), (1, "changed or lost"), out)
        seen = [s for s in edge["samples"] if "score" in s]
        self.assertTrue(any(s["in_view"] < 0.9 for s in seen), out)
        self.assertEqual(edge["verdict"], "holds", out)
        self.assertGreaterEqual(min(s["score"] for s in seen), 0.9, out)

    def box(self, name, box):
        return ["--hold", f"{name}=" + ",".join(str(v) for v in box)]

    def test_a_building_drawn_again_nearer_the_edge_fails_under_a_still_camera(self):
        # it is found well, with most of it past the edge: only the camera move can say that it did not leave
        code, out, result = self.check("drawn_again.mp4", "--shot", "still", *self.box("near", NEAR_L), *self.box("mid", MID),
                                       *self.box("edge", EDGE_R))
        verdicts = {th["name"]: th["verdict"] for th in result["hold"]}
        self.assertEqual((code, verdicts), (1, {"near": "holds", "mid": "holds", "edge": "changed or lost"}), out)
        self.assertTrue(any(s.get("moved") for s in result["hold"][2]["samples"]), out)

    def test_near_things_that_pass_faster_than_far_ones_are_not_called_lost(self):
        # nothing here was changed: near buildings cross a third of the picture a second, far ones a sixteenth
        code, out, result = self.check("depth.mp4", "--shot", "still", *self.box("far_left", (0.1, 0.2, 0.3, 0.55)),
                                       *self.box("far_right", (0.6, 0.2, 0.8, 0.55)), *self.box("near_mid", (0.55, 0.64, 0.75, 0.98)),
                                       *self.box("near_right", (0.8, 0.64, 0.98, 0.98)), *self.box("near_left", (0.05, 0.64, 0.25, 0.98)))
        verdicts = {th["name"]: th["verdict"] for th in result["hold"]}
        self.assertEqual(code, 0, out)
        self.assertEqual((verdicts["far_left"], verdicts["far_right"]), ("holds", "holds"), out)
        self.assertNotIn("changed or lost", verdicts.values(), out)
        self.assertEqual(verdicts["near_mid"], "holds", out)

    def test_a_building_that_goes_missing_as_the_camera_starts_is_not_reported_as_holding(self):
        # seen in place under a still camera, then gone once the push-in has begun: a near thing might have passed,
        # so it is not called lost, but what was seen before says nothing about now
        code, out, result = self.check("eased_in.mp4", "--shot", "still", *self.box("near", NEAR_L), *self.box("mid", MID),
                                       *self.box("edge", EDGE_R))
        edge = result["hold"][2]
        self.assertIn(edge["verdict"], ("look at it", "changed or lost"), out)
        self.assertNotIn("3 of 3 fixed things hold", out)
        self.assertNotIn("the camera moved past it", [line for line in out.splitlines() if line.startswith("  edge:")][0], out)
        self.assertTrue(self.levels(result, "LOOK") or self.levels(result, "FAIL"), out)

    def test_a_building_replaced_after_the_camera_stopped_fails(self):
        # the push-in of the first second would have carried it out, had it gone on
        code, out, result = self.check("stops_then_sky.mp4", "--shot", "still", *self.box("near", NEAR_R))
        self.assertEqual((code, result["hold"][0]["verdict"]), (1, "changed or lost"), out)

    def test_an_invented_skyline_after_the_camera_stopped_fails(self):
        code, out, result = self.check("stops_then_other.mp4", "--shot", "still", *self.box("left", NEAR_L), *self.box("right", NEAR_R),
                                       *self.box("edge", EDGE_R))
        verdicts = {th["name"]: th["verdict"] for th in result["hold"]}
        self.assertEqual(code, 1, out)
        self.assertEqual((verdicts["left"], verdicts["right"]), ("changed or lost", "changed or lost"), out)

    def test_a_camera_too_fast_to_compare_is_not_reported_as_clean(self):
        code, out, result = self.check("fast_slide.mp4", "--shot", "still", "--look", self.p("fast_look"))
        self.assertEqual(code, 0, out)
        self.assertTrue(any("measured nothing" in text for text in self.levels(result, "LOOK")), out)
        self.assertFalse(any("nothing was found crossing" in text for text in self.levels(result, "ok")), out)
        self.assertGreater(len([f for f in os.listdir(self.tmp) if f.startswith("fast_look_")]), 3, "the unmeasured moments get their own frames")

    def test_a_clip_of_one_second_is_not_reported_as_clean(self):
        code, out, result = self.check("other.mp4", "--shot", "still")
        self.assertTrue(any("measured nothing" in text for text in self.levels(result, "LOOK")), out)

    def test_a_missing_file_is_not_reported_as_a_failed_clip(self):
        for args in ((self.p("no_such_clip.mp4"), "--shot", "film"), (self.p("alive.mp4"), "--shot", "live", "--first", self.p("no_such.png")),
                     (self.p("alive.mp4"), "--shot", "film", "--sheet", self.p("sheet_without_extension"))):
            code, out = run("check_clip.py", *args)
            self.assertEqual(code, 2, out)
        with open(self.p("not_a_clip.mp4"), "w") as f:
            f.write("this is not a video")
        code, out = run("check_clip.py", self.p("not_a_clip.mp4"), "--shot", "film")
        self.assertEqual(code, 2, out)
        self.assertIn("did not run", out)

    def test_a_clip_whose_name_starts_with_a_dash_is_read_as_a_file(self):
        code, out = run("check_clip.py", "--shot", "film", "--", "-dash.mp4", cwd=self.tmp)
        self.assertEqual(code, 0, out)
        code, out = run("motion_profile.py", "--", "-dash.mp4", cwd=self.tmp)
        self.assertEqual(code, 0, out)
        self.assertIn("alive", out)

    def test_a_streak_across_the_lens_is_pointed_at(self):
        look = self.p("streak_look")
        code, out, result = self.check("streak.mp4", "--first", self.p("alive_first.png"), "--shot", "live", *HOLDS, "--look", look)
        self.assertEqual(code, 0, out)
        flagged = [row["time_s"] for row in result["crossing"] if row["share_pct"] and row["share_pct"] >= 3]
        self.assertTrue(flagged and all(1.5 <= time <= 2.0 for time in flagged), f"flagged {flagged}\n{out}")
        self.assertTrue(any("covers part of the picture" in text for text in self.levels(result, "LOOK")), out)
        sheets = [f for f in os.listdir(self.tmp) if f.startswith("streak_look_")]
        self.assertEqual(sorted(sheets), ["streak_look_0-1.5s.jpg", "streak_look_1.75-3s.jpg", "streak_look_3.5-3.96s.jpg"],
                         "the look sheets hold a frame every half second plus the strongest moment of the crossing")

    def test_a_clean_clip_reports_no_crossing(self):
        code, out, result = self.check("alive.mp4", "--shot", "live")
        self.assertTrue(all(row["share_pct"] is not None and row["share_pct"] < 3 for row in result["crossing"]), out)

    def test_a_repainted_building_fails(self):
        code, out, result = self.check("repaint.mp4", "--first", self.p("alive_first.png"), "--shot", "live", *HOLDS)
        self.assertEqual(code, 1, out)
        verdicts = {thing["name"]: thing["verdict"] for thing in result["hold"]}
        self.assertEqual(verdicts, {"left": "holds", "mid": "changed or lost", "right": "holds"})
        self.assertTrue(any("'mid'" in text and "from 2 s" in text for text in self.levels(result, "FAIL")), out)

    def test_a_building_hidden_for_a_moment_asks_for_a_look(self):
        code, out, result = self.check("hidden.mp4", "--first", self.p("alive_first.png"), "--shot", "live", *HOLDS)
        self.assertEqual(code, 0, out)
        mid = next(thing for thing in result["hold"] if thing["name"] == "mid")
        self.assertEqual(mid["verdict"], "look at it")
        self.assertIn("found again", mid["note"])

    def test_a_clip_that_starts_on_another_picture_fails(self):
        code, out, result = self.check("alive.mp4", "--first", self.p("other_first.png"), "--shot", "film")
        self.assertEqual(code, 1, out)
        self.assertEqual(result["pins"]["first"]["verdict"], "no match")

    def test_a_live_shot_without_fixed_things_asks_for_a_look(self):
        code, out, result = self.check("alive.mp4", "--first", self.p("alive_first.png"), "--shot", "live")
        self.assertEqual(code, 0, out)
        self.assertTrue(any("--hold" in text for text in self.levels(result, "LOOK")), out)
        self.assertTrue(any("--look" in text for text in self.levels(result, "LOOK")), out)

    def test_without_pins_or_a_shot_nothing_is_judged(self):
        code, out, result = self.check("alive.mp4", "--shot", "film", "--samples", "4", "--sheet", self.p("film.jpg"),
                                       "--look", self.p("film_look"))
        self.assertEqual(code, 0, out)
        self.assertIn("nothing was judged", out)
        self.assertTrue(os.path.getsize(self.p("film.jpg")) > 10000)
        self.assertTrue(os.path.exists(self.p("film_look_0-1.5s.jpg")), out)
        self.assertNotIn("movement_profile", result)       # the cuts of a film would read as crossings and as life
        self.assertEqual(result["verdict"]["lines"], [], out)

    def test_a_fixed_thing_found_much_smaller_is_not_trusted(self):
        sys.path.insert(0, SCRIPTS)
        try:
            import clip_pictures
        finally:
            sys.path.remove(SCRIPTS)
        seen = [{"time_s": 1.0, "score": 0.9, "size": 0.9}, {"time_s": 2.0, "score": 0.8, "size": 0.4}]
        self.assertEqual(clip_pictures.hold_verdict(seen)[0], "look at it")
        self.assertEqual(clip_pictures.hold_verdict(seen[:1])[0], "holds")
        self.assertEqual(clip_pictures.hold_verdict([{"time_s": 1.0, "left_frame": True}])[0], "left the frame before it could be checked")

    def test_help_says_what_fails_and_bad_boxes_are_refused(self):
        code, out = run("check_clip.py", "--help")
        self.assertEqual(code, 0)
        self.assertIn("FAIL  a fixed thing given with --hold changed, was lost, or moved while the camera stood still", out)
        code, out = run("check_clip.py", self.p("alive.mp4"), "--shot", "live", "--hold", "tower=0.5,0.5,0.2")
        self.assertEqual(code, 2, out)
        code, out = run("check_clip.py", self.p("alive.mp4"))
        self.assertEqual(code, 2, "a clip must be declared live, still or film")


@unittest.skipUnless(READY, "needs ffmpeg, ffprobe, numpy and pillow")
class MotionProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ifv_cases_")
        cls.p = staticmethod(lambda name: os.path.join(cls.tmp, name))
        make_clip(cls.p("still.mp4"), seconds=3)
        make_clip(cls.p("alive.mp4"), seconds=3, alive=True)
        make_clip(cls.p("tall.mp4"), seconds=3, alive=True, portrait=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_still_under_a_zoom_reads_as_a_still_picture(self):
        code, out = run("motion_profile.py", self.p("still.mp4"))
        self.assertEqual(code, 0, out)
        self.assertIn("a still picture with a camera move", out)
        self.assertIn("crossing: nothing passes in front of the camera", out)

    def test_a_lively_scene_reads_as_alive_and_the_map_is_written(self):
        code, out = run("motion_profile.py", self.p("alive.mp4"), "--cuts", "1,2", "--map", self.p("map.jpg"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("alive, camera moving"), 3, out)
        self.assertTrue(os.path.getsize(self.p("map.jpg")) > 10000)

    def test_the_measuring_scripts_say_when_they_did_not_run(self):
        for script in ("motion_profile.py", "beat_grid.py"):
            code, out = run(script, self.p("no_such_file.mp4"))
            self.assertEqual(code, 2, out)
            self.assertIn("did not run", out)

    def test_a_portrait_clip_is_measured_over_its_whole_height(self):
        code, out = run("motion_profile.py", self.p("tall.mp4"))
        self.assertEqual(code, 0, out)
        self.assertIn("alive", out)
        sys.path.insert(0, SCRIPTS)
        try:
            import motion_profile
        finally:
            sys.path.remove(SCRIPTS)
        self.assertEqual(motion_profile.set_shape(720, 1280), (176, 320))
        self.assertEqual(motion_profile.set_shape(1280, 720), (320, 176))
        self.assertEqual(motion_profile.set_shape(748, 562), (320, 240))


@unittest.skipUnless(READY, "needs ffmpeg, ffprobe, numpy and pillow")
class EditTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ifv_cases_")
        cls.p = staticmethod(lambda name: os.path.join(cls.tmp, name))
        make_clip(cls.p("a.mp4"), seconds=2, alive=True).save(cls.p("still.png"))
        make_clip(cls.p("b.mp4"), seconds=2, seed=3)
        beat = np.zeros(48000 * 12, dtype=np.int16)                        # a click every half second: 120 BPM
        for start in range(0, len(beat), 24000):
            beat[start:start + 600] = (np.sin(np.arange(600) * 0.3) * 20000).astype(np.int16)
        with wave.open(cls.p("click.wav"), "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(48000), f.writeframes(beat.tobytes())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_join_keeps_both_clips_whole(self):
        code, out = run("assemble.py", "join", self.p("joined.mp4"), self.p("a.mp4"), self.p("b.mp4"))
        self.assertEqual(code, 0, out)
        self.assertAlmostEqual(duration(self.p("joined.mp4")), 4.0, delta=0.1)

    def test_edit_trims_adds_a_move_over_a_still_and_lays_music(self):
        plan = {"output": "film.mp4", "size": [W, H], "fps": FPS,
                "clips": [{"file": "a.mp4", "start": 0.5, "end": 2.0},
                          {"image": "still.png", "seconds": 1.5, "from": [0.2, 0.2, 0.8, 0.8], "to": [0, 0, 1, 1], "ease": "out"}],
                "clip_audio_gain_db": None, "music": {"file": "click.wav", "gain_db": -3}, "fade_out": 0.3}
        with open(self.p("plan.json"), "w", encoding="utf-8") as f:
            json.dump(plan, f)
        code, out = run("assemble.py", "edit", self.p("plan.json"))
        self.assertEqual(code, 0, out)
        self.assertIn("planned length 3.00 s from 2 clips", out)
        self.assertAlmostEqual(duration(self.p("film.mp4")), 3.0, delta=0.1)

    def test_edit_keeps_clip_sound_changes_speed_and_lays_a_title_over(self):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", self.p("a.mp4"), "-i", self.p("click.wav"), "-shortest", "-c:v", "copy",
                        "-c:a", "aac", self.p("a_sound.mp4")], check=True)
        Image.new("RGBA", (W, H), (255, 255, 255, 60)).save(self.p("title.png"))
        plan = {"output": "sound.mp4", "size": [W, H], "fps": FPS, "clip_audio_gain_db": -12,
                "clips": [{"file": "a_sound.mp4", "start": 0.0, "end": 2.0, "speed": 2.0}, {"file": "b.mp4", "start": 0.0, "end": 1.0}],
                "overlays": [{"file": "title.png", "start": 1.0, "end": 2.0}], "video_filter": "eq=contrast=1.05"}
        with open(self.p("sound.json"), "w", encoding="utf-8") as f:
            json.dump(plan, f)
        code, out = run("assemble.py", "edit", self.p("sound.json"))
        self.assertEqual(code, 0, out)
        self.assertIn("planned length 2.00 s from 2 clips", out)
        self.assertIn("audio yes", out)
        self.assertAlmostEqual(duration(self.p("sound.mp4")), 2.0, delta=0.1)

    def test_edit_refuses_a_trim_past_the_end_of_a_clip_and_leaves_nothing_behind(self):
        before = set(os.listdir(tempfile.gettempdir()))
        plan = {"output": "long.mp4", "size": [W, H], "clips": [{"file": "a.mp4", "start": 1.0, "end": 9.0}]}
        with open(self.p("long.json"), "w", encoding="utf-8") as f:
            json.dump(plan, f)
        code, out = run("assemble.py", "edit", self.p("long.json"))
        self.assertEqual(code, 2, out)
        self.assertIn("do not fit", out)
        self.assertFalse(os.path.exists(self.p("long.mp4")))
        self.assertEqual({d for d in set(os.listdir(tempfile.gettempdir())) - before if d.startswith("assemble_")}, set())

    def test_join_says_when_the_clips_do_not_share_one_format_and_help_is_not_an_error(self):
        make_clip(self.p("tall.mp4"), seconds=1, portrait=True)
        code, out = run("assemble.py", "join", self.p("mixed.mp4"), self.p("a.mp4"), self.p("tall.mp4"))
        self.assertNotEqual(code, 0, out)
        code, out = run("assemble.py", "--help")
        self.assertEqual(code, 0)
        self.assertIn("A plan is trusted like code", out)

    def test_join_refuses_a_clip_name_that_would_add_a_line_to_its_list(self):
        code, out = run("assemble.py", "join", self.p("broken.mp4"), self.p("a.mp4"), self.p("b.mp4\nfile '/etc/hostname'"))
        self.assertEqual(code, 2, out)
        self.assertIn("line break", out)
        self.assertFalse(os.path.exists(self.p("broken.mp4")))

    def test_beat_grid_refuses_a_track_too_short_to_hold_a_beat(self):
        with wave.open(self.p("blip.wav"), "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(48000), f.writeframes(b"\x00\x00" * 24000)
        code, out = run("beat_grid.py", self.p("blip.wav"))
        self.assertEqual(code, 2, out)

    def test_edit_refuses_a_box_of_the_wrong_shape(self):
        plan = {"output": "bad.mp4", "size": [W, H], "clips": [{"image": "still.png", "seconds": 1, "from": [0, 0, 0.5, 1]}]}
        with open(self.p("bad.json"), "w", encoding="utf-8") as f:
            json.dump(plan, f)
        code, out = run("assemble.py", "edit", self.p("bad.json"))
        self.assertNotEqual(code, 0)
        self.assertIn("shape", out)

    def test_beat_grid_finds_120_beats_a_minute(self):
        code, out = run("beat_grid.py", self.p("click.wav"), "--every", "4", "--until", "10", "--json", both=False)
        self.assertEqual(code, 0, out)
        found = json.loads(out.strip().splitlines()[-1])
        self.assertAlmostEqual(found["tempo_bpm"], 120, delta=3)
        self.assertGreaterEqual(len(found["cuts_s"]), 4)
        self.assertTrue(all(abs(b - a - 2.0) < 0.1 for a, b in zip(found["cuts_s"], found["cuts_s"][1:])), found["cuts_s"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
