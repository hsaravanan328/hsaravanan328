#!/usr/bin/env python3
"""Builds the SVG cards for the hsaravanan328 GitHub profile README.

Runs in GitHub Actions (see .github/workflows/profile.yml). It reads public data
from the GitHub API with the workflow's token and writes light and dark versions
of each card to assets/. Only the Python standard library is used.

  python scripts/build_profile.py              # live data from GitHub
  python scripts/build_profile.py --static     # header, experience and placeholders only
  python scripts/build_profile.py --sample     # made-up data, for previewing the layout
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("PROFILE_USER", "hsaravanan328")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", "assets")
W = 840

THEMES = {
    "light": dict(bg="#FFFFFF", border="#D0D7DE", ink="#1F2328", muted="#59636E", soft="#F6F8FA",
                  accent="#26336A", accent2="#3B4FA0", ok="#1A7F37",
                  ramp=["#EBEDF0", "#C7CEEA", "#8E9BD6", "#4C5FB5", "#26336A"]),
    "dark": dict(bg="#0D1117", border="#30363D", ink="#E6EDF3", muted="#9198A1", soft="#161B22",
                 accent="#A5B4FF", accent2="#7C8FF0", ok="#3FB950",
                 ramp=["#161B22", "#1E2A5C", "#2F4296", "#5268D6", "#A5B4FF"]),
}

LANG_COLORS = {
    "Python": "#3572A5", "Jupyter Notebook": "#DA5B0B", "TypeScript": "#3178C6", "JavaScript": "#F1E05A",
    "HTML": "#E34C26", "CSS": "#663399", "C++": "#F34B7D", "SQL": "#E38C00", "TSQL": "#E38C00",
    "PLpgSQL": "#336790", "R": "#198CE7", "MATLAB": "#E16737", "Shell": "#89E051", "Java": "#B07219",
    "Go": "#00ADD8", "Dockerfile": "#384D54", "Vue": "#41B883", "C": "#555555", "Rust": "#DEA584",
}
# Add a language here to leave it out of the languages card.
EXCLUDE_LANGS = []

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


def esc(s):
    return escape(str(s), {'"': "&quot;"})


def tw(s, size, bold=False):
    """Rough text width for a sans-serif font."""
    return len(s) * size * (0.58 if bold else 0.54)


def clip(s, size, width, bold=False):
    if tw(s, size, bold) <= width:
        return s
    while s and tw(s + "…", size, bold) > width:
        s = s[:-1]
    return s.rstrip() + "…"


def wrap(s, size, width):
    out, cur = [], ""
    for word in s.split():
        t = (cur + " " + word).strip()
        if tw(t, size) > width and cur:
            out.append(cur)
            cur = word
        else:
            cur = t
    if cur:
        out.append(cur)
    return out


MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"


def svg(h, body, t, label, extra_css="", w=None, frame=True):
    w = w or W
    css = (f".mono{{font-family:{MONO}}}"
           f".up{{animation:u .8s cubic-bezier(.2,.7,.2,1) backwards}}@keyframes u{{from{{opacity:0;transform:translateY(12px)}}}}"
           f".grow{{transform-box:fill-box;transform-origin:left center;animation:g 1.2s cubic-bezier(.2,.7,.2,1) backwards}}@keyframes g{{from{{transform:scaleX(0)}}}}"
           f".ring{{transform-box:fill-box;transform-origin:center;animation:r 2.2s ease-out infinite}}@keyframes r{{0%{{transform:scale(1);opacity:.7}}100%{{transform:scale(3.2);opacity:0}}}}"
           f"@keyframes r2{{0%{{transform:scale(1);opacity:.6}}100%{{transform:scale(1.7);opacity:0}}}}"
           f"text{{font-family:{FONT};fill:{t['ink']}}}.m{{fill:{t['muted']}}}.a{{fill:{t['accent']}}}"
           f".b{{font-weight:600}}.pulse{{animation:p 2.4s ease-in-out infinite}}"
           f"@keyframes p{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}"
           f".in{{animation:i .7s ease-out backwards}}@keyframes i{{from{{opacity:0}}to{{opacity:1}}}}"
           f"@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}{extra_css}")
    fr = f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>' if frame else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(label)}"><title>{esc(label)}</title><style>{css}</style>'
            f"{fr}{body}</svg>")


def T(x, y, s, size=14, cls="", anchor="start", extra=""):
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x}" y="{y}" font-size="{size}"{c} text-anchor="{anchor}" {extra}>{esc(s)}</text>'


def chip(x, y, label, t, size=12):
    w = tw(label, size, True) + 20
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="24" rx="12" fill="{t["soft"]}" stroke="{t["border"]}"/>'
            + T(x + w / 2, y + 16, label, size, "b", "middle")), w


def title(x, y, s):
    return T(x, y, s, 16, "b")


# ---------------- static cards ----------------

PHRASES = ["building learning agents that close skill gaps",
           "shipping data pipelines for production AI",
           "writing tests that keep agents honest"]


def typing(t, x, y, size=15):
    """A prompt line that types and erases a few phrases in turn."""
    n, cycle = len(PHRASES), 4.0
    total = n * cycle
    cw = size * 0.6  # monospace advance
    out, css = [T(x, y, ">", size, "mono a b")], []
    tx = x + cw * 2
    for i, p in enumerate(PHRASES):
        w = len(p) * cw + 4
        a = 100 / n
        k1, k2, k3 = a * .35, a * .80, a * .97
        st = f"steps({len(p)},end)"
        # a cover slides right off the text (typing), then slides back (erasing); the clip hides it outside the text
        css.append(f"@keyframes cv{i}{{0%{{transform:translateX(0);animation-timing-function:{st}}}"
                   f"{k1:.2f}%,{k2:.2f}%{{transform:translateX({w:.1f}px)}}{k2+.01:.2f}%{{animation-timing-function:{st}}}"
                   f"{k3:.2f}%,100%{{transform:translateX(0)}}}}"
                   f"@keyframes cr{i}{{0%{{opacity:1;transform:translateX(0);animation-timing-function:{st}}}"
                   f"{k1:.2f}%,{k2:.2f}%{{opacity:1;transform:translateX({w-4:.1f}px)}}"
                   f"{k3:.2f}%{{opacity:1;transform:translateX(0)}}{k3+.01:.2f}%,100%{{opacity:0;transform:translateX(0)}}}}"
                   f"@keyframes vs{i}{{0%,{k3:.2f}%{{opacity:1}}{k3+.01:.2f}%,100%{{opacity:0}}}}")
        out.append(f'<clipPath id="tc{i}"><rect x="{tx-1}" y="{y-size}" width="{w+2:.1f}" height="{size*1.45:.1f}"/></clipPath>')
        out.append(f'<g style="opacity:0;animation:vs{i} {total}s infinite;animation-delay:{i*cycle}s"><g clip-path="url(#tc{i})">' + T(tx, y, p, size, "mono") +
                   f'<rect x="{tx-1}" y="{y-size}" width="{w+2:.1f}" height="{size*1.45:.1f}" fill="{t["soft"]}" '
                   f'style="animation:cv{i} {total}s infinite;animation-delay:{i*cycle}s"/></g></g>')
        out.append(f'<rect x="{tx}" y="{y-size+1}" width="2" height="{size+3}" fill="{t["accent"]}" '
                   f'style="opacity:0;animation:cr{i} {total}s infinite;animation-delay:{i*cycle}s"/>')
    return "".join(out), "".join(css)


def header(t):
    H = 296
    b = [f'<g class="up">{T(32, 62, "Harini Saravanan", 34, "b")}</g>',
         f'<g class="up" style="animation-delay:.12s">{T(32, 92, "Gen AI Intern at Apexon", 17, "a b")}</g>']
    tl, tcss = typing(t, 32, 130)
    b.append(f'<rect x="24" y="110" width="500" height="30" rx="6" fill="{t["soft"]}" stroke="{t["border"]}"/>')
    b.append(tl)
    intro = ("I build LLM agents and the full stack around them: the data pipelines that feed them, "
             "the APIs and React apps that serve them, and the tests that prove they work. "
             "M.S. Applied Data Analytics from Boston University and two first-author IEEE papers.")
    g = [T(32, 172 + i * 23, ln, 15, "m") for i, ln in enumerate(wrap(intro, 15, 480))]
    b.append(f'<g class="up" style="animation-delay:.3s">{"".join(g)}</g>')
    # open-to-roles panel
    px, py, pw, ph = 548, 32, 260, 232
    p = [f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="{t["soft"]}" stroke="{t["border"]}"/>',
         f'<circle cx="{px+24}" cy="{py+30}" r="5" fill="{t["ok"]}" class="ring"/>',
         f'<circle cx="{px+24}" cy="{py+30}" r="5" fill="{t["ok"]}"/>',
         T(px + 40, py + 35, "Open to new roles", 14, "b"),
         T(px + 24, py + 76, "Full Stack Gen AI Engineer", 15, "a b"),
         T(px + 24, py + 104, "Software Engineer", 15, "a b"),
         f'<line x1="{px+24}" y1="{py+128}" x2="{px+pw-24}" y2="{py+128}" stroke="{t["border"]}"/>',
         T(px + 24, py + 154, "Anywhere in the US", 13.5, "b"),
         f'<rect x="{px+24}" y="{py+170}" width="26" height="26" rx="5" fill="#0A66C2"/>',
         f'<text x="{px+37}" y="{py+189}" font-size="17" text-anchor="middle" style="fill:#fff;font-weight:800">in</text>']
    b.append(f'<g class="up" style="animation-delay:.2s">{"".join(p)}</g>')
    return svg(H, "".join(b), t, "Harini Saravanan, Gen AI Intern at Apexon. Open to Full Stack Gen AI Engineer and Software Engineer roles.", tcss)


def experience(t):
    bullets = [
        "Rebuilt the Learning module in 3 weeks as a LangGraph and Azure OpenAI agent workflow: adaptive, role-based assessments find skill gaps and generate development plans with courses, projects and a timeline.",
        "Rolled it out to a 3,000-employee pilot, and built its test observability dashboard so HR can read pass/fail results in plain language.",
        "Build Python and SQL pipelines with incremental (CDC) loads that deliver clean, validated data to 5+ production AI agents on AWS Bedrock.",
        "Build REST APIs and AI features with AWS Bedrock and the Claude API, with React and TypeScript views for end users.",
        "Write end-to-end tests that check agent outputs against source data before each weekly GitHub Actions release.",
    ]
    b = [title(32, 44, "Current role"),
         f'<line x1="32" y1="62" x2="{W-32}" y2="62" stroke="{t["border"]}"/>',
         T(32, 98, "Gen AI Intern", 20, "b"), T(32, 124, "Apexon  ·  Aug 2026 to present  ·  Remote", 14, "m")]
    b.append(f'<rect x="{W-128}" y="80" width="96" height="26" rx="13" fill="none" stroke="{t["ok"]}"/>')
    b.append(f'<circle cx="{W-112}" cy="93" r="4" fill="{t["ok"]}" class="ring"/>')
    b.append(f'<circle cx="{W-112}" cy="93" r="4" fill="{t["ok"]}"/>')
    b.append(T(W - 74, 98, "Current", 13, "b", "middle", f'style="fill:{t["ok"]}"'))
    y = 166
    for k, bl in enumerate(bullets):
        lines = wrap(bl, 14.5, W - 100)
        g = [f'<circle cx="40" cy="{y-5}" r="3" fill="{t["accent"]}"/>']
        for i, ln in enumerate(lines):
            g.append(T(54, y + i * 22, ln, 14.5))
        b.append(f'<g class="up" style="animation-delay:{.3+k*.12:.2f}s">{"".join(g)}</g>')
        y += len(lines) * 22 + 12
    x = 32
    y += 6
    for tag in ["LangGraph", "Azure OpenAI", "AWS Bedrock", "Claude API", "Python", "SQL", "React", "TypeScript", "GitHub Actions"]:
        w = tw(tag, 12, True) + 20
        if x + w > W - 32:
            x = 32
            y += 32
        c, w = chip(x, y, tag, t)
        b.append(c)
        x += w + 8
    y += 52
    b.append(f'<line x1="32" y1="{y-14}" x2="{W-32}" y2="{y-14}" stroke="{t["border"]}"/>')
    b.append(T(32, y + 8, "Previously", 13, "b m"))
    prev = "AI Engineer, ASQI  ·  AI Project Manager, BU Spark!  ·  Data & AI Intern, SEEK  ·  Research Assistant and TA, Boston University"
    for i, ln in enumerate(wrap(prev, 13, W - 140)):
        b.append(T(112, y + 8 + i * 20, ln, 13, "m"))
    H = y + 8 + len(wrap(prev, 13, W - 140)) * 20 + 14
    return svg(H, "".join(b), t, label= "Current role: Gen AI Intern at Apexon, building a learning agent in a 3,000-employee pilot, data pipelines for production AI agents, APIs and tests.")


def pill_button(t, label, icon):
    """A plain pill button: dark ink on light pages, light on dark pages."""
    dark = t["bg"] != "#FFFFFF"
    fill, ink = ("#F5F5F7", "#1D1D1F") if dark else ("#1D1D1F", "#FFFFFF")
    h = 48
    tw_ = tw(label, 15.5) + 4
    lead = 30 if icon == "linkedin" else 0
    w = int(24 + lead + tw_ + (30 if icon == "arrow" else 0) + 24)
    b = [f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{(h-2)/2}" fill="{fill}"/>']
    x = 24
    if icon == "linkedin":
        b.append(f'<rect x="{x}" y="{h/2-10}" width="20" height="20" rx="4" fill="#0A66C2"/>')
        b.append(f'<text x="{x+10}" y="{h/2+5}" font-size="13.5" text-anchor="middle" style="fill:#fff;font-weight:800">in</text>')
        x += lead
    b.append(f'<text x="{x}" y="{h/2+5.5}" font-size="15.5" style="fill:{ink};font-weight:500;letter-spacing:-.01em">{esc(label)}</text>')
    if icon == "arrow":
        ax = x + tw_ + 12
        b.append(f'<path d="M{ax} {h/2+5} l9 -9 m-6.5 0 h6.5 v6.5" fill="none" stroke="{ink}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    return svg(h, "".join(b), t, label, w=w, frame=False)


def icon(t, kind):
    """A small square icon for the footer links."""
    dark = t["bg"] != "#FFFFFF"
    n = 44
    if kind == "linkedin":
        body = (f'<rect x="1" y="1" width="{n-2}" height="{n-2}" rx="9" fill="#0A66C2"/>'
                f'<text x="{n/2}" y="{n/2+9}" font-size="25" text-anchor="middle" style="fill:#fff;font-weight:800">in</text>')
        label = "LinkedIn"
    else:
        fill, ink = ("#F5F5F7", "#1D1D1F") if dark else ("#1D1D1F", "#FFFFFF")
        body = (f'<rect x="1" y="1" width="{n-2}" height="{n-2}" rx="9" fill="{fill}"/>'
                f'<rect x="11" y="16" width="22" height="16" rx="3" fill="none" stroke="{ink}" stroke-width="2"/>'
                f'<path d="M18 16 v-3 a2 2 0 0 1 2 -2 h4 a2 2 0 0 1 2 2 v3 M11 23 h22" fill="none" stroke="{ink}" stroke-width="2"/>')
        label = "Portfolio"
    return svg(n, body, t, label, w=n, frame=False)


TILE_W = 412


def repo_tile(t, r):
    w, h = TILE_W, 132
    b = [T(22, 38, clip(r["name"], 16, w - 120, True), 16, "b a")]
    nw = min(tw(r["name"], 16, True), w - 120)
    b.append(f'<rect x="{30+nw:.0f}" y="23" width="52" height="20" rx="10" fill="none" stroke="{t["border"]}"/>')
    b.append(T(56 + nw, 37, "Public", 11.5, "m", "middle"))
    desc = r.get("description") or ""
    for i, ln in enumerate(wrap(desc, 13.5, w - 44)[:2]):
        if i == 1 and len(wrap(desc, 13.5, w - 44)) > 2:
            ln = clip(ln + " …", 13.5, w - 44)
        b.append(T(22, 66 + i * 20, ln, 13.5, "m"))
    y = h - 22
    x = 22
    lang = r.get("language")
    if lang:
        b.append(f'<circle cx="{x+6}" cy="{y-4}" r="6" fill="{LANG_COLORS.get(lang, t["muted"])}"/>')
        b.append(T(x + 18, y, lang, 12.5, "m"))
        x += 18 + tw(lang, 12.5) + 18
    stars = r.get("stargazers_count", 0)
    if stars:
        b.append(T(x, y, f"★ {stars}", 12.5, "m"))
        x += tw(f"★ {stars}", 12.5) + 18
    when = r.get("pushed_at") or r.get("updated_at")
    if when:
        d = dt.datetime.fromisoformat(when.replace("Z", "+00:00"))
        b.append(T(w - 22, y, "Updated " + d.strftime("%b %-d, %Y"), 12.5, "m", "end"))
    return svg(h, "".join(b), t, f'{r["name"]}: {desc}', w=w)


def section_title(t, label, note=""):
    h = 58
    b = [title(32, 36, label)]
    if note:
        b.append(T(W - 32, 36, note, 13, "m", "end"))
    return svg(h, "".join(b), t, label)


def pick_repos(repos):
    keep = [r for r in repos if not r.get("fork") and not r.get("private") and not r.get("archived")
            and r["name"].lower() != USER.lower()]
    return sorted(keep, key=lambda r: r.get("pushed_at") or "", reverse=True)[:6]


def write_repos(repos):
    """Write one card per repo and point the README's repo section at them."""
    for f in os.listdir(OUT):
        if f.startswith("repo-") or f.startswith("repos-title"):
            os.remove(os.path.join(OUT, f))
    repos = pick_repos(repos)
    for th, t in THEMES.items():
        write("repos-title", th, section_title(t, "Public repositories", f"{len(repos)} shown, latest first"))
        for r in repos:
            write("repo-" + r["name"], th, repo_tile(t, r))
    readme = os.environ.get("README_PATH", "README.md")
    if not os.path.exists(readme):
        return
    rel = os.path.relpath(OUT, os.path.dirname(os.path.abspath(readme)) or ".")
    def pic(name, alt, width):
        return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{rel}/{name}-dark.svg">'
                f'<img src="{rel}/{name}-light.svg" width="{width}" alt="{esc(alt)}"></picture>')
    parts = ["<p>", pic("repos-title", "Public repositories", "100%"), "</p>", "<p>"]
    for r in repos:
        parts.append(f'<a href="{esc(r["html_url"])}">{pic("repo-" + r["name"], r["name"], "49%")}</a>')
    parts.append("</p>")
    block = "\n".join(parts)
    text = open(readme, encoding="utf-8").read()
    start, end = "<!--REPOS:start-->", "<!--REPOS:end-->"
    if start in text and end in text:
        head, rest = text.split(start, 1)
        _, tail = rest.split(end, 1)
        text = f"{head}{start}\n{block}\n{end}{tail}"
        open(readme, "w", encoding="utf-8").write(text)


