"""Design tokens and global CSS. White theme, 8-pt spacing scale, mobile-first."""

# ---- palette -----------------------------------------------------------------------
PRIMARY = "#0F766E"        # teal 700
PRIMARY_DARK = "#115E59"   # teal 800 (hover)
PRIMARY_TINT = "#F0FDFA"   # teal 50
INK = "#0F172A"            # slate 900
MUTED = "#475569"          # slate 600  (7.5:1 on white)
SUBTLE = "#64748B"         # slate 500
LINE = "#E2E8F0"           # slate 200
SURFACE = "#F8FAFC"        # slate 50

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Bengali:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap');

:root {{
  --primary:{PRIMARY}; --primary-dark:{PRIMARY_DARK}; --primary-tint:{PRIMARY_TINT};
  --ink:{INK}; --muted:{MUTED}; --subtle:{SUBTLE}; --line:{LINE}; --surface:{SURFACE};
  --ok:#166534;   --ok-bg:#DCFCE7;
  --warn:#92400E; --warn-bg:#FEF3C7;
  --bad:#991B1B;  --bad-bg:#FEE2E2;
  --info:#115E59; --info-bg:#CCFBF1;
  --s1:4px; --s2:8px; --s3:16px; --s4:24px; --s5:32px; --s6:48px;
  --radius:16px; --radius-sm:10px;
  --shadow:0 1px 2px rgba(15,23,42,.05), 0 4px 16px rgba(15,23,42,.04);
}}

