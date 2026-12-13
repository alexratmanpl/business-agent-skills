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


def make_clip(path, seconds=4, zoom=0.03, alive=False, streak=None, repaint=None, hide=None, seed=7, portrait=False):
    """Write a clip and return its first frame.
    zoom: growth of the picture per second. alive: a tram a seventh of the frame wide crosses the lower middle and
    the river changes every frame. streak=(t0, t1): a broad bright band sweeps across the lens between those times.
    repaint=t: from that time the middle building is painted over. hide=(t0, t1): it is covered between those times.
    portrait: the same scene turned on its side, for a 9:16 clip."""
    base, rng = city(seed), np.random.default_rng(seed + 1)
    bw, bh = base.size
    ground, out = int(bh * 0.62), []
    for i in range(seconds * FPS):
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
        if repaint is not None and t >= repaint:
            d.rectangle([int(bw * 0.42), int(bh * 0.22), int(bw * 0.58), int(bh * 0.60)], fill=(30, 120, 60))
            for k in range(12):
                d.line([(int(bw * 0.42), int(bh * (0.24 + 0.03 * k))), (int(bw * 0.58), int(bh * (0.22 + 0.03 * k)))],
                       fill=(200, 230, 90), width=3)
        if hide and hide[0] <= t < hide[1]:
            d.rectangle([int(bw * 0.40), int(bh * 0.18), int(bw * 0.60), int(bh * 0.62)], fill=(128, 128, 128))
        s = 1 / (1 + zoom * t)
        cw, ch = bw * s, bh * s
        f = img.crop(((bw - cw) / 2, (bh - ch) / 2, (bw + cw) / 2, (bh + ch) / 2)).resize((W, H), Image.BILINEAR)
        if streak and streak[0] <= t < streak[1]:
            fa = np.asarray(f).astype(np.float32)
            across = np.arange(W)[None, :] + 0.6 * np.arange(H)[:, None]
            band = np.exp(-((across - (W + 0.6 * H) * (t - streak[0]) / (streak[1] - streak[0])) / 60.0) ** 2)[..., None]
            f = Image.fromarray((fa * (1 - 0.75 * band) + 235 * 0.75 * band).clip(0, 255).astype(np.uint8))
        out.append(f.transpose(Image.ROTATE_90) if portrait else f)
    encode(out, path, size=(H, W) if portrait else (W, H))
    return out[0]


def run(script, *args, both=True):
    """Run one bundled script in isolated mode. Returns (exit status, what it printed); both=False leaves out
    what it printed as errors, for a result that is read as JSON."""
    done = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)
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


@unittest.skipUnless(READY, "needs ffmpeg, ffprobe, numpy and pillow")
class ClipCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ifv_cases_")
        cls.p = staticmethod(lambda name: os.path.join(cls.tmp, name))
        make_clip(cls.p("still.mp4")).save(cls.p("still_first.png"))
        make_clip(cls.p("alive.mp4"), alive=True).save(cls.p("alive_first.png"))
        make_clip(cls.p("streak.mp4"), alive=True, streak=(1.5, 2.0))
        make_clip(cls.p("repaint.mp4"), alive=True, repaint=2.0)
        make_clip(cls.p("hidden.mp4"), alive=True, hide=(1.7, 2.3))
        make_clip(cls.p("other.mp4"), seed=99, seconds=1).save(cls.p("other_first.png"))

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
        code, out, result = self.check("alive.mp4", "--first", self.p("alive_first.png"), "--shot", "live", *HOLDS)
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
        code, out, result = self.check("alive.mp4", "--first", self.p("other_first.png"))
        self.assertEqual(code, 1, out)
        self.assertEqual(result["pins"]["first"]["verdict"], "no match")

    def test_a_live_shot_without_fixed_things_asks_for_a_look(self):
        code, out, result = self.check("alive.mp4", "--first", self.p("alive_first.png"), "--shot", "live")
        self.assertEqual(code, 0, out)
        self.assertTrue(any("--hold" in text for text in self.levels(result, "LOOK")), out)

    def test_without_pins_or_a_shot_nothing_is_judged(self):
        code, out, result = self.check("alive.mp4", "--samples", "4", "--sheet", self.p("film.jpg"))
        self.assertEqual(code, 0, out)
        self.assertIn("nothing was judged", out)
        self.assertTrue(os.path.getsize(self.p("film.jpg")) > 10000)

    def test_a_fixed_thing_found_much_smaller_is_not_trusted(self):
        sys.path.insert(0, SCRIPTS)
        try:
            import check_clip
        finally:
            sys.path.remove(SCRIPTS)
        seen = [{"time_s": 1.0, "score": 0.9, "size": 0.9}, {"time_s": 2.0, "score": 0.8, "size": 0.4}]
        self.assertEqual(check_clip.hold_verdict(seen)[0], "look at it")
        self.assertEqual(check_clip.hold_verdict(seen[:1])[0], "holds")
        self.assertEqual(check_clip.hold_verdict([{"time_s": 1.0, "left_frame": True}])[0], "left the frame before it could be checked")

    def test_help_says_what_fails_and_bad_boxes_are_refused(self):
        code, out = run("check_clip.py", "--help")
        self.assertEqual(code, 0)
        self.assertIn("FAIL  a fixed thing given with --hold changed or was lost", out)
        code, out = run("check_clip.py", self.p("alive.mp4"), "--hold", "tower=0.5,0.5,0.2")
        self.assertEqual(code, 2, out)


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