def placeholder(t, name, label, h=150):
    b = [title(32, 44, label), T(W / 2, h / 2 + 22, "Updating from GitHub. This fills in after the first workflow run.", 14, "m", "middle")]
    return svg(h, "".join(b), t, label)


# ---------------- live cards ----------------

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def streaks(days):
    cur = best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    # current streak counts back from today, allowing today to be empty
    for d in reversed(days):
        if d["contributionCount"] > 0:
            cur += 1
        elif cur == 0 and d is days[-1]:
            continue
        else:
            break
    return cur, best


def heatmap(t, cal):
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    cell, gap = 11, 3
    x0, y0 = 62, 84
    b = [title(32, 44, f'{cal["totalContributions"]:,} contribution{"s" if cal["totalContributions"] != 1 else ""} in the last year')]
    cur, best = streaks(days)
    b.append(T(W - 32, 44, f"Current streak {cur} day{'s' if cur != 1 else ''}   ·   Longest {best}", 13, "m", "end"))
    last_month = None
    for wi, w in enumerate(weeks):
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last_month and wi < len(weeks) - 2:
            if last_month is not None or first.day <= 7:
                b.append(T(x0 + wi * (cell + gap), y0 - 10, first.strftime("%b"), 11, "m"))
            last_month = first.month
        for d in w["contributionDays"]:
            wd = d.get("weekday", dt.date.fromisoformat(d["date"]).isoweekday() % 7)
            lvl = LEVELS.get(d.get("contributionLevel"), None)
            if lvl is None:
                c = d["contributionCount"]
                lvl = 0 if c == 0 else 1 if c < 3 else 2 if c < 6 else 3 if c < 10 else 4
            x, y = x0 + wi * (cell + gap), y0 + wd * (cell + gap)
            n = d["contributionCount"]
            b.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{t["ramp"][lvl]}" '
                     f'stroke="{t["border"]}" stroke-opacity=".35" class="in" style="animation-delay:{wi*0.012:.2f}s">'
                     f'<title>{n} contribution{"s" if n != 1 else ""} on {d["date"]}</title></rect>')
    last = weeks[-1]["contributionDays"][-1]
    lx_, ly_ = x0 + (len(weeks) - 1) * (cell + gap), y0 + last.get("weekday", 0) * (cell + gap)
    b.append(f'<rect x="{lx_}" y="{ly_}" width="{cell}" height="{cell}" rx="2" fill="none" stroke="{t["accent"]}" stroke-width="1.5" class="ring" style="animation-duration:2.6s"/>')
    gw = len(weeks) * (cell + gap)
    b.append(f'<defs><linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="{t["bg"]}" stop-opacity="0"/>'
             f'<stop offset=".5" stop-color="{t["bg"]}" stop-opacity=".55"/><stop offset="1" stop-color="{t["bg"]}" stop-opacity="0"/></linearGradient>'
             f'<clipPath id="gc"><rect x="{x0}" y="{y0}" width="{gw}" height="{7*(cell+gap)}"/></clipPath></defs>')
    b.append(f'<g clip-path="url(#gc)"><rect x="{x0-120}" y="{y0}" width="120" height="{7*(cell+gap)}" fill="url(#sw)" class="sweep"/></g>')
    for wd, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        b.append(T(32, y0 + wd * (cell + gap) + 9, lab, 11, "m"))
    yb = y0 + 7 * (cell + gap) + 24
    b.append(T(32, yb, "Updated automatically from GitHub", 12, "m"))
    lx = W - 32 - 5 * (cell + gap) - 34
    b.append(T(lx - 8, yb, "Less", 11, "m", "end"))
    for i in range(5):
        b.append(f'<rect x="{lx + i*(cell+gap)}" y="{yb-10}" width="{cell}" height="{cell}" rx="2" fill="{t["ramp"][i]}" stroke="{t["border"]}" stroke-opacity=".35"/>')
    b.append(T(lx + 5 * (cell + gap) + 4, yb, "More", 11, "m"))
    css = (f"@keyframes sw{{0%{{transform:translateX(0)}}60%,100%{{transform:translateX({gw+120}px)}}}}"
           f".sweep{{animation:sw 7s ease-in-out infinite;animation-delay:1.2s}}")
    return svg(yb + 22, "".join(b), t, f'{cal["totalContributions"]} GitHub contributions in the last year', css)


