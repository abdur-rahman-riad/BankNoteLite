import numpy as np
import pytest

from core import config as C
from core import log_store
from core.serial import _PATTERN, _decode, serial_status


def _logp(tokens):
    """One-hot CTC log-probs for a token sequence, with a blank between repeats."""
    T, V = 64, len(C.VOCAB)
    lp = np.full((T, V), -20.0)
    t = 0
    for tok in tokens:
        lp[t, C.VOCAB.index(tok)] = -0.01
        t += 1
        lp[t, 0] = -0.01
        t += 1
    lp[t:, 0] = -0.01
    return lp


def test_decode_collapses_and_keeps_confidence():
    text, conf = _decode(_logp(list("ঙষ0123456")))
    assert text == "ঙষ0123456" and len(conf) == 9 and min(conf) > 0.98


def test_pattern_is_two_letters_then_seven_digits():
    assert _PATTERN.match("ঙষ0123456")
    assert not _PATTERN.match("ঙ01234567")
    assert not _PATTERN.match("ঙষ012345")


def test_log_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "LOG_PATH", tmp_path / "log.csv")
    from core.classifier import DenominationResult
    from core.pipeline import ScanResult
    from core.serial import SerialResult

    den = DenominationResult("500", 500, 0.97, {"500": 0.97}, "high")
    scan = ScanResult(np.zeros((4, 4, 3), np.uint8), "abc", den, SerialResult("not_detected"), 12.0)
    log_store.append("a.jpg", scan)
    log_store.append("a.jpg", scan)
    df = log_store.load()
    assert len(df) == 2 and df.loc[0, "scan_flag"] == "Already Scanned (ID:1)" and df.loc[1, "scan_flag"] == "New"
    assert log_store.to_csv_bytes(df).startswith(b"\xef\xbb\xbf")
    log_store.clear()
    assert log_store.load().empty


def test_models_load_and_classify():
    from core.pipeline import BankNotePipeline

    pipe = BankNotePipeline()
    img = (np.random.default_rng(0).random((320, 512, 3)) * 255).astype(np.uint8)
    out = pipe.classifier.predict(img)
    assert out.label in {"100", "200", "500", "1000", "reject"} and 0 <= out.confidence <= 1


@pytest.mark.parametrize("valid,conf,want", [
    (True, 0.99, "detected"), (True, 0.75, "detected"),
    (True, 0.7499, "reverify"), (True, 0.50, "reverify"),
    (True, 0.4999, "unclear"), (True, 0.10, "unclear"),
    (False, 0.99, "not_detected"),
])
def test_serial_bands(valid, conf, want):
    assert serial_status(valid, conf) == want


def test_reverify_is_kept_unclear_is_not(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "LOG_PATH", tmp_path / "log.csv")
    from core.classifier import DenominationResult
    from core.pipeline import ScanResult
    from core.serial import SerialRead, SerialResult

    den = DenominationResult("500", 500, 0.97, {"500": 0.97}, "high")
    box, crop = np.zeros((4, 2), np.float32), np.zeros((48, 256, 3), np.uint8)
    for status, conf, kept in (("reverify", 0.60, True), ("unclear", 0.40, False)):
        read = SerialRead("ঙষ0123456", conf, [conf] * 9, True, box, crop)
        log_store.append("n.jpg", ScanResult(np.zeros((4, 4, 3), np.uint8), status, den, SerialResult(status, read), 1.0))
    df = log_store.load().set_index("serial_status")
    assert df.loc["Re-Verify", "serial_number"] == "ঙষ0123456"
    assert df.loc[C.SERIAL_UNCLEAR_LABEL, "serial_number"] == ""  # not kept in the log
    assert "serial_candidate" not in log_store.load().columns and df.loc[C.SERIAL_UNCLEAR_LABEL, "serial_confidence"] == 0.4


def test_same_serial_on_different_photo_is_flagged(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "LOG_PATH", tmp_path / "log.csv")
    from core.classifier import DenominationResult
    from core.pipeline import ScanResult
    from core.serial import SerialRead, SerialResult

    den = DenominationResult("500", 500, 0.97, {"500": 0.97}, "high")
    read = SerialRead("ঙষ0123456", 0.95, [0.95] * 9, True, np.zeros((4, 2), np.float32), np.zeros((48, 256, 3), np.uint8))
    for h in ("h1", "h2"):
        log_store.append("n.jpg", ScanResult(np.zeros((4, 4, 3), np.uint8), h, den, SerialResult("detected", read), 1.0))
    df = log_store.load()  # newest first
    assert df.loc[0, "scan_flag"] == "Already Scanned (ID:1)" and df.loc[1, "scan_flag"] == "New"


