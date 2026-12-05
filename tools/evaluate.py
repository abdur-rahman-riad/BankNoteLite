"""Measure serial-number accuracy on photos you already have labels for.

    python tools/evaluate.py --images path/to/photos --csv Note_Serials.csv \
        --file-col filename --serial-col serial

The CSV needs one column with the photo file name and one with the true serial
(2 Bangla letters + 7 digits, e.g. ঙষ0123456). Prints exact-match rate, coverage and the
error rate inside each fixed confidence band (>= 90%, 75-89%, < 75%), so you can confirm the app settings.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import config as C  # noqa: E402
from core.pipeline import BankNotePipeline  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", required=True, type=Path)
    ap.add_argument("--csv", required=True, type=Path)
    ap.add_argument("--file-col", default="filename")
    ap.add_argument("--serial-col", default="serial")
    a = ap.parse_args()

    truth = pd.read_csv(a.csv, dtype=str).fillna("")
    pipe, rows = BankNotePipeline(), []
    for r in truth.itertuples(index=False):
        name, want = getattr(r, a.file_col), getattr(r, a.serial_col).strip().translate(C.TO_LATIN).replace(" ", "")
        path = a.images / name
        if not path.exists():
            continue
        res = pipe.scan(path.read_bytes())
        got = res.serial.best.text if res.serial.best else ""
        rows.append({"file": name, "true": want, "read": got, "status": res.serial.status, "conf": res.serial.best.confidence if res.serial.best else 0})
    df = pd.DataFrame(rows)
    if df.empty:
        sys.exit("No matching image files found.")
    print(f"photos evaluated        : {len(df)}")
    print(f"exact match (all)       : {(df.true == df.read).mean():.1%}")
    for status, label in (("detected", f">= {C.SERIAL_ACCEPT:.0%} (detected)"), ("reverify", f"{C.SERIAL_REVIEW:.0%}-{C.SERIAL_ACCEPT:.0%} (re-verify)"), ("unclear", f"< {C.SERIAL_REVIEW:.0%} (unclear)")):
        part = df[df.status == status]
        err = (part.true != part.read).mean() if len(part) else float("nan")
        print(f"{label:<24}: {len(part) / len(df):6.1%} of photos, error rate {err:.1%}")
    df.to_csv("serial_eval.csv", index=False, encoding="utf-8-sig")
    print("details written to serial_eval.csv")


if __name__ == "__main__":
    main()
