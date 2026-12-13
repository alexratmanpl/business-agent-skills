# Checking frames against their photos

"Real" is a claim, so check it: first the photo, then every frame made from it. Report what you checked in plain words. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made. Source codes like [S22] point to `facts.md`.

Contents: [1 Photos](#1-photos) · [2 Frames](#2-frames-made-by-an-image-model) · [3 Quick check or full-size check](#3-quick-check-or-full-size-check) · [4 Look at it yourself](#4-look-at-it-yourself) · [5 Pass, redo or fall back](#5-pass-redo-or-fall-back) · [6 What to say in the report](#6-what-to-say-in-the-report)

## 1. Photos

For each photo record: page link, author, date taken or uploaded, licence, where it was taken, and how you know (description, coordinates, camera data, use in an encyclopedia article, or your own comparison with the reference set). If a photo's stated place does not fit what it shows, do not use it for a tier A or B frame. `sourcing.md` has the three checks every candidate goes through.

Keep a credits line per photo. Some licences ask for attribution and for adaptations to carry the same licence; say so in the report and leave the legal judgment to the user.

## 2. Frames made by an image model

Check every generated frame against the photo it came from before it is used. Use the job that matches how the frame was made:

```bash
# relight, grade, upscale: the whole frame may change colour, no shape may move
python3 scripts/check_frame.py same real.png relit.jpg --sheet check.jpg

# clean-up or any local edit: give the box where the change was asked for
python3 scripts/check_frame.py same real.png cleaned.jpg --edit 0.57,0.55,0.83,0.87 --sheet check.jpg

# extend: the whole photo should sit inside the wider frame, untouched
python3 scripts/check_frame.py contains photo.jpg wide.jpg --expect 0.125,0,0.875,1 --sheet check.jpg

# new view: name each landmark by its box in the real frame
python3 scripts/check_frame.py anchor real.png newview.jpg --region tower=0.55,0.36,0.86,0.56 --sheet check.jpg
```

Boxes are left, top, right, bottom as shares of the picture, so `0.57,0.55,0.83,0.87` is a box from 57% to 83% across and 55% to 87% down. Read them off a preview by eye; rough boxes are fine, because the script searches around them. Make a landmark box a little larger than the landmark, with some of its outline against the sky in it. `real.png` is the real frame at the same shape as the generated one (the crop that went into the model), not the uncropped photo; for `contains` it is the photo that was placed on the canvas. Add `--json` for machine-readable output.

| Line in the output | Meaning | Reading it |
|---|---|---|
| outline match | Do edges and silhouettes sit in the same places? It holds across a change of light | 0.80 and above passes; 0.60 to 0.80, look at it; below that the picture changed |
| zoom, moved, REFRAMED | Did the model scale or shift the picture? | More than about 1% is flagged. A reframed frame jumps when a video is pinned between it and the real one |
| light: brightness, warmth | How far the look moved, on a 0 to 255 scale | Near 0 for a clean-up; large for a relight |
| changed tiles | Share of the frame whose outlines no longer agree | 0% for a relight. For a clean-up, about the size of the patch |
| outside the edit box: SSIM, redrawn tiles | Is the rest of the frame still a copy of the photo? | SSIM 0.80 and above passes. "Redrawn" counts tiles that are no longer a copy |
| photo found inside the frame | Extend: where the photo sits and how exactly it was kept | An edge error under about 1% and SSIM above 0.80 pass |
| picture match and outline match per landmark | New view: is the landmark still there, at what size, moved how far? | 0.75 and above passes when the two searches agree on the place |
| redrawn, clearly different | New view: how much of the frame is no longer the real photo | Report this share. It is the part that needs a real reference of its own, or a label |

The script ends with exit status 1 when the verdict is `fail`, 0 for `pass` and `look at it`, and 2 when it did not run (a file that cannot be read): then nothing was judged. A `look at it` is settled on the side-by-side sheet (section 4).

The frame-wide scores are averages, and an average hides a local change: a relit frame with one tower removed still scored 0.94 on its outlines. So the tiles decide as well. Any tile whose outlines changed makes the verdict `look at it`, with the place printed and red on the sheet, and more than 3% of them make it `fail`; where the frame had to stay a copy (outside an edit box, inside an extended frame), more than 3% of redrawn tiles is a `look at it` and more than 15% a `fail`. A changed tile can be a new shadow as well as a missing tower, which is why it asks for your eyes. A thing a few pixels wide, such as a spire or a mast, changes too little of a tile to be counted, and so does a plain shape with no outlines inside it: an added spire 8 pixels wide passed on a painted test scene. Section 4 is not optional. For a relight SSIM is printed and not judged: it falls whenever the light changes.

What the thresholds rest on: four frames and their controls, measured at full size on 12 December 2026. [S22]

| Case | Outline match | SSIM | Verdict |
|---|---|---|---|
| Relit frame against its photo | 0.93 | 0.84 | pass |
| Clean-up against its photo, outside the edit box | 1.00 | 0.998 | pass |
| Extend: the photo area inside the wider frame | 1.00 | 0.997 | pass |
| The same picture twice | 1.00 | 1.00 | pass |
| The same picture zoomed 3% and shifted 2% | 0.92 after re-aligning | 0.93 | flagged as reframed |
| A new view held to the same-view rule | 0.53 | 0.70 | fail, as it should |
| Two unrelated pictures | -0.02 | 0.10 | fail |
| A painted test scene, relit, with part of one building removed | 0.98 | 0.95 | look at it: 0.6% of the tiles changed |
| The same scene with a third of its skyline removed, or its left third replaced by another place | | | fail: more than 3% of the tiles changed |
| Landmarks in the new view | 0.97 to 1.00, searches agree | | pass |
| Landmarks in the relit frame | 0.95 to 0.97, searches agree | | pass |
| A landmark looked for in unrelated frames | picture search up to 0.77, outline search 0.33 to 0.46, places disagree | | fail |

Two cautions. These are one take per job on one model, with one more relight on another place (outline match 0.99) [S26], so treat the thresholds as provisional and trust your eyes over a borderline number. And the last row is why a landmark verdict needs both searches: the picture search alone scored 0.77 on unrelated frames by settling on a small smooth patch.

## 3. Quick check or full-size check

The script compares pictures at 960 pixels across, or at the narrowest of them when that is less, so it does not need the full-size files to give a verdict.

- **Quick check:** run it on the preview images your tools return (about 1,000 pixels wide, compressed). It costs nothing and runs wherever Python does.
- **Full-size check:** run it on the original files, usually inside the provider's own workspace. Do this when a number lands near a threshold, when the frame will be shown large, and before restoring a real photo into an extended frame (`--composite`, which needs the full-size files).

The same four frames measured both ways gave the same verdicts, on 12 December and again with the final script on 13 December: [S23]

| Frame | Full size | Preview |
|---|---|---|
| Relight | outline 0.932, SSIM 0.843 | outline 0.926, SSIM 0.814 |
| Clean-up, outside the box | outline 1.000, SSIM 0.998, redrawn 0% | outline 0.991, SSIM 0.971, redrawn 0% |
| Extend, the photo area | match 1.000, SSIM 0.997 | match 0.998, SSIM 0.954, redrawn 0% |
| New view, one landmark | 0.996 and 0.983; 52% redrawn | 0.995 and 0.979; 54% redrawn |

Compression lowers SSIM by about 0.03 to 0.05 on previews and leaves the outline match almost unchanged. Say in the frame record which kind of check each number came from.

An extend is the weak case for previews. The photo area inside the preview of a wide frame is smaller than the preview of the photo (750 pixels against 1,000), and on a sharp picture that was compressed hard, tiles kept exactly can read as redrawn: 36% on a painted test scene saved at JPEG quality 80, none at quality 90, none on the real pair above. Below 960 pixels the script therefore lets redrawn tiles ask for a look and never fail the frame, and prints a note. Settle such a look with the full-size check, not with another paid take.

## 4. Look at it yourself

Numbers miss things. Open the side-by-side sheet (`--sheet`) and go through this list:

- Each identity anchor, one by one: outline, position, count.
- Lettering and signs still say the same thing.
- Nobody was added, and nobody's face or clothes changed.
- Light comes from one direction across the frame, and from the same direction as in the partner frame of the shot.
- In an extend, the new edges do not repeat the subject or grow a second one.
- In a new view, look hardest at the part the tool reports as clearly different. That part is invented unless a reference shows it.
- No hairline at a frame edge.

## 5. Pass, redo or fall back

- **Pass:** the numbers pass and the list above holds. Record the result.
- **Redo once:** a failed check with an obvious cause (see "What goes wrong" in `frame-jobs.md`). Change the prompt, make one more take, check again. Each take costs money, so say so before a second one if the user set a budget.
- **Fall back:** if the second take also fails, use a lighter job (a crop instead of a relight, a relight instead of a new view) and tell the user what they are getting instead.

Do not hand on a doubtful frame. A video model cannot repair a wrong frame, and it costs far more per try.

## 6. What to say in the report

| Frame | Honest wording |
|---|---|
| Crop | "A real photo, cropped." |
| Relit | "A real photo, relit by AI. Shapes and framing measured against the original." |
| Cleaned up | "A real photo with [what] removed by AI. The rest of the frame is unchanged." |
| Extended | "A real photo in the centre; the edges were generated to widen the frame." |
| New view | "Based on a real photo. The landmarks were checked against it; about [share] of the frame is generated." |
| Generated | "Generated; not a depiction of the real place." |

Add the credit line each licence asks for, what the frames cost, and anything you could not verify.
