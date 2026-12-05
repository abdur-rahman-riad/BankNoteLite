"""Serial-number extraction: locator (segmentation) -> rotated crop -> CTC reader."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import cv2
import numpy as np
import onnxruntime as ort

from . import config as C
from .imaging import letterbox

_MEAN = np.array(C.IMAGENET_MEAN, np.float32)
_STD = np.array(C.IMAGENET_STD, np.float32)
_LETTERS = "".join(C.VOCAB[1:33])
_PATTERN = re.compile(rf"^[{_LETTERS}]{{{C.SERIAL_PREFIX_LEN}}}[0-9]{{{C.SERIAL_DIGIT_LEN}}}$")

# (resize mode, normalisation, crop style). The first entry is the primary convention; the others
# are only tried when it does not produce an accepted read and C.ROBUST_SEARCH is on.
_VARIANTS = [
    ("letterbox", "imagenet", "fit"),
    ("letterbox", "imagenet", "aspect"),
    ("stretch", "imagenet", "fit"),
    ("letterbox", "unit", "fit"),
    ("stretch", "unit", "aspect"),
]


@dataclass
class SerialRead:
    text: str                 # e.g. "ঙষ0123456"
    confidence: float         # lowest per-character confidence
    char_conf: list[float]
    valid: bool               # matches 2 letters + 7 digits
    box: np.ndarray           # 4x2 float, original-image pixel coordinates (tl, tr, br, bl)
    crop: np.ndarray          # 48x256 RGB, as fed to the reader
    variant: str = ""

    @property
    def display(self) -> str:
        n = C.SERIAL_PREFIX_LEN
        return f"{self.text[:n]} {self.text[n:]}" if self.valid else self.text


@dataclass
class SerialResult:
    status: str                       # "detected" | "reverify" | "unclear" | "not_detected"
    best: SerialRead | None = None
    others: list[SerialRead] = field(default_factory=list)

    @property
    def text(self) -> str:
        """The serial that is kept: confident reads and Re-Verify reads. Unclear reads are shown on the scan page but never kept."""
        return self.best.text if self.status in KEPT_STATUSES and self.best else ""


KEPT_STATUSES = ("detected", "reverify")


def serial_status(valid: bool, confidence: float) -> str:
    """Fixed bands: >= 75% detected, 50-74% reverify, < 50% unclear; invalid grammar is not_detected."""
    if not valid:
        return "not_detected"
    if confidence >= C.SERIAL_ACCEPT:
        return "detected"
    if confidence >= C.SERIAL_REVIEW:
        return "reverify"
    return "unclear"


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _decode(logp: np.ndarray) -> tuple[str, list[float]]:
    """Greedy CTC: collapse repeats, drop blanks, keep the best frame confidence per character."""
    best = logp.argmax(1)
    conf = np.exp(logp.max(1))
    chars, confs, prev = [], [], 0
    for t, k in enumerate(best):
        k = int(k)
        if k != 0 and k != prev:
            chars.append(C.VOCAB[k])
            confs.append(float(conf[t]))
        elif k != 0 and k == prev and confs:
            confs[-1] = max(confs[-1], float(conf[t]))
        prev = k
    return "".join(chars).translate(C.TO_LATIN), confs


class SerialReader:
    def __init__(self, locator: ort.InferenceSession, reader: ort.InferenceSession):
        self.locator, self.reader = locator, reader

    # ---------------------------------------------------------------- locator
    def _locate(self, rgb: np.ndarray, mode: str, norm: str) -> list[np.ndarray]:
        """Return up to K rotated boxes (4x2, original pixel coords), best first."""
        h, w = rgb.shape[:2]
        S = C.LOCATOR_SIZE
        if mode == "letterbox":
            sq, px, py = letterbox(rgb, 1.0)
            side = sq.shape[0]
            x = cv2.resize(sq, (S, S), interpolation=cv2.INTER_AREA)
            to_orig = lambda p: p * (side / S) - np.array([px, py], np.float32)
        else:
            x = cv2.resize(rgb, (S, S), interpolation=cv2.INTER_AREA)
            to_orig = lambda p: p * np.array([w / S, h / S], np.float32)
        t = x.astype(np.float32) / 255.0
        if norm == "imagenet":
            t = (t - _MEAN) / _STD
        t = np.ascontiguousarray(t.transpose(2, 0, 1)[None])
        prob = _sigmoid(self.locator.run(None, {"img": t})[0][0, 0])
        prob = cv2.resize(prob, (S, S), interpolation=cv2.INTER_LINEAR)
        mask = (prob > C.LOCATOR_MASK_THRESHOLD).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        comps = []
        for i in range(1, n):
            area = stats[i, cv2.CC_STAT_AREA]
            if area >= C.LOCATOR_MIN_AREA:
                comps.append((float(prob[labels == i].sum()), i))
        boxes = []
        for _, i in sorted(comps, reverse=True)[: C.LOCATOR_TOP_K]:
            cnts, _ = cv2.findContours((labels == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            pts = max(cnts, key=cv2.contourArea)
            corners = cv2.boxPoints(cv2.minAreaRect(pts)).astype(np.float32)
            boxes.append(self._normalise_box(corners, to_orig))
        return boxes

    @staticmethod
    def _normalise_box(corners512: np.ndarray, to_orig) -> np.ndarray:
        """Padded, text-direction-aligned box (tl, tr, br, bl) in original pixel coordinates."""
        c = corners512.mean(0)
        e1, e2 = corners512[1] - corners512[0], corners512[2] - corners512[1]
        long_v, short_len = (e1, np.linalg.norm(e2)) if np.linalg.norm(e1) >= np.linalg.norm(e2) else (e2, np.linalg.norm(e1))
        wl = float(np.linalg.norm(long_v))
        u = long_v / max(wl, 1e-6)
        if u[0] < 0:
            u = -u
        v = np.array([-u[1], u[0]], np.float32)
        hw, hh = wl * C.CROP_PAD_W / 2, short_len * C.CROP_PAD_H / 2
        quad = np.stack([c - u * hw - v * hh, c + u * hw - v * hh, c + u * hw + v * hh, c - u * hw + v * hh])
        return to_orig(quad.astype(np.float32)).astype(np.float32)

    # ---------------------------------------------------------------- crop
    @staticmethod
    def _crop(rgb: np.ndarray, box: np.ndarray, style: str) -> np.ndarray:
        H, W = C.READER_HW
        if style == "aspect":  # grow the short side so the crop has the reader's aspect ratio (no stretching)
            tl, tr, br, bl = box
            c = box.mean(0)
            u, v = tr - tl, bl - tl
            wl, hl = np.linalg.norm(u), np.linalg.norm(v)
            target = W / H
            if wl / hl < target:
                u = u / wl * hl * target
            else:
                v = v / hl * wl / target
            box = np.stack([c - u / 2 - v / 2, c + u / 2 - v / 2, c + u / 2 + v / 2, c - u / 2 + v / 2]).astype(np.float32)
        dst = np.array([[0, 0], [2 * W - 1, 0], [2 * W - 1, 2 * H - 1], [0, 2 * H - 1]], np.float32)
        M = cv2.getPerspectiveTransform(box.astype(np.float32), dst)
        big = cv2.warpPerspective(rgb, M, (2 * W, 2 * H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)

    # ---------------------------------------------------------------- reader
    def _read_crops(self, crops: list[np.ndarray]) -> list[tuple[str, list[float]]]:
        x = np.stack(crops).astype(np.float32).transpose(0, 3, 1, 2) / 255.0
        logp = self.reader.run(None, {"crop": np.ascontiguousarray(x)})[0]
        return [_decode(lp) for lp in logp]

    def _read_box(self, rgb: np.ndarray, box: np.ndarray, style: str, tag: str) -> SerialRead:
        up = self._crop(rgb, box, style)
        # the note may be photographed upside down, so read the crop in both directions
        crops = [up, np.ascontiguousarray(up[::-1, ::-1])]
        flipped = [box, box[[2, 3, 0, 1]]]
        best: SerialRead | None = None
        for crop, bx, (text, confs) in zip(crops, flipped, self._read_crops(crops)):
            valid = bool(_PATTERN.match(text))
            read = SerialRead(text, min(confs) if confs else 0.0, confs, valid, bx, crop, tag)
            if best is None or (read.valid, read.confidence) > (best.valid, best.confidence):
                best = read
        return best  # type: ignore[return-value]

    # ---------------------------------------------------------------- public
    def read(self, rgb: np.ndarray) -> SerialResult:
        variants = _VARIANTS if C.ROBUST_SEARCH else _VARIANTS[:1]
        boxes_cache: dict[tuple[str, str], list[np.ndarray]] = {}
        reads: list[SerialRead] = []
        for mode, norm, style in variants:
            key = (mode, norm)
            if key not in boxes_cache:
                boxes_cache[key] = self._locate(rgb, mode, norm)
            for i, box in enumerate(boxes_cache[key]):
                reads.append(self._read_box(rgb, box, style, f"{mode}/{norm}/{style}#{i}"))
            if any(r.valid and r.confidence >= C.SERIAL_ACCEPT for r in reads):
                break
        if not reads:
            return SerialResult("not_detected")
        reads.sort(key=lambda r: (r.valid, r.confidence), reverse=True)
        best = reads[0]
        return SerialResult(serial_status(best.valid, best.confidence), best, reads[1:])


def draw_overlay(rgb: np.ndarray, result: SerialResult, max_side: int = 1100) -> np.ndarray:
    """Copy of the photo with the serial region outlined (green = detected, yellow = re-verify, red = unclear)."""
    out = rgb.copy()
    if result.best is None or result.status == "not_detected":
        return out
    t = max(2, round(max(out.shape[:2]) / 380))
    color = {"detected": (22, 163, 74), "reverify": (234, 179, 8)}.get(result.status, (220, 38, 38))
    cv2.polylines(out, [result.best.box.astype(np.int32)], True, color, t, cv2.LINE_AA)
    return out
