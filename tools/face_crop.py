#!/usr/bin/env python3
"""Crop a portrait to a square centred on the face, so round thumbnails never cut faces off.
Usage: python tools/face_crop.py input.jpg output.jpg"""
import sys
import cv2
import numpy as np
from PIL import Image, ImageOps


def face_square(img):
    """img: PIL RGB image. Returns a square PIL crop around the largest face (or a sensible fallback)."""
    w, h = img.size
    gray = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
    scale = 1000 / max(w, h) if max(w, h) > 1000 else 1.0
    small = cv2.resize(gray, (int(w * scale), int(h * scale))) if scale != 1 else gray
    faces = []
    for name in ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml"):
        import os
        base = os.environ.get("CASCADE_DIR") or getattr(getattr(cv2, "data", None), "haarcascades", "")
        det = cv2.CascadeClassifier(os.path.join(base, name))
        found = det.detectMultiScale(small, scaleFactor=1.08, minNeighbors=6, minSize=(30, 30))
        if len(found):
            faces = [tuple(int(v / scale) for v in f) for f in found]
            break
    if faces:
        x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
        cx, cy = x + fw / 2, y + fh / 2 + fh * 0.15     # nudge down to include chin/shoulders
        side = min(max(fw * 3.0, min(w, h) * 0.35), min(w, h))
    else:                                               # no face found: top-centre square
        side = min(w, h)
        cx, cy = w / 2, side / 2
    left = int(min(max(cx - side / 2, 0), w - side))
    top = int(min(max(cy - side / 2, 0), h - side))
    return img.crop((left, top, left + int(side), top + int(side))), bool(faces)


def main(src, dst, size=600):
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    sq, found = face_square(img)
    sq = sq.resize((size, size), Image.LANCZOS)
    sq.save(dst, "JPEG", quality=86, optimize=True, progressive=True)
    return found


if __name__ == "__main__":
    print("face found" if main(sys.argv[1], sys.argv[2]) else "no face found; used top-centre crop")
