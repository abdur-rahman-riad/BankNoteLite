"""HTML snippets for the custom-styled parts of the interface."""
from __future__ import annotations

import base64
from html import escape
from io import BytesIO

import numpy as np
import pandas as pd
from PIL import Image

from core import config as C
from core.pipeline import ScanResult

LOGO_SVG = (
    '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><circle cx="12" cy="12" r="2.8"/>'
    '<path d="M6 9.5v.01M18 14.5v.01"/></svg>'
)
EMPTY_SVG = (
    '<svg width="56" height="56" viewBox="0 0 24 24" fill="none" stroke="#94A3B8" stroke-width="1.4" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><circle cx="12" cy="12" r="2.8"/>'
    '<path d="M6 9.5v.01M18 14.5v.01"/></svg>'
)


def header(models_ready: bool) -> str:
    chip = '<span class="chip"><i></i>Models ready</span>' if models_ready else '<span class="chip off"><i></i>Models missing</span>'
    return (
        f'<header class="bnl-header"><div class="bnl-brand"><div class="bnl-logo">{LOGO_SVG}</div>'
        f'<div><h1 class="bnl-title">{C.APP.name}</h1><p class="bnl-sub">{C.APP.tagline}</p></div></div>{chip}</header>'
    )


def section(title: str, help_text: str = "") -> str:
    h = f'<p class="section-help">{help_text}</p>' if help_text else ""
    return f'<h2 class="section-title">{title}</h2>{h}'


def empty_state(title: str, text: str) -> str:
    return f'<div class="empty">{EMPTY_SVG}<h3>{escape(title)}</h3><p>{escape(text)}</p></div>'


def stats(items: list[tuple[str, str, str]], cls: str = "") -> str:
    tiles = "".join(
        f'<div class="stat"><p class="k">{escape(k)}</p><p class="v">{escape(v)}</p><p class="h">{escape(h)}</p></div>' for k, v, h in items
    )
    return f'<div class="stats {cls}">{tiles}</div>'


def log_stats(df: pd.DataFrame) -> str:
    n = len(df)
    got = int(df["serial_status"].isin(["Detected", "Re-Verify"]).sum())
    avg = df["denomination_confidence"].mean() * 100 if n else 0
    attention = int(((df["decision"] != "Verified") | df["serial_status"].isin(["Re-Verify", C.SERIAL_UNCLEAR_LABEL])).sum())
    dup = int(df["scan_flag"].astype(str).str.startswith("Already").sum())
    return stats([
        ("Total scans", f"{n:,}", f"{dup:,} already scanned" if dup else "all time"),
        ("Serials captured", f"{got:,}", f"{got / n:.0%} of scans" if n else ""),
        ("Avg. confidence", f"{avg:.1f}%", "denomination"),
        ("Need attention", f"{attention:,}", "re-verify or unclear"),
    ])


def _data_uri(rgb: np.ndarray) -> str:
    buf = BytesIO()
    Image.fromarray(rgb).save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def meter(label: str, pct: float, fill: str = "", style: str = "") -> str:
    """Confidence bar: green (default), yellow (fill='warn') or red (fill='bad')."""
    return (
        f'<div class="meter" style="{style}"><div class="meter-row"><span>{escape(label)}</span><b>{pct:.1f}%</b></div>'
        f'<div class="meter-track" role="progressbar" aria-label="{escape(label)}" aria-valuenow="{pct:.0f}" aria-valuemin="0" aria-valuemax="100">'
        f'<div class="meter-fill {fill}" style="width:{pct:.1f}%"></div></div></div>'
    )


def prob_bars(probs: dict[str, float]) -> str:
    top = max(probs, key=probs.get)
    rows = []
    for k, v in probs.items():
        name = "Not a note" if k == "reject" else f"{k} BDT"
        rows.append(
            f'<div class="pbar{" top" if k == top else ""}"><span>{name}</span><div class="t"><span style="width:{v * 100:.1f}%"></span></div><b>{v:.1%}</b></div>'
        )
    return "".join(rows)


