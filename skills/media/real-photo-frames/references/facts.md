# Facts, sources and what is still untested

Last checked: 13 December 2026. Tools, prices and licences in this field change within months. Re-check anything marked with a date before relying on it, and add what you learn to this file.

Status key:
- **Official**: stated by the maker, or by the platform we generate on.
- **Third-party**: stated by someone else; we have not checked it ourselves.
- **Our run**: seen in our own work on 12 and 13 December 2026, usually once. One take proves that something can work, not how often it does.
- **Untested**: our own design or assumption.

Claim numbers and source codes are shared with the image-first-video skill, so some numbers are missing here.

## Frames made from photos

| # | Claim | Status | Source |
|---|---|---|---|
| 7a | Relight: an image model changed the light of a real photo and kept its shapes and framing (outline match 0.93, no zoom, no shift) | Our run, one frame | S22 |
| 7b | Clean-up: a local edit changed about 1% of the frame and returned the rest as a copy (SSIM 0.998, no redrawn tiles) | Our run, one frame | S22 |
| 7c | Extend: a photo placed on a wider white canvas came back in place as a copy (SSIM 0.997, placement exact) with the bands filled in; the real photo can be put back on top | Our run, one frame | S22 |
| 7d | New view: far landmarks stayed exact (match 0.97 to 1.00 at the same size and place), but 52% of the frame was redrawn and 26% was clearly different content, invented where the foreground had been | Our run, one frame | S22 |
| 7e | The four frame jobs behave the same on other scenes (streets with lettering, night, crowds), other models and repeated takes | **Untested** | none |
| 7g | The frame check gives the same verdicts on 1,000-pixel previews as on full-size files; SSIM reads 0.03 to 0.05 lower on previews. Measured again with the final script on 13 December: the same four verdicts | Our run, four frames | S23 |
| 7i | What the tiles of the frame check catch, on a painted test scene: a relit frame with a tower removed scored 0.94 on its outlines and is a look on its changed tiles; a tower added, or a tenth of the frame swapped for another place, fails. A spire 8 pixels wide added to a relit frame passed. On previews saved at JPEG quality 80, an honest extend read 36% of its tiles as redrawn; at quality 90, and on the real preview pair, none: below 960 pixels redrawn tiles ask for a look and do not fail a frame | Our synthetic checks. The tile limits are untested on real frames with real defects | S33 |
| 16 | Nano Banana 3 makes precise local edits when told what to change and what to keep | Official | S1 |
| 18b | Four Nano Banana 3 frames at 2K through the ElevenLabs connector were charged 1,222 credits (229 to 458 each); the estimate tool had shown 1,985 | Our run | S22 |
| 18e | A Nano Banana 3 frame at 1K (1344×756) was charged 153 credits against an estimate of 305 | Our run, one frame | S26 |
| 7h | A lower-tier model, given only this skill, found a real photo of a new place, cropped it, relit it in one take and checked it: outline match 0.99, not reframed, four landmarks 0.95 to 0.99. An independent re-measurement agreed | Our run, one frame | S26 |
| 19 | The ElevenLabs sandbox (ffmpeg, Python) cost about 1 credit per second of run time | Our run | S12 |
| 31 | Other image models in the connector (Nano Banana Pro, Seedream 5.5, the FLUX family, Bria Eraser) do the frame jobs as well as the one we tested | **Untested**; their strengths are the connector's own notes | S24 |

## Image sources and licences (December 2026)

Read the licence itself before relying on any of these; summaries age.

| # | Claim | Status | Source |
|---|---|---|---|
| 25 | Pexels photos may be used commercially without credit and may be edited and adapted; selling unaltered copies and collecting content in bulk for machine learning are not allowed | Official | S16 |
| 26 | Pixabay content may be used without credit and modified into new works; not allowed: standalone resale, commercial use of recognisable trademarks on goods, misleading use; consent for people shown is the user's job. AI-generated uploads are accepted when labelled | Official | S17 |
| 27 | Unsplash restricts use of its photos in connection with machine learning or AI; the paid Unsplash+ licence lists machine learning and AI among uses that are not permitted | Official | S18 |
| 28 | FOTO POLSKA, the Polish Tourism Organisation's photo service, is free after login; its pictures are for illustrating Poland as a tourist destination, need a source credit, may not be sold, and are limited for commercial advertising; the extracts we read do not mention AI editing | Official, read as search extracts | S19 |
| 29 | Google Earth on the web generates images from its satellite, aerial and 3D views with Nano Banana 2; generated images stay inside Earth projects, with no download or sharing outside | Official | S20 |
| 30 | With web search alone an image model still imagines what a real place looks like; it needs reference images for visual accuracy | Third-party developer guide | S21 |
| 32 | No Pexels or Pixabay connector was listed in the connector registry; a web search for photos of one town returned stock pages with vague or missing place names, mixed with paid stock | Our run, one search | S23 |
| 33 | Both sites offer a programming interface that needs the user's own key; Pixabay's asks for results to be cached for 24 hours and forbids mass downloads | Official, read as search extracts | S16, S17 |
| 50 | A start frame comes alive in a video only where it shows something that can move, near the camera and large. A verified aerial photo of a city square gave a clip in which five of six buildings matched the photo throughout and none of the picture registered as moving, although trams and cars moved. A photo of a bridge seen from close by, with a river and low evening light, gave clips in which a quarter to a third of the picture moved | Our run, three clips; measured in the image-first-video skill (its claims 36 to 44) | S29, S31 |
| 51 | A photo carries a camera move only as far as it shows things in detail. In an 8-second flight from one aerial photo toward a skyline that the photo shows small and far away, the picture stayed the photo's for about 3 seconds; then the model drew a city of its own | Our run, one clip; measured in the image-first-video skill (its claim 42) | S31 |

