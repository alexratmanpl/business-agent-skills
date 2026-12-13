# The handoff between the two skills

`image-first-video` plans the film and sends a **frame order**. `real-photo-frames` finds and makes the frames and answers with them and a **frame record**. Both are plain tables, and this file is the same in both skills, so each side knows what the other expects. Either table also works by hand when only one of the skills is installed.

## Frame order

One row per frame, written by whoever needs the frames.

| Frame | Shot | Role | Place and subject | Shape | Must show | Room for motion | Look | Partner | Lowest tier |
|---|---|---|---|---|---|---|---|---|---|
| s1_first | 1 | first, live shot | The river, the tram bridge and the skyline behind | 16:9, at least 1280×720 | A tram on the bridge in the near third; water; the skyline far off | The camera glides forward over the bridge; the tram crosses | Golden hour; relight if the photo is flat | none | B |
| s2_first | 2 | first | The range seen from the hill | 16:9, at least 1280×720 | Close on the summit | Widens to s2_last | Golden hour | s2_last, a nested crop of the same picture | B |

- **Role** is first or last, and says when the frame starts a live shot: such a frame needs something that can move, near and large.
- **Must show** and **Room for motion** say what the picture has to contain and where the camera or the subject will travel, so the frame is chosen for the move and not only for its looks.
- **Partner** names the other frame of a shot pinned at both ends. The two must read as one shot.
- **Lowest tier** is the lowest realism tier the user accepts: A (a plain crop of a verified photo), B (a real photo improved by an image model and checked against it) or C (generated, only with the user's explicit yes).

## Frame record

One row per delivered frame, written by whoever made it.

| Frame | File or asset | Made by | From (photo, author, licence, link) | Model and prompt in short | Check | Label | Tier |
|---|---|---|---|---|---|---|---|
| s2_first | flow node abc | relight | Panorama from the hill, A. Author, CC BY-SA 3.0, link | Nano Banana 3, "golden hour, sun low on the right" | `same`: outline 0.93, not reframed, pass | Real photo, relit by AI | B |

- **Made by** is the job: crop, relight, clean-up, extend, new view, or generated.
- **Check** carries the job of the frame check, its main numbers and its verdict. A generated frame without a check is not ready to be wired into a paid clip.
- **Label** is the honest wording for the report. A frame that an image model touched is never called a photograph.

With the frames come the side-by-side sheet of every generated frame, the identity anchors of each place, the credit line each licence asks for, what the frames cost, and anything that could not be verified.
