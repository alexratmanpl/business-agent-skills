# Facts, sources and what is still untested

Last checked: 13 December 2026. Tools, prices and rankings in this field change within months. Re-check anything marked with a date before relying on it, and add what you learn to this file.

Status key:
- **Official**: stated by the maker, or by the platform we generate on.
- **Third-party**: stated by someone else; we have not checked it ourselves.
- **Our run**: seen in our own generations on 12 and 13 December 2026, usually once. One take proves that something can work, not how often it does.
- **Untested**: our own design or assumption.

Claim numbers and source codes are shared with the real-photo-frames skill, which keeps the claims about frames, image sources and licences. Some numbers are therefore missing here.

## The method

| # | Claim | Status | Source |
|---|---|---|---|
| 1 | Leading AI filmmakers make frames with an image model, animate with a video model and finish in a traditional editor | Third-party | S6, S7, S8 |
| 2 | Pinning a clip between a first and a last image is a standard way to control motion | Third-party | S4, S5, S15 |
| 3 | A zoom between nested crops of one photo, pinned at both ends, came out as plain crops of that photo in all 7 sampled frames | Our run | S12 |
| 4 | First-frame-only shots vary in how long they hold: a cable-car shot matched its photo for about 1 s; a street shot stayed plausible for 5 s; in a glide over a city square the buildings matched the photo for all 4 s (claim 39); in a flight toward a far skyline the photo held for about 3 of 8 s (claim 42) | Our run | S12, S29, S31 |
| 5 | "No pan, no tilt" in the prompt did not stop camera drift on a first-frame-only Seedance 2.5 shot | Our run, one clip | S12 |
| 6 | The model reached the last frame about 0.8 s before the end of a 5 s clip and held | Our run, one clip | S12 |
| 7 | An image model can relight, clean up and widen a real photo without changing the picture, and can build a new view that keeps the landmarks | Our run, one frame per job; details in the real-photo-frames skill | S22 |
| 7f | A clip pinned between a real frame and its relit copy came out as a time shift on a locked camera (pins 0.95 and 0.93). A clip pinned between a real frame and a new view of it came out as a rise-over reveal: the trees sank, the ridge stayed (pins 0.93 and 0.86), and the move was over after 2 of 4 seconds | Our run, one clip each on Veo 3.1 Lite at 720p | S27 |
| 7i | A lower-tier model, given only this skill, priced, generated, checked and judged three clips inside its budget; an independent measurement agreed with its verdicts | Our run | S27 |
| 8 | Two frames that share layout, light and horizon morph less | Third-party | S4, S5 |
| 9 | Speeding up a long smooth move in the edit gives cleaner fast motion than prompting for speed | **Untested** | none |
| 10 | Viewers decide within the first seconds; shots of 1.5 to 3 s suit short promos | Third-party convention. For films of places our one viewer's feedback went against the short shots (claim 34) | S14, S30 |
| 11 | One music bed with cuts on the beat is what makes the result feel catchy | **Not borne out.** The 12-second, six-shot film on a 120 BPM grid was judged no better than the three-shot film without music (claim 34). Music still binds the shots; it does not make still shots catchy | S6, S12, S28, S30 |
| 11c | A lower-tier model, given only this skill, cut a 12-second film of six shots from existing clips and stills: music generated once, cuts on the measured beat grid (confirmed by scene detection at 2, 4, 6, 7.5 and 9.5 s), two shots made in the edit from stills, a title on the last shot | Our run | S28 |
| 11b | A 360p draft on the cheapest model showed the same motion as the 720p clip of the same shot, but it saved only 140 of 364 credits, was too soft to use and came with a sound track that could not be switched off | Our run, one shot | S27 |

## What makes a film of a place catchy

Measured with `scripts/motion_profile.py`. "Own motion" is the share of the textured picture that moves differently from the camera.

