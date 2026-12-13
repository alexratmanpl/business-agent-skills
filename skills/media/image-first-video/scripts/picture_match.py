#!/usr/bin/env python3
"""How well two pictures match, and where one thing is found again in another picture.

A module for check_clip.py, which needs it next to itself; it has no command line of its own.
  ssim, psnr    how alike two pictures of the same size are
  best_crop     the crop of a photo that a clip frame matches best
  find_thing    one boxed thing of a first frame, looked for in a later frame at any size and place
Needs numpy and pillow.
"""
import numpy as np
from PIL import Image


def luma(img):
    return np.asarray(img.convert("L"), dtype=np.float64)


def _box(a, k):
    c = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def ssim(a, b, k=8):
    """Mean structural similarity on luma, uniform k x k windows."""
    x, y = luma(a), luma(b)
    mx, my = _box(x, k), _box(y, k)
    vx, vy = _box(x * x, k) - mx * mx, _box(y * y, k) - my * my
    cxy = _box(x * y, k) - mx * my
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    s = ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))
    return float(s.mean())


def psnr(a, b):
    mse = ((luma(a) - luma(b)) ** 2).mean()
    return 99.0 if mse == 0 else float(10 * np.log10(255 ** 2 / mse))


def _ncc_map(img, tpl):
    h, w = tpl.shape
    hh, ww = img.shape
    t = tpl - tpl.mean()
    tn = np.sqrt((t * t).sum()) or 1.0
    corr = np.fft.irfft2(np.fft.rfft2(img) * np.fft.rfft2(t[::-1, ::-1], s=(hh, ww)), s=(hh, ww))[h - 1:, w - 1:]
    c1 = np.pad(img, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    c2 = np.pad(img * img, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    s1 = c1[h:, w:] - c1[:-h, w:] - c1[h:, :-w] + c1[:-h, :-w]
    s2 = c2[h:, w:] - c2[:-h, w:] - c2[h:, :-w] + c2[:-h, :-w]
    var = s2 - s1 * s1 / (h * w)
    m = corr / (np.sqrt(np.maximum(var, 1e-6)) * tn)
    m[var < 0.5 * h * w] = -1.0          # flat picture (sky, still water) matches nothing
    return m


def best_crop(frame, region, s_min=0.15):
    """Find the crop of `region` that best matches `frame`. Returns (match info, crop image)."""
    fw, fh = frame.size
    aspect = fw / fh
    rw, rh = region.size
    s_max = min(1.0, rh * aspect / rw)
    gray = region.convert("L")
    best = (-2.0, s_max, 0.0, 0.0)
    for tw in (160, 320):
        th = int(round(tw / aspect))
        tpl = np.asarray(frame.convert("L").resize((tw, th), Image.LANCZOS), dtype=np.float64)
        if tw == 160:
            scales = np.linspace(s_min, s_max, 48)
        else:
            scales = np.linspace(max(s_min, best[1] - 0.02), min(s_max, best[1] + 0.02), 17)
            best = (-2.0,) + best[1:]
        for s in scales:
            iw = max(tw, int(round(tw / s)))
            ih = max(th, int(round(iw * rh / rw)))
            m = _ncc_map(np.asarray(gray.resize((iw, ih), Image.LANCZOS), dtype=np.float64), tpl)
            y, x = np.unravel_index(int(np.argmax(m)), m.shape)
            if m[y, x] > best[0]:
                best = (float(m[y, x]), tw / iw, x / iw, y / ih)
    ncc, s, xr, yr = best
    box = (xr * rw, yr * rh, xr * rw + s * rw, yr * rh + s * rw / aspect)
    crop = region.crop(tuple(int(round(v)) for v in box)).resize((fw, fh), Image.LANCZOS)
    return {"ncc": round(ncc, 4), "width_share": round(s, 4), "x": round(xr, 4), "y": round(yr, 4)}, crop


def edges(a):
    """Strength of outlines: gradient size of a lightly smoothed luma plane."""
    gy, gx = np.gradient(_box(np.pad(a, 1, mode="edge"), 3))
    return np.hypot(gx, gy)


def _find(plane, tpl, scales, use_edges, frame, best=(-2.0, 1.0, 0, 0)):
    """Best place and size of the template in a padded plane. frame = (left, top, right, bottom) of the real
    picture inside the plane: a place counts only if at least half of the template lies on the picture."""
    fx0, fy0, fx1, fy1 = frame
    for s in scales:
        tw, th = int(round(tpl.width * s)), int(round(tpl.height * s))
        if tw < 12 or th < 12 or tw > plane.shape[1] or th > plane.shape[0]:
            continue
        t = luma(tpl.resize((tw, th), Image.LANCZOS))
        m = _ncc_map(plane, edges(t) if use_edges else t)
        xs, ys = np.arange(m.shape[1]), np.arange(m.shape[0])
        ox = np.clip(np.minimum(xs + tw, fx1) - np.maximum(xs, fx0), 0, tw) / tw
        oy = np.clip(np.minimum(ys + th, fy1) - np.maximum(ys, fy0), 0, th) / th
        m[np.outer(oy, ox) < 0.5] = -1.0
        y, x = np.unravel_index(int(np.argmax(m)), m.shape)
        if m[y, x] > best[0]:
            best = (float(m[y, x]), float(s), int(x), int(y))
    return best


def find_thing(tpl, planes, around, size, whole=False):
    """Look for one boxed thing of the first frame in a later frame: near where it was last seen, or in the
    whole frame. It is searched twice, as picture and as outlines; when both land on the same place the better
    score counts, otherwise the worse one. The frame is padded, so a thing that is sliding out of the picture
    is still found; its score is then scaled up by the share of it that is still in view."""
    gray, edge, px, py = planes
    h, w = gray.shape[0] - 2 * py, gray.shape[1] - 2 * px
    if whole:
        x0, y0, x1, y1 = 0, 0, gray.shape[1], gray.shape[0]
    else:
        rx, ry = tpl.width * size * 0.7 + 0.2 * w, tpl.height * size * 0.7 + 0.2 * w
        x0, y0 = int(max(0, around[0] + px - rx)), int(max(0, around[1] + py - ry))
        x1, y1 = int(min(gray.shape[1], around[0] + px + rx)), int(min(gray.shape[0], around[1] + py + ry))
    scales = size * np.geomspace(0.72, 1.4, 14)
    frame = (px - x0, py - y0, px + w - x0, py + h - y0)
    got = []
    for use_edges, plane in ((False, gray), (True, edge)):
        best = _find(plane[y0:y1, x0:x1], tpl, scales, use_edges, frame)
        ncc, s, x, y = _find(plane[y0:y1, x0:x1], tpl, best[1] * np.linspace(0.95, 1.05, 9), use_edges, frame, best)
        l, t = (x0 + x - px) / w, (y0 + y - py) / h
        box = [l, t, l + tpl.width * s / w, t + tpl.height * s / h]
        view = (min(1, box[2]) - max(0, box[0])) * (min(1, box[3]) - max(0, box[1])) / ((box[2] - box[0]) * (box[3] - box[1]))
        got.append((min(1.0, ncc / np.sqrt(max(view, 0.25))), s, box, view))
    pic, out = got
    agree = max(abs(u - v) for u, v in zip(pic[2], out[2])) <= 0.04
    return {"score": round(float(max(pic[0], out[0]) if agree else min(pic[0], out[0])), 3), "picture": round(float(pic[0]), 3),
            "outline": round(float(out[0]), 3), "size": round(pic[1], 3), "box": [round(float(v), 4) for v in pic[2]],
            "in_view": round(float(pic[3]), 3), "agree": bool(agree)}
