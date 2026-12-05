"""Central configuration for the BankNoteLite app.

Everything that depends on how the models were trained lives here, so a change in the
training notebook only needs a change in this one file.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
DATA_DIR = ROOT / "data"
LOG_PATH = DATA_DIR / "scan_log.csv"

# --------------------------------------------------------------------------------------
# Model files
# --------------------------------------------------------------------------------------
CLASSIFIER_ONNX = MODELS_DIR / "banknotelite.onnx"
LOCATOR_ONNX = MODELS_DIR / "serial_locator.onnx"
READER_ONNX = MODELS_DIR / "serial_reader.onnx"
CALIBRATION_JSON = MODELS_DIR / "calibration.json"  # optional: {"temperatures": {"denomination": 1.3}}

# --------------------------------------------------------------------------------------
# Classifier (banknotelite.onnx)  -  same pre-processing as BanknotePredictor in the notebook
# --------------------------------------------------------------------------------------
DENOMINATIONS = (100, 200, 500, 1000)  # class ids 0..3; id 4 is the "reject" (not a note) class
REJECT_INDEX = len(DENOMINATIONS)
GLOBAL_HW = (320, 512)  # (H, W) of the "global view"
GLOBAL_ASPECT = GLOBAL_HW[1] / GLOBAL_HW[0]
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
MAX_SIDE = 2560  # uploads larger than this are down-scaled first (notebook: max_hires_side)

# NOTE (denomination) decision bands on the calibrated top-1 probability. Separate from the serial bands below.
CONF_HIGH = 0.50  # >= this: "Verified"
CONF_REVIEW = 0.25  # 25-49%: "Re-Verify (Low Confidence)";  below 25%: "Unclear (Human Verification Required)"

# --------------------------------------------------------------------------------------
# Serial locator (serial_locator.onnx): img 1x3x512x512 -> mask_logit 1x1x128x128
# --------------------------------------------------------------------------------------
LOCATOR_SIZE = 512
LOCATOR_MASK_THRESHOLD = 0.5
LOCATOR_MIN_AREA = 120  # in 512x512 pixels; smaller blobs are noise
LOCATOR_TOP_K = 2  # notes carry two serial prints; try the best two regions
CROP_PAD_W = 1.12  # box is enlarged a little so no glyph is clipped
CROP_PAD_H = 1.35

# --------------------------------------------------------------------------------------
# Serial reader (serial_reader.onnx): crop Bx3x48x256 in [0,1] -> logp Bx64x43 (CTC)
# The (x - 0.5) / 0.25 normalisation is already inside the ONNX graph.
# --------------------------------------------------------------------------------------
READER_HW = (48, 256)
VOCAB = (
    ["<blank>"]
    + list("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহ")
    + list("0123456789")
)  # 43 tokens, copied from serial_models_final.pt
# Serial decision bands on the LOWEST per-character confidence (fixed, not user-adjustable):
#   >= SERIAL_ACCEPT                      -> "detected"  kept in the log
#   SERIAL_REVIEW <= conf < SERIAL_ACCEPT -> "reverify"  kept in the log, flagged "Re-Verify"
#   <  SERIAL_REVIEW                      -> "unclear"   NOT kept in the log; shown on the scan page for human verification
SERIAL_ACCEPT = 0.75
SERIAL_REVIEW = 0.50
SERIAL_UNCLEAR_LABEL = "Unclear (Human Verification Required)"
TIMEZONE = "Asia/Dhaka"  # scan times are stored and shown in this timezone
SERIAL_PREFIX_LEN = 2  # Bangla letters
SERIAL_DIGIT_LEN = 7  # digits
BANGLA_DIGITS = "০১২৩৪৫৬৭৮৯"
TO_LATIN = str.maketrans(BANGLA_DIGITS, "0123456789")

# When True the pipeline also tries a few alternative locator/crop conventions and keeps the
# most confident valid read. Set to False once you have confirmed the primary one on real photos.
ROBUST_SEARCH = True


@dataclass(frozen=True)
class AppInfo:
    name: str = "BankNoteLite"
    tagline: str = "Bangladeshi banknote recognition and serial-number logging"
    version: str = "1.0"
    currency: str = "BDT"


APP = AppInfo()
