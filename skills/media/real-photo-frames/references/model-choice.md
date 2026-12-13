# Choosing the image model

Read this before the first paid frame. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made. Checked 12 December 2026; model line-ups and prices change within months, so look up what the session offers today instead of trusting this table. Source codes like [S24] point to `facts.md`.

## The rules

1. **The user's choice wins.** If they name a provider or a model, use it. Read its guide, say plainly what has not been tested with it, and check its frames like any others.
2. **Otherwise look up what this session can run.** Ask the provider for its model list (the provider notes say how). Do not rely on a model name from memory: models are renamed and retired.
3. **Keep the models that can do the job:**
   - they take an input image and change it by instruction (a text-to-image model cannot keep a real photo);
   - for a new view, they take two or more input images;
   - they can return the delivery shape at the delivery size or larger.
4. **Pick the cheapest setting that survives the check.** Resolution and the number of input images drive the price. A frame for a 720p or 1080p video does not need more than "2K"; a draft to test a prompt can be smaller.
5. **Get the price for your exact settings before running,** set the number of variations to one, and after the first frame read what was really charged. Leave room for one redo: if the budget cannot hold two estimates, choose a smaller setting, or tell the user before you start that a failed check will mean a lighter job, not a second take.
6. **Offer the pick with one alternative,** and let the user choose when they are there:

| | Model | Why | Price per frame | Tested by us? |
|---|---|---|---|---|
| Suggested | Nano Banana 3, 2K | Kept real photos intact in all four jobs | about 230 to 460 credits charged | Yes: one take per job, and a second relight on another place |
| Alternative | [a cheaper or stronger model from the list] | [what it promises] | [live estimate] | No: first frame is a test |

## What is known

Through the ElevenLabs connector on 12 December 2026 the workspace listed 37 image models. The ones that matter for frames:

| Model | Good for | Status |
|---|---|---|
| Nano Banana 3 (`gemini-nano-banana-3`) | Relight, clean-up, extend, new view from up to several references | **Tested by us**: four jobs, one take each, all passed the check [S22] |
| Nano Banana Pro (`gemini-3-pro-image`) | Editing an existing image, composing several into one | The connector's own note [S24]; untested by us |
| Seedream 5.5 (`bytedance-seedream-5.5`) | Repeated edits that keep the rest of the image intact; up to 4K | The connector's own note [S24]; untested by us |
| FLUX.1 Kontext (`flux-1-kontext`) | Edits from a single input image only | The connector's own note [S24]; untested by us |
| FLUX.2 Pro, FLUX 3 Image | Combining two or more references (up to 5, up to 10) | The connector's own note [S24]; untested by us |
| Bria Eraser, Bria FIBO-2 Edit | Removing an object, by their names | Untested by us; read the model guide first |
| Topaz Image Upscale, Nano Banana 3 Upscale | Enlarging a soft crop | Untested by us |

A model that is "untested by us" may well be better or cheaper. Its first frame is then a test: run one, check it, and only then make the rest.

## Prices seen

Nano Banana 3 through the ElevenLabs connector, one variation each. [S22]

| Setting | Estimate shown | Charged |
|---|---|---|
| 1K, one input image (returned 1344×756) | 305 credits | 153 on one frame [S26] |
| 2K, one input image | 458 | 229, 229 and 458 on three frames |
| 2K, two input images | 611 | 305 |

The estimate was an upper bound: three of four frames were charged half of it and one the full amount. Budget by the estimate and report the charge.

## Other providers

The method does not depend on the provider. For a different one, find out four things before the first frame: which of its models edit an input image by instruction, the price per image at your size, the default number of variations, and how to get the result out at full size. Record the provider and model in the frame record, because the check thresholds were set on one model and deserve a second look on another.
