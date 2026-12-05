"""PWA support: web-app manifest, icons and mobile meta tags so the app can be installed from a phone's browser.

Streamlit does not let an app edit the page <head>, so a zero-height component adds the tags at runtime.
Files live in ./static and are served at /app/static/ (server.enableStaticServing = true in .streamlit/config.toml).
"""
from __future__ import annotations

import streamlit.components.v1 as components

_JS = """
<script>
(function () {
  var d = window.parent.document, base = "/app/static/";
  function add(tag, attrs) {
    var sel = tag + Object.keys(attrs).filter(function (k) { return k === "rel" || k === "name"; })
      .map(function (k) { return "[" + k + "='" + attrs[k] + "']"; }).join("");
    var el = d.head.querySelector(sel) || d.head.appendChild(d.createElement(tag));
    Object.keys(attrs).forEach(function (k) { el.setAttribute(k, attrs[k]); });
  }
  add("link", { rel: "manifest", href: base + "manifest.json" });
  add("link", { rel: "apple-touch-icon", href: base + "apple-touch-icon.png" });
  add("meta", { name: "theme-color", content: "#0F766E" });
  add("meta", { name: "mobile-web-app-capable", content: "yes" });
  add("meta", { name: "apple-mobile-web-app-capable", content: "yes" });
  add("meta", { name: "apple-mobile-web-app-title", content: "BankNoteLite" });
  add("meta", { name: "apple-mobile-web-app-status-bar-style", content: "default" });
  add("meta", { name: "viewport", content: "width=device-width, initial-scale=1, viewport-fit=cover" });
})();
</script>
"""


def install() -> None:
    components.html(_JS, height=0)
