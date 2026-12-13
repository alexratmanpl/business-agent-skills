#!/usr/bin/env python3
"""Cases for scripts/check_frame.py.

    python3 -I skills/media/real-photo-frames/evals/test_check_frame.py

Each case paints a stand-in for a photo (a skyline over a river), changes it the way an image model might, and
runs the checker on the pair. The pictures are synthetic: they show that each job passes the change it allows
and catches the one it does not. The limits the script uses were set on real frames, and
references/verification.md says which.

The cases need numpy and pillow and are skipped without them. The checksum case needs nothing.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, "scripts")

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    READY = True
except ImportError:
    READY = False


def city(seed=7, w=1280, h=720):
    """A stand-in for a photo of a city: sky, a skyline of buildings with windows, a river."""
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


def sky_over(img, box):
    """Paint the sky's own gradient over a box given in shares: whatever stood there is gone."""
    out, (w, h) = img.copy(), img.size
    d = ImageDraw.Draw(out)
    for y in range(int(box[1] * h), int(box[3] * h)):
        d.line([(int(box[0] * w), y), (int(box[2] * w), y)], fill=(int(120 + 80 * y / h), int(150 + 50 * y / h), int(200 - 60 * y / h)))
    return out


def relit(img):
    """Golden hour by arithmetic: darker, warmer, more contrast. No shape moves."""
    a = np.asarray(ImageEnhance.Contrast(img).enhance(1.15)).astype(np.float32)
    return Image.fromarray((a * np.array([1.05, 0.85, 0.62]) * 0.9).clip(0, 255).astype(np.uint8))


