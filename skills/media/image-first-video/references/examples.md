# Examples to work from

Use these as starting points, not templates to copy word for word. Examples 1 to 7 are real runs with measured results, including what one viewer said about them. They are this skill's own test runs: when you cite one to a user, say so, and never present it as something the user made. Examples 8 and 9 are plans written for this skill and have not been generated yet. The last section lists other people's material worth studying.

Contents: [1 Real run: Zakopane clips](#1-real-run-zakopane-in-three-shots) · [2 Real run: frames from the same photos](#2-real-run-four-frames-made-from-the-same-photos) · [3 Real run: two shots from the tested frames](#3-real-run-two-shots-from-the-tested-frames) · [4 Real run: a film cut on the beat](#4-real-run-a-12-second-film-cut-on-the-beat) · [5 The clip the viewer liked](#5-the-clip-the-viewer-liked-measured) · [6 Real run: the same move from a real photo](#6-real-run-the-same-move-from-a-real-photo) · [7 Real run: a flight along a bridge](#7-real-run-a-flight-along-a-bridge-in-three-clips) · [8 Plan: mountain resort](#8-plan-mountain-resort-20-s-169) · [9 Plan: city at golden hour](#9-plan-city-at-golden-hour-16-s-916) · [10 Other people's material](#10-other-peoples-material)

## 1. Real run: Zakopane in three shots

12 December 2026 · Seedance 2.5 through the ElevenLabs connector · 480p, 16:9, 5 s per shot, sound on · tier A frames from three Wikimedia Commons photos.

| Shot | Frames | Prompt in short | Result | Life measured later |
|---|---|---|---|---|
| 1 Gubałówka view | Nested crops of one panorama; first frame 43.5% of the last frame's width | Smooth pull-back from the summit to the whole range and town; tree tops sway, clouds still | Seven sampled frames each matched a crop of the photo (correlation 0.995 to 0.999). Reached the last frame at about 4.2 s and held. **Keep.** | 0%: a still picture with a camera move |
| 2 Krupówki street | First frame only | Forward glide at walking pace behind people walking away | First frame matched. People kept consistent clothing and natural gait through 5 s. Real place, invented motion. **Keep, trim to taste.** | 21%: alive for the whole 5 s |
| 3 Cable car | First frame only | Car glides up its cables, camera stays in place with a slow push-in, "no pan, no tilt" | Matched for about 1 s. Then the view swung, the car slid behind foreground leaves and was gone by 5 s. **Trim to 2 s or redo with a pinned last frame.** | 17%: 29% at first, 1% once the car had gone |

What it cost: 3,255 credits per clip (the estimate tool had said 6,511), about 86 credits for joining and checking. The clips were 854×480, 24 fps, 121 frames, and joined without re-encoding.

What the viewer said: real, but not dynamic or catchy enough. We read that as a problem of the edit (three long shots, hard cuts, no music) and answered with example 4. That reading was wrong; see there.

## 2. Real run: four frames made from the same photos

12 December 2026 · Nano Banana 3 · one take per job. A relit frame, a cleaned-up frame and a widened frame all kept the real photo (they passed the frame check on the first take); a new view kept the far landmarks and invented about a quarter of the frame. The full table, the frame record and the prompts are in the real-photo-frames skill (`references/examples.md`). Cost: 1,222 credits for four frames, against an estimate of 1,985. Plan with the estimate.

## 3. Real run: two shots from the tested frames

12 December 2026 · Veo 3.1 Lite (720p, 4 s, no sound) and Gemini Omni Flash 1.2 (360p, 3 s) through the ElevenLabs connector · frames from example 2 · run end to end by a lower-tier model following this skill, then measured again independently.

| Clip | Frames | Model | Estimate, charge | Pins: first, last | What it showed | Verdict | Life measured later |
|---|---|---|---|---|---|---|---|
| Time shift (recipe 6) | The real wide view → the same view relit to golden hour | Veo 3.1 Lite, 720p | 727, 364 | 0.95, 0.93 | Camera locked; ridge, trees and clouds in place; the light warms, mostly in the second half | **Keep**, use the second half | 0% |
| Time shift, cheapest draft | The same two frames | Omni Flash 1.2, 360p | 448, 224 | 0.65, 0.54 | The same motion, a soft picture, and a sound track nobody asked for | **Draft only** | not measured |
| Rise-over reveal (recipe 5) | The real wide view with trees in front → the view above the trees | Veo 3.1 Lite, 720p | 727, 364 | 0.93, 0.86 | The trees sink out of the frame, the ridge stays, the valley opens; the move is over after 2 s | **Trim** to the first 2 s | 10% for 2 s, then 2% |

Prompt for the rise-over reveal:
> Smooth crane-style rise: the camera starts at ground level among the trees looking at the mountain range, then lifts steadily upward and slightly forward over the tree line, revealing the valley floor below. It ends on a high wide view of the valley with the mountain range in the distance. The distant ridge and peak keep their position and shape while the foreground drops away beneath the camera. One continuous move.

What it cost: 952 credits for the three clips against estimates of 1,902, and about 30 credits of sandbox time for the checks.

What it taught: both shots work when each end is pinned to a checked frame. The cheapest draft was not worth making: it saved a third of the price and could not be used. Neither clip spread its change evenly over its length, so every clip needs trimming. The valley floor at the end of the reveal is generated, and the report has to say so.

## 4. Real run: a 12-second film cut on the beat

12 December 2026 · cut by a lower-tier model following an earlier version of this skill, from the clips of examples 1 and 3 and the frames of example 2 · no new clip · 1280×720, 24 fps · music from Eleven Music v2.5 at 120 BPM · cuts every 4 beats, with 3 and 5 beats for shots 4 and 6.

| # | Time | Material | How it was made | How real | Life |
|---|---|---|---|---|---|
| 1 | 0.0 to 2.0 s | Time shift clip, its second half | Veo 3.1 Lite, both ends pinned | B: real photo to its AI-relit copy | 0% |
| 2 | 2.0 to 4.0 s | Pull-back from the summit, 4.2 s played at 2.1 times speed | Seedance 2.5, both ends pinned; sped up in the edit | A: every frame a crop of the photo | 0% |
| 3 | 4.0 to 6.0 s | Street walk, first 2 s | Seedance 2.5, first frame pinned | A at the first frame, then the model's motion | 19% |
| 4 | 6.0 to 7.5 s | Cable-car still, push-in | Made in the edit (recipe 14) | The real photo in the centre; the generated edges stay outside the move | 0% |
| 5 | 7.5 to 9.5 s | Rise-over reveal, first 2 s | Veo 3.1 Lite, both ends pinned | B: landmarks checked, valley floor generated | 9% |
| 6 | 9.5 to 12.0 s | Golden wide still, slow pull-back that eases to rest, title | Made in the edit (recipe 14), title overlay | B: real photo relit by AI | 6%, the title appearing |

The plan file entries for shots 2, 4 and 6:

```json
{"file": "/workspace/in/s2_giewont.mp4", "start": 0.0, "end": 4.2, "speed": 2.1},
{"image": "/workspace/in/s4_cable.png", "seconds": 1.5, "from": [0.15, 0.15, 0.85, 0.85], "to": [0.25, 0.25, 0.75, 0.75]},
{"image": "/workspace/in/s6_golden.png", "seconds": 2.5, "from": [0.2, 0.2, 0.8, 0.8], "to": [0, 0, 1, 1], "ease": "out"}
```

Checked afterwards: 12.00 s, 288 frames, sound present; the picture cuts at 2, 4, 6, 7.5 and 9.5 s, on the half-second grid of the music; the title is readable; no broken frames at any cut.

What it cost: 120 credits for the music (estimate 220) and about 85 credits of sandbox time.

What the viewer said: "no big difference between this and the previous one", "mostly static images changing the colours or zooming in / out". The life column shows why: in four of the six shots nothing moved, and the one lively shot was cut down to 2 s. The edit was correct and the film was still not catchy. Three of the six shots also show the same view from the hill.

## 5. The clip the viewer liked, measured

The reference for "catchy". Seedance 2.5 from text alone, 720p, 5 s, with sound: an aerial glide toward the Warsaw skyline over the river at golden hour, a bridge with a tram in the foreground, boats on the water. The city in it is invented, which is why it could not be used. Its movement can be:

| Second | Own motion | Camera: zoom per second | What moves |
|---|---|---|---|
| 0 to 1 | 34% | +5.2% | The bridge and the tram pass under the camera |
| 1 to 2 | 25% | +9.3% | The river surface, boats and their wakes |
| 2 to 3 | 25% | +3.7% | Water, boats |
| 3 to 4 | 19% | +4.7% | Water, boats |
| 4 to 5 | 11% | +5.3% | Less water in view as the skyline nears |

Whole clip: own motion 23%, zoom +5.2% a second, slide 1% of the frame width a second, saturation 26, contrast 61. Three planes (the bridge near, the river in the middle, the skyline far), something large moving in each of the first two, and low warm light.

## 6. Real run: the same move from a real photo

12 December 2026 · Seedance 2.5 through the ElevenLabs connector · 480p, 4 s, sound on, shape left on automatic (it followed the 4:3 frame: 748×562) · one pin: a Wikimedia Commons aerial photo of Plac Konstytucji in Warsaw, 2022, by Emptywords, CC BY-SA 4.0.

The plan was to wire the clip of example 5 in as a movement reference next to the start frame. The model refused the combination at the estimate (facts, claim 12b), so the move was described in words:

> Slow, smooth aerial drone glide forward along the avenue, starting from exactly this view and continuing in one steady move. Trams run along the tracks in the middle of the avenue, cars drive around the square and along the side streets, people cross at the crossings, tree crowns sway lightly, soft cloud shadows drift over the rooftops. Every building, street, tram track and tree stays exactly where it is and keeps its shape; nothing is added and nothing is removed. Natural daylight, stabilized camera, photorealistic, no distortion, no morphing, no text. Sound: quiet city ambience heard from above, a tram bell, light wind.

| Check | Result |
|---|---|
| First frame against the photo | 0.88, match |
| Six buildings followed every second (`--hold`) | Five between 0.83 and 0.98 throughout. The sixth, nearest the camera, fell from 0.90 to 0.71 as it grew by 16%; the same building by eye |
| Camera | A steady glide, +2.2% a second in every second (the reference: +5.2%). The prompt said "slow" and got slow |
| Own motion | 0% in every second: "a still picture with a camera move" |
| What did move | Two trams and a handful of cars, each under a twentieth of the frame wide |
| Colour | Saturation 12 (the reference: 26) |

What it cost: 2,559 credits against an estimate of 5,119, and about 110 credits of sandbox time for the measurements and their pictures.

What it taught: the model can add a camera move and traffic to a real photo and leave the buildings alone. It cannot make a far, flat, midday view feel like the reference. Nothing was near the camera, every moving thing was a speck, and the light was plain. The next attempt changed the frame, not the prompt: a near plane, large moving things, warm light. Example 7 is that attempt.

## 7. Real run: a flight along a bridge, in three clips

12 and 13 December 2026 · Veo 3.1 Lite through the ElevenLabs connector · 720p, 16:9 · one pin for every clip: a 16:9 crop of an aerial photo of the Świętokrzyski Bridge in Warsaw with the city skyline far behind it, in low evening light, by Arne Müseler (arne-mueseler.com), CC BY-SA 3.0 DE, from Wikimedia Commons. The bridge is near and large, cars and the river can move, and the light is warm: the frame that example 6 lacked.

| Clip | What the prompt asked for | Start | Life | Camera | Fixed things | What went wrong | Verdict |
|---|---|---|---|---|---|---|---|
| A, 8 s, with sound | Dive to the bridge, fly along it, carry on to the city | 0.83 | 26% (45% at its best second) | +11.5% a second | Skyline towers followed at 0.94 to 0.98, lost at 2.5 s | From about 3 s the model invented the far bank: a wall of glass towers. Propellers in the corners throughout | **Fail.** Real for 3 s |
| B, 4 s, with sound | The same dive, ending over the middle of the river | 0.84 | 32% | +5.3% a second | Three skyline things held to the end (0.84 to 0.94) | Blurred streaks swept across the lens between 1.5 and 2 s. No propellers | **Fail.** The viewer: "immediately not real" |
| C, 4 s, silent draft | A flight over open water beside the bridge, the bridge kept on the right half of the frame | 0.85 | 0% | +2.4% a second | Not followed: the view hardly changed | Nothing crossed, nothing invented, and nothing moved | **Rejected:** clean, and a still picture |

The prompt of clip A:

> One continuous FPV drone shot that starts from exactly this view. The camera dives forward and to the right toward the bridge, picking up speed, and levels off just above the road deck beside the tall pylon. It then flies fast along the bridge toward the far bank, the cables sweeping past and cars passing below, and carries on over the river bank toward the city skyline, slowing down as the towers grow large. Cars drive across the bridge, boats move on the river, the water glitters in the low evening sun. The pylon, the cables, the bridge deck, both river banks and every building keep their real shape and position throughout. Warm golden evening light, photorealistic. Ambient noise: rushing wind, traffic on the bridge, a distant city hum.

Two things in it came back as pictures. "FPV drone shot" gave propellers. "Carries on toward the city skyline, slowing down as the towers grow large" asked for towers that the photo shows as specks, so the model drew its own.

The prompt of clip B, with "propellers, rotor blades, drone body or any aircraft parts in the frame, tall skyscrapers close to the river bank" as its negative prompt:

> One continuous aerial shot from a stabilised cinema camera flying through the air; the whole frame is landscape. Starting from exactly this view, the camera sweeps forward and to the right in a fast, smooth dive toward the bridge, levels off just above the road deck beside the tall pylon, and glides along the bridge with the cables sweeping past. The shot ends above the bridge over the middle of the river, with the far bank and the city skyline still far away in the distance, as small as at the start. Cars drive across the bridge, boats move on the river, the water glitters in the low evening sun. The pylon, the cables, the bridge deck, both river banks and the distant skyline keep their real shape, size and position. Warm golden evening light, photorealistic. Ambient noise: rushing wind, traffic on the bridge.

Ending the flight inside what the photo shows kept the skyline real, and the aircraft words in the negative prompt kept the propellers out. The path still led through the cables of the bridge, and the prompt named them sweeping past.

The prompt of clip C, with "anything close to the camera, anything crossing in front of the camera, foreground streaks, motion-blurred lines across the frame, cables near the camera, propellers, rotor blades, aircraft parts, tall skyscrapers close to the river bank" as its negative prompt:

> One continuous aerial shot from a stabilised cinema camera; the whole frame is landscape. Starting from exactly this view, the camera flies forward over open water and descends smoothly, travelling parallel to the bridge toward the far bank. It starts slowly, speeds up, and ends low over the middle of the river. The bridge and its pylon stay on the right half of the frame for the whole shot, seen from the side at a distance; the space between the camera and the bridge is open air above the water. The far bank and the city skyline stay far away, as small as at the start. Cars drive across the bridge, boats move on the river, the water glitters in the low evening sun. The bridge, the pylon, both river banks and the skyline keep their real shape, size and position. Warm golden evening light, photorealistic.

The crossing check, written after clip B, read 6% to 10% of the picture where the streaks crossed in B and 0% at every moment of C (`verification.md`, section 6).

What it cost: clip A 1,212 credits against an estimate of 2,424; clip B 1,212 against 1,212; clip C 727 against 727. The measurements and their pictures ran in the sandbox at about 35 to 50 credits a clip; one check that followed lost things frame after frame ran into the 180-second limit and cost about 190 credits for nothing, which is why a lost thing is now searched for in the whole frame only once.

What it taught:

- A real photo with a near plane, moving things and warm light does come alive: 26% and 32% of the picture, against 0% from the far view of example 6.
- One photo carries a camera only as far as it shows detail (`plan.md`).
- The model draws the words of the prompt, and a careful prompt can stop the move (`models.md`, "Wording rules").
- A clip can be lively, hold its buildings, and still fail on half a second. Measuring is not enough without looking at the clip every half second.
- No clip of the three was alive, real and clean at once. The next draft is clip B's dive without the words for cables, a clear distance beside the bridge.

## 8. Plan: mountain resort, 20 s, 16:9

Four shots, all live; the last is a reveal pinned at both ends, which then holds for the title. One music bed; the cuts fall where each movement ends.

| # | Length | Recipe | First frame → last frame | What is alive | Camera path | Difficulty | Tier | Sound |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 s | 9 Walk-through | Main street at golden hour, people from behind, stalls close by → none | People walking, awnings and leaves moving | Forward at walking pace, stalls pass on both sides | 3 | B (relit) then model | Street ambience under the music |
| 2 | 5 s | 8 Subject glide | Cable car large in the frame, widened so it has room → none | The car climbing, branches swaying | Camera still | 3 | B (widened) then model | Mechanical hum, wind |
| 3 | 4 s | 12 Detail, live | A mountain stream over stones, close → none | The water | Slow forward drift, low over the stones | 3 | A then model | Water |
| 4 | 6 s | 5 Rise-over reveal + 13 hold | The range behind trees → the view above the trees | The trees sinking away, near against far | Crane rise, then hold for the title | 3 | B | Music resolves |

Frames needed: 5. Clips to generate: 4. Fixed things to follow, three to six a shot: three house fronts and the church tower at the end of the street in shot 1; the station building, the ridge and the peak behind it in shot 2 (a pylon is too thin to follow); the ridge, the peak and the valley wall in shot 4.

## 9. Plan: city at golden hour, 16 s, 9:16

Vertical, for Shorts and Reels. Three live shots and one still move.

| # | Length | Recipe | First frame → last frame | What is alive | Camera path | Difficulty | Tier | Sound |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 s | 15 Glide over a living scene | From a bridge or a river bank: the bridge near, the river, the skyline far, low sun → none | A tram crossing, boats, the water | A forward glide low over the bridge, ending over the river, clear of railings and wires | 3 | B (relit if flat) then model | Tram, water, light wind |
| 2 | 4 s | 9 Walk-through | The riverside boulevard, people from behind → none | People walking, trees, a cyclist | Forward at walking pace | 3 | A then model | Voices far off, steps |
| 3 | 2 s | 6 Time shift | The main square by day → the same frame at blue hour | Nothing; the lights come on | Locked | 2 | B | Music |
| 4 | 5 s | 8 Subject glide + 13 hold | A tram entering a street toward the lit tower → none | The tram passing close, people on the pavement | Camera still, then the title | 3 | A then model | Tram rumble, music resolves |

For 9:16, crop vertical frames from high-resolution photos or use vertical photos; do not let the video model reframe a horizontal frame.

## 10. Other people's material

Third-party material, not reviewed in full. Read before relying on it, and do not copy prompts wholesale; lift the structure.

| What | Where | Look at |
|---|---|---|
| Official model guides | The model guide tool of the platform you are generating on | Worked examples for first/last frame and references |
| Seedance 2.5 usage guide (edited by BytePlus) | https://fal.ai/learn/devs/how-to-use-seedance-2-5 | Reference roles, timed beats, limits |
| ByteDance's Seedance 2.5 manual in English (third-party rendering) | https://dev.to/super_lewis/the-seedance-25-prompting-guide-in-english-4hen | Stages with end states, anchor sentences |
| First and last frame shot design | https://magichour.ai/blog/first-frame-last-frame-ai-video | Failure modes and fixes |
| First and last frame QA list | https://www.media.io/video-tips/first-last-frame-ai-video.html | The final checklist |
| What award-winning AI filmmakers use | https://vibedex.ai/blog/the-ai-filmmaking-report | Layered prompts, finishing in an editor |
| Seedance 2.5 prompting playbook as a skill | https://www.instasd.com/post/claude-skills-for-ai-video | Timestamped beat structures |
| Director-style prompt skills | https://github.com/smixs/visual-skills | How a director phrases a shot (attribution required by its licence) |
| Shot recipe cards for coded motion graphics | https://github.com/Vincentwei1021/video-shotcraft | Title and transition ideas for the edit (Apache-2.0) |
| Motion transfer from real footage | https://curiousrefuge.com/blog/ai-motion-control-workflow | Borrowing a real camera move through a depth map |
