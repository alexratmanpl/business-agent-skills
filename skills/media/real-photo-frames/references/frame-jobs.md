# Making a frame from a photo

Read this when deciding how each frame is made, and before writing a prompt for an image model. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made. Source codes like [S22] point to `facts.md`.

Contents: [Which job](#which-job) · [Crop](#crop) · [The four image-model jobs](#the-four-image-model-jobs) · [Prompts](#prompts) · [Frames for a video shot](#frames-for-a-video-shot) · [What goes wrong](#what-goes-wrong)

## Which job

Start from what is wrong with the photo, and pick the lightest job that fixes it.

| The photo is | Job | The frame is then | Label for the report |
|---|---|---|---|
| Right as it is | **Crop** | Real pixels | "Real photo" |
| The right view in dull light, or the wrong time of day | **Relight** | The same picture, recoloured | "Real photo, relit by AI" |
| Spoiled by one thing: rubbish, scaffolding, a van, a passer-by | **Clean-up** | The same picture with one patch redrawn | "Real photo, retouched" |
| Too tight, or the wrong shape | **Extend** | The photo with generated picture around it | "Real photo in the centre, edges generated" |
| Taken from the wrong position | **New view** | A new picture that keeps the landmarks | "Based on a real photo; landmarks checked; foreground generated" |

Jobs can be chained: extend, then relight. Check after each one, because an error in the first is baked into the second.

## Crop

A crop is free, exact and tier A. Use it whenever it gives the picture.

- Crop at the delivery shape (16:9, 9:16) and at the delivery size or larger.
- Fill the canvas completely. A crop whose edges fall between pixels can leave a transparent line at one edge; an image model will paint over it and a check will flag it.
- Two crops of one photo make a camera move for a video shot: nested crops give a zoom, side-by-side crops a slide, stacked crops a tilt.
- Take a tight crop from the highest-resolution copy of the photo, or it will be soft.

## The four image-model jobs

Each was run once on 12 December 2026 with Nano Banana 3 on real photos, and measured against the photo; the relight was run a second time, on another place, by a lower-tier model following this skill. [S22] [S26]

| Job | What the test showed |
|---|---|
| Relight | Shapes and framing kept (outline match 0.93, no zoom, no shift); every pixel recoloured |
| Clean-up | The edited patch was about 1% of the frame; the rest came back as a copy (similarity 0.998) |
| Extend | The photo came back in place as a copy (0.997); the new bands continued the scene |
| New view | Far landmarks stayed exact (match 0.97 to 1.00, same size and place). The model redrew half the frame, and a quarter of it was new content: the ground the foreground had hidden |

What this means when planning:

- Relight, clean-up and extend keep the real picture. Use them freely on tier B work and say what was done.
- A new view is only as true as its references. The model keeps what it can see and invents what it cannot. If the hidden area matters (a town, a square, the other side of a building), give the model a second real photo that shows it and check that area as a landmark. If it does not matter, keep it small, dark or brief on screen, and label the frame.
- These are single takes on one model and three scenes. Treat every new frame as unproven until its own check passes.

## Prompts

The pattern that worked: say what the picture is, say exactly what changes, and name everything that must stay. Adapt the nouns and keep the structure. [S1] [S22]

> Edit the provided image. Change: [exactly what changes]. Keep: [everything else, named explicitly]. Match the original image seamlessly. Do not change the input aspect ratio.

**Relight.** The whole frame changes colour; no shape may move.

> Edit the provided photograph of [the place]. Change: only the light and the time of day. Turn the flat midday light into golden hour, about forty minutes before sunset, with the sun low and outside the frame on the right-hand side. [Two or three sentences on what that light does in this scene: which faces catch it, where the shadows fall, what happens to haze and sky.] Keep: every shape exactly as it is - [the outline of the ridge, the position of every tree, the buildings, the shape of every cloud], the camera position, framing and lens. Add nothing and remove nothing. Do not change the input aspect ratio. Match the original photograph seamlessly, as if it were taken from the same tripod later the same day.

Work out which way the photo looks and put the sun on the side where it would really be.

**Clean-up.** One small patch changes; the rest must come back as a copy.

> Edit the provided photograph of [the place]. Change: remove [the object] that [where it is, in words a stranger could follow]. Show what stands behind it instead: [what should be there], with the same sunlight and shadow. Keep: everything else exactly as it is - [the people, the signs and their lettering, the buildings, trees, paving, shadows, colours, sharpness], camera position, framing and lens. Do not change the input aspect ratio. Match the original photograph seamlessly.

What appears behind a removed object is the model's guess, so keep such patches small.

**Extend.** New picture appears around the photo; the photo itself must not change. First put the whole photo on a canvas of the target shape, with plain white wherever picture is missing. Then:

> Edit the provided image. It is a real photograph of [the subject], placed in the centre of a wider canvas. The plain white bands on the left and right are empty canvas. Change: fill the two white bands by continuing the photograph outward past its edges. [What continues: the slopes, the trees, the sky, the cables] carry on naturally, with the same light, colours, sharpness and perspective, so that the result is one seamless wide photograph with no visible border where the original ends. Keep: the photograph in the centre exactly as it is - [its main subjects] - at the same size and in the same position. Do not change the input aspect ratio.

Afterwards put the real photo back over its place (`scripts/check_frame.py contains ... --composite`; see the provider notes). The centre is then real pixels again and only the bands are generated.

**New view.** A different camera position; the landmarks must hold.

> Using the attached references: Reference 1 is a real photograph taken from [where], looking [which way] to [what]. It provides the true outline, order and proportions of [the landmarks], the [middle ground], the sky and the light. Reference 2 is a closer view of [the main landmark]. It provides its exact outline and structure. Create a new photograph of the same place at the same moment, taken by [a drone that has risen about forty metres and moved forward beyond the trees]. The camera looks in the same direction with the same lens. [The landmarks] keep exactly the outline, order and proportions of Reference 1 and stay at the same height in the frame. [What is now behind the camera, and what comes into view in its place, described from what the references show.] Same light, same sky, natural colours, deep focus, realistic documentary photograph in 16:9.

In our run the model did not so much move the camera as clear the foreground. Sky, ridge and far slopes stayed exactly where they were, the trees went, and the valley floor they had hidden was invented. Expect that. When the revealed area matters, add a real photo that shows it as a further reference.

**Model quirks seen or documented:** aspect ratios can drift during edits, and with several input images the model adopts the shape of the last one, so give the output shape explicitly. For pictures that depend on real-world facts, gather the facts first and put them in the prompt. [S1] A model with web search still imagines what a place looks like unless it is shown reference images. [S21]

## Frames for a video shot

A video shot usually needs two frames, and they have to belong together.

- Same shape and size. The video model takes its output shape from the first frame.
- Same layout and identity: what exists in one frame exists in the other, in a place the motion can reach.
- Compatible light and horizon, unless the light is the thing that changes.
- **One dominant change** between them: the camera moved, or the light changed, or the subject moved. Two changes at once is where the middle of a clip falls apart.
- For a locked-camera shot (a time shift), the generated frame must not be reframed at all. Even a 1% zoom between the two frames shows as drift.
- Leave room in the frame for whatever will move.

Typical pairs:

| Shot | First frame | Last frame |
|---|---|---|
| Zoom, slide, tilt | A crop | Another crop of the same photo |
| Time shift | A crop | The same crop, relit |
| Rise-over reveal | A crop with something in the foreground | A new view of the same scene with the foreground cleared |
| Subject passes through | An extended frame with room on both sides | none, or a clean-up of the same frame with the subject further along |

## What goes wrong

| Symptom | Likely cause | Fix |
|---|---|---|
| The check says "reframed" | The model zoomed or shifted the picture | Add "same camera position, framing and lens" to Keep; state the aspect ratio; regenerate once |
| A hairline of difference at one edge | The real frame has a transparent row or column | Redo the crop so the canvas is filled, then regenerate |
| A relight moved the clouds or added lights in windows | The Change paragraph asked for more than light | Name clouds and windows in Keep; describe only where light falls |
| A clean-up changed faces or lettering nearby | The patch was too big or badly described | Describe the object and its position so a stranger could find it; keep patches small |
| An extend grew a second subject | The prompt did not say what continues | Say what the edges are made of (slope, trees, sky) and that the subject appears once |
| A new view moved a landmark | Too few references, or too big a move | Add a closer reference of the landmark; ask for a smaller move |
| Four pictures arrived, and four were charged | The tool's default count | Set the count to one before running |
