#!/usr/bin/env python3
"""Join or edit clips with a single ffmpeg pass.

  python3 assemble.py join out.mp4 a.mp4 b.mp4 c.mp4    # no re-encode; checks every frame is identical
  python3 assemble.py edit plan.json                    # trims, speed changes and music, encoded once

plan.json for `edit`:
{
  "output": "final.mp4",
  "size": [1280, 720],
  "fps": 24,
  "clips": [
    {"file": "shot1.mp4", "start": 0.0, "end": 2.5},
    {"file": "shot2.mp4", "start": 0.4, "end": 4.4, "speed": 2.0}
  ],
  "clip_audio_gain_db": -12,
  "music": {"file": "music.mp3", "gain_db": -3, "start": 0.0},
  "video_filter": "eq=contrast=1.06:saturation=1.12",
  "overlays": [{"file": "title.png", "start": 12.0, "end": 15.0}],
  "fade_out": 0.4
}
A clip can also be a move over a still image, made here at no cost and from real pixels only:
    {"image": "photo.jpg", "seconds": 2.0, "from": [0.30, 0.20, 0.70, 0.60], "to": [0, 0, 1, 1]}
"from" and "to" are crop boxes (left, top, right, bottom as shares of the image) with the shape of
the output; the view travels from one to the other: a zoom, a slide or a tilt. Leave "to" out for a
held still. "ease" is "linear" (default), "inout" or "out".
"clip_audio_gain_db": null drops the clips' own sound. "speed" above 1 plays faster.
"video_filter" is one ffmpeg filter chain applied to every clip (a light, shared grade).
"overlays" are transparent PNGs of the output size (titles, credits) shown between two times.
`join` needs clips with the same size, frame rate and codecs (clips from one model and one setting are).

Needs ffmpeg and ffprobe on PATH.
"""
import json
import os
import subprocess
import sys
import tempfile


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def has_audio(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return bool(out)


def frame_md5(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:v", "-f", "framemd5", "-"],
                         capture_output=True, text=True, check=True).stdout
    return [line.rsplit(",", 1)[-1].strip() for line in out.splitlines() if line and not line.startswith("#")]


def summary(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames",
                          "-show_entries", "format=duration,size", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    audio = any(s["codec_type"] == "audio" for s in j["streams"])
    print(f"{path}: {v['width']}x{v['height']} {v['codec_name']}, {float(j['format']['duration']):.2f} s, "
          f"{int(j['format']['size']) / 1e6:.1f} MB, audio {'yes' if audio else 'NO'}")


def join(out, clips):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for c in clips:
            f.write("file '%s'\n" % os.path.abspath(c).replace("'", "'\\''"))
        listing = f.name
    part = out + ".part.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy",
         "-movflags", "+faststart", part])
    os.replace(part, out)
    os.unlink(listing)
    source = [m for c in clips for m in frame_md5(c)]
    joined = frame_md5(out)
    same = source == joined
    print(f"frames: {len(source)} in the clips, {len(joined)} in the joined file -> "
          f"{'identical, nothing was re-encoded' if same else 'DIFFERENT, check the clips share one format'}")
    summary(out)
    return 0 if same else 1


def atempo(speed):
    parts = []
    while speed < 0.5:
        parts.append("atempo=0.5")
        speed /= 0.5
    parts.append(f"atempo={speed:.6f}")
    return ",".join(parts)