| # | Claim | Status | Source |
|---|---|---|---|
| 34 | One viewer judged two of our films. Three 5-second shots with hard cuts and no music: real, but not dynamic or catchy. Six shots of 1.5 to 2.5 s on a 120 BPM music grid: "no big difference between this and the previous one", "mostly static images changing the colours or zooming in / out" | Our run, one viewer | S12, S28, S30 |
| 35 | The working definition for films of places: movement makes the viewer feel part of the scene; the change should be slow enough to catch the important details; a still image gives an impression, movement gives the feeling and the wish to be there. Other genres, such as an advert for a clothes shop, need other things | The viewer's own account, adopted here. One person's view, not a study | S30 |
| 36 | The clip that viewer liked (Seedance 2.5, text only, 720p, 5 s, an invented view of Warsaw over a river): own motion 23% (34% in the first second, falling to 11% in the last), the picture growing 5.2% a second (3.7 to 9.3), saturation 26 of 100, contrast 61. What moved: a bridge and a tram passing under the camera, boats and the water | Our run, one clip | S29 |
| 37 | Moves pinned between two views of one instant scored 0% own motion: a pull-back between nested crops, a time shift between a frame and its relit copy, and a move made in the edit (a second one scored 6% only because a title appeared over it). A rise-over reveal scored 10% while the foreground moved, then 2% | Our run | S29 |
| 38 | Two first-frame-only clips from real photos were alive: a street walk behind people, 21% (16% to 24% by second), and a cable car filling a third of the frame, 17% (29% falling to 1% as the car left) | Our run | S29 |
| 39 | A real aerial photo of a city square as the only pin, the liked clip's move described in words as a slow glide, same model at 480p for 4 s: the camera glided steadily at 2.2% a second; the first frame matched the photo (0.88); five of six buildings followed every second matched the photo at 0.83 to 0.98, the sixth fell from 0.90 to 0.71 while the camera closed in on it and looked unchanged by eye; two trams and several cars moved, each under a twentieth of the frame wide; own motion 0%; saturation 12 | Our run, one clip | S29 |
| 40 | The limits used by the scripts and the text (own motion 3% and 12% for "a little life" and "alive"; moving things a tenth of the frame wide; fixed things at 0.75 and 0.60; a crossing from 3% of the picture, a block counted as covered at 14 grey levels) | **Untested as rules**: drawn from about fifteen clips of three projects and synthetic controls | S29, S31 |
| 40b | The fixed-things check on synthetic clips, six things boxed in each: a replaced building was called lost in 162 of 162 clips, and in 162 of 162 when it was followed alone; so was one drawn again nearer the edge under a still camera, and one replaced after a push-in had stopped (32 of 32). A change covering a third of a box was flagged in 26 of 27 clips (lost in 6, a look in 20), a fifth in 11 of 27, a seventh in 2 of 27; a blurred building in 11 of 12. No untouched thing was called lost under a camera that zooms or slides: 712 of 729 held next to a replaced one, 108 of 108 in clean clips, and near things passing five times as fast as far ones held. Under a roll of one degree a second, two of three untouched buildings were called lost after 4 seconds: the search knows no rotation | Our run, synthetic clips only. The real clips of claims 39 and 42 to 46 were measured with earlier versions of the check: before the middle of the picture was followed as the camera move, and before things at the edge were scored on their visible part. They were not measured again | S33 |
| 41 | A real photo with near, large moving things, depth and warm light, animated with a forward glide, gives a clip that this viewer finds catchy and that stays real | **Untested.** The bridge clips came close: from a real photo in golden light, 26% and 32% of the picture moved on its own. Each failed on realness (claims 42 to 44), and the clean one was still (claim 45) | S31 |

## A camera flight from one photo, and what a prompt draws

Three Veo 3.1 Lite clips at 720p from one start frame: a 16:9 crop of an aerial photo of a cable-stayed bridge over a river, with the city skyline far behind it, in low evening light. Measured with `scripts/check_clip.py` and `scripts/motion_profile.py`.

