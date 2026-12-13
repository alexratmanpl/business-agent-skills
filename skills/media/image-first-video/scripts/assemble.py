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

A plan is trusted like code. Its "video_filter" goes to ffmpeg as written, and ffmpeg filters can read
and write files; its paths are opened as given. Write the plan yourself, and do not run one that came
from somewhere else without reading it.

Exit status: 0 done; 1 `join` wrote the file but its frames differ from the clips; 2 the plan or the
arguments are wrong, or ffmpeg failed, and nothing usable was written.
Needs ffmpeg and ffprobe on PATH; a move over a still also needs pillow.
"""
import json
import os
import subprocess
import sys
import tempfile


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def stop(message):
    """Leave with status 2: the plan or the arguments are wrong, and nothing was made."""
    print(message, file=sys.stderr)
    sys.exit(2)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          "-i", os.path.abspath(path)], capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def has_audio(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                          "-of", "csv=p=0", "-i", os.path.abspath(path)], capture_output=True, text=True).stdout.strip()
    return bool(out)


def frame_md5(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.abspath(path), "-map", "0:v", "-f", "framemd5", "-"],
                         capture_output=True, text=True, check=True).stdout
    return [line.rsplit(",", 1)[-1].strip() for line in out.splitlines() if line and not line.startswith("#")]


def summary(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames",
                          "-show_entries", "format=duration,size", "-of", "json", "-i", os.path.abspath(path)],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    audio = any(s["codec_type"] == "audio" for s in j["streams"])
    print(f"{path}: {v['width']}x{v['height']} {v['codec_name']}, {float(j['format']['duration']):.2f} s, "
          f"{int(j['format']['size']) / 1e6:.1f} MB, audio {'yes' if audio else 'NO'}")


def join(out, clips):
    if any("\n" in c or "\r" in c for c in clips):
        stop("a clip name holds a line break, which the list ffmpeg reads cannot carry: rename the file")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for c in clips:
            f.write("file '%s'\n" % os.path.abspath(c).replace("'", "'\\''"))
        listing = f.name
    out = os.path.abspath(out)        # absolute, so that no name can be read by ffmpeg as an option
    part = out + ".part.mp4"
    try:
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy",
             "-movflags", "+faststart", part])
    except subprocess.CalledProcessError:
        if os.path.exists(part):
            os.unlink(part)
        raise
    finally:
        os.unlink(listing)
    os.replace(part, out)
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
        if len(box) != 4:
            stop(f"{c['image']}: box {box} is not left,top,right,bottom as shares between 0 and 1")
        bw, bh = (box[2] - box[0]) * W, (box[3] - box[1]) * H
        if bw <= 1 or bh <= 1 or min(box) < 0 or max(box) > 1:
            stop(f"{c['image']}: box {box} is not left,top,right,bottom as shares between 0 and 1")
        if abs((bw / bh) / (w / h) - 1) > 0.02:
            stop(f"{c['image']}: box {box} has shape {bw / bh:.3f} (width / height) but the output needs "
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
        stop(f"{c['image']}: ffmpeg could not encode the still move")
    return out, n / fps


def edit(plan_path):
    with open(plan_path) as f:
        plan = json.load(f)
    base = os.path.dirname(os.path.abspath(plan_path))
    with tempfile.TemporaryDirectory(prefix="assemble_") as tmpdir:      # the rendered still moves live here
        return render(plan, base, tmpdir)


def trimmed(c, path):
    """Start, end and speed of one clip entry as numbers, refused when they do not fit the clip."""
    start, end, speed = float(c["start"]), float(c["end"]), float(c.get("speed", 1.0))
    length = duration(path)
    if not 0 <= start < end <= length + 0.05:
        stop(f"{c['file']}: start {start} and end {end} do not fit a clip that is {length:.2f} s long")
    if speed <= 0:
        stop(f"{c['file']}: speed must be more than 0")
    return start, end, speed


def render(plan, base, tmpdir):
    w, h = (int(v) for v in plan["size"])
    if w % 2 or h % 2:
        stop(f"size {w}x{h}: both numbers must be even")
    fps = float(plan.get("fps", 24))
    gain = plan.get("clip_audio_gain_db", None)
    gain = None if gain is None else float(gain)
    grade = "," + plan["video_filter"] if plan.get("video_filter") else ""
    cmd, graph, total = ["ffmpeg", "-v", "error", "-y"], [], 0.0
    for i, c in enumerate(plan["clips"]):
        if "image" in c:                               # a move over a still, rendered first
            path, seconds = still_move(c, w, h, fps, base, tmpdir, i)
            start, end, speed = 0.0, seconds, 1.0
        else:
            path = os.path.join(base, c["file"])
            start, end, speed = trimmed(c, path)
        cmd += ["-i", path]
        dur = (end - start) / speed
        total += dur
        graph.append(f"[{i}:v]trim=start={start}:end={end},setpts=(PTS-STARTPTS)/{speed},"
                     f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}{grade},"
                     f"format=yuv420p,setsar=1[v{i}]")
        if gain is not None and has_audio(path):
            graph.append(f"[{i}:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS,{atempo(speed)},"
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
        graph.append(f"[{vlast}][ov{k}]overlay=0:0:enable='between(t,{float(ov['start'])},{float(ov['end'])})'[vo{k}]")
        inputs, vlast = inputs + 1, f"vo{k}"
    last = "ac"
    music = plan.get("music")
    if music:
        cmd += ["-i", os.path.join(base, music["file"])]
        graph.append(f"[{inputs}:a]atrim=start={float(music.get('start', 0.0))},asetpts=PTS-STARTPTS,aresample=48000,"
                     f"aformat=channel_layouts=stereo,volume={float(music.get('gain_db', -3))}dB,apad[m]")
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
    try:
        run(cmd)
    except subprocess.CalledProcessError:
        if os.path.exists(part):
            os.unlink(part)
        raise
    os.replace(part, out)
    print(f"planned length {total:.2f} s from {n} clips")
    summary(out)
    return 0


def main():
    if len(sys.argv) >= 5 and sys.argv[1] == "join":
        return join(sys.argv[2], sys.argv[3:])
    if len(sys.argv) == 3 and sys.argv[1] == "edit":
        return edit(sys.argv[2])
    print(__doc__)
    return 0 if sys.argv[1:] in (["-h"], ["--help"]) else 2


def cli():
    """Status 1 is kept for a join whose frames differ. Anything that stops the work is status 2."""
    try:
        return main()
    except Exception as err:                # noqa: BLE001  whatever stopped it, no film was made
        print(f"assemble did not finish: {type(err).__name__}: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(cli())