def still_move(c, w, h, fps, base, tmpdir, index):
    """Render a move between two crop boxes of one still image as a clip. Returns (path, seconds)."""
    from PIL import Image
    img = Image.open(os.path.join(base, c["image"])).convert("RGB")
    W, H = img.size
    a = [float(v) for v in c.get("from", [0, 0, 1, 1])]
    b = [float(v) for v in c.get("to", a)]
    for box in (a, b):
        bw, bh = (box[2] - box[0]) * W, (box[3] - box[1]) * H
        if len(box) != 4 or bw <= 1 or bh <= 1 or min(box) < 0 or max(box) > 1:
            sys.exit(f"{c['image']}: box {box} is not left,top,right,bottom as shares between 0 and 1")
        if abs((bw / bh) / (w / h) - 1) > 0.02:
            sys.exit(f"{c['image']}: box {box} has shape {bw / bh:.3f} (width / height) but the output needs "
                     f"{w / h:.3f}. For this image a box {box[2] - box[0]:.3f} wide must be "
                     f"{(box[2] - box[0]) * W / (w / h) / H:.3f} high.")
    n = max(2, int(round(float(c["seconds"]) * fps)))
    l0, t0, w0, h0 = a[0] * W, a[1] * H, (a[2] - a[0]) * W, (a[3] - a[1]) * H
    l1, t1, w1 = b[0] * W, b[1] * H, (b[2] - b[0]) * W
    ratio = w1 / w0
    ease = c.get("ease", "linear")
    out = os.path.join(tmpdir, f"still{index}.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(n):
        u = i / (n - 1)
        if ease == "inout":
            u = u * u * (3 - 2 * u)
        elif ease == "out":
            u = 1 - (1 - u) ** 2
        if abs(ratio - 1) < 1e-6:                      # a slide or a hold: same size, travel in a straight line
            k, left, top = 1.0, l0 + (l1 - l0) * u, t0 + (t1 - t0) * u
        else:                                          # a zoom: scale steadily about the point that stays fixed
            k = ratio ** u
            fx, fy = (l1 - l0 * ratio) / (1 - ratio), (t1 - t0 * ratio) / (1 - ratio)
            left, top = fx + (l0 - fx) * k, fy + (t0 - fy) * k
        box = (left, top, left + w0 * k, top + h0 * k)
        enc.stdin.write(img.resize((w, h), Image.LANCZOS, box=box).tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit(f"{c['image']}: ffmpeg could not encode the still move")
    return out, n / fps


def edit(plan_path):
    with open(plan_path) as f:
        plan = json.load(f)
    base = os.path.dirname(os.path.abspath(plan_path))
    w, h = plan["size"]
    fps = plan.get("fps", 24)
    tmpdir = tempfile.mkdtemp(prefix="assemble_")
    gain = plan.get("clip_audio_gain_db", None)
    grade = "," + plan["video_filter"] if plan.get("video_filter") else ""
    cmd, graph, total = ["ffmpeg", "-v", "error", "-y"], [], 0.0
    for i, c in enumerate(plan["clips"]):
        if "image" in c:                               # a move over a still, rendered first
            path, seconds = still_move(c, w, h, fps, base, tmpdir, i)
            c = dict(c, start=0.0, end=seconds)
        else:
            path = os.path.join(base, c["file"])
        cmd += ["-i", path]
        speed = float(c.get("speed", 1.0))
        dur = (c["end"] - c["start"]) / speed
        total += dur
        graph.append(f"[{i}:v]trim=start={c['start']}:end={c['end']},setpts=(PTS-STARTPTS)/{speed},"
                     f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}{grade},"
                     f"format=yuv420p,setsar=1[v{i}]")
        if gain is not None and has_audio(path):
            graph.append(f"[{i}:a]atrim=start={c['start']}:end={c['end']},asetpts=PTS-STARTPTS,{atempo(speed)},"
                         f"aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB,"
                         f"apad,atrim=duration={dur:.4f}[a{i}]")
        else:
            graph.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={dur:.4f}[a{i}]")
    n = len(plan["clips"])
    graph.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    inputs, vlast = n, "vc"
    for k, ov in enumerate(plan.get("overlays", [])):
        cmd += ["-i", os.path.join(base, ov["file"])]
        graph.append(f"[{inputs}:v]format=rgba,scale={w}:{h}[ov{k}]")
        graph.append(f"[{vlast}][ov{k}]overlay=0:0:enable='between(t,{ov['start']},{ov['end']})'[vo{k}]")
        inputs, vlast = inputs + 1, f"vo{k}"
    last = "ac"
    music = plan.get("music")
    if music:
        cmd += ["-i", os.path.join(base, music["file"])]
        graph.append(f"[{inputs}:a]atrim=start={music.get('start', 0.0)},asetpts=PTS-STARTPTS,aresample=48000,"
                     f"aformat=channel_layouts=stereo,volume={music.get('gain_db', -3)}dB,apad[m]")
        graph.append("[ac][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mix]")
        last = "mix"
    fade = float(plan.get("fade_out", 0))
    if fade > 0:
        graph.append(f"[{last}]afade=t=out:st={max(0.0, total - fade):.4f}:d={fade}[aout]")
        last = "aout"
    out = os.path.join(base, plan["output"])
    part = out + ".part.mp4"
    if vlast != "vc":
        graph.append(f"[{vlast}]format=yuv420p[vfinal]")
        vlast = "vfinal"
    cmd += ["-filter_complex", ";".join(graph), "-map", f"[{vlast}]", "-map", f"[{last}]",
            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.4f}", part]
    run(cmd)
    os.replace(part, out)
    print(f"planned length {total:.2f} s from {n} clips")
    summary(out)
    return 0


def main():
    if len(sys.argv) >= 5 and sys.argv[1] == "join":
        sys.exit(join(sys.argv[2], sys.argv[3:]))
    if len(sys.argv) == 3 and sys.argv[1] == "edit":
        sys.exit(edit(sys.argv[2]))
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