def contributions(t, cc, contributed_total):
    stats = [("Commits", cc["totalCommitContributions"]), ("Pull requests", cc["totalPullRequestContributions"]),
             ("Code reviews", cc["totalPullRequestReviewContributions"]), ("Issues", cc["totalIssueContributions"])]
    b = [title(32, 44, "What I've contributed this year")]
    cw = (W - 64) / 4
    for i, (lab, v) in enumerate(stats):
        x = 32 + i * cw
        b.append(f'<g class="up" style="animation-delay:{i*.12:.2f}s">'
                 f'<rect x="{x + (6 if i else 0):.0f}" y="64" width="{cw - 6:.0f}" height="86" rx="10" fill="{t["soft"]}" stroke="{t["border"]}"/>'
                 + T(x + (6 if i else 0) + 18, 108, f"{v:,}", 28, "b a")
                 + T(x + (6 if i else 0) + 18, 134, lab, 13, "m") + '</g>')
    repos = {}
    for key, kind in [("commitContributionsByRepository", "commits"), ("pullRequestContributionsByRepository", "PRs")]:
        for r in cc.get(key, []):
            if r["repository"].get("isPrivate"):
                continue
            n = r["repository"]["nameWithOwner"]
            e = repos.setdefault(n, {"commits": 0, "PRs": 0, "lang": r["repository"].get("primaryLanguage")})
            e[kind] += r["contributions"]["totalCount"]
    rows = sorted(repos.items(), key=lambda kv: -(kv[1]["commits"] + kv[1]["PRs"] * 3))[:6]
    y = 190
    priv = cc.get("restrictedContributionsCount") or 0
    if priv:
        b.append(T(32, 178, f"Plus {priv:,} contribution{'s' if priv != 1 else ''} in private repositories that I can't show here.", 13, "m"))
        y = 220
    b.append(T(32, y, "Where my work went", 14, "b"))
    if contributed_total:
        b.append(T(W - 32, y, f"Also contributed to {contributed_total} repo{'s' if contributed_total != 1 else ''} owned by others", 12, "m", "end"))
    y += 16
    top = max([v["commits"] + v["PRs"] for _, v in rows] or [1])
    if not rows:
        b.append(T(32, y + 28, "No public contributions recorded yet this year.", 14, "m"))
        y += 40
    for n, v in rows:
        y += 34
        lang = v["lang"] or {}
        col = lang.get("color") or t["muted"]
        b.append(f'<circle cx="38" cy="{y-5}" r="5" fill="{col}"/>')
        b.append(T(52, y, clip(n, 14, 300, True), 14, "b"))
        bw = 220 * (v["commits"] + v["PRs"]) / top
        b.append(f'<rect x="380" y="{y-11}" width="220" height="8" rx="4" fill="{t["soft"]}" stroke="{t["border"]}" stroke-opacity=".6"/>')
        b.append(f'<rect x="380" y="{y-11}" width="{max(bw,6):.0f}" height="8" rx="4" fill="{t["accent"]}" class="grow" style="animation-delay:{.4+len(b)*.002:.2f}s"/>')
        parts = []
        if v["commits"]:
            parts.append(f'{v["commits"]} commit{"s" if v["commits"] != 1 else ""}')
        if v["PRs"]:
            parts.append(f'{v["PRs"]} PR{"s" if v["PRs"] != 1 else ""}')
        b.append(T(W - 32, y, " · ".join(parts), 13, "m", "end"))
    return svg(y + 30, "".join(b), t, "My GitHub contributions this year: " + ", ".join(f"{v} {k.lower()}" for k, v in stats))


