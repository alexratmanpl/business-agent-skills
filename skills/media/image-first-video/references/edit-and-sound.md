# Edit and sound

The generator gives you material; the edit puts it in order and binds it with sound. It cannot rescue shots in which nothing moves: that is decided at the frame and the clip. Our own test showed it: a correct cut on a music grid, made mostly of still moves, was judged no better than the uncut clips [S30]. Makers who do this for a living all finish in a real editor [S6]; here the editor is ffmpeg, driven by `scripts/assemble.py`. The runs called ours in this file are this skill's own tests: say so when you cite one, and never present one as something the user made.

## Working defaults

These are conventions from practitioners, not measured laws. Treat them as a starting point and adjust to the piece. [S14]

- **Open on the best thing.** The first one to three seconds decide whether a viewer stays, so start on the strongest image already in motion. No fade-in, no logo, no slow establishing shot.
- **Shot length follows the movement.** In a film of a place, let a live shot run 4 to 8 s, for as long as it holds and moves, and keep a still move to 2 or 3 s. The short-form habit of 1.5 to 3 s a shot [S14] did not help our films of places; it may suit other genres, such as a product montage.
- **Change something at every cut:** scale (wide, medium, detail), direction of motion, or subject. Two similar shots in a row feel like one long shot.
- **15 to 20 s in total** for a promo, unless the brief says otherwise.
- **End on the most iconic frame** and hold it for the title.

## Music first

Choose or generate the music before the final trims, because the cut points come from it.

1. Get a track of the right length and mood. If you generate it, ask for a clear, steady beat and say the tempo.
2. Find the beat grid:
   ```bash
   python3 scripts/beat_grid.py music.mp3 --every 4 --until 18
   ```
   At 120 BPM a beat is 0.5 s, so a 5-second shot is 10 beats long, and `--every 4` lists a possible cut point every 2 seconds. The script fits one steady grid to the beats it finds and counts it back to the start of the track, so the first cut point can be the first beat even when the tracker missed it. If it reports that the beats are not steady, check the grid by ear.
3. Start the first shot on a beat, and set a shot's length to a whole number of beats where its movement allows. Do not cut a move short to hit a beat. Give the last shot one or two beats more, so the title has time to be read.

One music bed across the whole piece is what turns separate clips into one film. Per-clip generated sound with hard cuts between clips is audible as seams. Clips kept from silent drafts bring no sound of their own, which costs less and leaves nothing to fight the music.

## Sound layers

- Music bed at about −3 dB.
- The clips' own ambience underneath at about −12 dB, or dropped entirely (`"clip_audio_gain_db": null`) if it fights the music.
- A short fade-out at the end.

## The plan file

```json
{
  "output": "final.mp4",
  "size": [1280, 720],
  "fps": 24,
  "clips": [
    {"file": "s1.mp4", "start": 0.0, "end": 1.0},
    {"file": "s1.mp4", "start": 1.0, "end": 4.0, "speed": 3.0},
    {"file": "s1.mp4", "start": 4.0, "end": 5.0},
    {"file": "s2.mp4", "start": 0.2, "end": 2.2},
    {"image": "s5_detail.png", "seconds": 2.0, "from": [0.30, 0.20, 0.70, 0.60], "to": [0.20, 0.10, 0.80, 0.70]}
  ],
  "clip_audio_gain_db": -12,
  "music": {"file": "music.mp3", "gain_db": -3},
  "video_filter": "eq=contrast=1.06:saturation=1.12",
  "overlays": [{"file": "title.png", "start": 15.0, "end": 18.0}],
  "fade_out": 0.4
}
```

```bash
python3 scripts/assemble.py edit plan.json
```

- **Trims:** `start` and `end` are seconds inside the source clip. Trim away the early hold on the last frame unless you want it.
- **Speed ramp:** the first three entries above play the first second at normal speed, the middle three seconds at triple speed, and the last second at normal speed. That is recipe 11.
- **A move over a still (recipe 14):** an entry with `image` instead of `file` is rendered by the script itself, with no video model. `from` and `to` are crop boxes (left, top, right, bottom as shares of the image) that must both have the shape of the output; the script says what height a box needs if one does not. A smaller `from` than `to` pulls back, the reverse pushes in, equal sizes slide or tilt, and leaving `to` out holds the still. `ease` is `linear` (default, best when cutting on motion), `inout` or `out` (comes to rest, for the last shot).
- **Grade:** `video_filter` applies one filter chain to every clip. Keep it light and identical across shots, so the piece looks like one film without changing what is in the picture. Raising contrast and saturation a little is usually enough.
- **Titles and credits:** draw them as a transparent PNG at the output size and list them under `overlays`. Never ask the video model for exact text.
- **One encode:** everything happens in a single pass. Do not re-encode a finished file to add something; change the plan and run it again.

If the clips need no edits at all, join them without re-encoding and with a check that every frame is identical:

```bash
python3 scripts/assemble.py join out.mp4 s1.mp4 s2.mp4 s3.mp4
```

## Before you call it finished

- Watch the frames on both sides of every cut. A cut inside a warp or a hold looks wrong.
- Run `scripts/motion_profile.py film.mp4 --cuts` with your cut times. Most of the film's length should read "alive"; a run of "still picture" lines is a slideshow, however good the cuts. Its crossing line does not see across a cut: each clip was checked for that before the edit.
- Check the length, that sound is present, and that the title is readable at phone size.
- Look at the first two seconds once more on their own.
