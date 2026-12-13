# Examples

Real runs with measured results. Use them to see what a finished piece of work looks like, not as templates to copy word for word. They are this skill's own test runs: when you cite one to a user, say so, and never present it as something the user made. Source codes like [S22] point to `facts.md`.

## 1. Four frames made from three real photos

12 December 2026 · Nano Banana 3 through the ElevenLabs connector · 16:9 at 2K (2720×1530) · one take per job · every result measured at full size with `scripts/check_frame.py`. [S22]

The complaint behind this run: a video cut from honest encyclopedia photos of Zakopane looked real and dull. The question was whether an image model can make a better frame out of a real photo without losing the place.

| Job | Starts from | Asked for | Measured | Verdict |
|---|---|---|---|---|
| Relight | The wide view from the hill (a crop of a 2006 panorama) | Midday turned into golden hour, sun low on the right; every shape kept | Outline match 0.93; zoom ×1.000; no shift; warmth +58 and brightness -18 on a 0 to 255 scale | **Pass.** Same picture, new light |
| Clean-up | A street frame | Black rubbish bags at a lamp-post base removed; everything else kept | Outside the edit box: SSIM 0.998, outline 1.00, no redrawn tiles. The changed patch was 1.2% of the frame | **Pass.** The rest is a copy of the photo |
| Extend | A whole 4:3 cable-car photo centred on a white 16:9 canvas | The two white side bands filled in; the photo untouched | Photo found exactly where it was placed; SSIM 0.997 inside it. A quarter of the frame is new | **Pass.** The real photo was then put back over the centre |
| New view | The wide view plus a close crop of the main massif as a second reference | A drone view from above and beyond the hilltop trees, landmarks unchanged | Both landmarks found at the same size and place (0.97 to 1.00). But 52% of the frame was redrawn and 26% was clearly different content | **Landmarks pass; the foreground is generated** |

What the new view really was: the model kept sky, ridge and far slopes exactly, removed the trees, the lamp post and the railing, and painted a valley floor where they had been. It looks right, and a local would still spot invented meadows. The fix is a real photo of that valley as a further reference.

Cost: 1,222 credits for the four images (the estimate tool had said 1,985) and about 140 credits of sandbox time for the checks, including re-runs while the check script was being finished.

Two things the run taught about tooling: the real frame had a one-pixel transparent column from a fractional crop, which the check flagged at the left edge until the crop was redone; and the connector would have made four variations of every image if the count had not been set to one.

## 2. The frame record from that run

| Frame | File or asset | Made by | From (photo, author, licence) | Model and prompt in short | Check | Label | Tier |
|---|---|---|---|---|---|---|---|
| wide_day | flow node, 1920×1080 | crop | "Panorama Tatr z Gubałówki" (2006), Daro998, CC BY-SA 3.0, Wikimedia Commons | none | real pixels | Real photo | A |
| wide_golden | flow node, 2720×1530 | relight | the same crop | Nano Banana 3, "golden hour, sun low on the right, keep every shape" | `same`, full size: outline 0.93, not reframed, pass | Real photo, relit by AI | B |
| street_clean | flow node, 2720×1530 | clean-up | "2024 Zakopane Krupówki, 1" (2024), Cybularny, CC0, Wikimedia Commons | Nano Banana 3, "remove the black bags at the lamp post" | `same --edit`, full size: outside the box SSIM 0.998, pass | Real photo, retouched | B |
| cablecar_wide | flow node, 1920×1080 | extend, real photo restored | "2022 Myślenickie Turnie, kolejka, 6" (Kasprowy Wierch cable car, 2022), Cybularny, CC0, Wikimedia Commons | Nano Banana 3, "fill the white side bands" | `contains`, full size: photo in place, 0.997, pass | Real photo in the centre, edges generated | B |
| wide_above | flow node, 2720×1530 | new view | the wide crop plus a close crop of the massif | Nano Banana 3, "drone risen forty metres beyond the trees" | `anchor`, full size: two landmarks 0.97 to 1.00; 26% clearly different | Based on a real photo; landmarks checked; foreground generated | B |

Credits to carry with anything published from these: the panorama is CC BY-SA, so the relit and new-view frames are adaptations under the same licence, with the author named.

## 3. A relight prompt in full

The prompt that produced `wide_golden`, as an example of how much to name in Keep:

> Edit the provided photograph of the Tatra mountains seen from Gubałówka hill above Zakopane.
>
> Change: only the light and the time of day. Turn the flat midday light into golden hour, about forty minutes before sunset, with the sun low and outside the frame on the right-hand side. Warm, low side light rakes across the rock faces and ridges and catches the tips of the spruce trees; the slopes facing left fall into soft blue shadow; the haze over the valley becomes a thin golden mist; the sky turns a deeper blue toward the top and warm near the horizon, and the same clouds are lit warm from the right.
>
> Keep: every shape exactly as it is - the outline, order and proportions of the mountain ridge, the foothills and valley, the town, the position and shape of every spruce tree, the lamp post and the white railing at the bottom right, the shape and position of every cloud, the camera position, framing and lens. Add nothing and remove nothing.
>
> Do not change the input aspect ratio. Match the original photograph seamlessly, as if it were taken from the same tripod later the same day.
