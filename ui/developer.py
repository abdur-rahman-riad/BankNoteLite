"""Developer card shown in a pop-up dialog from the button at the bottom of the page."""
from __future__ import annotations

import base64
from functools import lru_cache
from html import escape

from core import config as C

NAME = "Abdur Rahman Riad"
ROLE = "Computer Science Professional"
EMAIL = "rahmanriad.cse@gmail.com"
GITHUB = "https://github.com/abdur-rahman-riad"
LINKEDIN = "https://www.linkedin.com/in/rahmanriad/"
PHOTO = C.ROOT / "assets" / "developer.jpg"

_ICON = 'width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"'
ICONS = {
    "mail": f'<svg {_ICON}><rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3.5 7l8.5 6 8.5-6"/></svg>',
    "github": f'<svg {_ICON}><path d="M9 19c-4.3 1.4-4.3-2.5-6-3m12 5v-3.5c0-1 .1-1.4-.5-2 2.8-.3 5.5-1.4 5.5-6a4.6 4.6 0 0 0-1.3-3.2 4.2 4.2 0 0 0-.1-3.2s-1.1-.3-3.5 1.3a12.3 12.3 0 0 0-6.2 0C6.5 2.8 5.4 3.1 5.4 3.1a4.2 4.2 0 0 0-.1 3.2A4.6 4.6 0 0 0 4 9.5c0 4.6 2.7 5.7 5.5 6-.6.6-.6 1.2-.5 2V21"/></svg>',
    "linkedin": f'<svg {_ICON}><path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/></svg>',
}


@lru_cache(maxsize=1)
def _photo_uri() -> str:
    if not PHOTO.exists():
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(PHOTO.read_bytes()).decode()


def _icon(icon: str, label: str, href: str, new_tab: bool = True) -> str:
    tgt = ' target="_blank" rel="noopener noreferrer"' if new_tab else ""
    return f'<a class="dev-ic" href="{escape(href)}"{tgt} title="{escape(label)}" aria-label="{escape(label)}">{ICONS[icon]}</a>'


def card_html() -> str:
    uri = _photo_uri()
    avatar = f'<img class="dev-photo" src="{uri}" alt="{escape(NAME)}">' if uri else '<div class="dev-photo"></div>'
    links = _icon("mail", f"Email: {EMAIL}", f"mailto:{EMAIL}", new_tab=False) + _icon("github", "GitHub", GITHUB) + _icon("linkedin", "LinkedIn", LINKEDIN)
    return f'<div class="dev">{avatar}<h3 class="dev-name">{escape(NAME)}</h3><p class="dev-role">{escape(ROLE)}</p><div class="dev-links">{links}</div></div>'


CSS = """
<style>
/* page footer + Developer button */
.page-foot { border-top:1px solid var(--line); margin:var(--s6) 0 var(--s4); }
.st-key-dev-wrap, .st-key-dev-wrap [data-testid="stVerticalBlock"] { align-items:center; }
.st-key-dev-wrap .stButton > button { width:auto; min-height:40px; padding:0 var(--s4); border-radius:999px; font-size:14px; color:var(--muted); background:var(--surface); }
/* pop-up */
[role="dialog"]:has(.dev) h2 { display:none; }
.dev { text-align:center; padding:var(--s4) 0 var(--s3); }
.dev-photo { display:block; width:160px; height:160px; margin:0 auto var(--s4); border-radius:50%; object-fit:cover; background:var(--surface); }
.dev h3.dev-name { font-family:Georgia,'Times New Roman',serif !important; font-size:28px !important; line-height:36px !important; font-weight:700 !important; color:#1F2937 !important; margin:0 !important; padding:0 !important; }
.dev p { margin:0 !important; }
.dev p.dev-role { font-size:16px; line-height:24px; color:var(--subtle); margin-top:var(--s2) !important; }
.dev-links { display:flex; justify-content:center; gap:var(--s4); margin-top:var(--s4); }
.dev-ic { width:40px; height:40px; display:grid; place-items:center; border-radius:10px; color:var(--subtle) !important; text-decoration:none !important; transition:color .15s, background .15s; }
.dev-ic svg { width:28px; height:28px; }
.dev-ic:hover { color:var(--primary) !important; background:var(--primary-tint); }
</style>
"""