def languages(t, langs):
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:8]
    b = [title(32, 44, "Languages across my repositories")]
    x, y, bw = 32, 68, W - 64
    b.append(f'<clipPath id="lc"><rect x="{x}" y="{y}" width="{bw}" height="12" rx="6"/></clipPath><g clip-path="url(#lc)">')
    cx = x
    for name, v in top:
        w = bw * v / total
        b.append(f'<rect x="{cx:.1f}" y="{y}" width="{w + .5:.1f}" height="12" fill="{LANG_COLORS.get(name, t["muted"])}" class="grow" style="animation-delay:{(cx-x)/bw*0.9:.2f}s;animation-duration:.6s"/>')
        cx += w
    if cx < x + bw:
        b.append(f'<rect x="{cx:.1f}" y="{y}" width="{x + bw - cx:.1f}" height="12" fill="{t["border"]}"/>')
    b.append("</g>")
    col_w = (W - 64) / 3
    for i, (name, v) in enumerate(top):
        r, c = divmod(i, 3)
        lx, ly = 32 + c * col_w, 116 + r * 30
        b.append(f'<circle cx="{lx+6}" cy="{ly-5}" r="6" fill="{LANG_COLORS.get(name, t["muted"])}"/>')
        b.append(f'<g class="up" style="animation-delay:{.3+i*.08:.2f}s">' + T(lx + 20, ly, clip(name, 14, col_w - 90, True), 14, "b")
                 + T(lx + col_w - 16, ly, f"{100*v/total:.1f}%", 13, "m", "end") + '</g>')
    if not top:
        b.append(T(32, 116, "No language data yet.", 14, "m"))
    rows = (len(top) + 2) // 3 or 1
    return svg(116 + rows * 30 + 6, "".join(b), t, "Languages: " + ", ".join(f"{n} {100*v/total:.0f}%" for n, v in top))