| # | Claim | Status | Source |
|---|---|---|---|
| 42 | An 8-second flight down to the bridge and on toward the city: first frame 0.83 against the photo; 26% of the picture moving on its own (18, 15, 34, 33, 45, 33, 20 and 6 by second); the picture growing 11.5% a second on average. The skyline towers were followed at 0.98, 0.97 and 0.94 and lost at 2.5 s; a building on the bank was lost at 2 s. From about 3 s the far bank filled the frame and the model drew a wall of glass towers that the place does not have. One photo carried the flight only as far as it showed things in detail | Our run, one clip | S31 |
| 43 | That prompt began "One continuous FPV drone shot": propellers sat in the corners of the picture for the whole clip. The next clip said "aerial shot from a stabilised cinema camera" and carried "propellers, rotor blades, drone body or any aircraft parts" in the negative prompt: none appeared | Our run, one clip each | S31 |
| 44 | A 4-second dive that ended over the bridge: first frame 0.84; 32% moving on its own (8, 34, 47 and 43 by second); the picture growing 5.3% a second; three skyline things held to the last frame (0.84 to 0.94). The prompt said the camera "glides along the bridge with the cables sweeping past", on a path through the real cables of the bridge: blurred streaks swept across the lens between 1.5 and 2 s. The viewer: "immediately not real". The 8-second prompt of claim 42 carried the same phrase; that clip was not examined for streaks | Our run, one clip, one viewer | S31, S32 |
| 45 | A silent 4-second draft whose prompt kept the camera over open water, said the bridge "stays on the right half of the frame for the whole shot, seen from the side at a distance", and listed "anything close to the camera" and crossing things in the negative prompt: nothing crossed the picture, no aircraft parts, the real skyline throughout. The picture grew 2.4% a second and 0% of it moved on its own. Which phrase stopped the flight is not known: the lively clip of claim 44 also said the skyline stays "as small as at the start" | Our run, one clip | S31 |
| 46 | The crossing check on these and two earlier clips: 0% at every moment on the clean draft and on the glide over a city square; 4% once on the clip the viewer liked, where a bridge passes under the camera; 6% to 10% where the invented cables crossed; 4% to 9% where the real pylon passed. It points at moments; it cannot tell a thing the photo shows from a thing the model drew | Our run, four clips | S31 |
| 47 | "Anything in a clip that its first frame does not show fails the shot" | A rule adopted from the viewer's reaction to claim 44. One viewer, one clip | S32 |
| 48 | Kling 4.0 accepted a start frame together with a reference video at the estimate (6 s at 720p: 6,835 credits), which Seedance 2.5 refuses through the same connector (claim 12b) | Our run, estimate only; no clip made | S31 |
| 49 | A flight that ends inside what the photo shows, written without a word for anything unwanted, without pinning the layout, and kept clear of thin things near the lens, comes out alive, real and clean | **Untested.** Claims 42 to 45 each got part of it. The next draft is the dive of claim 44 with the cable wording removed and the path a clear distance beside the bridge | none |

## The models

| # | Claim | Status | Source |
|---|---|---|---|
| 12 | Seedance 2.5 takes clips up to 30 s, a first frame, a last frame or both, and reference images, videos and audio | Official | S1, S2 |
| 12b | Through the ElevenLabs connector, Seedance 2.5 does not take references together with a start or end frame. The price estimate returned a blocking error: "Reference images/videos/audios cannot be used with start or end frame". An earlier version of this file said the two could be combined; that was wrong for this connector | Our run | S29 |
| 13 | Reference limits for Seedance 2.5 differ by platform: 10 through the ElevenLabs connector, up to 50 in ByteDance's own limits | Official | S1, S2 |
| 14 | Veo 3.1 clips run 4, 6 or 8 s, in 16:9 or 9:16, from a start frame, an end frame or reference images; negative-only phrasing is unreliable | Official | S1 |
| 15 | Gemini Omni takes references or start and end frames, not both | Official | S1 |
| 15b | Gemini Omni Flash 1.2 offers 3 to 15 s and 360p to 4K in the connector's settings (its guide says up to 10 s) | Official, the two differ | S1, S25 |
| 17 | An independent test lab ranked Seedance 2.5 first for video and Nano Banana 3 first for images | Third-party, late 2026 | S7 |
| 17b | The shot-difficulty ladder (which kind of shot needs which class of model) | **Untested** as a rule; built from claims 3 to 5 and the model guides. A low-priced model (Veo 3.1 Lite) has now made live shots that were alive (claims 42, 44); none has passed every check yet | S1, S12, S31 |

## Platforms and cost (December 2026)