def result_panel(scan: ScanResult, filename: str, saved_id: int | None) -> str:
    d, s = scan.denomination, scan.serial
    # ---- denomination
    badge = {"high": ("ok", "Verified"), "review": ("warn", "Re-Verify (Low Confidence)"), "unclear": ("bad", "Unclear"), "reject": ("bad", "Not recognised")}[d.band]
    pct = d.confidence * 100
    fill = {"high": "", "review": "warn", "unclear": "bad", "reject": "bad"}[d.band]
    if d.label == "reject":
        big, cur, sub = "Not a note", "", "This image does not look like a Bangladeshi taka banknote."
    elif d.band == "unclear":
        big, cur = "Unclear", ""
        sub = f"Best guess is {d.label} BDT. Human verification required: retake the photo with the whole note flat and well lit."
    else:
        big, cur, sub = d.label, "BDT", "Bangladeshi taka" + (" · low confidence, please re-verify" if d.band == "review" else "")
    denom = f'<p class="denom"><span class="num">{escape(big)}</span><span class="cur">{cur}</span></p>' if cur else (
        f'<p class="denom"><span class="num" style="font-size:32px;line-height:40px">{escape(big)}</span></p>')

    # ---- serial
    if d.label == "reject":
        sbadge, sval, smeta, crop = ("muted", "Skipped"), None, "Serial reading is skipped when the image is not a banknote.", ""
    elif s.status == "detected":
        sbadge, sval = ("ok", "Detected"), s.best.display
        smeta = f"Confidence {s.best.confidence:.1%}. Saved as <b>{escape(s.best.text)}</b>."
    elif s.status == "reverify":
        sbadge, sval = ("warn", "Re-Verify"), s.best.display
        smeta = (f"Confidence {s.best.confidence:.1%} is between {C.SERIAL_REVIEW:.0%} and {C.SERIAL_ACCEPT:.0%}. "
                 f"Saved as <b>{escape(s.best.text)}</b> with a <b>Re-Verify</b> flag. Please check it against the note.")
    elif s.status == "unclear":
        sbadge, sval = ("bad", "Unclear"), s.best.display
        smeta = (f"Confidence {s.best.confidence:.1%} is below {C.SERIAL_REVIEW:.0%}. <b>Unclear: human verification required.</b> "
                 "This read is shown for reference only and is not saved to the log; check the number on the note or retake the photo.")
    else:
        sbadge, sval = ("muted", "Not detected"), None
        smeta = "No readable serial number was found. Make sure the printed serial is in focus and not covered."
    crop = ""
    if s.best is not None and s.status != "not_detected" and d.label != "reject":
        sfill = {"detected": "", "reverify": "warn", "unclear": "bad"}[s.status]
        crop = (
            f'<img class="serial-crop" alt="Cropped serial number region" src="{_data_uri(s.best.crop)}"/>'
            + meter("Serial confidence", s.best.confidence * 100, sfill, "margin:16px 0 0")
        )
    sv = f'<p class="serial-val">{escape(sval)}</p>' if sval else '<p class="serial-val is-empty">No serial number</p>'

    saved = f"Saved to log · #{saved_id}" if saved_id else "Not saved to log yet"
    return (
        f'<div class="res-top"><span class="badge {badge[0]}">{badge[1]}</span><span class="res-file" title="{escape(filename)}">{escape(filename)}</span></div>'
        f'<p class="eyebrow">Denomination</p>{denom}<p class="denom-sub">{sub}</p>'
        f'{meter("Note confidence", pct, fill)}'
        f'<div class="divider"></div>'
        f'<div class="serial-box"><div class="serial-head"><span class="eyebrow" style="margin:0">Serial number</span><span class="badge {sbadge[0]}">{sbadge[1]}</span></div>'
        f'{sv}<p class="serial-meta">{smeta}</p>{crop}</div>'
        f'<p class="foot">{saved} · analysed in {scan.latency_ms:.0f} ms</p>'
    )