def describe(e):
    p, repo, typ = e.get("payload", {}), e["repo"]["name"], e["type"]
    if typ == "PushEvent":
        n = p.get("size") or len(p.get("commits", []) or [])
        branch = (p.get("ref") or "").replace("refs/heads/", "")
        what = f"Pushed {n} commit{'s' if n != 1 else ''}" if n else "Pushed"
        return "push", f"{what} to {repo}" + (f" ({branch})" if branch else "")
    if typ == "PullRequestEvent":
        pr = p.get("pullRequest") or p.get("pull_request") or {}
        act = p.get("action", "")
        if act == "closed" and pr.get("merged"):
            act = "merged"
        num = p.get("number") or pr.get("number")
        return "pr", f"{act.capitalize()} pull request #{num} in {repo}" + (f": {pr['title']}" if pr.get("title") else "")
    if typ == "PullRequestReviewEvent":
        return "review", f"Reviewed a pull request in {repo}"
    if typ == "IssuesEvent":
        iss = p.get("issue", {})
        return "issue", f"{p.get('action','').capitalize()} issue #{iss.get('number')} in {repo}" + (f": {iss['title']}" if iss.get("title") else "")
    if typ == "IssueCommentEvent":
        return "comment", f"Commented on #{p.get('issue', {}).get('number')} in {repo}"
    if typ == "CreateEvent":
        rt = p.get("ref_type", "repository")
        if rt == "repository":
            return "create", f"Created repository {repo}"
        return "create", f"Created {rt} {p.get('ref')} in {repo}"
    if typ == "ReleaseEvent":
        return "release", f"Released {p.get('release', {}).get('tag_name', '')} of {repo}"
    if typ == "ForkEvent":
        return "fork", f"Forked {repo}"
    if typ == "WatchEvent":
        return "star", f"Starred {repo}"
    if typ == "PublicEvent":
        return "create", f"Made {repo} public"
    return None


