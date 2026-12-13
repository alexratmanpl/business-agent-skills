# Provider notes: ElevenLabs connector

Exact steps for clips, music, checks and the edit through the ElevenLabs connector (tools named `creative_*` and `account_get_usage`). Written from our own sessions on 12 and 13 December 2026 [S12] [S25] [S31]. Tool names and parameters change: if a call is refused, read the tool's current description and the model's settings instead of guessing. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made.

Contents: [Ground rules](#ground-rules) · [1 One flow](#1-one-flow-for-the-film) · [2 Look up models](#2-look-up-models-and-prices) · [3 A clip](#3-generate-a-clip) · [4 Scripts in the sandbox](#4-put-the-scripts-into-the-sandbox) · [5 Check a clip](#5-check-a-clip) · [6 Look at a sheet](#6-look-at-a-sheet-or-a-frame) · [7 Music](#7-music) · [8 The edit](#8-the-edit) · [9 Tier A crops](#9-tier-a-crops-without-the-frames-skill) · [10 Money](#10-money)

## Ground rules

- **Free:** creating flows and nodes, wiring, estimates, reading results, image-transform nodes.
- **Paid:** running a video, music or image-model node, and sandbox time (about 1 credit per second).
- **Never repeat a paid call to "retry" it.** A second call starts and charges a second generation. If a run seems slow, read its status.
- **Estimate before every paid run** (`estimate_only: true`), compare it with the budget, and stop if it does not fit.
- **Label every node** so the user can read the canvas: "SHOT 2 - time shift (Veo 3.1 Lite, 720p, 4 s)".
- The clips stay in the provider's workspace. Where your own shell can reach their download addresses and the user agrees to the download, fetch a clip and run this skill's scripts on it locally, which costs nothing. Otherwise the sandbox is the place to run them.
- A sandbox command is stopped after 180 seconds and charged all the same. Keep each command short, and write pictures in a separate command from a long check.

## 1. One flow for the film

Nodes on different flows cannot be wired together, so the frames and the clips must sit on one flow. Work in the flow where the frames were made. If a frame lives on another flow, copy it in by its generation id:

```
creative_add_flow_asset_node(flow_id, generation_id="<frame's generation id>", modality="image",
                             label="s1_first - real photo, crop")
```

A new film with no frames yet starts with `creative_create_flow(name="[Subject] - film")`.

## 2. Look up models and prices

- `creative_get_flow_node_types()` lists every model the workspace can run. The list is long; pick out the video-generation entries.
- `creative_get_model_schema(node_type="video-generation", model_id="...")` returns the settings (sizes, lengths, sound) and the input ports. A model that takes both pins lists `start_frame` and `end_frame`.
- `creative_get_model_guide(model_id="...")` explains how to prompt it. Read it before the first prompt for a model.
- A price needs a node: add the node, wire it, and run it with `estimate_only: true`. Nothing is generated or charged. You do not have to price every model: rank the candidates with the table in `model-choice.md`, then get live estimates for the one you would pick and the next one up.

## 3. Generate a clip

```
creative_add_flow_node(flow_id, node_type="video-generation", model_id="veo-3.1-lite-generate-001",
    label="SHOT 1 - time shift (Veo 3.1 Lite, 720p, 4 s)",
    prompt="<motion between the frames, what stays stable, sound>",
    model_parameters={"duration_secs": 4, "aspect_ratio": "16:9", "resolution": "720p", "generate_audio": false})
creative_connect_flow_nodes(flow_id, edges=[
    {"source_node_id": "<first frame node>", "target_node_id": "<video node>", "target_port": "start_frame"},
    {"source_node_id": "<last frame node>",  "target_node_id": "<video node>", "target_port": "end_frame"}])
creative_run_flow_nodes(flow_id, node_ids=["<video node>"], estimate_only=true)
# show or compare the estimate, then:
creative_run_flow_nodes(flow_id, node_ids=["<video node>"])
creative_get_flow_run_status(flow_id, session_ids=[...])     # wait the suggested seconds between polls
```

- **Name the port on every frame edge.** Left to itself the wiring can put a frame on a reference input instead of a pin.
- **A live shot is wired at `start_frame` only.** Leave `end_frame` empty.
- **A silent draft** sets `"generate_audio": false`. On Veo 3.1 Lite that cut the estimate for 4 seconds from 1,212 credits to 727.
- Veo 3.1 Lite also takes `"negative_prompt"` in `model_parameters`: plain nouns for what must not appear (`models.md`, "Wording rules").
- Setting names differ by model. The example is Veo 3.1 Lite. Gemini Omni Flash 1.2 takes `duration_secs` (3 to 15), `resolution` (`360p`, `720p`, `1080p`, `4k`) and `aspect_ratio`, and has an extra `images` port for references that must stay empty when the two pins are used. Seedance 2.5 takes `duration_secs` (4 to 30), `resolution` (`480p` to `4k`), `aspect_ratio` (`auto` keeps the shape of the start frame) and `generate_audio`, and has the ports `start_frame`, `end_frame`, `reference_images`, `reference_videos` and `reference_audios`. Read the schema of any other model.
- Seedance 2.5 refuses a reference together with a start or end frame. The estimate shows it as a blocking error, so estimate before you plan around a reference clip.
- A node's stored settings can list keys that an update refuses (a Veo node shows `enhance_prompt`). When you change settings, send only the keys the schema names.
- A video node always makes one take.
- Both frames need the same shape. They may differ in pixel size.
- Clips took from under a minute to several minutes. Poll the status; do not start the node again.
- After the first clip, read the charge before starting the others. The run result and the run status carry the price of each generation (`credit_costs`); the account counter can lag by a minute or more, so use it for the total at the end.
- Not every model has a switch for sound. Gemini Omni Flash 1.2 returned a sound track although none was asked for. `check_clip.py` prints whether a clip has sound, and the edit drops clip sound with `"clip_audio_gain_db": null`.

## 4. Put the scripts into the sandbox

`creative_execute_sandbox` runs commands in an offline workspace with ffmpeg, ffprobe and Python (numpy, pillow, librosa). It cannot read this skill's files, so each script you need is written into it once per sandbox session:

1. Read the script from this skill's `scripts/` folder and send a command of this shape, with the file's text between the two marker lines, unchanged:

   ```
   mkdir -p /workspace/tools && cat > /workspace/tools/check_clip.py <<'PYEOF'
   ...the whole file...
   PYEOF
   md5sum /workspace/tools/check_clip.py
   ```
2. Compare the printed checksum with `scripts/MD5SUMS`. If it differs, the copy is damaged, which happens: in one run a single word went missing from a 10,000-character script. Send the file again, or find the damaged line and repair it; either way the checksum must match before the script is used. Never change a script in the sandbox to make it behave differently.
3. Keep the `session_id` from the result and pass it on every later call; the session keeps `/workspace/tools` for hours. Without the `session_id` you get an empty workspace.

Send one script per command: a command holds 30,000 characters, and the largest script is about 22,000. The clip check needs three files in the same folder, `check_clip.py`, `motion_profile.py` and `clip_pictures.py`; the edit needs `beat_grid.py` and `assemble.py`.

## 5. Check a clip

```
creative_execute_sandbox(flow_id, session_id=..., wait_seconds=60,
  inputs=[{"node_id": "<video node>", "filename": "shot1.mp4"},
          {"node_id": "<first frame node>", "filename": "s1_first.png"},
          {"node_id": "<last frame node>", "filename": "s1_last.png"}],
  description="Check shot 1 against its two frames",
  command="timeout 150 python3 /workspace/tools/check_clip.py /workspace/in/shot1.mp4 --first /workspace/in/s1_first.png --last /workspace/in/s1_last.png --shot still --sheet \"$OUT/shot1_check.jpg\"; echo \"exit status $?\"")
```

- Inputs can be named by `node_id` (a node on this flow with a finished result), `generation_id` or `content_asset_id`. A clip or frame that lives on another flow has to be named by its generation id; `creative_get_flow_node` on that flow lists it. A frame file may arrive as `.png` or `.jpg`; if the command cannot find it, list `/workspace/in`.
- For a zoom, slide or tilt cut from one photo, add `--source /workspace/in/photo.jpg --region L,T,R,B` with the photo as a further input.
- For a live shot, leave out `--last`, say `--shot live`, add `--hold name=L,T,R,B` once for each fixed thing to follow, and `--look "$OUT/shot1_look"` for the half-second sheets. Most of the time goes into the fixed things. On a two-core machine the whole check took 18 seconds for a 4-second 720p clip with six things and 38 seconds for an 8-second one, against 5 and 8 seconds without any. The sandbox ran an earlier version of the check at about half the speed of that machine; this version has not been timed there. For a clip longer than 8 seconds, run the check twice with half of the `--hold` boxes each, so that neither run comes near the limit.
- The command prints the script's exit status, because the sandbox reports a failed command in its result instead of raising it: 0 is PASS or LOOK, 1 is FAIL, and 2 means the check did not run (also when `timeout` stopped it, which prints 124).
- If the result says `running`, wait for it with `creative_get_sandbox_run`; do not start it again.

## 6. Look at a sheet or a frame

Image files written to `$OUT` become nodes on the flow, and other file types are not kept. Such a node has no preview of its own. To look at it, wire it into an image-transform node whose only step draws it, run that node (free) and open the render:

```
creative_add_flow_node(flow_id, node_type="image-transform", model_id="eleven_image_transform",
    connect_from=["<sheet node>"], label="VIEW - shot 1 check sheet",
    model_parameters={"ops": [{"type": "place", "asset": "source", "x": 0, "y": 0, "width": 1, "height": 1, "fit": "contain"}]})
creative_run_flow_nodes(flow_id, node_ids=["<viewer>"])
creative_get_generations(flow_id, generation_ids=["<generation id from the run>"])
```

- Ask for one generation per `creative_get_generations` call when you need to see detail: the preview is about 1,000 pixels on its long side, and smaller when several are requested at once.
- The contact sheets from `check_clip.py` are wide for this reason, and its `--look` sheets hold only four frames each. View the look sheets one per call.
- `creative_get_generations` also shows frames and other image renders directly. For a clip it reports status and size; judge the clip from its contact sheet.

## 7. Music

```
creative_add_flow_node(flow_id, node_type="music", model_id="eleven_music_v2_5",
    label="MUSIC - 20 s, 120 BPM",
    prompt="<genre, mood, instruments, a steady stated tempo>",
    model_parameters={"duration_seconds": 20, "lyrics_type": "instrumental", "instrumental": true})
creative_run_flow_nodes(flow_id, node_ids=["<music node>"], estimate_only=true, generations_count=1)
creative_run_flow_nodes(flow_id, node_ids=["<music node>"], generations_count=1)
```

Pass `generations_count: 1`: left unset, the tool makes several takes and charges for each. Describe how the music sounds (genre, energy, instruments, tempo), not what the film shows. Make the track a few seconds longer than the film. A 16-second track was estimated at 220 credits and charged 120.

## 8. The edit

In one sandbox session that holds `beat_grid.py` and `assemble.py`:

1. **Beat grid:** input the music node as `music.mp3`, then `python3 /workspace/tools/beat_grid.py /workspace/in/music.mp3 --every 4 --until 20`. It prints the tempo, where the first beat falls, and a cut point every four beats on a steady grid. If it says the beats are not steady, check the cut points by ear or ask for music with a plainer beat.
2. **Plan:** write `/workspace/plan.json` with a heredoc, as in `edit-and-sound.md`. Give clips, stills and music by their full paths (`/workspace/in/shot1.mp4`; a frame node used for an edit-made move is an input like any other), set `"output": "/workspace/film.mp4"`, and make a shot a whole number of beats long where its movement allows. Clips of different sizes are scaled and cropped to `"size"`; clips without sound are filled with silence.
3. **Encode once:** `python3 /workspace/tools/assemble.py edit /workspace/plan.json && cp /workspace/film.mp4 "$OUT/film_v1.mp4"`. The script prints the length, the size and whether the file has sound.
4. **Title:** draw it as a transparent picture of the output size and list it under `"overlays"` in the plan. The sandbox has the DejaVu fonts:

   ```
   python3 - <<'PY'
   from PIL import Image, ImageDraw, ImageFont
   W, H = 1280, 720
   img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
   f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 96)
   text = "Zakopane"; w = d.textlength(text, font=f)
   d.text(((W - w) / 2, H * 0.72), text, font=f, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 160))
   img.save("/workspace/title.png")
   PY
   ```
5. The film appears on the flow as a new video node. Label it "FILM - [title], [length]". Give the user the flow link; that is where they watch and download it.

Look at the film as well: run `check_clip.py` on it with `--shot film`, `--samples` set to two per shot and no pins, write the sheet to `$OUT`, and look at it (section 6). For a film the script judges nothing about movement: the sheet is for your eyes. Look at the frames on both sides of every cut as well; `ffmpeg -i film.mp4 -vf "select='gt(scene,0.25)',showinfo" -an -f null -` lists the times where the picture really cuts, to compare with the plan.

## 9. Tier A crops without the frames skill

A plain crop of a verified photo needs no image model:

```
creative_add_flow_node(flow_id, node_type="image-transform", model_id="eleven_image_transform",
                       connect_from=["<photo node>"], label="s1_first - real photo, crop")
creative_update_node(flow_id, node_id="<new node>", model_parameters={
  "canvas": {"width": 1920, "height": 1080},
  "ops": [
    {"type": "crop", "input": "source", "output": "source", "left": 0.33, "top": 0.0, "right": 0.114, "bottom": 0.0},
    {"type": "place", "asset": "source", "x": 0, "y": 0, "width": 1, "height": 1, "fit": "cover"}],
  "output_width": 1920, "output_height": 1080})
creative_run_flow_nodes(flow_id, node_ids=["<new node>"])      # free
```

`left`, `top`, `right`, `bottom` are the shares cut away from each edge. What remains must have the canvas shape. Use `"fit": "cover"` so the canvas is filled to the last pixel. A photo gets onto the flow with `creative_attach_reference_file(url=<direct link to the file>, flow_id=...)`.

## 10. Money

- `account_get_usage()` first, before choosing models, and after each paid run: remaining credits are `character_limit` minus `character_count`. The difference between two readings is what the run really cost. The balance is a harder limit than the user's stated budget; mention it if the two differ.
- Budget by the estimate, report the charge. Many of our clips were charged half of their estimate, and some the whole of it.
- If an estimate is above the budget, stop and say so. Choose a cheaper model, a smaller size or a shorter clip instead of hoping the charge comes in under.
- Keep a small table as you go: step, estimate, charge, credits left.
