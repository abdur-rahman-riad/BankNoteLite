"""BankNoteLite - Streamlit app.

Upload (or photograph) a Bangladeshi banknote -> denomination + serial number -> CSV-ready scan log.
Run with:  streamlit run app.py
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from core import config as C
from core import log_store
from core.imaging import sha1, thumbnail
from core.pipeline import BankNotePipeline, ScanResult
from core.serial import draw_overlay
from ui import components as ui
from ui import dashboard as dash
from ui import developer, pwa
from ui.theme import CSS

st.set_page_config(
    page_title=f"{C.APP.name} · banknote recognition",
    page_icon=str(C.ROOT / "assets" / "favicon.png"),
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(CSS + dash.CSS + developer.CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------------------ resources
@st.cache_resource(show_spinner="Loading models…")
def get_pipeline() -> BankNotePipeline:
    return BankNotePipeline()


def missing_models() -> list[str]:
    return [p.name for p in (C.CLASSIFIER_ONNX, C.LOCATOR_ONNX, C.READER_ONNX) if not p.exists()]


def init_state() -> None:
    st.session_state.setdefault("current", None)  # the ONE note in the pipeline: ScanResult | None
    st.session_state.setdefault("saved", {})      # current note's image hash -> scan_id in the log
    st.session_state.setdefault("input_n", 0)     # bumped by "Scan another note" to reset the input widgets


# ------------------------------------------------------------------------------ scan tab
def clear_current() -> None:
    """Drop the note that is in the pipeline (result, image and its saved-to-log marker)."""
    st.session_state["current"] = None
    st.session_state["saved"] = {}


def run_scan(pipe: BankNotePipeline, data: bytes) -> ScanResult:
    """Only one note lives in the pipeline: a different photo replaces the previous note entirely."""
    cur: ScanResult | None = st.session_state["current"]
    if cur is None or cur.image_hash != sha1(data):
        clear_current()
        st.session_state["current"] = pipe.scan(data)
    return st.session_state["current"]


def new_note() -> None:
    clear_current()
    st.session_state["input_n"] += 1  # new widget keys -> uploader / camera start empty


def save_to_log(name: str, scan: ScanResult) -> int:
    row = log_store.append(name, scan)
    st.session_state["saved"][scan.image_hash] = row["scan_id"]
    return row["scan_id"]


def render_card(scan: ScanResult, name: str) -> None:
    saved = st.session_state["saved"]
    with st.container(border=True):
        st.markdown('<span class="bnl-card-marker"></span>', unsafe_allow_html=True)
        left, right = st.columns([5, 6], gap="large")
        with left:
            st.image(thumbnail(draw_overlay(scan.image, scan.serial)), width="stretch")
            if scan.serial.status != "not_detected" and scan.denomination.label != "reject":
                st.caption("The outlined area is where the serial number was read.")
        with right:
            st.markdown(ui.result_panel(scan, name, saved.get(scan.image_hash)), unsafe_allow_html=True)
            with st.expander("Details"):
                st.markdown('<p class="eyebrow">Class probabilities</p>' + ui.prob_bars(scan.denomination.probabilities), unsafe_allow_html=True)
                best = scan.serial.best
                if best is not None and scan.serial.status != "not_detected":
                    cc = " ".join(f"{ch}:{c:.2f}" for ch, c in zip(best.text, best.char_conf))
                    st.markdown(f'<p class="eyebrow" style="margin-top:16px">Per-character confidence</p><p class="serial-meta">{cc}</p>', unsafe_allow_html=True)


def scan_tab(pipe: BankNotePipeline) -> None:
    st.markdown(ui.section("Scan a banknote"), unsafe_allow_html=True)

    n = st.session_state["input_n"]
    mode = st.segmented_control("Input method", ["Upload photo", "Use camera"], default="Upload photo", label_visibility="collapsed", key="mode") or "Upload photo"
    note: tuple[str, bytes] | None = None
    if mode == "Upload photo":
        up = st.file_uploader("Banknote photo", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=False, label_visibility="collapsed", key=f"uploader-{n}")
        if up is not None:
            note = (up.name, up.getvalue())
    else:
        shot = st.camera_input("Take a photo of the banknote", label_visibility="collapsed", key=f"camera-{n}")
        if shot is not None:
            note = (f"camera_{datetime.now():%Y%m%d_%H%M%S}.jpg", shot.getvalue())

    if note is None:
        clear_current()  # input emptied (file removed / mode switched): nothing stays in the pipeline
        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
        st.markdown(ui.empty_state("No photo yet", "Your result appears here: denomination, confidence and serial number."), unsafe_allow_html=True)
        return

    name, data = note
    try:
        with st.spinner("Analysing…"):
            scan = run_scan(pipe, data)
    except Exception as exc:  # unreadable image, corrupt file, ...
        clear_current()
        st.error(f"Could not analyse **{name}**: {exc}")
        return
    if scan.image_hash not in st.session_state["saved"]:
        save_to_log(name, scan)

    st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
    render_card(scan, name)
    st.button("Scan another note", key="new-note", on_click=new_note, width="stretch")


# ------------------------------------------------------------------------------ log tab
@st.dialog("Clear the whole log?")
def confirm_clear() -> None:
    st.write("This permanently deletes every saved scan. Download a CSV first if you still need the data.")
    a, b = st.columns(2)
    if a.button("Cancel", width="stretch"):
        st.rerun()
    if b.button("Delete everything", type="primary", width="stretch"):
        log_store.clear()
        st.session_state["saved"] = {}
        st.rerun()


def log_tab() -> None:
    st.markdown(ui.section("Scan log", "Every scan is saved here for analysis. Filter it, then download the result as a CSV file."), unsafe_allow_html=True)
    df = log_store.load()
    if df.empty:
        st.markdown(ui.empty_state("The log is empty", "Scan a banknote and it will be recorded here automatically."), unsafe_allow_html=True)
        return

    st.markdown(ui.log_stats(df), unsafe_allow_html=True)

    f1, f2, f3, f4 = st.columns([2, 1.3, 1.3, 1.3], gap="medium")
    query = f1.text_input("Search", placeholder="Search serial number, file name or hash", label_visibility="collapsed")
    denoms = f2.multiselect("Denomination", sorted(df["denomination_bdt"].unique()), placeholder="All denominations", label_visibility="collapsed")
    status = f3.multiselect("Serial status", sorted(df["serial_status"].unique()), placeholder="Any serial status", label_visibility="collapsed")
    flags = f4.multiselect("Scan flag", ["New", "Already Scanned"], placeholder="Any scan flag", label_visibility="collapsed")

    view = df
    if query.strip():
        q = query.strip()
        view = view[view["serial_number"].str.contains(q, case=False, na=False, regex=False) | view["filename"].str.contains(q, case=False, na=False, regex=False) | view["image_hash"].str.contains(q, case=False, na=False, regex=False)]
    if denoms:
        view = view[view["denomination_bdt"].isin(denoms)]
    if status:
        view = view[view["serial_status"].isin(status)]
    if flags:
        dup = view["scan_flag"].str.startswith("Already")
        view = view[(dup & ("Already Scanned" in flags)) | (~dup & ("New" in flags))]

    st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
    shown = view.assign(
        denomination_confidence=view["denomination_confidence"] * 100,
        serial_confidence=view["serial_confidence"] * 100,
    ).rename(columns={
        "scan_id": "ID", "scanned_at": "Time", "filename": "File", "denomination_bdt": "Note (BDT)",
        "denomination_confidence": "Note Confidence", "decision": "Note Status", "serial_number": "Serial Number",
        "serial_status": "Serial Status", "serial_confidence": "Serial Confidence",
        "scan_flag": "Scan flag", "image_hash": "Hash", "latency_ms": "ms",
    })[["Time", "Note (BDT)", "Note Confidence", "Note Status", "Serial Number", "Serial Confidence", "Serial Status", "Scan flag", "File", "Hash", "ID"]]
    styled = (
        shown.style
        .map(dash.cell_style, subset=["Note Status", "Serial Status"])
        .format({"Note Confidence": "{:.1f}%", "Serial Confidence": "{:.1f}%"}, na_rep="")
    )
    st.dataframe(
        styled, hide_index=True, width="stretch",
        column_config={
            "ID": st.column_config.NumberColumn(width="small"),
            "Note Confidence": st.column_config.NumberColumn(format="%.1f%%", width="small", help="Denomination confidence"),
            "Serial Confidence": st.column_config.NumberColumn(format="%.1f%%", width="small", help="Lowest per-character serial confidence"),
            "Serial Status": st.column_config.TextColumn(width="large"),
            "Note Status": st.column_config.TextColumn(width="large", help="Note (denomination) decision: 50%+ Verified, 25-49% Re-Verify (Low Confidence), below 25% Unclear (Human Verification Required)"),
            "Serial Number": st.column_config.TextColumn(width="medium"),
            "Hash": st.column_config.TextColumn(width="medium", help="SHA-1 of the photo"),
            "Scan flag": st.column_config.TextColumn(width="medium", help="Set automatically. 'Already Scanned (ID:n)' lists the earlier scan(s) with the same photo or the same serial number"),
        },
    )

    a, b, c = st.columns([1.3, 1, 2.4], gap="medium")
    label = f"Download CSV ({len(view):,} rows)" if len(view) != len(df) else f"Download CSV ({len(df):,} rows)"
    a.download_button(label, data=log_store.to_csv_bytes(view), file_name=f"banknotelite_log_{datetime.now():%Y%m%d_%H%M}.csv", mime="text/csv", type="primary", width="stretch", disabled=view.empty)
    if b.button("Clear log", width="stretch"):
        confirm_clear()

    if view.empty:
        return
    st.markdown('<div style="height:16px"></div>', unsafe_allow_html=True)
    st.markdown('<p class="eyebrow">Dashboard (follows the filters above)</p>', unsafe_allow_html=True)
    dash.show(view)


@st.dialog("Developer", width="small")
def developer_dialog() -> None:
    st.markdown(developer.card_html(), unsafe_allow_html=True)


# ------------------------------------------------------------------------------ main
def main() -> None:
    init_state()
    missing = missing_models()
    st.markdown(ui.header(not missing), unsafe_allow_html=True)
    if missing:
        st.error(f"Model files not found in `{C.MODELS_DIR}`: {', '.join(missing)}")
        st.stop()
    pipe = get_pipeline()

    tab_scan, tab_log = st.tabs(["Scan", "Log"])
    with tab_scan:
        scan_tab(pipe)
    with tab_log:
        log_tab()

    st.markdown('<div class="page-foot"></div>', unsafe_allow_html=True)
    with st.container(key="dev-wrap"):
        if st.button("Developer", key="dev-btn", icon=":material/code:"):
            developer_dialog()
    pwa.install()  # manifest + icons for "Install app" / "Add to Home Screen"


main()
