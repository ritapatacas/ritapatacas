#!/usr/bin/env python3
"""Writes highlights/preview.html: a local mock-up of the profile page, to see README.md before pushing.

The README is rendered by GitHub's markdown API (needs `gh`, logged in), and the page copies the width
of the profile's README column at every window width (as measured on github.com), so the cards switch
layout where they would there. Light or dark follows the system, or the button at the top. Run: python3 highlights/preview.py
"""
import json
import subprocess
from pathlib import Path

import build

ROOT = Path(__file__).parent
REPO = ROOT.parent

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>README preview (mock-up)</title>
<base href="{base}">
<style>
:root {{ color-scheme: light; --bg:#fff; --fg:#1f2328; --muted:#59636e; --border:#d1d9e0; --soft:#f6f8fa; --link:#0969da; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme=light]) {{ color-scheme: dark; --bg:#0d1117; --fg:#f0f6fc; --muted:#9198a1; --border:#3d444d; --soft:#151b23; --link:#4493f8; }} }}
:root[data-theme=dark] {{ color-scheme: dark; --bg:#0d1117; --fg:#f0f6fc; --muted:#9198a1; --border:#3d444d; --soft:#151b23; --link:#4493f8; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; background:var(--bg); color:var(--fg);
  font: 14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif; }}
header {{ height:64px; background:var(--soft); border-bottom:1px solid var(--border); display:flex;
  align-items:center; justify-content:space-between; gap:16px; padding:0 16px; color:var(--muted); font-size:13px; }}
#theme {{ font:inherit; color:var(--fg); background:var(--bg); border:1px solid var(--border); border-radius:6px;
  padding:5px 12px; cursor:pointer; }}
/* column widths: window - 82 (<768), - 370 (768-1011), - 434 (1012-1279), 846 from 1280 */
.layout {{ max-width:1280px; margin:0 auto; padding:24px 16px; }}
.side {{ display:flex; gap:16px; align-items:center; margin-bottom:24px; }}
.avatar {{ width:72px; height:72px; border-radius:50%; background:var(--border); flex:none; }}
.side b {{ font-size:20px; display:block; }}
.box {{ border:1px solid var(--border); border-radius:6px; padding:24px; }}
@media (min-width:768px) {{
  .layout {{ display:flex; gap:32px; padding:24px 32px; }}
  .side {{ width:224px; flex:none; display:block; }}
  .avatar {{ width:224px; height:224px; margin-bottom:16px; }}
  .main {{ flex:1; min-width:0; }}
}}
@media (min-width:1012px) {{ .layout {{ gap:24px; }} .side {{ width:296px; }} .avatar {{ width:296px; height:296px; }} }}
.markdown-body {{ font-size:16px; line-height:1.5; word-wrap:break-word; }}
.markdown-body img {{ max-width:100%; box-sizing:content-box; }}
.markdown-body a {{ color:var(--link); text-decoration:none; }}
.markdown-body p, .markdown-body ul, .markdown-body table {{ margin:0 0 16px; }}
.markdown-body h1, .markdown-body h2 {{ border-bottom:1px solid var(--border); padding-bottom:.3em; margin:24px 0 16px; font-weight:600; line-height:1.25; }}
.markdown-body h1 {{ font-size:2em; }} .markdown-body h2 {{ font-size:1.5em; }}
.markdown-body h3, .markdown-body h6 {{ margin:24px 0 16px; font-weight:600; }} .markdown-body h6 {{ font-size:.85em; color:var(--muted); }}
.markdown-body code {{ padding:.2em .4em; font-size:85%; background:var(--soft); border-radius:6px; }}
.markdown-body table {{ border-collapse:collapse; display:block; width:max-content; max-width:100%; overflow:auto; }}
.markdown-body td, .markdown-body th {{ padding:6px 13px; border:1px solid var(--border); }}
.markdown-body > *:first-child {{ margin-top:0 !important; }}
#ruler {{ position:fixed; right:8px; bottom:8px; padding:4px 8px; border-radius:6px; font:12px monospace;
  background:var(--fg); color:var(--bg); opacity:.85; }}
</style>
</head>
<body>
<header><span>Local mock-up of the profile page, not GitHub. Resize the window to see the layouts.</span><button id="theme" type="button"></button></header>
<div class="layout">
  <aside class="side"><div class="avatar"></div><div><b>Rita Patacas</b><span>ritapatacas</span></div></aside>
  <main class="main"><div class="box"><article class="markdown-body">
{body}
  </article></div></main>
</div>
<div id="ruler"></div>
<script>
const layouts = {layouts};
function ruler() {{
  const w = window.innerWidth;
  const found = layouts.find(([lo, hi]) => w >= lo && w <= hi);
  const column = document.querySelector(".markdown-body").clientWidth;
  document.getElementById("ruler").textContent = `window ${{w}}px · column ${{column}}px · ${{found ? found[2] : ""}}`;
}}
addEventListener("resize", ruler); ruler();

// Theme: system, light or dark. The page follows data-theme; the README images choose by
// (prefers-color-scheme), so their media queries are rewritten to always or never match.
const THEMES = ["system", "light", "dark"];
const sources = [...document.querySelectorAll("source[media]")];
sources.forEach(source => source.dataset.media = source.media);
function setTheme(theme) {{
  document.documentElement.dataset.theme = theme;
  const yes = "(min-width: 0px)", no = "(max-width: 0px)";
  for (const source of sources) {{
    let media = source.dataset.media;
    if (theme !== "system") {{
      media = media.replaceAll("(prefers-color-scheme: dark)", theme === "dark" ? yes : no)
                   .replaceAll("(prefers-color-scheme: light)", theme === "light" ? yes : no);
    }}
    source.media = media;
  }}
  document.getElementById("theme").textContent = "Theme: " + theme;
  localStorage.setItem("preview-theme", theme);
}}
document.getElementById("theme").addEventListener("click", () => {{
  const now = document.documentElement.dataset.theme || "system";
  setTheme(THEMES[(THEMES.indexOf(now) + 1) % THEMES.length]);
}});
setTheme(localStorage.getItem("preview-theme") || "system");
</script>
</body>
</html>
"""


def main():
    request = json.dumps({"text": (REPO / "README.md").read_text(), "mode": "gfm",
                          "context": "ritapatacas/ritapatacas"})
    body = subprocess.run(["gh", "api", "markdown", "--input", "-"], input=request,
                          capture_output=True, text=True, check=True).stdout
    names = {(1, "narrow"): "1 column narrow", (1, "wide"): "1 column wide",
             (2, "narrow"): "2 columns narrow", (3, "narrow"): "3 columns narrow",
             (2, "wide"): "2 columns wide"}
    ranges = []
    for window in range(0, 4000):
        key = build.layout(min(max(window, build.WINDOWS[0]), build.WINDOWS[-1]))
        if ranges and ranges[-1][2] == names[key]:
            ranges[-1][1] = window
        else:
            ranges.append([window, window, names[key]])
    page = PAGE.format(base=REPO.as_uri() + "/", body=body, layouts=json.dumps(ranges))
    out = ROOT / "preview.html"
    out.write_text(page)
    print(out)


if __name__ == "__main__":
    main()
