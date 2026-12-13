# Shot recipes

Fifteen shots that fit the frames-first method. Each one says what the viewer sees, which frames you need, an example motion prompt, the lowest realism tier it works at, how much life we measured in it, and what goes wrong. The example prompts are originals written for this skill; adapt the nouns, keep the shape. Read `models.md` for how each model wants the wording, and `model-choice.md` for what the difficulty number means for the choice of model.

**Life** is the share of the picture that moved on its own when we ran `scripts/motion_profile.py` on a clip of that recipe: 0% is a still picture with a camera move, 12% and more read as alive. A film of a place is carried by the live shots; the still moves are punctuation (`plan.md` says why).

Status: **proven** = worked in our own runs, **partly proven** = ran once with mixed results, **frames proven** = the frames were made and passed their check but no clip has been generated from them yet, **untested** = follows from the model guides and other makers' workflows but we have not run it yet. `facts.md` has the details. A status holds for the model named with it: on another model the first clip is a test. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made.

Contents: live shots: [8 Subject glide](#8-subject-glide) · [9 Walk-through](#9-walk-through) · [15 Glide over a living scene](#15-glide-over-a-living-scene) · [5 Two viewpoints and the rise-over reveal](#5-two-viewpoint-move) · still moves: [1 Pull-back reveal](#1-pull-back-reveal) · [2 Push-in](#2-push-in-to-a-detail) · [3 Slide](#3-slide-across-a-panorama) · [4 Tilt-up](#4-tilt-up-reveal) · [6 Time shift](#6-time-shift-on-a-locked-camera) · [7 Map to place](#7-map-to-place) · transitions and edit shots: [10 Whip-pan](#10-whip-pan-between-two-places) · [11 Speed ramp](#11-long-move-speed-ramped) · [12 Detail insert](#12-detail-insert) · [13 Closing hold](#13-closing-hold) · [14 Edit-made move](#14-edit-made-move)

## Live shots

These carry a film of a place. Something moves in each: things in the scene, or, in recipe 5, a foreground that slides against the background between two views. The first frame is pinned and the model invents the motion, so the first frame has to contain something that can move, near and large, and the clip has to pass the fixed-things check (`verification.md`). Only recipe 5 also pins a last frame, and that frame shows another view. How long a live shot stays usable varies: a street walk held for 5 s, a glide over a square for 4 s, a cable car for 1 s. Check each one.

### 8. Subject glide
**Status:** partly proven (Seedance 2.5, 480p) · **Tier:** A at the first frame, then the model's motion · **Difficulty:** 3 · **Life:** 17% over 5 s in our run, 29% in the first second
**Sees:** a cable car, tram, boat or cyclist travels through the frame.
**Frames:** first frame only. A last frame from the same photo would hold the subject in place. The subject should be a tenth of the frame wide or more (our cable car filled a third) and have room ahead of it.
**Prompt:**
> The cable car glides steadily up along its cables toward the upper left, staying in view. The camera stays in place. Branches sway lightly. Photorealistic, clear morning. Sound: a soft mechanical hum and wind.

**Watch out:** in our run the picture matched the photo for about one second; after that the model swung the view and the car slid out of frame, despite "no pan, no tilt" in the prompt. Life fell to 1% once the car was gone. Two fixes to try, both untested as clips: widen the frame first with the extend job so the subject has room to travel (the widened frame itself passed its check), and make a tier B last frame with the subject further along its path so both ends are pinned.

### 9. Walk-through
**Status:** proven once (Seedance 2.5, 480p) · **Tier:** A at the first frame, then the model's motion · **Difficulty:** 3 · **Life:** 21% over 5 s, steady between 16% and 24%
**Sees:** the camera strolls forward along a street behind people.
**Frames:** first frame only, with people seen from behind in the near and middle distance, and stalls, trees or house fronts close enough to pass by.
**Prompt:**
> A smooth forward glide at walking pace along the pedestrian street, a few steps behind the people ahead. They keep walking away from the camera. Leaves flutter; sunlight shifts on the pavement. Nobody turns to face the camera. Sound: relaxed street ambience, no clear words.

**Watch out:** this animates real passers-by. Prefer frames with few people, none recognisable, no children as the subject. Our clip was shot in hard midday light and looked plain next to a golden-hour clip; order the frame relit if the light is flat.

### 15. Glide over a living scene
**Status:** partly proven (Veo 3.1 Lite, 720p): alive from a real photo, not yet clean · **Tier:** A or B at the first frame, then the model's motion · **Difficulty:** 3 · **Life:** 23% in the invented clip our viewer liked; 0% from a real photo taken from high above a square; 26% and 32% from a real photo of a bridge with the river and a skyline behind it
**Sees:** the camera glides slowly forward and slightly down over something close (a bridge, a quay, a roof edge, a street) toward a landmark, while the scene lives: a tram crosses, boats move, people walk.
**Frames:** first frame only. It needs three planes: something near that the camera can pass over, a middle ground in which things move and are large enough to see, and the landmark far off. Low warm light does half the work.
**Prompt:**
> One continuous, steady forward glide at a constant pace. The camera passes low over the bridge in the foreground and ends above the river, the skyline still far off. A tram crosses the bridge from left to right; boats leave soft wakes on the river; the water ripples. Every building keeps its shape and its position. Photorealistic, golden hour, long shadows. Sound: light wind, the tram rolling over the bridge, distant city hum, no music.

**Watch out:** three things have each cost us a clip of this kind (`examples.md`, example 7). End the move inside what the photo shows large: a flight on toward a far skyline was real for 3 seconds and then invented the city. Name no aircraft and nothing that should not be seen: "drone shot" drew propellers. Keep the path clear of cables, railings and wires near the lens: they smear across the picture. And the frame decides. From a real aerial photo of a city square the model did what a prompt of this kind asked: a steady glide, trams and cars moving, five of six buildings matching the photo for all 4 seconds. It still read as a zoom over a photo, because nothing was near the camera and every moving thing was a speck. Mind the pace as well: the word "slow" gave a picture growing 2% a second, which felt like a zoom, while the clip our viewer liked grew 5% a second and felt like travel.

### 5. Two-viewpoint move
**Status:** the rise-over variant is proven once (Veo 3.1 Lite, 720p); a move between two different real viewpoints is untested · **Tier:** B · **Difficulty:** 4 (3 for the rise-over variant) · **Life:** 10% while the foreground moves (rise-over variant)
**Sees:** a drone-like rise, orbit or fly-over between two different views of the same place.
**Frames:** the first frame is a real photo. The last frame is a second real photo of the same spot from another position, or a tier B "new view" made from references by the real-photo-frames skill. Because the two frames differ in viewpoint, near things move against far ones, and that reads as life.
**Prompt:**
> One continuous aerial move that rises from street level in the market square and arcs to the right, ending high above the roofs with the river in view. Buildings keep their shapes and positions throughout. Photorealistic, golden hour. Sound: city hum falling away into wind.

**The easy variant, a rise-over reveal:** start on a real view with something in the foreground (trees, a wall, a crowd) and end on the same view with the foreground cleared. In our frame test the image model produced exactly this last frame: far landmarks stayed in place to within 0.2% of the frame and the hidden ground was filled in.
> Smooth crane-style rise: the camera starts at ground level among the trees looking at the mountain range, then lifts steadily upward and slightly forward over the tree line, revealing the valley floor below. It ends on a high wide view of the valley with the mountain range in the distance. The distant ridge and peak keep their position and shape while the foreground drops away beneath the camera. One continuous move.

This prompt, on Veo 3.1 Lite, gave trees that sank out of the frame while the ridge stayed put. The move was over after about 2 of its 4 seconds, so trim the hold.

**Watch out:** the two views must agree on what exists and where. Check both frames against the identity anchors before generating. Keep the light the same in both, and expect the middle of the clip to be the weakest part; check it frame by frame. Whatever the last frame reveals was invented unless a real reference showed it, so say so or keep it brief.

## Still moves

Both ends are pinned to views of the same instant, so every frame can be traced to the photo and nothing inside the picture moves. Every one we measured scored 0% life. Use one between live shots, for a reveal or a breath; two in a row read as a slideshow.

### 1. Pull-back reveal
**Status:** proven (Seedance 2.5, 480p) · **Tier:** A · **Difficulty:** 1 · **Life:** 0%
**Sees:** a tight view of the hero subject widens until the whole scene is revealed.
**Frames:** two nested crops of one photo. The first frame sits inside the last frame.
**Prompt:**
> One continuous, smooth pull-back, like a long lens zooming out while the camera stays in one place. The shot starts close on the rocky summit and widens steadily until the whole range, the forest and the town in the valley are revealed, easing to rest on the last frame. Tree tops sway lightly; clouds, mountains and town stay still. Photorealistic, bright summer daylight. Sound: light wind and birdsong, no music.

**Watch out:** do not ask for moving clouds or traffic; both frames are the same instant, so anything that moved would have to snap back. A widening of about 2.3 times over 5 s read as calm rather than exciting.

### 2. Push-in to a detail
**Status:** untested (the mirror of recipe 1) · **Tier:** A · **Difficulty:** 1 · **Life:** none expected
**Sees:** the wide scene tightens onto one detail: a summit cross, a clock face, a doorway.
**Frames:** nested crops again, with the wide one first. Take the detail crop from the highest-resolution copy of the photo so it stays sharp.
**Prompt:**
> One continuous push-in from the full valley view toward the small wooden chapel at the forest edge, ending close on its roof and bell tower. Nothing else moves. Photorealistic, soft morning light. Sound: distant church bell, quiet air.

**Watch out:** a detail crop smaller than the output size will look soft.

### 3. Slide across a panorama
**Status:** untested · **Tier:** A · **Difficulty:** 1 · **Life:** none expected
**Sees:** the camera travels sideways along a ridge line or a waterfront.
**Frames:** two same-size crops from one wide panorama, side by side with some overlap.
**Prompt:**
> A steady sideways tracking move from left to right along the mountain range, starting on the pine forest and ending on the highest peak. The horizon stays level. Photorealistic. Sound: wind.

**Watch out:** keep at least a third of the picture shared between the two crops, or the model has too little to hold on to.

### 4. Tilt-up reveal
**Status:** untested · **Tier:** A · **Difficulty:** 1 · **Life:** none expected
**Sees:** the view rises from street level to a tower top or a summit.
**Frames:** two crops stacked vertically from one tall photo.
**Prompt:**
> A slow tilt up from the cobbled square to the top of the clock tower against the sky. Photorealistic, late afternoon light. Sound: square ambience fading into wind.

### 6. Time shift on a locked camera
**Status:** proven once (Veo 3.1 Lite, 720p) · **Tier:** B · **Difficulty:** 2 · **Life:** 0%; the light changes, nothing moves
**Sees:** day turns to dusk, lights come on; or summer turns to winter.
**Frames:** the real photo, and the same photo relit by an image model with the geometry kept exactly.
**Prompt:**
> Locked-off camera. The light falls from late afternoon to blue hour: the sky deepens, street lamps and windows come on one by one. Nothing moves except the light. Sound: evening ambience.

**Watch out:** change only the light. A new sky with different clouds plus new lights plus a moved camera is three changes, and the middle will morph. The frame record must say the relit frame is not reframed, because even a 1% zoom between the pins shows as drift on a locked shot. In our run the camera stayed locked and the light did most of its changing in the second half of a 4-second clip, so that is the half to use. In the test film that opened with this shot, our viewer saw "static images changing the colours".

### 7. Map to place
**Status:** untested · **Tier:** B (the map is a graphic) · a popular travel-video opener · **Difficulty:** 4
**Sees:** a map zooms into a pin and becomes the real view.
**Frames:** the first frame is a clean map centred on the place, the last frame is the real photo.
**Prompt:**
> The camera dives into the map toward the marked town; the paper map dissolves into the real valley as the view levels out over the rooftops. One continuous move. Sound: a rising whoosh that settles into mountain air.

**Watch out:** make your own map graphic or use one with a suitable licence; do not screenshot a commercial map service.

## Transitions and edit shots

### 10. Whip-pan between two places
**Status:** untested · **Tier:** A at both ends, blur in between · **Difficulty:** 2
**Sees:** a fast pan blurs out of one place and lands in another.
**Frames:** the last frame of the outgoing shot and the first frame of the incoming shot.
**Prompt:**
> A fast whip-pan to the right: the mountain view streaks into motion blur and settles on the lively street. One continuous move.

**Watch out:** use about one second of it and cut on the blur.

### 11. Long move, speed-ramped
**Status:** untested · an edit technique
Generate a smooth version of a camera move, then in the edit play the middle at two to four times speed and the ends at normal speed. Split the clip into three entries of the same file in the `assemble.py` plan, each with its own `speed`. This gives fast motion without asking the model for it, which is where models smear and warp. It adds pace, not life: a sped-up still move is still a still picture.

### 12. Detail insert
**Status:** untested · **Tier:** A or B · **Difficulty:** 1
A short close shot between wide shots: food on a table, a wooden carving, water over stones. Prefer a detail that moves by nature (water, steam, a flag, leaves) and make it a live shot from one frame; a still detail with a slow push-in is a still move like any other.

### 13. Closing hold
**Status:** proven as a side effect · **Tier:** A
Models tend to reach a pinned last frame early and hold it. Use that hold on the final shot for the title, added as an overlay in the edit.

### 14. Edit-made move
**Status:** the tool is proven (every frame is a crop of the still by construction); as film material it did not hold our viewer · **Tier:** that of the still · **Difficulty:** 0, no video model · **Life:** 0%
**Sees:** a zoom, a slide or a tilt over one still, or a held still.
**Frames:** one photo or frame and two crop boxes. No clip is generated: `assemble.py` renders the move during the edit, from real pixels and at no cost (see `edit-and-sound.md`).
**Use it for:** the closing hold with a title (recipe 13), and a single still move between two live shots when the budget is spent.
**Watch out:** nothing inside the picture moves. In our six-shot test film two shots were made this way and two more were pinned still moves; the viewer saw "static images zooming in and out". Never put two side by side, and give the film's running time to live shots. A move over a relit or widened frame is still tier B.
