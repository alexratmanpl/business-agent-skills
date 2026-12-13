# Checking clips

"Real" is a claim and so is "alive", so check both. Realness is checked at three points: the photos, the frames, the clips. The first two are done by the real-photo-frames skill and arrive in its frame record; this file covers what you check on arrival, the clips, and the wording of the report. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made. Source codes like [S4] point to `facts.md`.

Contents: [1 Frames, on arrival](#1-frames-on-arrival) · [2 The clip check](#2-the-clip-check) · [3 Did it start on the frame?](#3-did-it-start-on-the-frame) · [4 Is the place still the place?](#4-is-the-place-still-the-place) · [5 Is it alive?](#5-is-it-alive) · [6 Does anything cross the picture?](#6-does-anything-cross-the-picture) · [7 Look at it](#7-look-at-it) · [8 Keep, trim or redo](#8-keep-trim-or-redo) · [9 The report](#9-what-to-say-in-the-report) · [10 Publishing](#10-publishing)

## 1. Frames, on arrival

Before a frame is wired into a paid clip, read its row in the frame record:

- Every generated frame has a check result, and it passed. A frame without a check is not ready.
- A first frame for a live shot shows what the beat sheet says is alive, near and large enough to see, and has something close to the camera to travel past.
- A relit frame for a locked-camera shot says "not reframed". Even a 1% zoom between two pins shows as drift.
- A new view states how much of it is generated. Decide whether that part may be on screen, and for how long.
- The two frames of a shot pinned at both ends agree with each other: same shape and size, same layout, the same light direction unless light is the change, the same horizon. [S4] [S5]
- The photo behind each frame has a source, an author and a licence.

If you made tier A crops yourself because the frames skill was not available, record the photo, its source and licence, and how you know where it was taken.

## 2. The clip check

One command per clip answers four questions and ends in one verdict:

```bash
# a live shot: first frame pinned, three to six fixed things boxed, half-second sheets to look through
python3 scripts/check_clip.py shot1.mp4 --shot live --first s1_first.png --sheet s1_check.jpg --look s1_look \
        --hold palace=0.29,0.06,0.40,0.23 --hold hotel=0.30,0.29,0.46,0.47 --hold left_wing=0.15,0.36,0.31,0.72

# a still move cut from one photo: both ends pinned, every sampled frame matched to the photo
python3 scripts/check_clip.py shot2.mp4 --shot still --first s2_first.png --last s2_last.png \
        --source photo.jpg --region 0.33,0,0.886,1 --sheet s2_check.jpg
```

`--shot` is required. A reveal or a move between two viewpoints is a live shot with a last frame: give it `--shot live` and `--last`. A finished film takes `--shot film`, which writes frames to look at and judges nothing about movement.

| Verdict | Exit status | Meaning |
|---|---|---|
| `PASS` | 0 | Nothing measured speaks against the clip. Look through the sheets all the same |
| `LOOK` | 0 | Nothing failed, and one or more lines need your eyes. Each LOOK line says what to look at |
| `FAIL` | 1 | A pin did not hold, a fixed thing changed or was lost, or a live shot has no life. Trim or redo |
| none | 2 | The check did not run: a file that cannot be read, a wrong argument. Nothing was judged, so nothing is redone on its account |

`--help` lists every rule. The script measures; it cannot see. A LOOK line is a question it puts to you, and the half-second sheets are there because some defects have no number at all.

Sections 3 to 6 explain the lines of its output. `scripts/motion_profile.py` prints the movement lines on their own, for a finished film (`--cuts`) or for a clip whose move you want to copy; it measures and never fails anything.

## 3. Did it start on the frame?

| Line | Meaning | Reading it |
|---|---|---|
| first / last frame vs the image you wired | Did the model honour the pins? | SSIM above about 0.80 is a match; between 0.55 and 0.80 is a LOOK; below, the clip fails |
| picture change over time | How far the picture moves from its first frame | A sudden drop on a locked shot means the camera drifted. On a live shot it falls quickly and means little |
| best photo crop (with `--source`) | Is each sampled frame a plain crop of the real photo? | Correlation above about 0.98 means yes. Unrelated pictures score below 0.5 |

`--region` is the part of the source photo, as left, top, right, bottom shares, that the widest frame of the shot covers. The crop test only applies to still moves cut from one photo. It will rightly say "no match" for a live shot once things move, and for tier B frames.

The thresholds assume a clip of 480p or more. A 360p draft scored 0.65 on both pins while following them by eye, because soft detail lowers the score; the script prints a note for small clips. Judge those on the contact sheet.

If a clip was pinned to a tier B frame, the crop test does not apply to it. Check the clip against its pins, and rely on the frame's own check in the frame record for the link back to the real photo.

## 4. Is the place still the place?

A live shot has no last frame to compare with, so follow the things that must not change. Give `--hold` once per fixed thing: a name and its box on the first frame, as left, top, right, bottom shares. Box three to six things spread over the picture: buildings, towers, peaks, bridge piers, a shoreline. Prefer things with a clear outline that stay in view for the whole shot, and leave out sky, water, trees and anything that is meant to move. The script cuts each box from the image you wired as first frame (or from the clip's first frame) and looks for it again every second, at any size and position.

| Verdict | Meaning | What to do |
|---|---|---|
| holds | Found at every second with a match of 0.75 or more | Nothing |
| look at it | The match fell to between 0.60 and 0.75; or the thing was not found at one moment and came back; or it was found at under half its size; or, under a moving camera, it jumped further than the move and its own lead explain | Look at the contact sheet at that second. A near building that the camera approaches changes its angle and scores lower while staying the same building, and passes faster than far ones. A thing that vanished and came back was hidden, often by whatever section 6 points at. A thing that shrank that far is usually a false match |
| changed or lost | Below 0.60 and not found again, or found away from its place while the camera stood still: the clip fails | Treat it as redrawn until your eyes say otherwise. Trim the clip before that second or redo it |
| out of the picture | The camera move has carried most of it past the edge | Not counted. Box something nearer the middle if too many leave; when none is followed to the end, the check says so as a LOOK |

How the script knows where a thing should be: it follows the middle of the first frame as well, and where that goes is the camera move (when the middle is not found well, the boxed things that were found stand in for it). A thing that the move has not carried out and that is not found counts as lost, at the edge as well as in the middle: that catches a building the model replaced with sky after the camera had stopped. A thing that is found, but not in its place, is judged by what the camera did. Under a still camera nothing can have moved it, so it counts as lost: a building drawn again half a width nearer the edge. Under a moving camera a near thing rightly runs ahead of far ones, and one picture does not tell depth. Once the script has seen how far a thing leads the move, a jump that neither explains asks for a look, and never fails the clip. For the same reason a thing that goes missing before the script has seen it under the moving camera is not called lost when a near thing's pace (six times the move) would have carried it out. It is reported as not checked, a LOOK, whatever was seen of it while the camera stood still. A thing that is sliding out of the picture is scored on the part of it still in view.

A thing with a thin shape (a pylon, a mast, a crane) cannot be followed: its box holds more background than thing. Box the solid things around it.

What we have seen. In a 4-second forward glide over a city square, five of six buildings scored between 0.83 and 0.98 at every second against the real photo; the sixth, the one nearest the camera, fell from 0.90 to 0.71 while it grew by 16%, and was the same building by eye. In an 8-second flight toward a skyline the towers were lost after 2.5 seconds: the model had replaced them. In a 4-second flight that ended earlier, the same towers held to the end at 0.94. In synthetic tests a building that was painted over fell below 0.60 at the next second, one whose windows were blurred away fell to 0.69 and then to 0.43, one that was covered for half a second came back at 0.97, and a still skyline under a push-in stayed at 0.83 or above. The limits are provisional: three real clips and a handful of synthetic ones. Those real clips were measured before things at the edge were scored on their visible part; a thing fully in view scores as it did. [S29] [S31]

How far to trust the verdicts, from synthetic clips with six things boxed in each [S33]:

| What happened to a boxed thing | What the check said |
|---|---|
| Replaced after 2 seconds by sky, by paint or by another building (162 clips; 162 more with that thing followed alone) | "changed or lost" in every one |
| Drawn again half a box nearer the edge, under a still camera | "changed or lost" |
| Replaced after a fast push-in had stopped (32 clips), or with two neighbours as an invented skyline (12 clips) | "changed or lost" in all 32; all 12 clips failed |
| A third of its box replaced (27 clips) | "changed or lost" in 6, "look at it" in 20, "holds" in 1 |
| A fifth of its box replaced (27 clips) | "look at it" in 11, "holds" in 16 |
| A seventh of its box replaced (27 clips) | "look at it" in 2, "holds" in 25 |
| Its detail blurred away (12 clips) | "changed or lost" in 8, "look at it" in 3, "holds" in 1 |
| Nothing, while another thing in the clip was replaced (729 things) | "holds" for 712, "look at it" for 17, lost for none |
| Nothing, in a clean clip (54 things in 9 clips, and 54 followed alone) | "holds" for all 108 |
| Nothing, in a clip with depth: near buildings pass five times as fast as far ones | "holds", or "out of the picture" once they had passed |
| Replaced just as a camera that had stood still began to push in | "look at it": not found, and not checked |
| Nothing, under a push-in that also rolls one degree a second | two of three "changed or lost" after 4 seconds, their scores sliding from 0.89 to 0.54 |

So a change that covers less than about a third of a box can pass, and so can a soft copy: box the thing itself, tightly, and go through the sheets. A jump under a moving camera is only ever a LOOK, so a building drawn again nearer the edge during a zoom is yours to catch on the sheet. And the search knows a zoom and a slide, not a turn: under a camera that rolls or orbits by a few degrees, an untouched building's score slides down until it reads as lost. When several things decline together and smoothly, look before you pay for another clip.

This check follows shapes. It does not notice a small invented detail on a building that otherwise matches, and it says nothing about the things that move. Those are the model's own in every live shot.

## 5. Is it alive?

The script finds the camera move between frames a quarter of a second apart (a slide plus a zoom), takes it out, and reports what still moves.

| In the movement line | Meaning | For reference |
|---|---|---|
| travel | How fast the picture slides, in % of the frame width per second | 1 in the clip our viewer liked; 3 to 8 in a street walk and a pan |
| zoom | How fast the picture grows (+) or shrinks (−), in % per second | +5 felt like gliding through a city; +2 felt like a slow zoom |
| moves on its own | Share of the textured picture that moves differently from the camera: people, vehicles, water, and near things passing faster than far ones | 23% in the clip our viewer liked; 21% in a street walk; 0% in every still move |
| reads as | The verdict in words | "alive" from 12%, "a little life" from 3%, otherwise "a still picture", with or without a camera move |
| by second | The same share for each second | Shows where the life is, and where to trim |

With `--shot live`, under 3% fails the clip and 3% to 12% is a LOOK. With `--shot still`, 12% or more is a LOOK: both pins show one instant, so whatever moves was invented.

`motion_profile.py --map motion.jpg` writes four moments of a clip with the moving blocks tinted red. It shows whether the life is where you planned it, and it exposes a wrong reading at once. Its first line also gives colour saturation and contrast: the clip our viewer liked had saturation 26, our midday city and street clips 12 to 16.

How to read the result:

- A live shot should read "alive" for most of its length.
- "A still picture with a camera move" on a shot that was meant to be alive points at the frame or at the prompt. The frame: nothing in it was near or large enough to move. The prompt: it pinned the layout of a shot that should travel (`models.md`, "Wording rules").
- The picture is looked at in blocks of a twentieth of the frame's long side. Things much smaller than a block do not count, however busily they move. That is deliberate: a viewer does not feel them either. A portrait clip is measured over its whole height.
- The number does not know whether the motion is beautiful or believable. A warping building moves too. That is what the fixed-things check and your eyes are for.

The limits of 3% and 12% come from about fifteen clips of three projects and fifteen synthetic controls (stills, zooms, slides and light changes all scored 0; a moving patch scored its true share). Treat them as a first calibration. [S29] [S31]

## 6. Does anything cross the picture?

A model can draw things that the frame does not hold: a blurred cable sweeping across the lens, a propeller in a corner, a bird that is gone a moment later. One such moment is enough for a viewer to stop believing the clip.

The crossing line compares every quarter second with the picture half a second earlier and half a second later, both lined up with the camera move. A block that differs from both in the same direction was covered for under a second. From 3% of the picture, the moment is named as a LOOK, and `--look` adds its strongest frame to the sheets with the covered blocks outlined in red.

| What it said | On which clip |
|---|---|
| Nothing, 0% at every moment | A clean 4-second draft of a flight beside a bridge, and a 4-second glide over a city square |
| 4% in the first half second, then nothing | The clip our viewer liked: a bridge and a tram pass under the camera at the start |
| 6% to 10% from 1.5 to 2.25 s | A 4-second dive along a bridge: blurred streaks swept across the lens where the camera flew through the cables. The viewer called the clip "immediately not real" |
| 4% to 9% from 2.75 to 3.25 s, in the same clip | The real pylon of the bridge passing the camera |

The last two rows are the limit of this check: **it cannot tell a thing the photo shows from a thing the model invented.** It also fires on anything that moves fast through the scene, it misses things much thinner than a block, and it does not see a thing that stays in one place for the whole clip, such as a propeller in a corner. Where it cannot line pictures up (a whip-pan, the first and last half second, a clip of about a second) it measures nothing: that is a LOOK line of its own, and `--look` adds those moments to the sheets. So the rule is not in the script:

**Anything in the clip that the first frame does not show fails the shot.** Open every half-second sheet. For each moment the crossing line names, and for anything else that catches your eye, find the thing in the first frame. If you can point to it there and it still looks like itself as it passes, it is the place: a pylon, a mast, a tram. If it is a smear, a streak, or a shape you cannot point to, the shot fails, however good the rest looks. [S31] [S32]

## 7. Look at it

Numbers miss things. Go through the half-second sheets and the contact sheet with this list, adapted from published first/last-frame checklists [S4] [S5]:

- The first frame matches the intended composition.
- Nothing appears that the first frame does not show: streaks or cables across the lens, parts of an aircraft at the edges, extra buildings, towers, bridges.
- Buildings and landmarks keep their identity all the way through, including the middle of the clip.
- What moves does so believably: people walk, vehicles follow the road, water flows one way.
- The main action has time to finish.
- The camera has one clear direction, with no unexplained correction.
- On a shot pinned at both ends, the final state is readable before the clip ends, and arrives naturally instead of snapping in.
- Lettering, logos, hands, faces and straight edges stay stable.
- The light changes only where it was meant to.

If a tool shrinks a sheet until you cannot judge it, look at the sheets one at a time; the half-second sheets hold four frames each for that reason.

## 8. Keep, trim or redo

- **Keep** when the check passes, every LOOK line is settled in the clip's favour, and the list above holds.
- **Trim** when the clip is good up to a point. Note the second where a fixed thing changes, something crosses, the subject leaves or the life stops, and use only the part before it. Run the check again on the trimmed clip.
- **Redo** when the pins did not hold, a fixed thing changed early, something invented crossed the picture, or the shot is not alive. Change one thing before paying again:
  - not alive: the frame (nearer, larger moving things, a near plane, better light), or a prompt that asked for two things at once;
  - something crossed the picture: the wording (a noun in the prompt that the model drew) or the camera path (away from thin things near the lens);
  - an invented place late in the clip: a shorter move that ends inside what the photo shows (`plan.md`);
  - a shot that warps: a simpler move, a shorter action, or a last frame. [S4] [S5]

Never present a clip as working while a FAIL stands or a LOOK line is unjudged. Say what failed and what you will change.

## 9. What to say in the report

| Shot type | Honest wording |
|---|---|
| Tier A still move, both ends pinned, crop test passed | "Real from first to last frame: each checked frame matches a crop of the photo." |
| Tier A live shot, fixed things held, nothing foreign in the sheets | "Starts on a real photo. The buildings we followed stayed the photo's throughout; the people and traffic that move are generated." |
| Tier A live shot, not checked or not held | "Starts on a real photo; the motion after it is the model's." |
| Tier B, relit | "A real photo, relit by AI. Shapes and framing measured against the original." |
| Tier B, cleaned up | "A real photo with [what] removed by AI. The rest of the frame is unchanged." |
| Tier B, extended | "A real photo in the centre; the edges were generated to widen the frame." |
| Tier B, new view | "Based on a real photo. The landmarks were checked against it; about [share] of the frame is generated." |
| Tier C | "Generated; not a depiction of the real place." |

Give the movement as well, in one line per shot: "alive, about a fifth of the picture moving" or "a still picture with a slow zoom". Where nothing could be measured, say that the clip was judged by eye only.

## 10. Publishing

YouTube asks creators to disclose realistic content that was generated or meaningfully altered with AI, and says the resulting label does not by itself limit a video's audience or its eligibility to earn money. [S9] Other platforms have their own rules. Mention this when the piece looks realistic; the decision is the user's.
