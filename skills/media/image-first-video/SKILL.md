---
name: image-first-video
description: Make a short film of a real place or thing from real photos — plan the shots, animate checked frames with an image-to-video model (Veo, Seedance, Kling and similar), prove each clip stayed real and came alive, and finish in an edit. Use when someone wants an AI video, image-to-video, a clip animated from photos, a travel, city or product promo, a reel or short, or says a generated clip looks fake, static or like a slideshow. Film only — real-photo-frames finds and prepares the still frames.
compatibility: Needs a video model the session can run; references/provider-elevenlabs.md covers the ElevenLabs connector. The bundled checks need code execution with ffmpeg, numpy and pillow; without it, judge every clip by eye with references/verification.md and say in the report that nothing was measured.
budget: 1250
---

# Image-first video

A generated clip is decided in three places. **The frame** decides what is true and what can move: a model animates what the frame shows, at the size the frame shows it. **The motion** is what the video model adds, and where "catchy" comes from. **The edit** orders the shots and lays the music; it cannot bring a still shot to life. Text-to-video skips the frame, which is why it looks lively and invents the place.

## Stance

- **Real is a claim, and so is alive.** Both are measured on every clip and reported per shot. A frame that an image model touched is never called a photograph.
- **The frame decides how alive a clip can be.** When a live shot comes out still, change the frame before paying for another prompt.
- **The model draws the words.** Any noun in a prompt can turn up in the picture: "drone shot" drew propellers, "cables sweeping past" drew streaks across the lens. Name only what should be seen.
- **A failed check is not a matter of taste.** Anything in a clip that its first frame does not show — a streak across the lens, part of an aircraft, a new tower — fails the shot, and so does a fixed thing that changed. A failed or unjudged clip is never shown as working.
- **Plan before spending, draft before the film.** A plan costs nothing, and a silent four-second draft a fraction of a finished clip.
- **A paid call is never repeated as a retry.** A second call is a second charge. Read the status of the first.
- **People stay anonymous.** From behind or far off; no recognisable faces, no children as the subject.

## Brief

Settle the subject, what the viewer should feel (for a place: "I want to be there"), the shape (16:9 or 9:16), the length (15 to 20 s unless told), the music mood, the budget, any provider or model they want, and the realism tier:

- **A, real:** frames are plain crops of verified photos.
- **B, faithful** (the default for a promo): real photos improved by an image model, each checked against its photo.
- **C, invented:** frames generated without a photo. Only with their explicit yes.

The tier describes the frames. Whatever moves in a live shot is the model's work at every tier.

Given only a subject, choose defaults and state them rather than interviewing. **If nobody is watching** — a scheduled or delegated run — stop at the plan, unless the request sets a budget and says to proceed.

## Beat sheet

Before planning, read `references/plan.md`: what carries a film of a place, the beat-sheet table, and what a first frame needs. Take each shot from `references/shot-recipes.md`; `references/examples.md` holds whole plans and measured runs.

A **live shot** has something alive in it and is pinned at its first frame only. A **still move** — a zoom or slide over one photo, a change of light, a move made in the edit — is real in every frame, and nothing in it moves. Live shots carry the film: at most one still move for every two live shots, never two in a row, never the opener.

**Stop when** every shot names what is alive, the camera path, the fixed things to follow, and its tier.

## Frames

Write the beat sheet out as a frame order (`references/handoff.md`) and get the frames made:

- **With `real-photo-frames` installed,** invoke it by name with the order. It returns the frames and a frame record.
- **Without it,** stay at tier A: plain crops of photos whose place and licence you verified yourself. Say that relit, cleaned-up, widened and new-view frames need that skill.

Turn down a frame that cannot come alive now, not after the clip is paid for.

## Models and price

Before choosing, read `references/model-choice.md`. A provider or model they named wins. Otherwise read the balance, look up what the session can run, and price the live shots first: they are the film. Offer one suggestion and one alternative, with live prices.

Through the ElevenLabs connector, read `references/provider-elevenlabs.md` before the first call.

## Show the plan

Show the plan that `references/plan.md` sets out, then wait for a yes. Where a budget and an instruction to proceed were already given, post the plan and continue inside the budget.

## Generate

Before the first prompt for a model, read `references/models.md`: the wording rules, and how that model wants to be asked.

- **A live shot pins the first frame only.** A last frame cut from the same photo freezes the scene. To end on an exact view, pin a frame of another viewpoint or a later moment.
- **A still move pins both ends,** or is made in the edit for nothing.
- **One continuous move per clip,** and the shortest clip that covers it.
- **Draft first.** Make each live shot once as a silent clip of the shortest length, and check it. A draft that passes is the shot; its sound comes in the edit.
- **One clip, then the rest.** Read the real charge of the first clip before starting the others.

## Check every clip

Run `scripts/check_clip.py` on each clip with `python3`, from the skill's folder (`${CLAUDE_SKILL_DIR}` in Claude Code). Give it `--first` with the frame the clip was pinned to, `--last` when the end is pinned too, and `--shot live` or `--shot still`. A live shot also gets one `--hold name=left,top,right,bottom` for each of three to six fixed things, and `--look` for a sheet of frames every half second. `--help` lists what fails a clip and what only asks for a look.

Before judging, read `references/verification.md`: what each line means, what to look for by eye, and the wording for the report.

**Stop when** it exits 0, every LOOK line is judged against the first frame, and you have looked through the half-second sheets yourself. Then decide per clip: **keep**, **trim** to the part that passes, or **redo** after changing one thing — the frame when the shot is not alive, the wording or the camera path when something crossed the picture.

## Edit and report

Before the edit, read `references/edit-and-sound.md`. Keep each live shot for as long as it holds and moves, cut straight from one place to the next, lay one music bed, add titles in the edit, and encode once with `scripts/assemble.py`. `scripts/beat_grid.py` finds cut points in the music; `scripts/motion_profile.py` with `--cuts` shows how much of the finished film is alive.

Report where the file is; per shot its tier, what the check showed and how much of it moves; sources and credits; the cost against the estimate; and what you would change next time. `references/facts.md` holds the evidence behind every rule here, and what is still untested.
