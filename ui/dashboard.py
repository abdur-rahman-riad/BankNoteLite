"""Mini dashboard for the Log tab: three interactive Vega-Lite visuals that follow the log filters.

    1. Note Status donut      2. Serial Status donut      3. Scans by note (stacked)

Interaction: hover = highlight + tooltip (donuts also show the slice value in the centre);
click a slice, bar or legend entry = isolate it (click empty space to reset).
Colour logic is shared by Note Status and Serial Status:
    green  = Verified / Detected      amber = Re-Verify      red = Unclear      grey = Not recognised / Not detected
"""
from __future__ import annotations

from html import escape

import altair as alt
import pandas as pd
import streamlit as st

# ---- shared colour logic -----------------------------------------------------------
LEVELS = ("ok", "warn", "bad", "none")
COLOR = {"ok": "#16A34A", "warn": "#EAB308", "bad": "#DC2626", "none": "#94A3B8"}
SOFT = {"ok": "#DCFCE7", "warn": "#FEF9C3", "bad": "#FEE2E2", "none": "#F1F5F9"}
CELL = {"ok": ("#DCFCE7", "#166534"), "warn": ("#FEF3C7", "#92400E"), "bad": ("#FEE2E2", "#991B1B"), "none": ("#F1F5F9", "#475569")}
NOTE_NAMES = {"ok": "Verified", "warn": "Re-Verify", "bad": "Unclear", "none": "Not recognised"}
SERIAL_NAMES = {"ok": "Detected", "warn": "Re-Verify", "bad": "Unclear", "none": "Not detected"}
DENOM_ORDER = ["100", "200", "500", "1000", "reject"]
TEAL, VIOLET = "#0F766E", "#7C3AED"
INK, MUTED, GRID = "#0F172A", "#64748B", "#E2E8F0"
FONT = "Inter, system-ui, sans-serif"


def level(value: object) -> str:
    """Map any Note Status / Serial Status text to ok / warn / bad / none."""
    v = str(value)
    if v.startswith("Verified") or v == "Detected":
        return "ok"
    if v.startswith("Re-Verify"):
        return "warn"
    if v.startswith("Unclear"):
        return "bad"
    return "none"


def cell_style(value: object) -> str:
    """CSS for a Note Status / Serial Status table cell."""
    if not str(value):
        return ""
    bg, fg = CELL[level(value)]
    return f"background-color:{bg};color:{fg};font-weight:600"


# ---- chart helpers -----------------------------------------------------------------
def _finish(chart: alt.Chart | alt.LayerChart, height: int) -> alt.Chart | alt.LayerChart:
    return (
        chart.properties(height=height, padding={"left": 4, "right": 8, "top": 8, "bottom": 4})
        .configure(font=FONT, background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=12)
        .configure_legend(labelColor=INK, labelFontSize=12, orient="bottom", title=None, symbolType="circle", symbolSize=90, columns=2, columnPadding=16, rowPadding=4)
    )


def _picks(field: str):
    """Legend-click + mark-click isolation (both dim everything that is not selected)."""
    legend = alt.selection_point(name="pick", fields=[field], bind="legend")
    click = alt.selection_point(name="click", fields=[field])
    return legend, click, alt.condition(legend & click, alt.value(1), alt.value(0.22))


def _head(title: str, sub: str) -> None:
    st.markdown(f'<p class="dt">{escape(title)}</p><p class="ds">{escape(sub)}</p>', unsafe_allow_html=True)


def _status_scale(names: dict[str, str]) -> alt.Scale:
    return alt.Scale(domain=[names[lv] for lv in LEVELS], range=[COLOR[lv] for lv in LEVELS])


def _status_counts(series: pd.Series, names: dict[str, str]) -> pd.DataFrame:
    lv = series.map(level)
    d = pd.DataFrame({"Status": [names[x] for x in LEVELS], "Order": range(4), "Scans": [int((lv == x).sum()) for x in LEVELS]})
    total = max(int(d["Scans"].sum()), 1)
    d["Share"] = d["Scans"] / total
    d["Caption"] = d["Status"] + " · " + (d["Share"] * 100).round(0).astype(int).astype(str) + "%"
    return d