| # | Claim | Status | Source |
|---|---|---|---|
| 18 | A 5 s, 480p Seedance 2.5 clip through the ElevenLabs connector was charged 3,255 credits; the estimate tool had shown about double | Our run | S12 |
| 18c | The same 4-second pinned shot was estimated at 592 to 5,209 credits across eleven video models in one workspace | Our run, estimates only | S25 |
| 18d | A 20-second instrumental music track was estimated at 275 credits | Our run, estimate only | S25 |
| 18h | A 16-second instrumental track was charged 120 credits (estimate 220); cutting and checking the film took about 85 credits of sandbox time | Our run | S28 |
| 18f | A 4 s, 720p Veo 3.1 Lite clip was charged 364 credits (estimate 727), twice; a 3 s, 360p Gemini Omni Flash 1.2 clip was charged 224 (estimate 448) | Our run | S27 |
| 18i | A 4 s, 480p Seedance 2.5 clip from one start frame, with sound, was charged 2,559 credits (estimate 5,119). With the shape left on automatic it came out 748×562, the 4:3 shape of its start frame | Our run | S29 |
| 18j | On Veo 3.1 Lite sound adds two thirds to the estimate: a 6 s, 720p clip from one start frame was estimated at 1,091 credits without sound and 1,818 with it | Our run, estimates only | S29 |
| 18k | The charge is not always half the estimate. On Veo 3.1 Lite at 720p: an 8 s clip with sound was charged 1,212 against 2,424; a 4 s clip with sound 1,212 against 1,212; a silent 4 s clip 727 against 727, where the same setting had been charged 364 twice the day before | Our run | S31 |
| 18l | A silent 4-second draft was estimated at 727 credits, a 4-second clip with sound at 1,212 and an 8-second clip with sound at 2,424: the draft is 0.3 to 0.6 of the price of the clip it stands in for | Our run, estimates | S31 |
| 18g | Estimates scaled in proportion to clip length; 9:16 cost the same as 16:9; going from 720p to 1080p cost 1.7 times on Veo 3.1 Lite, and from 360p to 720p 2.9 times on Omni Flash 1.2 | Our run, estimates only | S25 |
| 19 | The ElevenLabs sandbox (ffmpeg, Python) cost about 1 credit per second of run time | Our run | S12 |
| 20 | Google Flow has no public API; its credits are spent on the Flow website | Third-party, several sources | S11 |
| 21 | Google AI Pro includes 1,000 Flow credits a month plus 50 a day; a Veo 3.1 Lite clip costs 10 credits; Omni Flash 1.2 costs 1 credit per second at 360p and 3 at 720p | Third-party | S11 |
| 22 | Google AI Pro includes 10 US dollars a month of Gemini API credits, claimed in AI Studio after a 5 dollar prepayment and usable with a paid API key in external applications; the plan's consumer AI credits are a separate system that does not work there | Official | S10 |
| 23 | Those API credits cover video and image generation models | **Untested**; the official page does not list models | S10 |
| 24 | YouTube requires disclosure of realistic AI-generated or AI-altered content; the label alone does not limit audience or monetisation | Official | S9 |

## To test next, in order of value

1. The dive along the bridge again, as a silent draft, with no word for anything unwanted and the path beside the bridge: the first clip that could be alive, real and clean at once. Then show it to the viewer. (claims 41, 49)
2. A flight pinned at both ends, with a second real photo of the destination as the last frame, to carry a camera further than one photo can. (claim 42)
3. A reference clip for the camera move next to a real start frame, on a model that takes both. (claim 48)
4. The same live shot on a low-priced model and on a strong one, to see what the price difference buys. (claim 17b)
5. A whole film made of three to five live shots, with one music bed, shown to the viewer. (claims 34, 35)
6. More clips through `check_clip.py`, to firm up the limits for life, fixed things and crossings; and a crossing measure that sees thin things. (claims 40, 46)
7. A subject glide inside a widened frame (recipe 8), a live shot whose first frame was relit to golden hour, and recipes 2, 3, 4, 10 and 12.
8. Whether Google's bundled API credits pay for video generation. (claim 23)

## Sources

