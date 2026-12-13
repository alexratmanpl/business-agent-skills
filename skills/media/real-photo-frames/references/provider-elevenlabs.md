# Provider notes: ElevenLabs connector

Exact steps for making and checking frames through the ElevenLabs connector (tools named `creative_*` and `account_get_usage`). Written from our own sessions on 12 December 2026 [S22] [S23]. Tool names and parameters change: if a call is refused, read the tool's current description and the model schema instead of guessing. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made.

Contents: [Ground rules](#ground-rules) · [1 A flow](#1-a-flow-to-work-on) · [2 Photo in](#2-get-a-photo-in) · [3 Crop](#3-crop-a-real-frame-free) · [4 Look](#4-look-at-a-result) · [5 Generate](#5-generate-a-frame-with-an-image-model) · [6 Quick check](#6-quick-check-here-free) · [7 Full-size check](#7-full-size-check-in-the-sandbox) · [8 Extend](#8-extend-canvas-and-restore) · [9 Money](#9-money)

## Ground rules

- **Free:** creating flows and nodes, attaching files, image-transform nodes (crop, canvas), estimates, reading results.
- **Paid:** running an image-model node, and sandbox time (about 1 credit per second).
- **Never repeat a paid call to "retry" it.** A second call starts and charges a second generation. If a run seems slow, read its status.
- **Always pass `generations_count: 1`** when running an image-model node. Left unset, the tool makes 4 variations and charges for 4.
- **Label every node** (`label`) so the user can read the canvas: "REAL PHOTO 1 - [title], [author], [licence]", "REAL FRAME s1_first - crop", "FRAME s1_last - relight (generated)".
- Keep one flow per job. Nodes on different flows cannot be wired together.

## 1. A flow to work on

`creative_create_flow(name="[Place] - frames")` returns a `flow_id`. Pass it to every later call.

## 2. Get a photo in

- **From a link:** `creative_attach_reference_file(url=<direct link to the image file>, flow_id=..., name="...")`. The link must point at the file itself, not at a page. It returns a node id for the photo.
- **Wikimedia Commons:** give the connector an address that needs only the file name: `https://commons.wikimedia.org/wiki/Special:FilePath/File_name_with_underscores.jpg?width=3840`. This worked in a run where the direct thumbnail address was refused with "too many requests" (HTTP 429), and full-size originals were refused in an earlier one. If the original is narrower than 3840 pixels, ask for 1920 or 1280. The direct thumbnail address is the fallback; it can be built from the file name too:

  ```bash
  python3 -c "import hashlib,urllib.parse,sys; n=sys.argv[1].replace(' ','_'); h=hashlib.md5(n.encode()).hexdigest(); q=urllib.parse.quote(n); print(f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/3840px-{q}')" "Example file name.jpg"
  ```

  Author and licence are on the file page. If your fetch tool cannot open it, take them from a search result or a mirror that quotes the page, write "licence version to confirm on the file page" in the frame record, and give the user the page link.
- **From the user's computer:** `creative_upload_flow_reference` shows the user a file picker; the node stays empty until they pick a file.
- **Already in the workspace library:** `creative_get_available_assets(search="...")`, then `creative_add_flow_asset_node(content_asset_id=..., modality="image")`.

Then relabel the node with title, author and licence.

## 3. Crop a real frame (free)

Add an image-transform node wired to the photo, then set its recipe.

```
creative_add_flow_node(flow_id, node_type="image-transform", model_id="eleven_image_transform",
                       connect_from=[<photo node>], label="REAL FRAME s1_first - crop")
creative_update_node(flow_id, node_id=<new node>, model_parameters={
  "canvas": {"width": 1920, "height": 1080},
  "ops": [
    {"type": "crop", "input": "source", "output": "source",
     "left": 0.33, "top": 0.0, "right": 0.114, "bottom": 0.0},
    {"type": "place", "asset": "source", "x": 0, "y": 0, "width": 1, "height": 1, "fit": "cover"}
  ],
  "output_width": 1920, "output_height": 1080
})
creative_run_flow_nodes(flow_id, node_ids=[<new node>])        # free; no generations_count needed
```

- `left`, `top`, `right`, `bottom` are the shares **cut away** from each edge of the photo. Work them out so that what remains has the canvas shape: remaining width × photo width ÷ (remaining height × photo height) should equal 16 ÷ 9 for a 16:9 canvas.
- Use `"fit": "cover"`. With `contain`, a crop whose edge fell between pixels left a transparent column that later showed up as a false difference.
- For a frame that uses the whole photo, leave out the crop step.
- Choosing a crop from a very wide photo: look at the whole photo first (section 4), read off where the subject begins and ends as shares of the width, and set `left` and `right` so that what remains has the frame shape with the subject and the anchors at both edges inside it. Look at the crop render before paying for anything.
- For 9:16 use a canvas of 1080×1920.

## 4. Look at a result

`creative_get_generations(flow_id, generation_ids=[...])` shows a preview of each finished render (up to 4 per call) and names a local file for it ("Image source: ..."). The generation id comes from the run result, or from `creative_get_flow_node(flow_id, node_id)` under `generations`.

A photo node or a file written by the sandbox has no generation of its own. To look at it, wire it into an image-transform node whose only step draws it, run that node (free) and open its render:

```
creative_add_flow_node(flow_id, node_type="image-transform", model_id="eleven_image_transform",
    connect_from=["<photo node>"], label="VIEW - whole photo",
    model_parameters={"ops": [{"type": "place", "asset": "source", "x": 0, "y": 0, "width": 1, "height": 1, "fit": "contain"}]})
creative_run_flow_nodes(flow_id, node_ids=["<viewer>"])
```

A preview is about 1,000 pixels on its long side when one generation is requested, and smaller when several are requested in one call. Ask for one at a time when you need detail or will measure.

## 5. Generate a frame with an image model

```
creative_get_model_guide(model_id="gemini-nano-banana-3")           # once, before prompting
creative_get_model_schema(node_type="image-generation", model_id="gemini-nano-banana-3")
creative_add_flow_node(flow_id, node_type="image-generation", model_id="gemini-nano-banana-3",
                       connect_from=[<real frame node>],            # second reference: add it here too
                       label="FRAME s1_last - relight (generated)",
                       prompt="<the prompt from frame-jobs.md>",
                       model_parameters={"aspect_ratio": "16:9", "resolution": "2K"})
creative_run_flow_nodes(flow_id, node_ids=[<node>], estimate_only=true, generations_count=1)
# tell the user the estimate, or compare it with the budget, then:
creative_run_flow_nodes(flow_id, node_ids=[<node>], generations_count=1)
creative_get_flow_run_status(flow_id, session_ids=[...])           # wait the suggested seconds between polls
```

- Input pictures arrive on the port `images`. With `connect_from` the wiring is automatic; to add a reference later use `creative_connect_flow_nodes` with `target_port: "images"`.
- "2K" at 16:9 came back as 2720×1530. Give `aspect_ratio` explicitly.
- A frame took about one to two minutes.

## 6. Quick check here (free)

Open the real frame and the generated frame with `creative_get_generations`, note the two local files it names, and run the script from this skill on them:

```bash
python3 scripts/check_frame.py same <real preview file> <generated preview file> --sheet /tmp/s1_last_check.jpg
```

Then open the sheet and look at it. Previews are about 1,000 pixels wide and compressed; `verification.md` shows that they gave the same verdicts as the full-size files. For an extend, a look that the previews ask for on account of redrawn tiles is settled by the full-size check of section 7. Write "checked on previews" in the frame record.

## 7. Full-size check in the sandbox

`creative_execute_sandbox` runs commands in an offline workspace that has Python with numpy and pillow. It cannot read files from this skill, so the script has to be written into it once per sandbox session:

1. Read `scripts/check_frame.py` and send it in a command of this shape, with the file's text between the two marker lines, unchanged:

   ```
   mkdir -p /workspace/tools && cat > /workspace/tools/check_frame.py <<'PYEOF'
   ...the whole file...
   PYEOF
   md5sum /workspace/tools/check_frame.py
   ```
2. Compare the printed checksum with the one in `scripts/MD5SUMS`. If it differs, the copy is damaged, which happens with long scripts. Send the file again, or find the damaged line and repair it; either way the checksum must match before the script is used. Never change the script in the sandbox to make it behave differently.
3. Keep the `session_id` from the result and pass it on every later call. The session keeps `/workspace/tools` for hours.
4. Run the check, naming the inputs by generation id:

   ```
   creative_execute_sandbox(flow_id, session_id=..., wait_seconds=60,
     inputs=[{"generation_id": "<real frame>", "filename": "real.png"},
             {"generation_id": "<generated frame>", "filename": "made.jpg"}],
     description="Compare the generated frame with the real photo",
     command="python3 /workspace/tools/check_frame.py same /workspace/in/real.png /workspace/in/made.jpg --sheet \"$OUT/s1_last_check.jpg\"")
   ```

Image files written to `$OUT` become nodes on the flow; other file types are not kept. One pass over four 2720×1530 frames took about 45 seconds. If a run returns `running`, wait for it with `creative_get_sandbox_run`; do not start it again.

## 8. Extend: canvas and restore

Build the padded canvas with a free image-transform node:

```
"canvas": {"width": 1920, "height": 1080, "background": "#ffffff"},
"ops": [{"type": "place", "asset": "source", "x": 0, "y": 0, "width": 1, "height": 1, "fit": "contain"}],
"output_width": 1920, "output_height": 1080
```

Here `contain` is right: the whole photo sits in the middle and the rest is white. Feed that render to the image model with the extend prompt. A 4:3 photo on a 16:9 canvas occupies the box `0.125,0,0.875,1`; in general the photo's width share is (photo width ÷ photo height) ÷ (canvas width ÷ canvas height).

To put the real photo back over its place, run the full-size check with `contains ... --expect 0.125,0,0.875,1 --composite "$OUT/s3_first_final.png"`. The new node is the frame to use. A frame that fails the check gets no composite: there is then no new node, and the frame is rejected.

## 9. Money

- `account_get_usage()` first, before choosing a model, and again after the last paid run: remaining credits are `character_limit` minus `character_count`. The balance is a harder limit than the user's stated budget; mention it if the two differ.
- An estimate is free and only leaves an unrun node on the flow, so get one while planning. If you may not create anything yet, quote the prices in `model-choice.md` and call them a dated ceiling.
- The estimate was an upper bound in our runs: three of four frames were charged half of it. Budget by the estimate, report the charge.
- If an estimate is above the budget, stop and say so. Lower the resolution or choose a lighter job instead of hoping the charge comes in under.
