"""Persistent scan log (CSV on disk). Thread-safe; safe to call from Streamlit reruns."""
from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone
from io import StringIO

import pandas as pd

from . import config as C
from .pipeline import ScanResult
from .classifier import note_band
from .serial import KEPT_STATUSES, serial_status

COLUMNS = [
    "scan_id", "scanned_at", "filename", "denomination_bdt", "denomination_confidence", "decision",
    "serial_number", "serial_status", "serial_confidence",
    "scan_flag", "image_hash", "latency_ms",
]
_LOCK = threading.Lock()


FLAG_NEW = "New"


def flag_label(ids: list[int]) -> str:
    """'New', or 'Already Scanned (ID:2)' / 'Already Scanned (ID:2, ID:3)' naming the earlier scans it matches."""
    return FLAG_NEW if not ids else "Already Scanned (" + ", ".join(f"ID:{i}" for i in sorted(set(ids))) + ")"


def _matching_ids(df: pd.DataFrame, image_hash: str, serial: str) -> list[int]:
    """IDs of earlier scans with the same photo (hash) or the same serial number."""
    if df.empty:
        return []
    hit = df["image_hash"] == image_hash
    if serial:
        hit |= df["serial_number"] == serial
    return [int(i) for i in pd.to_numeric(df.loc[hit, "scan_id"], errors="coerce").dropna()]


def _normalise(df: pd.DataFrame) -> pd.DataFrame:
    """Bring rows written under older rules in line with the current ones (the file on disk is rewritten on the next scan)."""
    df = df.copy()
    ids = pd.to_numeric(df["scan_id"], errors="coerce")
    # denomination decision follows the current bands
    conf = pd.to_numeric(df["denomination_confidence"], errors="coerce")
    ok = conf.notna()
    df.loc[ok, "decision"] = [
        DECISION[note_band(lab == "reject", float(c))]
        for lab, c in zip(df.loc[ok, "denomination_bdt"], conf[ok])
    ]
    # serial status follows the current bands; a read that is now kept moves from the candidate column to the serial column
    sconf = pd.to_numeric(df["serial_confidence"], errors="coerce")
    for i in df.index[sconf.notna() & df["serial_status"].isin(["Detected", "Re-Verify", "Low confidence", C.SERIAL_UNCLEAR_LABEL])]:
        key = serial_status(True, float(sconf[i]))
        df.at[i, "serial_status"] = SERIAL_STATUS[key]
        text = df.at[i, "serial_number"] or df.at[i, "serial_candidate"]
        df.at[i, "serial_number"] = text if key in KEPT_STATUSES else ""  # unclear reads are not kept
    # scan flag from scratch, in scan order
    by_hash: dict[str, list[int]] = {}
    by_serial: dict[str, list[int]] = {}
    flags = []
    for sid, h, ser in zip(ids.fillna(0).astype(int), df["image_hash"], df["serial_number"]):
        match = list(by_hash.get(h, [])) + (list(by_serial.get(ser, [])) if ser else [])
        flags.append(flag_label(match))
        by_hash.setdefault(h, []).append(sid)
        if ser:
            by_serial.setdefault(ser, []).append(sid)
    df["scan_flag"] = flags
    return df


def _now() -> str:
    """Scan time in the configured timezone, with its offset, e.g. '2026-12-05 12:17:21 +06'."""
    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(C.TIMEZONE)
    except Exception:  # tzdata missing (e.g. Windows without the package): Dhaka is fixed UTC+6
        tz = timezone(timedelta(hours=6), "+06")
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")

DECISION = {"high": "Verified", "review": "Re-Verify (Low Confidence)", "unclear": "Unclear (Human Verification Required)", "reject": "Not recognised"}
SERIAL_STATUS = {"detected": "Detected", "reverify": "Re-Verify", "unclear": C.SERIAL_UNCLEAR_LABEL, "not_detected": "Not detected"}


def _read() -> pd.DataFrame:
    if not C.LOG_PATH.exists():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(C.LOG_PATH, dtype={"serial_number": str, "serial_candidate": str, "denomination_bdt": str}, keep_default_na=False)
    for col in COLUMNS + ["serial_candidate"]:  # legacy column: read once so old rows can be migrated, then dropped
        if col not in df:
            df[col] = ""
    return _normalise(df)[COLUMNS]


def load() -> pd.DataFrame:
    with _LOCK:
        df = _read()
    for col in ("denomination_confidence", "serial_confidence", "latency_ms"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.iloc[::-1].reset_index(drop=True)  # newest first


def append(filename: str, scan: ScanResult) -> dict:
    """Add one scan to the log and return the stored row."""
    with _LOCK:
        df = _read()
        ser = scan.serial
        flag = flag_label(_matching_ids(df, scan.image_hash, ser.text))
        row = {
            "scan_id": int(pd.to_numeric(df["scan_id"], errors="coerce").max() + 1) if len(df) else 1,
            "scanned_at": _now(),
            "filename": filename,
            "denomination_bdt": scan.denomination.label,
            "denomination_confidence": round(scan.denomination.confidence, 4),
            "decision": DECISION[scan.denomination.band],
            "serial_number": ser.text,
            "serial_status": SERIAL_STATUS[ser.status],
            "serial_confidence": round(ser.best.confidence, 4) if ser.best and ser.status != "not_detected" else "",
            "scan_flag": flag,
            "image_hash": scan.image_hash,
            "latency_ms": round(scan.latency_ms, 1),
        }
        C.DATA_DIR.mkdir(parents=True, exist_ok=True)
        new = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        tmp = C.LOG_PATH.with_suffix(".tmp")
        new.to_csv(tmp, index=False, encoding="utf-8")
        tmp.replace(C.LOG_PATH)  # atomic swap: a crash never leaves a half-written log
    return row


def clear() -> None:
    with _LOCK:
        if C.LOG_PATH.exists():
            C.LOG_PATH.unlink()


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """UTF-8 with BOM so Excel shows the Bangla letters correctly."""
    buf = StringIO()
    df.to_csv(buf, index=False)
    return ("\ufeff" + buf.getvalue()).encode("utf-8")
