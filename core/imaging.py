"""Image helpers shared by the classifier and the serial reader."""
from __future__ import annotations

import hashlib
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps

from . import config as C


def load_image(data: bytes) -> np.ndarray:
    """Decode bytes -> RGB uint8 array. Applies the EXIF rotation and caps the longest side."""
    img = ImageOps.exif_transpose(Image.open(BytesIO(data))).convert("RGB")
    scale = C.MAX_SIDE / max(img.size)
    if scale < 1:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.Resampling.LANCZOS)
    return np.asarray(img)


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def letterbox(rgb: np.ndarray, aspect: float) -> tuple[np.ndarray, float, float]:
    """Pad with black (never crop) so that width/height == aspect. Returns (image, pad_x, pad_y)."""
    h, w = rgb.shape[:2]
    if w / h >= aspect:
        new_w, new_h = w, int(round(w / aspect))
    else:
        new_w, new_h = int(round(h * aspect)), h
    px, py = (new_w - w) // 2, (new_h - h) // 2
    canvas = np.zeros((new_h, new_w, 3), np.uint8)
    canvas[py : py + h, px : px + w] = rgb
    return canvas, px, py


def to_jpeg_bytes(rgb: np.ndarray, quality: int = 88) -> bytes:
    buf = BytesIO()
    Image.fromarray(rgb).save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def thumbnail(rgb: np.ndarray, max_side: int = 900) -> np.ndarray:
    h, w = rgb.shape[:2]
    s = max_side / max(h, w)
    if s >= 1:
        return rgb
    return cv2.resize(rgb, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
