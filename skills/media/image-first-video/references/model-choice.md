# Choosing the provider and the models

Read this before the plan is shown. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made. Checked 13 December 2026. Line-ups and prices change within months: look up what the session offers today and treat the tables here as a starting point. Source codes like [S25] point to `facts.md`.

Contents: [The rules](#the-rules) · [Shot difficulty](#shot-difficulty) · [What to offer the user](#what-to-offer-the-user) · [Models and prices seen](#models-and-prices-seen) · [Music](#music) · [Other providers](#other-providers)

## The rules

1. **The user's choice wins.** If they name a provider or a model, use it. Read its guide, say what it cannot do for this plan (no last frame, a fixed length) and what has not been tested with it.
2. **Otherwise look up what this session can run.** Ask the provider for its model list and read the settings of each candidate (the provider notes say how). Do not rely on names from memory: models are renamed and retired.
3. **Keep the models that can take the pins.** A shot planned with a first and a last frame needs a model with both inputs. Check the length range and the shape as well.
4. **Match the model to the difficulty of the shot,** not to the film. An easy shot on an expensive model wastes money; a hard shot on a weak model wastes it twice.
5. **Draft before the film, and one clip before the rest.** Make each live shot first as a silent clip of the shortest length, check it, and only then start the others. On Veo 3.1 Lite a silent 4-second draft was estimated at 727 credits, against 1,212 with sound and 2,424 for 8 seconds with sound; a draft that passes is the shot, and its sound comes in the edit. Draft on the model you mean to use: a separate draft model only pays when it is several times cheaper. In our run the cheapest 360p draft saved a third of the price of a usable 720p clip and could not go into the film.
6. **Read the account balance first, and get a live price for the exact settings** before every paid run. An estimate is free: it only leaves an unrun node behind. After the first clip, read what was really charged. If you may not create anything yet, quote the table below and call it a dated ceiling.
7. **Generate the shortest clip that covers the shot.** A live shot runs 4 to 8 s, a still move 2 to 3 s, and models make 3 to 5 s at the least. Where price grows with length (pay per second), the shortest length that covers the shot wins. Where a clip costs the same at any length (some subscription plans), take the longest and cut the best part.

## Shot difficulty

Each recipe in `shot-recipes.md` carries one of these numbers.

| Difficulty | The shot | What the model has to do | Life in it | Reach for |
|---|---|---|---|---|
| **0** | A zoom, slide, tilt or hold over one still, made in the edit (recipe 14) | Nothing: the editor crops real pixels | None | No model. Free and exact. One between two live shots at most |
| **1** | A camera move inside one photo: zoom, slide, tilt, detail push-in. Both ends pinned | Interpolate between two views of picture it has been shown | None: both frames are one instant | The cheapest model that takes a first and a last frame, or the edit |
| **2** | One change on a locked camera: the light, the weather; or a blur transition between two places | Change the look while every shape stays put | None beyond the change itself | A cheap or middle model. Look for a plain cross-fade, which is a fail |
| **3** | A live shot: people, vehicles or water move through a real frame, the camera glides through a living scene, or a foreground slides away to reveal the view | Believable motion on a background that must not change | 10% to 25% of the picture in our clips | A middle or top model. Follow the fixed things through the clip and plan to trim |
| **4** | The viewpoint changes: two different views of a place, a map that becomes the place | Invent the path between two views in three dimensions | Near things move against far ones | The strongest model you can afford, and money for two or three attempts |

A film of a place is carried by difficulty 3: give it about two thirds of the running time. We planned our first films the other way round, mostly at difficulty 1 and 2 because those shots are cheap and exact, and the viewer saw static images zooming in and out. When the budget is short, make fewer live shots rather than more still ones: three live shots of 5 s are a film, seven still moves are a slideshow.

Which class of model a live shot needs is not settled. Our first live shots ran on the most expensive model in the table below. The second-cheapest, Veo 3.1 Lite, has since made live flights from a real photo in which a quarter to a third of the picture moved on its own; none of them passed every check, for reasons that lay in the prompt and the path, not plainly in the model (`examples.md`, example 7). The same shot on both has not been compared.

## What to offer the user

Show the pick per difficulty with one alternative, the next model down or up at the size you will deliver, so the user chooses between cheaper and better with the prices in front of them:

| Shots | Suggested | Price each | Alternative | Price each | Tested by us on this kind of shot? |
|---|---|---|---|---|---|
| 1, 2, 4 (live shots, difficulty 3) | [model] at [size, length] | [live estimate] | [next model down or up] | [live estimate] | [yes / no: the first clip is a test] |
| 3 (still move, difficulty 2) | [cheapest model with both pins] | ... | ... | ... | ... |

Add one line with the total for each column. If the user is not there to choose, take the suggested column and say so.

The total holds more than clips. Frames are priced by the frames skill (its `references/model-choice.md`): in our run a 2K frame made from one photo was estimated at 458 credits and charged 229 or 458, and four frames were estimated at 1,985 and charged 1,222. Music was estimated at 220 to 275 credits a track. Sandbox time is about 1 credit a second: allow 50 credits for each clip checked and 100 for the edit.

## Models and prices seen

The ElevenLabs connector listed 61 video models on 12 December 2026; many are for lip-sync, avatars, upscaling or editing existing video. The ones below take a still frame and animate it. Inputs, sizes and lengths were read from each model's settings; the estimate is the connector's price for one and the same pinned shot at the smallest size and shortest length the model offers. Nothing in this table was generated unless the last column says so. Only the Veo 3.1 Lite figure was read with sound switched off; the others stand for each model's default, and a size or a sound setting changes the price. Without a live estimate, quote a figure from here as a dated guide for that exact setting and no other. [S25]

| Model | Pins | Sizes | Lengths | Estimate, smallest setting | Our own experience |
|---|---|---|---|---|---|
| Gemini Omni Flash 1.2 | first and last | 360p to 4K | 3 to 15 s | 592 credits (360p, 4 s) | One 360p, 3 s time shift (difficulty 2): right motion, but soft, pin score 0.65, and it came with a sound track. Charged 224 against 448 [S27] |
| Veo 3.1 Lite | first and last; takes a negative prompt | 720p, 1080p | 4, 6 or 8 s | 727 (720p, 4 s, silent) | Two 720p, 4 s clips: a time shift (difficulty 2) and a rise-over reveal (difficulty 3) both held their pins (0.86 to 0.95). Charged 364 each against 727 [S27]. Three live flights from one real photo (difficulty 3): 26% and 32% of the picture moving on its own in two of them, each failing one check; the third clean and still. Charged 1,212, 1,212 and 727 [S31] |
| Runway Gen-4 Turbo | first only | 720p | 2 to 10 s | 1,212 (720p, 4 s) | none |
| LTX 2 Fast | first only | 1080p to 4K | 6 to 20 s | 1,454 (1080p, 6 s) | none |
| MiniMax H3 | first and last | 480p to 4K | 5 to 15 s | 1,515 (480p, 5 s) | none |
| HappyWan | first and last | 480p to 1080p | 5 to 45 s | 1,515 (480p, 5 s) | none |
| Seedance 2.0 Mini | first and last | 480p, 720p | 4 to 15 s | 1,706 (480p, 4 s) | none |
| Kling 2.5 Turbo | first and last | no size setting | 5 or 10 s | 2,121 (5 s) | none |
| Seedance 2.5 Flash | first and last | 480p, 720p | 4 to 30 s | 3,408 (480p, 4 s) | none |
| Kling 4.0 | first and last; a reference video next to a start frame was accepted at the estimate | 720p, 1080p | 3 to 30 s | 3,805 (720p, 4 s) | No clip made. A 6 s, 720p clip from a start frame and a reference video was estimated at 6,835 [S31] |
| Seedance 2.5 | first and last, or references (not both through this connector) | 480p to 4K | 4 to 30 s | 5,209 (480p, 4 s) | Three 5 s clips at 480p: a pinned zoom held perfectly (difficulty 1); of two live shots (difficulty 3) a street walk held for 5 s and was alive, a cable car held for 1 s. Charged 3,255 each against 6,511 [S12]. One 4 s live glide over a city square: five of six buildings matched the photo throughout. Charged 2,559 against 5,119 [S29] |

How the price moves with the settings, from further estimates on two of these models: [S25]

| Model | Setting | Estimate |
|---|---|---|
| Veo 3.1 Lite | 720p, 4 s | 727 |
| Veo 3.1 Lite | 720p, 8 s | 1,454 |
| Veo 3.1 Lite | 1080p, 4 s | 1,212 |
| Veo 3.1 Lite | 720p, 4 s, vertical 9:16 | 727 |
| Gemini Omni Flash 1.2 | 360p, 3 s | 448 |
| Gemini Omni Flash 1.2 | 360p, 4 s | 592 |
| Gemini Omni Flash 1.2 | 720p, 4 s | 1,741 |

Price is proportional to length, a vertical clip costs the same as a horizontal one, and a step up in size costs 1.7 times on one model and 2.9 times on the other. So the model with the lowest entry price is not the cheapest at every size: at 720p, Veo 3.1 Lite costs less than half of Omni Flash 1.2. Price the size you will deliver.

How to read it:

- The same shot costs nine times more on the most expensive model than on the cheapest. That is why the model is chosen per shot.
- Budget by the estimate, report the charge. Until 12 December every clip we generated (Seedance 2.5, Veo 3.1 Lite, Omni Flash 1.2) and most image frames were charged half of their estimate. Since then two Veo 3.1 Lite clips were charged the full estimate and one half. The estimate is the figure to plan with. [S31]
- At 720p, Veo 3.1 Lite was the best buy we have tested, for shots pinned at both ends and for live shots from one frame: 364 to 727 credits charged for a silent 4 seconds.
- Price grows with length and with size. Sound is priced differently from model to model: on Veo 3.1 Lite a 6-second 720p clip was estimated at 1,091 credits without sound and 1,818 with it, while on another model switching the sound off changed nothing. Estimate both ways. [S29]
- Quality rankings come from others: an independent test lab ranked Seedance 2.5 first for video in late 2026 [S7]. Cheap models are cheap for a reason; that is what the draft clip is for.

## Music

One music bed for the whole film is part of the method (`edit-and-sound.md`). Through the ElevenLabs connector, a 20-second instrumental from Eleven Music v2.5 was estimated at 275 credits [S25]. Ask for a steady, clearly stated tempo so the beat grid is easy to find, and generate the music before the final trims.

## Other providers

The method does not depend on the provider. For a different one, find out before the plan: which of its models take a first and a last frame; lengths, sizes and shapes; the price per clip or per second and whether a failed clip is charged; how to get clips out at full quality; and what its terms say about commercial use.

Google Flow (Veo and Omni models on the user's Google plan) had no public programming interface when this was written, so its credits can only be spent on its website; a Veo 3.1 Lite clip was reported to cost the same at 4, 6 or 8 seconds there, which makes the longest clip the best buy [S11]. Untested by us.
