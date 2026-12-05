"""Denomination classifier (banknotelite.onnx)."""
from __future__ import annotations

import json
from dataclasses import dataclass

import cv2
import numpy as np
import onnxruntime as ort

from . import config as C
from .imaging import letterbox

_MEAN = np.array(C.IMAGENET_MEAN, np.float32)
_STD = np.array(C.IMAGENET_STD, np.float32)


def note_band(is_reject_class: bool, conf: float, high: float = C.CONF_HIGH, review: float = C.CONF_REVIEW) -> str:
    """Note-confidence bands: >= high verified, review..high re-verify, below review unclear; the reject class stays 'reject'."""
    if is_reject_class:
        return "reject"
    if conf >= high:
        return "high"
    return "review" if conf >= review else "unclear"


@dataclass
class DenominationResult:
    label: str            # "500" or "reject"
    value: int | None     # 500, or None when rejected
    confidence: float     # calibrated top-1 probability
    probabilities: dict[str, float]
    band: str             # "high" | "review" | "unclear" | "reject" (the model's own "not a note" class)


def _softmax(x: np.ndarray, t: float = 1.0) -> np.ndarray:
    z = x / t
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


class DenominationClassifier:
    def __init__(self, session: ort.InferenceSession):
        self.session = session
        self.temperature = 1.0
        if C.CALIBRATION_JSON.exists():
            try:
                cal = json.loads(C.CALIBRATION_JSON.read_text(encoding="utf-8"))
                self.temperature = float(cal.get("temperatures", {}).get("denomination", 1.0))
            except (ValueError, OSError):
                pass
        self._out_names = [o.name for o in session.get_outputs()]

    def _prepare(self, rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        boxed, _, _ = letterbox(rgb, C.GLOBAL_ASPECT)
        h, w = C.GLOBAL_HW
        g = cv2.resize(boxed, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
        hires = g.copy()  # the ONNX graph also contains the notebook's serial head; it only needs *a* hires tensor
        g = ((g - _MEAN) / _STD).transpose(2, 0, 1)[None]
        return np.ascontiguousarray(g), np.ascontiguousarray(hires.transpose(2, 0, 1)[None])

    def predict(self, rgb: np.ndarray, thresholds: tuple[float, float] | None = None) -> DenominationResult:
        g, hires = self._prepare(rgb)
        logits = self.session.run(["denomination"], {"global_view": g, "hires": hires})[0][0]
        p = _softmax(logits.astype(np.float64), self.temperature)
        k = int(p.argmax())
        names = [str(v) for v in C.DENOMINATIONS] + ["reject"]
        conf = float(p[k])
        high, review = thresholds or (C.CONF_HIGH, C.CONF_REVIEW)
        band = note_band(k == C.REJECT_INDEX, conf, high, review)
        return DenominationResult(
            label=names[k],
            value=None if k == C.REJECT_INDEX else C.DENOMINATIONS[k],
            confidence=conf,
            probabilities={n: float(x) for n, x in zip(names, p)},
            band=band,
        )
