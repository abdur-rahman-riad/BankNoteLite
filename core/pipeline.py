"""End-to-end pipeline: one photo in, one structured result out."""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import onnxruntime as ort

from . import config as C
from .classifier import DenominationClassifier, DenominationResult
from .imaging import load_image, sha1
from .serial import SerialReader, SerialResult


@dataclass
class ScanResult:
    image: np.ndarray
    image_hash: str
    denomination: DenominationResult
    serial: SerialResult
    latency_ms: float


class BankNotePipeline:
    def __init__(self) -> None:
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        mk = lambda p: ort.InferenceSession(str(p), sess_options=opts, providers=["CPUExecutionProvider"])
        self.classifier = DenominationClassifier(mk(C.CLASSIFIER_ONNX))
        self.serial = SerialReader(mk(C.LOCATOR_ONNX), mk(C.READER_ONNX))

    def scan(
        self,
        data: bytes,
        class_thresholds: tuple[float, float] | None = None,
    ) -> ScanResult:
        t0 = time.perf_counter()
        rgb = load_image(data)
        den = self.classifier.predict(rgb, class_thresholds)
        # A rejected image is not a banknote, so there is nothing to read.
        ser = SerialResult("not_detected") if den.band == "reject" and den.label == "reject" else self.serial.read(rgb)
        return ScanResult(rgb, sha1(data), den, ser, (time.perf_counter() - t0) * 1000)