ICON = {"push": "↑", "pr": "↔", "review": "✓", "issue": "!", "comment": "…", "create": "+", "release": "◆", "fork": "↳", "star": "★"}


def activity(t, events):
    items = []
    seen = set()
    for e in events:
        d = describe(e)
        if not d:
            continue
        key = (d[1], e["created_at"][:10])
        if key in seen:
            continue
        seen.add(key)
        items.append((d[0], d[1], e["created_at"]))
        if len(items) == 6:
            break
    b = [title(32, 44, "Recent activity")]
    y = 58
    if not items:
        b.append(T(32, 96, "No public activity in the last 90 days.", 14, "m"))
        y = 110
    for i, (kind, text, when) in enumerate(items):
        y += 44
        b.append(f'<g class="up" style="animation-delay:{i*.12:.2f}s">')
        b.append(f'<circle cx="46" cy="{y-5}" r="14" fill="{t["soft"]}" stroke="{t["border"]}"/>')
        if i == 0:
            b.append(f'<circle cx="46" cy="{y-5}" r="14" fill="none" stroke="{t["accent"]}" class="ring" style="animation-name:r2;animation-duration:2.8s"/>')
        b.append(T(46, y, ICON.get(kind, "•"), 13, "b a", "middle"))
        if i < len(items) - 1:
            b.append(f'<line x1="46" y1="{y+9}" x2="46" y2="{y+25}" stroke="{t["border"]}" stroke-width="2"/>')
        b.append(T(74, y, clip(text, 14, W - 230), 14))
        date = dt.datetime.fromisoformat(when.replace("Z", "+00:00")).strftime("%b %-d")
        b.append(T(W - 32, y, date, 13, "m", "end"))
        b.append('</g>')
    return svg(y + 30, "".join(b), t, "Recent GitHub activity: " + "; ".join(i[1] for i in items))