# ---- 1 & 2: status donuts ----------------------------------------------------------
def donut(series: pd.Series, names: dict[str, str], label: str) -> alt.LayerChart:
    """Donut of statuses. Hover a slice: it is outlined and the centre shows its count. Click a slice or legend entry to isolate it."""
    d = _status_counts(series, names)
    total = int(d["Scans"].sum())
    good = f"{d['Share'][0]:.0%}" if total else "–"
    pick, click, dim = _picks("Status")
    hov = alt.selection_point(name="hov", fields=["Status"], on="mouseover", clear="mouseout", empty=False)
    any_hover = "length(data('hov_store')) > 0"
    arcs = (
        alt.Chart(d)
        .mark_arc(innerRadius=64, outerRadius=98, strokeWidth=2, cursor="pointer")
        .encode(
            theta=alt.Theta("Scans:Q", stack=True),
            order=alt.Order("Order:Q"),
            color=alt.Color("Status:N", scale=_status_scale(names)),
            stroke=alt.condition(hov, alt.value(INK), alt.value("white")),
            opacity=dim,
            tooltip=[alt.Tooltip("Status:N", title=label), alt.Tooltip("Scans:Q"), alt.Tooltip("Share:Q", format=".0%", title="Share")],
        )
        .add_params(pick, click, hov)
    )
    centre = alt.Chart(pd.DataFrame({"big": [good], "small": [names["ok"]]}))
    big = centre.mark_text(fontSize=30, fontWeight=700, color=INK, dy=-8).encode(text="big:N", opacity=alt.condition(any_hover, alt.value(0), alt.value(1)))
    small = centre.mark_text(fontSize=13, color=MUTED, dy=16).encode(text="small:N", opacity=alt.condition(any_hover, alt.value(0), alt.value(1)))
    big_h = alt.Chart(d).mark_text(fontSize=30, fontWeight=700, color=INK, dy=-8).encode(text="Scans:Q", opacity=alt.condition(hov, alt.value(1), alt.value(0)))
    small_h = alt.Chart(d).mark_text(fontSize=13, color=MUTED, dy=16).encode(text="Caption:N", opacity=alt.condition(hov, alt.value(1), alt.value(0)))
    return _finish(arcs + big + small + big_h + small_h, 240)


# ---- 3: scans by note --------------------------------------------------------------
def by_note(df: pd.DataFrame, mode: str) -> alt.LayerChart | None:
    """Stacked horizontal bars: one row per denomination, split by Note Status or Serial Status."""
    if df.empty:
        return None
    col, names = ("decision", NOTE_NAMES) if mode == "Note Status" else ("serial_status", SERIAL_NAMES)
    label = lambda k: "Not a note" if k == "reject" else f"{k} BDT"
    d = df.assign(Note=df["denomination_bdt"].map(label), Status=df[col].map(lambda v: names[level(v)]))
    g = d.groupby(["Note", "Status"]).size().reset_index(name="Scans")
    g["Share"] = g["Scans"] / g.groupby("Note")["Scans"].transform("sum")
    order = [label(k) for k in DENOM_ORDER if label(k) in set(g["Note"])]
    totals = g.groupby("Note", as_index=False)["Scans"].sum().rename(columns={"Scans": "Total"})
    y = alt.Y("Note:N", sort=order, title=None, axis=alt.Axis(labelFontWeight=600, labelColor=INK, ticks=False, domain=False))
    pick, click, dim = _picks("Status")
    hov = alt.selection_point(name="hov", fields=["Note", "Status"], on="mouseover", clear="mouseout", empty=False)
    bars = (
        alt.Chart(g)
        .mark_bar(cornerRadius=4, strokeWidth=2, cursor="pointer")
        .encode(
            y=y,
            x=alt.X("Scans:Q", stack="zero", title=None, axis=alt.Axis(tickMinStep=1, format="d", grid=True)),
            color=alt.Color("Status:N", scale=_status_scale(names)),
            stroke=alt.condition(hov, alt.value(INK), alt.value("white")),
            opacity=dim,
            tooltip=[alt.Tooltip("Note:N"), alt.Tooltip("Status:N", title=mode), alt.Tooltip("Scans:Q"), alt.Tooltip("Share:Q", format=".0%", title="Share of this note")],
        )
        .add_params(pick, click, hov)
    )
    tot = alt.Chart(totals).mark_text(align="left", dx=6, fontWeight=700, fontSize=13, color=INK).encode(y=y, x=alt.X("Total:Q"), text=alt.Text("Total:Q", format="d"))
    return _finish(bars + tot, 36 * len(order) + 24)


# ---- layout ------------------------------------------------------------------------


def show(df: pd.DataFrame) -> None:
    """Render the dashboard for the (already filtered) log."""
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1, st.container(border=True):
        st.markdown('<span class="bnl-card-marker"></span>', unsafe_allow_html=True)
        _head("Note Status", f"{len(df):,} scans · denomination result")
        st.altair_chart(donut(df["decision"], NOTE_NAMES, "Note Status"), width="stretch", theme=None)
    with c2, st.container(border=True):
        st.markdown('<span class="bnl-card-marker"></span>', unsafe_allow_html=True)
        _head("Serial Status", f"{len(df):,} scans · serial number read")
        st.altair_chart(donut(df["serial_status"], SERIAL_NAMES, "Serial Status"), width="stretch", theme=None)
    with c3, st.container(border=True):
        st.markdown('<span class="bnl-card-marker"></span>', unsafe_allow_html=True)
        _head("Scans by note", "Split by status")
        mode = st.segmented_control("Split by", ["Note Status", "Serial Status"], default="Note Status", key="by_note_mode", label_visibility="collapsed") or "Note Status"
        st.altair_chart(by_note(df, mode), width="stretch", theme=None)


CSS = """
<style>
.stApp .dt { font-size:16px; line-height:24px; font-weight:650; color:var(--ink); margin:0; }
.stApp .ds { font-size:13px; line-height:20px; color:var(--subtle); margin:0 0 var(--s3); }
[data-testid="stVegaLiteChart"] { display:flex; justify-content:center; }
</style>
"""