- S1: Model guides served by the ElevenLabs connector for the Seedance, Veo 3.1 and Gemini Omni families, read 12 December 2026.
- S2: "How To Use Seedance 2.5", fal.ai, edited by BytePlus, August 2026. https://fal.ai/learn/devs/how-to-use-seedance-2-5
- S3: An English rendering of ByteDance's Seedance 2.5 prompting manual (third-party). https://dev.to/super_lewis/the-seedance-25-prompting-guide-in-english-4hen
- S4: "First-frame and last-frame AI video: shot design guide", Magic Hour. https://magichour.ai/blog/first-frame-last-frame-ai-video
- S5: First and last frame guide with QA checklist, Media.io. https://www.media.io/video-tips/first-last-frame-ai-video.html
- S6: "What top AI filmmakers actually use", Vibedex AI Filmmaking Report, 21 June 2026. https://vibedex.ai/blog/the-ai-filmmaking-report
- S7: Curious Refuge Labs tool rankings, read 12 December 2026. https://curiousrefuge.com/new-tools-page-test
- S8: Creative Boom on PJ Accetturo's AI ad workflow, 11 November 2025. https://www.creativeboom.com/insight/how-ai-is-turning-the-ad-industry-on-its-head/
- S9: "Disclosing use of GenAI content", YouTube Help. https://support.google.com/youtube/answer/14328491
- S10: "Google AI plans", Google AI Studio documentation. https://aistudio.google.com/docs/google-ai-plans
- S11: Google Flow pricing guides (third-party), December 2026. https://diyai.io/ai-tools/video-generation/google-veo-pricing/ and https://www.frameliq.com/blog/google-flow-pricing-explained
- S12: Our own run: three Seedance 2.5 clips of Zakopane from Wikimedia Commons photos, 12 December 2026. See `examples.md`.
- S14: Practitioner guidance on opening hooks, for example CapCut. https://www.capcut.com/create/short-form-video-hooks
- S15: Guide to start and end frames, Dreamina. https://dreamina.capcut.com/ai-video/ai-video-guide-from-start-to-end
- S22: Our own frame test: four Nano Banana 3 frames made from the Zakopane photos and measured against the originals, 12 December 2026. See the real-photo-frames skill.
- S25: Our own price survey through the ElevenLabs connector, 12 December 2026: settings read for twelve video models, and estimates (nothing generated) for one pinned shot on eleven of them and for a music track.
- S27: Our own skill test of 12 December 2026: three clips of Zakopane made by a lower-tier model following this skill (two on Veo 3.1 Lite, one on Gemini Omni Flash 1.2), then measured again independently. See `examples.md`.
- S28: Our own skill test of 12 December 2026: a 12-second Zakopane film cut by a lower-tier model following this skill from five existing clips and four stills, then checked independently. See `examples.md`.
- S29: Our own measurements of 12 December 2026: `motion_profile.py` run on the clip the viewer liked, on both Zakopane films and on the test clip; the test clip itself (Seedance 2.5, 480p, 4 s, from a Wikimedia Commons aerial photo of Plac Konstytucji in Warsaw, 2022, by Emptywords, CC BY-SA 4.0), checked with `check_clip.py --hold` against that photo. See `examples.md`.
- S30: The viewer's feedback on our films, given in the working session of 12 December 2026.
- S31: Our own runs of 12 and 13 December 2026: three Veo 3.1 Lite clips at 720p (8 s with sound, 4 s with sound, 4 s silent) from one start frame, a 16:9 crop of an aerial photo of the Świętokrzyski Bridge in Warsaw with the city skyline, by Arne Müseler (arne-mueseler.com), CC BY-SA 3.0 DE, from Wikimedia Commons; each measured with `check_clip.py` and `motion_profile.py`; one estimate on Kling 4.0. See `examples.md`.
- S32: The viewer's feedback on the 4-second bridge clip, given in the working session of 13 December 2026.
- S33: Our own synthetic checks of 13 December 2026: the script cases in this skill's `evals/`; a grid of painted scenes run through the fixed-things check (three scenes, three camera zooms, six boxed buildings, one of them replaced after two seconds in three ways: 162 clips, nine clean clips, and the same clips with one building followed alone); and the cases a code reviewer built against it (a building drawn again nearer the edge, blurred or mirrored, a camera that stops, an invented skyline).
