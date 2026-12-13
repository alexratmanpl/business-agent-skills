# Prompt patterns by model

Checked 13 December 2026. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made. Models change fast: if a model version here is not the one you are using, read its current guide before trusting the details. Source codes like [S1] point to `facts.md`.

Contents: [Wording rules](#wording-rules) · [What all models share](#what-all-models-share) · [Seedance 2.5](#seedance-25) · [Veo 3.1 family](#veo-31-family) · [Gemini Omni Flash 1.2](#gemini-omni-flash-12) · [Frames and model choice](#frames-and-model-choice)

## Wording rules

Four rules from our own clips. Each cost a paid clip to learn, on one model (Veo 3.1 Lite), once each: treat them as strong habits, not laws. [S31]

1. **The model draws the words.** Any noun in the prompt can turn up in the picture. "One continuous FPV drone shot" came back with propellers in the corners for the whole clip. A prompt in which the camera "glides along the bridge with the cables sweeping past" came back with blurred streaks sweeping across the lens. So name only what the viewer should see. Describe the camera by its path ("the camera flies forward and descends"), never by the machine that carries it, and do not describe speed by naming a thing that rushes by.
2. **Keep the path clear of thin things near the lens.** Cables, wires, railings, masts and branches close to the camera are where a model smears. That bridge has real cables, and the path led through them: route the camera beside or above such things and say at what distance, or choose another path.
3. **Do not pin the layout of a shot that should travel.** A draft said the bridge "stays on the right half of the frame for the whole shot, seen from the side at a distance" and carried "anything close to the camera" in the negative prompt. It came back clean and still: the picture grew 2.4% a second and nothing moved on its own. A camera cannot travel and leave the picture as it was. Say where the move ends, and let that decide what grows and what leaves the frame. This is one clip, and its prompt differed from the lively one in several phrases, so which of them stopped the flight is not known.
4. **Things to keep out go in the negative prompt, where the model has one, as plain nouns.** In the main prompt, "no propellers" still names propellers. With "propellers, rotor blades, aircraft parts" in the negative prompt and no aircraft word in the main prompt, the next clip had none. Keep the list to things: "anything close to the camera" may have cost a clip its near plane (rule 3). Where a model has no negative prompt, leave the thing unnamed.

After any clip that fails on something invented, read the prompt for the noun the model drew before changing anything else.

## What all models share

- For image-to-video, describe the motion and what must stay stable. Do not re-describe the picture; the model can see it. [S1]
- With a first and a last frame, write the bridge between them: where the view starts, the path, what the last frame reveals. [S1]
- Keep to one continuous action per clip; multi-beat stories drift. [S1]
- Composite exact on-screen text, signs and logos in the edit rather than generating them. [S3]
- Say what the sound is: ambience, effects, music or no music, dialogue in quotes.
- Words for pace are relative. "Slow" gave a picture that grew 2% a second and felt like a zoom; the clip our viewer liked grew 5% a second. Say what the camera passes and how far it gets ("passes low over the bridge and reaches the river bank by the end"), not only how fast. [S29]

A skeleton for a live shot from one frame:

> [Camera path and pace, and where the move ends], starting from exactly this view, in one continuous move. [What is alive: who or what moves, where, in which direction]. Every [building, street, peak] stays where it is and keeps its shape; nothing is added and nothing is removed. [Light and look]. Sound: [ambience]; [music or "no music"].

For a silent draft, leave the sound sentence out and switch generated sound off in the settings.

A skeleton for a shot pinned at both ends:

> [Camera move in plain film words], starting on [the first frame in a few words] and ending on [what the last frame reveals]. [What moves inside the scene, if anything]. Everything else keeps its shape and position. [Light and look]. Sound: [ambience]; [music or "no music"].

## Seedance 2.5

**What it takes:** text, images, video and audio together; a first frame, a last frame, or both; reference images, videos and audio; clips up to 30 s; separate Edit and Extend variants; sound generated with the picture. An audio track can drive the cut: the model choreographs to the beat. [S1] [S2] Through the ElevenLabs connector the references cannot be used together with a first or last frame, so a clip whose movement you want to copy cannot ride along with a real start frame there; describe the move in words. [S29]

**Prompt order:** shot, subject, action, environment and light, style. Subject and action are required, the rest is optional. Summarise the whole move first, then detail only the key action, and never describe the same action twice. [S1] [S3]

**First and last frames:**
- Declare each anchor in its own sentence. [S3]
- Both frames need the same aspect ratio or the last one may stretch; the output ratio locks to the first frame. [S2] [S3]
- Anchors control order and key states, not every frame in between. [S3]
- Write a prompt that bridges the two states rather than describing a still. [S1]

**Longer clips:** use stages, each with one main change and a stated end state. Time ranges allocate time; they are not exact cut points. [S2] [S3]

**Camera words:** shot size, angle and movement in ordinary terms (push in, pull out, pan, orbit, dolly). Say what is followed and where the move starts and ends. Translate unusual terms into the visible result. [S2]

**Saying no:** sources disagree. The connector's guide says negative phrases work [S1]; ByteDance's manual prefers positive wording plus explicit "do not take" clauses for reference roles [S3]. In our run, "no pan and no tilt" did not stop the camera on a first-frame-only shot [S12]. So describe what you want positively, and use a last frame when the camera must be controlled.

**Sound syntax (ByteDance's own apps):** ( ) music, < > effects, { } dialogue. Exclude what you do not want in words, such as "no background music". [S2] [S3] Plain sentences worked through the ElevenLabs connector. [S12]

**Seen in our runs (480p, ElevenLabs connector):** 5 s clips came out 854×480, 24 fps, 121 frames, stereo AAC sound. With nested crops pinned at both ends, the clip was a clean zoom that reached the last frame about 0.8 s early and held. [S12] With one 4:3 photo as the start frame and the shape left on automatic, a 4 s clip came out 748×562: the model kept the frame's own shape. It glided as described, moved the trams and cars, and left the buildings as they were. [S29]

## Veo 3.1 family

**What it takes:** a start frame, an end frame, or reference images ("ingredients"); clips of 4, 6 or 8 s (with reference images, 8 s is the only length); 16:9 or 9:16; sound generated from the prompt. Lite is the fast tier. [S1]

**Prompt order:** cinematography, subject, action, context, style and ambience. Write scene direction, not a description of a still. [S1]

- **First and last frame:** describe the starting view, the ending view, the camera motion that connects them, and any sound that carries through. [S1]
- **From one image:** say what motion to add, what stays stable, and whether the camera, the subject or both move. [S1]
- **Several beats in one clip:** use timed segments such as `[00:00-00:02] ...`. [S1]
- **Saying no:** negative-only phrasing in the prompt is unreliable. Describe the exclusion positively ("an empty road at dawn" rather than "no cars"). [S1] Through the ElevenLabs connector the model also takes a separate `negative_prompt` setting; see wording rule 4. [S31]
- **Sound:** dialogue in quotes, `SFX: ...`, `Ambient noise: ...`. [S1]

**Seen in our runs (Veo 3.1 Lite, 720p, 4 s, sound switched off, ElevenLabs connector):** 1280×720, 24 fps, 96 frames, no sound track. A time shift and a rise-over reveal both started and ended on their pinned frames. Neither spread its change evenly: the light changed late, the camera move finished early. Plan to trim. [S27]

**Live shots from one frame (Veo 3.1 Lite, 720p, an aerial photo of a bridge and a skyline):** every clip started on the photo (0.83 to 0.85). An 8-second flight toward the city was the liveliest clip we have made from a real photo, with 26% of the picture moving on its own, and it kept the photo for about 3 seconds before it invented the far bank. A 4-second dive that ended over the bridge kept the real skyline to its last frame with 32% moving, and failed on blurred streaks across the lens. A 4-second draft with over-careful wording was clean and still. None of the three passed every check. `examples.md` has the prompts and the numbers. [S31]

## Gemini Omni Flash 1.2

**What it takes:** natural-language intent rather than a shot list. Either references (up to 10 images, up to 3 videos) **or** start and end frames; the two modes cannot be combined. Clips of 3 to 15 s in the connector's settings (its guide says up to 10 s); sizes from 360p to 4K. [S25] 360p renders fast and suits drafts. [S1]

- Keep prompts short: one or two sentences for motion, plus sound or text clauses only when they matter. [S1]
- Camera vocabulary it follows: one continuous shot, locked off, push in, punch in, dolly zoom, whip-pan, tilt up. [S1]
- **First to last frame:** the starting view, the path between, what the final frame reveals. [S1]
- **Changing one thing:** wire the previous clip as a video reference and prompt only the change, with an explicit "keep everything else the same". [S1]
- It can render and animate text; give the exact words in quotes. [S1]

**Seen in our run (360p, 3 s, ElevenLabs connector):** 640×360, 24 fps, with a sound track although none was asked for; the node has no sound switch. The motion followed the two pins but the picture was soft. [S27]

## Frames and model choice

Frames are made and checked by the real-photo-frames skill; its `frame-jobs.md` has the tested prompts for relighting, cleaning up, extending and re-angling a real photo. Which video model to use for which shot, and what each costs, is in `model-choice.md`.