## To test next, in order of value

1. A second and third scene for each job: a street with lettering, a night scene, water. (claim 7e)
2. Three takes of each job, to learn how often a take passes. (claim 7e)
3. A new view made with a second real photo of the area that gets revealed, to see whether the invented share falls. (claim 7d)
4. The same jobs through one other model from the list in `model-choice.md`. (claim 31)
5. A stock photo taken through all three checks and one frame job, end to end. (claim 32)
6. Re-calibrate the thresholds in `scripts/check_frame.py` on the new material.

## Sources

- S1: Model guides served by the ElevenLabs connector for the Nano Banana family, read 12 December 2026.
- S12: Our own run: three Seedance 2.5 clips of Zakopane from Wikimedia Commons photos, 12 December 2026.
- S16: Pexels licence pages and help centre, read 12 December 2026. https://www.pexels.com/license/ and https://www.pexels.com/creative-commons-images/ and https://help.pexels.com/hc/en-us/articles/360042790573-Can-I-sell-photos-or-videos-from-Pexels and https://pexels.com/terms-of-service
- S17: Pixabay Content License summary, read 12 December 2026. https://pixabay.com/service/license-summary/
- S18: Unsplash licence, Unsplash+ licence and help centre, read 12 December 2026. https://unsplash.com/license and https://unsplash.com/plus/license and https://help.unsplash.com/en/articles/2612332-what-do-you-mean-by-compiling-photos-to-replicate-a-similar-or-competing-service
- S19: FOTO POLSKA regulations, Polish Tourism Organisation. https://en.fotopolska.pot.gov.pl/?p=2846 and https://foto.polska.travel/upload/docs/regulamin_fotopolska.pdf
- S20: "Generate images with Nano Banana (Experimental)", Google Earth documentation, and Google's announcement of 30 July 2026. https://developers.google.com/maps/documentation/earth/nano-banana and https://blog.google/products-and-platforms/products/earth/transform-any-place-with-nano-banana-in-google-earth/
- S21: "Developer Guide: Nano Banana 2 with the Gemini Interactions API", Philipp Schmid. https://www.philschmid.de/nano-banana-2-interactions-api
- S22: Our own frame test: four Nano Banana 3 frames made from Zakopane photos and measured at full size with `scripts/check_frame.py`, 12 December 2026. See `examples.md`.
- S23: Our own follow-up on 12 December 2026: the same four frames measured again on previews, and a trial web search for stock photos of Zakopane.
- S24: Model notes in the ElevenLabs connector's own tool descriptions and its list of 37 image models, read 12 December 2026.
- S26: Our own skill test of 12 December 2026: a relit frame of Wawel castle in Kraków, made end to end by a lower-tier model following this skill, from "Krakow - Wawel from Vistula - 4.jpg" by Ingo Mehling (Wikimedia Commons, CC BY-SA).
- S31: Our own runs of 12 and 13 December 2026 with the image-first-video skill: three Veo 3.1 Lite clips from one aerial photo of the Świętokrzyski Bridge in Warsaw with the city skyline, by Arne Müseler (arne-mueseler.com), CC BY-SA 3.0 DE, from Wikimedia Commons. See that skill's `examples.md`.
- S29: Our own test of 12 December 2026, run with the image-first-video skill: one Seedance 2.5 clip from a Wikimedia Commons aerial photo of Plac Konstytucji in Warsaw (2022, Emptywords, CC BY-SA 4.0), with its movement and its buildings measured. See that skill's `examples.md`.
- S33: Our own synthetic checks of 13 December 2026: the script cases in this skill's `evals/`, and painted test scenes with towers removed or added, parts swapped for another place, thin additions, and previews at two JPEG qualities, run through `scripts/check_frame.py`.