@unittest.skipUnless(READY, "needs numpy and pillow")
class CheckFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="rpf_cases_")
        cls.p = staticmethod(lambda name: os.path.join(cls.tmp, name))
        real = city()
        w, h = real.size
        real.save(cls.p("real.png"))
        city(seed=99).save(cls.p("other.png"))
        relit(real).save(cls.p("relit.jpg"), quality=92)
        relit(real.crop((int(w * 0.03), int(h * 0.03), w, h)).resize((w, h), Image.LANCZOS)).save(cls.p("reframed.jpg"), quality=92)
        cleaned = real.copy()                                             # one thing removed: sky painted over a tower top
        ImageDraw.Draw(cleaned).rectangle([int(w * 0.44), int(h * 0.18), int(w * 0.56), int(h * 0.30)], fill=(150, 170, 180))
        cleaned.save(cls.p("cleaned.jpg"), quality=95)
        relit(sky_over(real, (0.44, 0.15, 0.50, 0.50))).save(cls.p("relit_part_gone.jpg"), quality=92)    # part of a building removed
        relit(sky_over(real, (0.30, 0.05, 0.62, 0.62))).save(cls.p("relit_block_gone.jpg"), quality=92)   # a third of the skyline removed
        swapped = real.copy()                                             # the left third is another place
        swapped.paste(city(seed=99).crop((0, 0, w // 3, h)), (0, 0))
        relit(swapped).save(cls.p("relit_third_swapped.jpg"), quality=92)
        sky_over(cleaned, (0.74, 0.15, 0.84, 0.55)).save(cls.p("cleaned_and_more.jpg"), quality=95)       # a clean-up that also took a tower elsewhere
        wide = Image.new("RGB", (int(w * 4 / 3), h), (90, 120, 150))      # the photo in the middle of a wider canvas
        wide.paste(real, (int(w / 6), 0))
        wide.save(cls.p("wide.jpg"), quality=95)
        for q in (80, 90):                                                # the same two pictures as a tool's previews
            real.resize((1000, 563), Image.LANCZOS).save(cls.p(f"real_preview_q{q}.jpg"), quality=q)
            wide.resize((1000, 422), Image.LANCZOS).save(cls.p(f"wide_preview_q{q}.jpg"), quality=q)
        redrawn = wide.copy()                                             # an extend in which the model painted the photo again
        redrawn.paste(real.filter(ImageFilter.GaussianBlur(3)), (int(w / 6), 0))
        redrawn.save(cls.p("wide_redrawn.jpg"), quality=95)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def check(self, *args):
        done = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "check_frame.py"), *args, "--json"],
                              capture_output=True, text=True)
        self.assertIn(done.returncode, (0, 1), done.stdout + done.stderr)
        return done.returncode, done.stdout, json.loads(done.stdout.strip().splitlines()[-1])

    def test_the_same_picture_passes(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("real.png"))
        self.assertEqual((code, res["verdict"], res["reframed"]), (0, "pass", False), out)

    def test_a_relit_frame_passes_and_keeps_its_framing(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("relit.jpg"), "--sheet", self.p("sheet.jpg"))
        self.assertEqual((code, res["verdict"], res["reframed"]), (0, "pass", False), out)
        self.assertGreater(abs(res["warmth_shift"]), 6, out)
        self.assertTrue(os.path.getsize(self.p("sheet.jpg")) > 10000)

    def test_a_relit_frame_that_was_zoomed_is_flagged(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("reframed.jpg"))
        self.assertEqual(code, 0, out)
        self.assertTrue(res["reframed"], out)
        self.assertEqual(res["verdict"], "look at it", out)
        self.assertIn("REFRAMED", out)

    def test_another_place_fails(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("other.png"))
        self.assertEqual((code, res["verdict"]), (1, "fail"), out)

    def test_a_relit_frame_with_part_of_a_building_gone_does_not_pass(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("relit_part_gone.jpg"))
        self.assertNotEqual(res["verdict"], "pass", out)
        self.assertGreater(res["changed_tiles_share"], 0, out)

    def test_a_relit_frame_with_a_third_of_the_skyline_gone_fails(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("relit_block_gone.jpg"))
        self.assertEqual((code, res["verdict"]), (1, "fail"), out)

    def test_a_relit_frame_whose_left_third_is_another_place_fails(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("relit_third_swapped.jpg"))
        self.assertEqual((code, res["verdict"]), (1, "fail"), out)

    def test_a_clean_up_that_also_removed_a_tower_elsewhere_does_not_pass(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("cleaned_and_more.jpg"), "--edit", "0.42,0.16,0.58,0.32")
        self.assertNotEqual(res["verdict"], "pass", out)

    def test_the_photo_is_not_put_back_into_a_frame_that_failed(self):
        code, out, res = self.check("contains", self.p("real.png"), self.p("other.png"), "--composite", self.p("never.png"))
        self.assertEqual((code, res["verdict"]), (1, "fail"), out)
        self.assertFalse(os.path.exists(self.p("never.png")), out)

    def test_a_missing_file_is_not_reported_as_a_failed_frame(self):
        done = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "check_frame.py"), "same", self.p("real.png"),
                               self.p("no_such_frame.jpg")], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn("did not run", done.stderr)

    def test_a_clean_up_passes_when_the_rest_is_a_copy(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("cleaned.jpg"), "--edit", "0.42,0.16,0.58,0.32")
        self.assertEqual((code, res["verdict"]), (0, "pass"), out)
        self.assertGreaterEqual(res["kept_area_ssim"], 0.9, out)

    def test_a_clean_up_that_redrew_the_frame_fails(self):
        code, out, res = self.check("same", self.p("real.png"), self.p("other.png"), "--edit", "0.42,0.16,0.58,0.32")
        self.assertEqual((code, res["verdict"]), (1, "fail"), out)

    def test_an_extended_frame_holds_the_photo_where_it_was_placed(self):
        code, out, res = self.check("contains", self.p("real.png"), self.p("wide.jpg"), "--expect", "0.125,0,0.875,1",
                                    "--composite", self.p("restored.png"))
        self.assertEqual((code, res["verdict"]), (0, "pass"), out)
        self.assertLessEqual(res["placement_error"], 0.012, out)
        self.assertAlmostEqual(res["new_picture_share"], 0.25, delta=0.02)
        with Image.open(self.p("restored.png")) as restored, Image.open(self.p("wide.jpg")) as wide:
            self.assertEqual(restored.size, wide.size)

    def test_an_honest_extend_checked_on_previews_is_not_failed_for_their_compression(self):
        # the photo area of a preview is smaller than the preview of the photo; enlarging it used to read as redrawing
        for q, allowed in ((90, ("pass",)), (80, ("pass", "look at it"))):
            code, out, res = self.check("contains", self.p(f"real_preview_q{q}.jpg"), self.p(f"wide_preview_q{q}.jpg"),
                                        "--expect", "0.125,0,0.875,1")
            self.assertEqual(code, 0, out)
            self.assertIn(res["verdict"], allowed, out)

    def test_an_extend_that_painted_the_photo_again_fails_at_full_size(self):
        code, out, res = self.check("contains", self.p("real.png"), self.p("wide_redrawn.jpg"), "--expect", "0.125,0,0.875,1")
        self.assertEqual((code, res["verdict"]), (1, "fail"), out)
        self.assertGreater(res["kept"]["redrawn_tiles_share"], 0.15, out)

    def test_landmarks_are_found_in_a_relit_frame_and_not_in_another_place(self):
        boxes = ["--region", "tower=0.40,0.20,0.60,0.62", "--region", "left=0.02,0.2,0.22,0.62"]
        code, out, res = self.check("anchor", self.p("real.png"), self.p("relit.jpg"), *boxes)
        self.assertEqual((code, res["verdict"]), (0, "pass"), out)
        code, out, res = self.check("anchor", self.p("real.png"), self.p("other.png"), *boxes)
        self.assertEqual((code, res["verdict"]), (1, "fail"), out)

    def test_a_box_that_is_not_four_shares_is_refused(self):
        done = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "check_frame.py"), "same", self.p("real.png"),
                               self.p("real.png"), "--edit", "0.5,0.5,0.2"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)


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


class Handoff(unittest.TestCase):
    """The two skills pass a frame order and a frame record between them, so both must describe the same tables."""

    def test_both_skills_carry_the_same_handoff_file(self):
        other = os.path.join(os.path.dirname(SKILL), "image-first-video", "references", "handoff.md")
        if not os.path.exists(other):
            self.skipTest("image-first-video is not installed next to this skill")
        with open(os.path.join(SKILL, "references", "handoff.md"), "rb") as mine, open(other, "rb") as theirs:
            self.assertEqual(mine.read(), theirs.read(), "references/handoff.md differs between the two skills")


if __name__ == "__main__":
    unittest.main(verbosity=2)