/* ---------- base ---------- */
html, body, [data-testid="stAppViewContainer"], .stApp {{
  background:#fff; color:var(--ink);
  font-family:'Inter','Noto Sans Bengali',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
  -webkit-font-smoothing:antialiased;
}}
:where(.stApp) :where(p,h1,h2,h3,h4,label,li,button,input,textarea,div,td,th):not([data-testid="stIconMaterial"]) {{
  font-family:'Inter','Noto Sans Bengali',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
}}
.serial-val, .serial-val * {{ font-family:'JetBrains Mono','Noto Sans Bengali',ui-monospace,monospace !important; }}
.serial-val.is-empty {{ font-family:'Inter','Noto Sans Bengali',system-ui,sans-serif !important; }}
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display:none !important; }}
[data-testid="stHeader"] {{ background:transparent; height:0; }}
.block-container {{
  max-width:1120px; padding:var(--s5) var(--s4) var(--s6) !important;
}}
h1,h2,h3 {{ color:var(--ink); letter-spacing:-.01em; font-weight:650; }}
.stApp h1.bnl-title, .stApp h2.section-title, .stApp .empty h3 {{ padding:0 !important; margin:0 !important; }}
:focus-visible {{ outline:3px solid #5EEAD4 !important; outline-offset:2px; }}

/* ---------- header ---------- */
.bnl-header {{ display:flex; align-items:center; justify-content:space-between; gap:var(--s3); flex-wrap:wrap;
  padding-bottom:var(--s4); margin-bottom:var(--s4); border-bottom:1px solid var(--line); }}
.bnl-brand {{ display:flex; align-items:center; gap:var(--s3); min-width:0; }}
.bnl-logo {{ width:48px; height:48px; border-radius:14px; background:var(--primary); display:grid; place-items:center; flex:none;
  box-shadow:0 4px 12px rgba(15,118,110,.28); }}
.stApp h1.bnl-title {{ font-size:24px !important; line-height:30px !important; font-weight:700; color:var(--ink); }}
.stApp .bnl-sub {{ font-size:14px; line-height:20px; color:var(--muted); margin:0; }}

/* ---------- chips & badges ---------- */
.chip, .badge {{ display:inline-flex; align-items:center; gap:6px; font-size:13px; line-height:16px; font-weight:600;
  padding:6px 12px; border-radius:999px; white-space:nowrap; }}
.chip {{ background:var(--surface); border:1px solid var(--line); color:var(--muted); }}
.chip i {{ width:8px; height:8px; border-radius:50%; background:#16A34A; display:inline-block; }}
.chip.off i {{ background:#DC2626; }}
.badge.ok {{ background:var(--ok-bg); color:var(--ok); }}
.badge.warn {{ background:var(--warn-bg); color:var(--warn); }}
.badge.bad {{ background:var(--bad-bg); color:var(--bad); }}
.badge.info {{ background:var(--info-bg); color:var(--info); }}
.badge.muted {{ background:#F1F5F9; color:var(--muted); }}

/* ---------- section headings ---------- */
.stApp h2.section-title {{ font-size:22px !important; line-height:30px !important; font-weight:650; margin:0 0 var(--s1) !important; }}
.stApp .section-help {{ font-size:14px; line-height:22px; color:var(--muted); margin:0 0 var(--s3); }}

/* ---------- tabs ---------- */
[data-baseweb="tab-list"] {{ gap:var(--s2); border-bottom:1px solid var(--line); }}
button[data-baseweb="tab"] {{ min-height:48px; padding:0 var(--s3); font-weight:600; color:var(--muted); background:transparent; }}
button[data-baseweb="tab"][aria-selected="true"] {{ color:var(--primary); }}
[data-baseweb="tab-highlight"] {{ background:var(--primary) !important; height:3px !important; }}
[data-baseweb="tab-border"] {{ display:none; }}
[data-baseweb="tab-panel"] {{ padding-top:var(--s4); }}

/* ---------- inputs ---------- */
[data-testid="stFileUploaderDropzone"] {{ background:var(--surface); border:2px dashed #CBD5E1; border-radius:var(--radius);
  padding:var(--s4); transition:border-color .15s, background .15s; }}
[data-testid="stFileUploaderDropzone"]:hover {{ border-color:var(--primary); background:var(--primary-tint); }}
[data-testid="stFileUploaderDropzone"] button {{ min-height:44px; }}
[data-testid="stCameraInput"] > div {{ border-radius:var(--radius); overflow:hidden; border:1px solid var(--line); }}
.stButton > button, .stDownloadButton > button {{ min-height:44px; border-radius:var(--radius-sm); font-weight:600; padding:0 var(--s4);
  border:1px solid var(--line); background:#fff; color:var(--ink); transition:all .15s; }}
.stButton > button:hover, .stDownloadButton > button:hover {{ border-color:var(--primary); color:var(--primary); }}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{ background:var(--primary); border-color:var(--primary); color:#fff; }}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {{ background:var(--primary-dark); border-color:var(--primary-dark); color:#fff; }}
[data-testid="stExpander"] {{ border:1px solid var(--line); border-radius:var(--radius-sm); background:#fff; }}
[data-testid="stExpander"] summary {{ min-height:44px; font-weight:600; }}
[data-testid="stTextInput"] input, [data-baseweb="select"] > div {{ min-height:44px; border-radius:var(--radius-sm); }}

/* ---------- bordered containers become cards ---------- */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] .bnl-card-marker) {{
  border:1px solid var(--line) !important; border-radius:var(--radius) !important; padding:var(--s4) !important;
  box-shadow:var(--shadow); background:#fff;
}}
.stElementContainer:has(.bnl-card-marker) {{ display:none; }}
[data-testid="stImage"] img {{ border-radius:12px; border:1px solid var(--line); }}

/* ---------- result card ---------- */
.res-top {{ display:flex; align-items:center; justify-content:space-between; gap:var(--s2); flex-wrap:wrap; margin-bottom:var(--s3); }}
.stApp .res-file {{ font-size:13px; color:var(--subtle); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:100%; }}
.stApp .eyebrow {{ font-size:12px; line-height:16px; letter-spacing:.06em; text-transform:uppercase; font-weight:600; color:var(--subtle); margin:0 0 var(--s1); }}
.stApp .denom {{ display:flex; align-items:baseline; gap:var(--s2); margin:0; }}
.denom .num {{ font-size:48px; line-height:56px; font-weight:700; letter-spacing:-.02em; color:var(--ink); }}
.denom .cur {{ font-size:18px; font-weight:600; color:var(--muted); }}
.stApp .denom-sub {{ font-size:14px; color:var(--muted); margin:0 0 var(--s3); }}
.meter {{ margin:0 0 var(--s4); }}
.meter-row {{ display:flex; justify-content:space-between; font-size:14px; color:var(--muted); margin-bottom:6px; }}
.meter-row b {{ color:var(--ink); font-variant-numeric:tabular-nums; }}
.meter-track {{ height:8px; background:#EEF2F6; border-radius:999px; overflow:hidden; }}
.meter-fill {{ height:100%; border-radius:999px; background:#16A34A; }}
.meter-fill.warn {{ background:#EAB308; }} .meter-fill.bad {{ background:#DC2626; }}
.divider {{ height:1px; background:var(--line); margin:0 0 var(--s4); }}
.serial-box {{ background:var(--surface); border:1px solid var(--line); border-radius:var(--radius-sm); padding:var(--s3); }}
.serial-head {{ display:flex; justify-content:space-between; align-items:center; gap:var(--s2); flex-wrap:wrap; margin-bottom:var(--s2); }}
.stApp .serial-val {{ font-family:'JetBrains Mono','Noto Sans Bengali',ui-monospace,monospace; font-size:26px; line-height:34px; font-weight:600;
  letter-spacing:.04em; color:var(--ink); word-break:break-all; margin:0; }}
.stApp .serial-val.is-empty {{ color:var(--subtle); font-family:inherit; font-size:18px; font-weight:500; letter-spacing:0; }}
.stApp .serial-meta {{ font-size:13px; color:var(--muted); margin:var(--s1) 0 0; }}
.serial-crop {{ display:block; width:100%; max-width:320px; height:auto; margin-top:var(--s3); border-radius:8px; border:1px solid var(--line); background:#fff; }}
.stApp .foot {{ font-size:13px; color:var(--subtle); margin:var(--s3) 0 0; }}

/* ---------- stat tiles ---------- */
.stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(168px,1fr)); gap:var(--s3); margin:0 0 var(--s4); }}
.stat {{ background:#fff; border:1px solid var(--line); border-radius:var(--radius); padding:var(--s3) var(--s4); box-shadow:var(--shadow); }}
.stApp .stat .k {{ font-size:13px; font-weight:600; color:var(--muted); margin:0 0 var(--s1); }}
.stApp .stat .v {{ font-size:30px; line-height:38px; font-weight:700; color:var(--ink); margin:0; font-variant-numeric:tabular-nums; }}
.stApp .stat .h {{ font-size:12px; color:var(--subtle); margin:2px 0 0; }}

.stats.three {{ grid-template-columns:repeat(3,1fr); }}
/* ---------- prob bars (details) ---------- */
.pbar {{ display:grid; grid-template-columns:64px 1fr 56px; align-items:center; gap:var(--s2); font-size:13px; color:var(--muted); margin:6px 0; }}
.pbar .t {{ height:8px; background:#EEF2F6; border-radius:999px; overflow:hidden; }}
.pbar .t span {{ display:block; height:100%; background:#94A3B8; border-radius:999px; }}
.pbar.top .t span {{ background:var(--primary); }}
.pbar b {{ text-align:right; font-variant-numeric:tabular-nums; color:var(--ink); }}

/* ---------- empty state ---------- */
.empty {{ text-align:center; padding:var(--s6) var(--s4); border:1px dashed #CBD5E1; border-radius:var(--radius); background:var(--surface); }}
.stApp .empty h3 {{ font-size:18px !important; line-height:26px; margin:var(--s3) 0 var(--s1) !important; }}
.stApp .empty p {{ color:var(--muted); font-size:14px; margin:0 auto; max-width:380px; }}

.stApp .privacy {{ font-size:13px; color:var(--subtle); text-align:center; margin-top:var(--s5); }}

/* ---------- responsive ---------- */
@media (max-width: 900px) {{
  .block-container {{ padding:var(--s4) var(--s3) var(--s5) !important; }}
}}
@media (max-width: 640px) {{
  .block-container {{ padding:var(--s3) 12px var(--s5) !important; }}
  .bnl-header {{ padding-bottom:var(--s3); margin-bottom:var(--s3); }}
  .bnl-logo {{ width:40px; height:40px; border-radius:12px; }}
  .stApp h1.bnl-title {{ font-size:20px !important; line-height:26px !important; }}
  .stApp .bnl-sub {{ font-size:13px; }}
  .denom .num {{ font-size:40px; line-height:48px; }}
  .stApp .serial-val {{ font-size:22px; line-height:30px; }}
  .stApp .stat .v {{ font-size:24px; line-height:32px; }}
  .stats {{ grid-template-columns:repeat(2,1fr); gap:var(--s2); }}
  .stats.three {{ grid-template-columns:repeat(3,1fr); }}
  .stats.three .stat {{ padding:12px 12px; }}
  .stats.three .stat .k {{ font-size:12px; }}
  .stat {{ padding:12px var(--s3); }}
  [data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] .bnl-card-marker) {{ padding:var(--s3) !important; }}
  [data-testid="stHorizontalBlock"] {{ gap:var(--s3) !important; }}
  .stDownloadButton > button, .stButton > button {{ width:100%; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ transition:none !important; }} }}
</style>
"""
