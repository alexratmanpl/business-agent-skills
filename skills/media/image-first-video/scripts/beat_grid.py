#!/usr/bin/env python3
"""Find the beat grid of a music track, so cuts can land on beats.

  python3 beat_grid.py music.mp3                        # tempo and beat times
  python3 beat_grid.py music.mp3 --every 4 --until 18   # a cut point every 4 beats, up to 18 s
  python3 beat_grid.py music.mp3 --json

Uses librosa when it is installed, otherwise a small numpy estimator. The beats found are then fitted
to one steady grid that starts at the beginning of the track; the tempo and the cut points come from
that grid. If the beats do not fit a steady grid the script says so: check those by ear. The numpy
estimator always returns an even grid, whatever the music does, so with --json it reports "steady" as
null: check its grid by ear unless the track has a clear, steady beat.

Exit status 0 when the track was read, 2 when it could not be or an argument is wrong.
Needs ffmpeg on PATH and numpy.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

SR = 22050


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.abspath(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def numpy_beats(y, hop=256, win=1024):
    n = 1 + (len(y) - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    mag = np.abs(np.fft.rfft(y[idx] * np.hanning(win), axis=1))
    flux = np.maximum(0, np.diff(np.log1p(mag), axis=0)).sum(1)
    fps = SR / hop
    k = int(fps) | 1
    env = np.maximum(flux - np.convolve(flux, np.ones(k) / k, mode="same"), 0)
    lags = np.arange(int(fps * 60 / 180), int(fps * 60 / 60) + 1)
    ac = np.array([np.dot(env[:-lag], env[lag:]) / (len(env) - lag) for lag in lags])
    prior = np.exp(-0.5 * (np.log2((60 * fps / lags) / 120) / 0.6) ** 2)
    lag = int(lags[int(np.argmax(ac * prior))])

    def comb(period, phase):
        pos = np.round(phase + period * np.arange(int((len(env) - 1 - phase) / period) + 1)).astype(int)
        return env[pos].mean()

    best = max(((comb(p, ph), p, ph) for p in np.arange(lag - 1, lag + 1.0001, 0.02) for ph in range(int(p) + 1)),
               key=lambda item: item[0])
    _, period, phase = best
    # +1 for the frame difference, + half a window so times point at the window centre
    beats = (phase + period * np.arange(int((len(env) - 1 - phase) / period) + 1) + 1) * hop / SR + win / (2 * SR)
    return 60 * fps / period, beats, "numpy estimate"


def find_beats(y):
    try:
        import librosa
        tempo, frames = librosa.beat.beat_track(y=y.astype(np.float32), sr=SR)
        return float(np.atleast_1d(tempo)[0]), librosa.frames_to_time(frames, sr=SR), "librosa"
    except ImportError:
        return numpy_beats(y)


def steady_grid(beats):
    """Fit one steady grid to the detected beats. Returns (seconds per beat, first beat of the grid counted
    back to the start of the track, largest miss in seconds, whether the beats really sit on that grid),
    or None when there are too few beats."""
    if len(beats) < 4:
        return None
    gaps = np.diff(beats)
    step = float(np.median(gaps))
    # count beats gap by gap, so that rounding in the beat times cannot add up to a wrong count
    k = np.concatenate([[0.0], np.cumsum(np.maximum(1, np.round(gaps / step)))])
    step, start = (float(v) for v in np.linalg.lstsq(np.vstack([k, np.ones_like(k)]).T, beats, rcond=None)[0])
    off = np.abs(beats - (start + k * step))
    steady = bool(np.median(off) <= 0.06 * step and off.max() <= 0.25 * step)
    return step, start - step * np.floor(start / step), float(off.max()), steady


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--every", type=int, default=0, help="print a cut point every N beats")
    ap.add_argument("--first", type=int, default=0, help="index of the beat to start cutting from")
    ap.add_argument("--until", type=float, default=0, help="stop after this many seconds")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.every < 0 or a.first < 0 or a.until < 0:
        ap.error("--every, --first and --until cannot be negative")

    y = decode(a.audio)
    length = len(y) / SR
    if length < 3:
        ap.error(f"{a.audio} is {length:.1f} s long: too short to find a beat in")
    guess, beats, method = find_beats(y)
    beats = np.asarray(beats, dtype=np.float64)
    grid = steady_grid(beats)
    steady = bool(grid and grid[3])
    if steady:                                   # cut on the fitted grid: trackers often miss the first beats
        step, first, miss, _ = grid
        tempo = 60 / step
        points = first + step * np.arange(int((length - first) / step) + 1)
    else:
        tempo, points = guess, beats
    if a.until:
        points = points[points <= a.until]
    cuts = points[a.first::a.every] if a.every else np.array([])
    if a.json:
        # only librosa's beats are measured one by one; the numpy estimate is an even grid by construction
        print(json.dumps({"tempo_bpm": round(tempo, 2), "method": method, "steady": steady if method == "librosa" else None,
                          "first_beat_s": round(float(points[0]), 3) if len(points) else None,
                          "beats_s": [round(float(b), 3) for b in points],
                          "cuts_s": [round(float(c), 3) for c in cuts]}))
        return
    if steady:
        print(f"tempo {tempo:.1f} BPM, measured from the spacing of {len(beats)} detected beats ({method}); "
              f"one beat = {step:.3f} s")
        if method == "librosa":
            print(f"steady grid: first beat at {first:.2f} s, then every {step:.3f} s "
                  f"(detected beats miss it by at most {miss:.2f} s)")
        else:
            print(f"even grid: first beat at {first:.2f} s, then every {step:.3f} s. This estimator always returns "
                  f"an even grid, so check it by ear unless the track has a clear, steady beat")
    else:
        print(f"tempo about {tempo:.1f} BPM ({method}); the detected beats do not sit on one steady grid, "
              f"so check the cut points by ear")
    print("beats (s):", " ".join(f"{b:.2f}" for b in points))
    if a.every:
        print(f"cut points every {a.every} beats (s):", " ".join(f"{c:.2f}" for c in cuts))
        print("shot lengths (s):", " ".join(f"{d:.2f}" for d in np.diff(cuts)))


def cli():
    try:
        main()
        return 0
    except Exception as err:                # noqa: BLE001  whatever stopped it, no grid was found
        print(f"beat_grid did not run: {type(err).__name__}: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(cli())