# ---------------- data ----------------

def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "profile-readme-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


QUERY = """query($login:String!){ user(login:$login){
 contributionsCollection{
  contributionCalendar{ totalContributions weeks{ contributionDays{ date weekday contributionCount contributionLevel } } }
  totalCommitContributions totalPullRequestContributions totalIssueContributions totalPullRequestReviewContributions restrictedContributionsCount
  commitContributionsByRepository(maxRepositories:10){ repository{ nameWithOwner isPrivate primaryLanguage{ name color } } contributions{ totalCount } }
  pullRequestContributionsByRepository(maxRepositories:10){ repository{ nameWithOwner isPrivate primaryLanguage{ name color } } contributions{ totalCount } }
 }
 repositoriesContributedTo(first:1, contributionTypes:[COMMIT,PULL_REQUEST,PULL_REQUEST_REVIEW], includeUserRepositories:false){ totalCount }
}}"""


def live():
    g = api("https://api.github.com/graphql", {"query": QUERY, "variables": {"login": USER}})
    if "errors" in g:
        raise SystemExit(f"GraphQL error: {g['errors']}")
    u = g["data"]["user"]
    langs = {}
    repos = api(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100")
    for r in repos:
        if r.get("fork") or r.get("private"):
            continue
        for k, v in api(r["languages_url"]).items():
            if k not in EXCLUDE_LANGS:
                langs[k] = langs.get(k, 0) + v
    events = api(f"https://api.github.com/users/{USER}/events/public?per_page=50")
    return u["contributionsCollection"], u["repositoriesContributedTo"]["totalCount"], langs, events, repos


def sample():
    random.seed(4)
    today = dt.date(2026, 12, 28)
    start = today - dt.timedelta(days=364 + (today.isoweekday() % 7))
    weeks, w = [], []
    d = start
    while d <= today:
        c = random.choice([0] * 6 + [1, 2, 3, 5, 8])
        w.append({"date": d.isoformat(), "weekday": d.isoweekday() % 7, "contributionCount": c})
        if len(w) == 7:
            weeks.append({"contributionDays": w}); w = []
        d += dt.timedelta(days=1)
    if w:
        weeks.append({"contributionDays": w})
    total = sum(x["contributionCount"] for wk in weeks for x in wk["contributionDays"])
    cc = {"contributionCalendar": {"totalContributions": total, "weeks": weeks},
          "totalCommitContributions": 180, "totalPullRequestContributions": 24, "totalIssueContributions": 6,
          "totalPullRequestReviewContributions": 11,
          "commitContributionsByRepository": [
              {"repository": {"nameWithOwner": f"{USER}/spendwise_app", "primaryLanguage": {"color": "#3572A5"}}, "contributions": {"totalCount": 64}},
              {"repository": {"nameWithOwner": f"{USER}/FDA-Recall", "primaryLanguage": {"color": "#3572A5"}}, "contributions": {"totalCount": 38}},
              {"repository": {"nameWithOwner": "sample-org/sample-repo", "primaryLanguage": {"color": "#3178C6"}}, "contributions": {"totalCount": 21}}],
          "pullRequestContributionsByRepository": [
              {"repository": {"nameWithOwner": "sample-org/sample-repo", "primaryLanguage": {"color": "#3178C6"}}, "contributions": {"totalCount": 9}}]}
    langs = {"Python": 61000, "Jupyter Notebook": 30000, "TypeScript": 9000, "SQL": 4000, "HTML": 2500}
    now = "2026-12-2{}T15:00:00Z"
    events = [
        {"type": "PushEvent", "repo": {"name": f"{USER}/spendwise_app"}, "payload": {"size": 3, "ref": "refs/heads/main"}, "created_at": now.format(8)},
        {"type": "PullRequestEvent", "repo": {"name": "sample-org/sample-repo"}, "payload": {"action": "opened", "number": 42, "pull_request": {"title": "Sample pull request title"}}, "created_at": now.format(7)},
        {"type": "CreateEvent", "repo": {"name": f"{USER}/{USER}"}, "payload": {"ref_type": "repository"}, "created_at": now.format(6)},
        {"type": "IssuesEvent", "repo": {"name": "sample-org/sample-repo"}, "payload": {"action": "opened", "issue": {"number": 17, "title": "Sample issue"}}, "created_at": now.format(5)},
        {"type": "PushEvent", "repo": {"name": f"{USER}/FDA-Recall"}, "payload": {"size": 1, "ref": "refs/heads/main"}, "created_at": now.format(3)},
    ]
    repos = [{"name": "spendwise_app", "description": "Your Spending Assistant", "language": "Python", "stargazers_count": 0,
              "pushed_at": "2026-07-22T12:00:00Z", "html_url": f"https://github.com/{USER}/spendwise_app"},
             {"name": "FDA-Recall", "description": "", "language": None, "stargazers_count": 0,
              "pushed_at": "2025-12-15T12:00:00Z", "html_url": f"https://github.com/{USER}/FDA-Recall"}]
    return cc, 2, langs, events, repos


def write(name, theme, content):
    with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w", encoding="utf-8") as f:
        f.write(content)


def main():
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "--live"
    for th, t in THEMES.items():
        write("header", th, header(t))
        write("experience", th, experience(t))
        write("icon-linkedin", th, icon(t, "linkedin"))
        write("icon-portfolio", th, icon(t, "portfolio"))
    if mode == "--static":
        for th, t in THEMES.items():
            write("heatmap", th, placeholder(t, "heatmap", "Contributions in the last year", 180))
            write("contributions", th, placeholder(t, "contributions", "What I've contributed this year"))
            write("languages", th, placeholder(t, "languages", "Languages across my repositories"))
            write("activity", th, placeholder(t, "activity", "Recent activity"))
        # the two public repos seen on the profile page; the first workflow run replaces these with live data
        write_repos([{"name": "spendwise_app", "description": "Your Spending Assistant", "html_url": f"https://github.com/{USER}/spendwise_app"},
                     {"name": "FDA-Recall", "description": "", "html_url": f"https://github.com/{USER}/FDA-Recall"}])
        return
    cc, contributed, langs, events, repos = sample() if mode == "--sample" else live()
    write_repos(repos)
    for th, t in THEMES.items():
        write("heatmap", th, heatmap(t, cc["contributionCalendar"]))
        write("contributions", th, contributions(t, cc, contributed))
        write("languages", th, languages(t, langs))
        write("activity", th, activity(t, events))


if __name__ == "__main__":
    main()