def test_multiple_matches_list_every_id(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "LOG_PATH", tmp_path / "log.csv")
    from core.classifier import DenominationResult
    from core.pipeline import ScanResult
    from core.serial import SerialRead, SerialResult

    den = DenominationResult("500", 500, 0.97, {"500": 0.97}, "high")
    read = SerialRead("ঙষ0123456", 0.95, [0.95] * 9, True, np.zeros((4, 2), np.float32), np.zeros((48, 256, 3), np.uint8))
    for h in ("a", "b", "c"):
        log_store.append("n.jpg", ScanResult(np.zeros((4, 4, 3), np.uint8), h, den, SerialResult("detected", read), 1.0))
    df = log_store.load().set_index("scan_id")
    assert df.loc[1, "scan_flag"] == "New"
    assert df.loc[2, "scan_flag"] == "Already Scanned (ID:1)"
    assert df.loc[3, "scan_flag"] == "Already Scanned (ID:1, ID:2)"


def test_old_log_is_brought_in_line_with_current_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "LOG_PATH", tmp_path / "log.csv")
    (tmp_path / "log.csv").write_text(
        "scan_id,scanned_at,filename,denomination_bdt,denomination_confidence,decision,serial_number,serial_status,serial_confidence,serial_candidate,repeat_scan,image_hash\n"
        "1,2026-12-05 10:00:00,a.jpg,500,0.85,Needs review,,Low confidence,0.85,ঙষ0123456,False,x\n"
        "2,2026-12-05 10:05:00,a.jpg,500,0.30,Needs review,,Low confidence,0.60,ঙষ0123456,True,x\n"
        "3,2026-12-05 10:06:00,b.jpg,200,0.10,Not recognised,,Low confidence,0.30,ঙষ0123457,False,y\n",
        encoding="utf-8")
    df = log_store.load().set_index("scan_id")
    assert df.loc[1, "decision"] == "Verified" and df.loc[2, "decision"] == "Re-Verify (Low Confidence)"
    assert df.loc[3, "decision"] == "Unclear (Human Verification Required)"
    assert df.loc[1, "serial_status"] == "Detected" and df.loc[1, "serial_number"] == "ঙষ0123456"
    assert df.loc[2, "serial_status"] == "Re-Verify" and df.loc[2, "serial_number"] == "ঙষ0123456"
    assert df.loc[3, "serial_status"] == C.SERIAL_UNCLEAR_LABEL and df.loc[3, "serial_number"] == ""
    assert df.loc[1, "scan_flag"] == "New" and df.loc[2, "scan_flag"] == "Already Scanned (ID:1)"


def test_serial_confidence_bar_in_result_panel():
    from core.classifier import DenominationResult
    from core.pipeline import ScanResult
    from core.serial import SerialRead, SerialResult
    from ui.components import result_panel

    den = DenominationResult("500", 500, 0.97, {"500": 0.97}, "high")
    box, crop = np.zeros((4, 2), np.float32), np.zeros((48, 256, 3), np.uint8)
    for status, conf, cls in (("detected", 0.92, ""), ("reverify", 0.60, "warn"), ("unclear", 0.40, "bad")):
        read = SerialRead("ঙষ0123456", conf, [conf] * 9, True, box, crop)
        html = result_panel(ScanResult(np.zeros((4, 4, 3), np.uint8), "h", den, SerialResult(status, read), 1.0), "a.jpg", None)
        tail = html.rsplit("Serial confidence", 1)[1]
        assert f"{conf * 100:.1f}%" in tail and f'meter-fill {cls}"' in tail


@pytest.mark.parametrize("reject,conf,want", [
    (False, 0.99, "high"), (False, 0.50, "high"),
    (False, 0.4999, "review"), (False, 0.25, "review"),
    (False, 0.2499, "unclear"), (False, 0.01, "unclear"),
    (True, 0.99, "reject"),
])
def test_note_bands(reject, conf, want):
    from core.classifier import note_band

    assert note_band(reject, conf) == want
