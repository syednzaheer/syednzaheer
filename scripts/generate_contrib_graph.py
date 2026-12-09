#!/usr/bin/env python3
"""Generate assets/contrib-graph.svg: a GitHub-style contribution calendar
drawn in the same palette as assets/system-card.svg.

Data source, in order:
  1. GitHub GraphQL API   (needs GH_TOKEN; set GH_PAT to a personal access token
                           with read:user if you want private contributions included)
  2. Public contributions page (no token; public contributions only)

Set THEME=mint to use the mint palette instead of GitHub greens.
Standard library only.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import date

USER = os.environ.get("GH_USER", "syednzaheer")
OUT = os.environ.get("OUT", "assets/contrib-graph.svg")
TOKEN = os.environ.get("GH_PAT") or os.environ.get("GH_TOKEN")

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}"""


def fetch_graphql():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}",
                 "Content-Type": "application/json",
                 "User-Agent": "contrib-graph"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    cal = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = []
    for w in cal["weeks"]:
        col = {}
        for d in w["contributionDays"]:
            dt = date.fromisoformat(d["date"])
            row = (dt.weekday() + 1) % 7  # Sunday = 0, like GitHub
            col[row] = (dt, d["contributionCount"], LEVELS[d["contributionLevel"]])
        weeks.append(col)
    return weeks, cal["totalContributions"]


def fetch_html():
    req = urllib.request.Request(
        f"https://github.com/users/{USER}/contributions",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    tips = {}
    for m in re.finditer(
            r'<tool-tip[^>]*for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', html):
        n = re.match(r"\s*(\d+)", m.group(2))
        tips[m.group(1)] = int(n.group(1)) if n else 0
    cols = {}
    for tag in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        dm = re.search(r'data-date="([\d-]+)"', tag)
        lm = re.search(r'data-level="(\d)"', tag)
        im = re.search(r'id="(contribution-day-component-(\d+)-(\d+))"', tag)
        if not (dm and lm and im):
            continue
        row, col = int(im.group(2)), int(im.group(3))
        cols.setdefault(col, {})[row] = (
            date.fromisoformat(dm.group(1)), tips.get(im.group(1), 0), int(lm.group(1)))
    weeks = [cols[k] for k in sorted(cols)]
    total = sum(c for w in weeks for (_, c, _) in w.values())
    return weeks, total


# ---- rendering -------------------------------------------------------------
FONT = ("ui-monospace,'SF Mono','Cascadia Code',Consolas,"
        "'DejaVu Sans Mono','Liberation Mono',monospace")
THEMES = {
    # classic GitHub greens, like the reference graph (default)
    "green": ["#252B33", "#0E4429", "#006D32", "#26A641", "#39D353"],
    # mint, to match assets/system-card.svg
    "mint": ["#252B33", "#2A4A47", "#3F7F72", "#74B8A6", "#A6D6C8"],
}
COLORS = THEMES.get(os.environ.get("THEME", "green"), THEMES["green"])
W, PAD = 880, 28
CELL, GAP = 12, 3
PITCH = CELL + GAP
MUTED = "#8B93A7"


def render(weeks, total):
    x0, y0 = PAD + 28, 92
    h = y0 + 7 * PITCH + 62
    o = [
        f'<svg width="{W}" height="{h}" viewBox="0 0 {W} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'font-family="{FONT}" role="img" '
        f'aria-label="{USER} contribution graph: {total} contributions in the last year">',
        f'<title>{USER} contributions in the last year: {total}</title>',
        '<defs>'
        '<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#A6D6C8"/><stop offset="100%" stop-color="#303947"/></linearGradient>'
        f'<clipPath id="card"><rect x="1" y="1" width="{W-2}" height="{h-2}" rx="14"/></clipPath>'
        '</defs>',
        f'<rect x="1" y="1" width="{W-2}" height="{h-2}" rx="14" fill="#171A20"/>',
        # header bar, like the reference
        f'<rect x="1" y="1" width="{W-2}" height="46" fill="#1D2129" clip-path="url(#card)"/>',
        f'<line x1="1" y1="47" x2="{W-1}" y2="47" stroke="#303947" stroke-width="1"/>',
        f'<text x="{PAD}" y="30" fill="#F1F0EA" font-size="14" font-weight="700">{USER}\u2019s Contributions</text>',
        f'<text x="{W-PAD}" y="30" fill="{MUTED}" font-size="12" text-anchor="end">'
        f'{total} contributions in the last year</text>',
        f'<rect x="1" y="1" width="{W-2}" height="{h-2}" rx="14" fill="none" stroke="url(#edge)" stroke-width="1.4"/>',
    ]

    # month labels: one over the first week of each new month; if the very first
    # (partial) month would crowd the next label, drop it, like GitHub does
    labels = []
    last_month = None
    for i, w in enumerate(weeks):
        first = min(d for (d, _, _) in w.values())
        if first.month != last_month:
            labels.append((i, first.strftime("%b")))
            last_month = first.month
    if len(labels) > 1 and labels[1][0] - labels[0][0] < 3:
        labels.pop(0)
    for i, name in labels:
        o.append(f'<text x="{x0 + i*PITCH}" y="{y0-10}" fill="{MUTED}" font-size="11">{name}</text>')

    # weekday labels (M / W / F, like the reference)
    for row, label in ((1, "M"), (3, "W"), (5, "F")):
        o.append(f'<text x="{PAD+4}" y="{y0 + row*PITCH + CELL - 2}" fill="{MUTED}" font-size="11">{label}</text>')

    # cells
    for i, w in enumerate(weeks):
        for row, (_, _, lvl) in sorted(w.items()):
            o.append(f'<rect x="{x0 + i*PITCH}" y="{y0 + row*PITCH}" width="{CELL}" '
                     f'height="{CELL}" rx="2" fill="{COLORS[lvl]}"/>')

    # footer: "?" icon + summary on the left, Less / More legend on the right
    fy = y0 + 7 * PITCH + 24
    o.append(f'<circle cx="{PAD+7}" cy="{fy+6}" r="7" fill="none" stroke="{MUTED}" stroke-width="1.2"/>')
    o.append(f'<text x="{PAD+7}" y="{fy+10}" fill="{MUTED}" font-size="10" font-weight="700" text-anchor="middle">?</text>')
    o.append(f'<text x="{PAD+22}" y="{fy+10}" fill="{MUTED}" font-size="11">'
             f'Summary of commits, pull requests and issues opened.</text>')
    lx = W - PAD - 176
    o.append(f'<text x="{lx}" y="{fy+10}" fill="{MUTED}" font-size="11">Less</text>')
    for k in range(5):
        o.append(f'<rect x="{lx+38+k*PITCH}" y="{fy}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[k]}"/>')
    o.append(f'<text x="{lx+38+5*PITCH+6}" y="{fy+10}" fill="{MUTED}" font-size="11">More</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main():
    weeks = total = None
    if TOKEN:
        try:
            weeks, total = fetch_graphql()
            print("source: GraphQL")
        except Exception as e:  # fall back to the public page
            print(f"GraphQL failed ({e}); falling back to public page", file=sys.stderr)
    if weeks is None:
        weeks, total = fetch_html()
        print("source: public contributions page")
    if not weeks:
        sys.exit("no contribution data returned; leaving the existing SVG untouched")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(weeks, total))
    print(f"wrote {OUT}: {len(weeks)} weeks, {total} contributions")


if __name__ == "__main__":
    main()
