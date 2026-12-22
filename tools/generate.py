"""Draws the cards that change over time, from GitHub's own API: stats and contribution snake.

Needs only Python's standard library. The "Update cards" workflow runs it; to try it yourself:

    GITHUB_TOKEN=... python tools/generate.py mrrajamiaraj output/
"""

import json
import os
import sys
import urllib.request
from collections import Counter
from pathlib import Path

GLYPHS = json.loads(Path(__file__).with_name("glyphs.json").read_text())
FONT_LICENCE = "Lettering: Bricolage Grotesque, SIL Open Font License 1.1"

THEMES = {
    "dark": {
        "card": "#0B1226", "edge": "#1E2B52", "ink": "#F4F7FF", "muted": "#9AA8CC",
        "levels": ["#17213F", "#1D4F8F", "#2F7FE0", "#3FBFE8", "#A99BFF"],
        "snake": "#F4F7FF",
        "bars": ["#4C8DFF", "#3FD6F2", "#A99BFF", "#7FA0D8", "#5E6FA8", "#3A4877"],
    },
    "light": {
        "card": "#F7F9FF", "edge": "#D3DDF5", "ink": "#0B1330", "muted": "#4D5B82",
        "levels": ["#DFE7FA", "#A9C5F8", "#5B93EE", "#1F7FB8", "#6A55D8"],
        "snake": "#0B1330",
        "bars": ["#1F5FE0", "#0A87A8", "#6A55D8", "#6C8ACB", "#93A5D1", "#BECAE8"],
    },
}

# Markup, styling and one-line config files would drown out the languages the code is written in.
NOT_COUNTED = {"HTML", "CSS", "SCSS", "Dockerfile", "Procfile", "Batchfile", "Makefile"}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel weekday } }
      }
    }
    pullRequests(states: MERGED) { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}
"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": f"{login}-profile-cards"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errors") or not (reply.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub did not return the data: {reply.get('errors') or reply}")
    return reply["data"]["user"]


def text_width(text, size, face="text"):
    return sum(GLYPHS[face][c][0] for c in text) * size / 1000


def text(value, x, y, size, colour, face="text", anchor="start"):
    if anchor != "start":
        x -= text_width(value, size, face) / (2 if anchor == "middle" else 1)
    parts, pen = [], 0
    for char in value:
        advance, path = GLYPHS[face][char]
        if path:
            parts.append(f'<path transform="translate({pen})" d="{path}"/>')
        pen += advance
    return f'<g fill="{colour}" transform="translate({x:.1f} {y}) scale({size / 1000:g})">{"".join(parts)}</g>'


def card(width, height, title, desc, body, theme, css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
        f'height="{height}" role="img" aria-labelledby="t d"><title id="t">{title}</title>'
        f'<desc id="d">{desc}</desc><!-- {FONT_LICENCE} --><style>{css}{STILL}</style>'
        f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="16" '
        f'fill="{theme["card"]}" stroke="{theme["edge"]}" stroke-width="1.5"/>{body}</svg>\n'
    )


def language_shares(user, top=5):
    sizes = Counter()
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            if edge["node"]["name"] not in NOT_COUNTED:
                sizes[edge["node"]["name"]] += edge["size"]
    total = sum(sizes.values())
    if not total:
        return []
    shares = [(name, size / total) for name, size in sizes.most_common(top)]
    rest = 1 - sum(share for _, share in shares)
    return shares + ([("Other", rest)] if rest > 0.0005 else [])


def draw_stats(user, theme):
    repos = user["repositories"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    figures = [
        (user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "contributions in a year"),
        (user["pullRequests"]["totalCount"], "pull requests merged"),
        (repos["totalCount"], "public repositories"),
    ]
    if stars:
        figures.append((stars, "stars received"))

    width, height, pad = 1200, 236, 48
    body, step = [], (width - 2 * pad) / len(figures)
    for i, (value, label) in enumerate(figures):
        x = pad + i * step
        body.append(text(f"{value:,}", x, 84, 50, theme["ink"], "display"))
        body.append(text(label, x, 114, 21, theme["muted"]))

    shares = language_shares(user)
    x, bar = pad, width - 2 * pad
    body.append(f'<clipPath id="b"><rect x="{pad}" y="146" width="{bar}" height="14" rx="7"/></clipPath><g clip-path="url(#b)">')
    for (name, share), colour in zip(shares, theme["bars"]):
        body.append(f'<rect x="{x:.1f}" y="146" width="{bar * share + 0.5:.1f}" height="14" fill="{colour}"/>')
        x += bar * share
    body.append("</g>")
    x = pad
    for (name, share), colour in zip(shares, theme["bars"]):
        label = f"{name} {share:.0%}" if share >= 0.01 else f"{name} <1%"
        body.append(f'<rect x="{x:.1f}" y="188" width="13" height="13" rx="3.5" fill="{colour}"/>')
        body.append(text(label, x + 21, 201, 20, theme["ink"]))
        x += 21 + text_width(label, 20) + 30

    spoken = ", ".join(f"{value:,} {label}" for value, label in figures)
    languages = ", ".join(f"{name} {share:.0%}" for name, share in shares)
    return card(width, height, "GitHub activity",
                f"{spoken}. Code in public repositories by size: {languages}.", "".join(body), theme)


def draw_snake(user, theme):
    """A snake visits every day of the last year in order and eats the active ones."""
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"]
    cell, gap, left, top = 15, 5.2, 0, 62
    pitch = cell + gap
    width, height = 1200, 238
    left = (width - len(weeks) * pitch + gap) / 2

    days = {(w, d["weekday"]): d for w, week in enumerate(weeks) for d in week["contributionDays"]}
    # Down one column, up the next, so the snake never jumps.
    route = [(w, r if w % 2 == 0 else 6 - r) for w in range(len(weeks)) for r in range(7)]
    length, seconds = 7, 44
    steps = len(route) + length

    css, body = [], []
    body.append(text(f"{calendar['totalContributions']:,} contributions in the last year", left, 38, 21, theme["ink"]))
    month = None
    for w, week in enumerate(weeks):
        name = week["contributionDays"][0]["date"][5:7]
        if name != month and w < len(weeks) - 2:
            if month is not None or week["contributionDays"][0]["date"][8:] <= "07":
                label = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(name) - 1]
                body.append(text(label, left + w * pitch, top + 7 * pitch + 15, 16, theme["muted"]))
            month = name

    for step, (w, r) in enumerate(route):
        day = days.get((w, r))
        if day is None:
            continue
        x, y = left + w * pitch, top + r * pitch
        level = LEVELS[day["contributionLevel"]]
        rect = f'x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="4"'
        body.append(f'<rect {rect} fill="{theme["levels"][0]}"/>')
        if level:
            eaten = 94 * step / steps
            css.append(f"@keyframes e{step}{{0%,{eaten:.2f}%{{opacity:1}}{eaten + 0.25:.2f}%,97%{{opacity:0}}100%{{opacity:1}}}}")
            body.append(f'<rect {rect} fill="{theme["levels"][level]}" style="animation:e{step} {seconds}s linear infinite"/>')

    # One set of keyframes moves the head; the other segments replay it slightly later.
    frames = []
    for step, (w, r) in enumerate(route):
        corner = step == 0 or step == len(route) - 1 or r in (0, 6)
        if corner:
            frames.append(f"{94 * step / steps:.2f}%{{transform:translate({w * pitch:.1f}px,{r * pitch:.1f}px)}}")
    end_w, end_r = route[-1]
    exit_x = (end_w + length + 3) * pitch
    frames.append(f"{94 * (len(route) + length) / steps:.2f}%,100%{{transform:translate({exit_x:.1f}px,{end_r * pitch:.1f}px)}}")
    css.append("@keyframes s{" + "".join(frames) + "}")
    for i in reversed(range(length)):
        size = cell - i * 1.1
        inset = (cell - size) / 2
        delay = seconds * 0.94 * i / steps * 0.8
        body.append(
            f'<rect x="{left + inset:.1f}" y="{top + inset:.1f}" width="{size:.1f}" height="{size:.1f}" rx="5" '
            f'fill="{theme["snake"]}" opacity="{1 - i * 0.09:.2f}" '
            f'style="transform:translate(-60px,0);animation:s {seconds}s linear {delay:.2f}s infinite"/>')

    clip = f'<clipPath id="k"><rect width="{width}" height="{height}" rx="16"/></clipPath>'
    return card(width, height, "Contribution snake",
                f"{calendar['totalContributions']:,} contributions in the last year, shown as a calendar. "
                "A snake moves through it and eats the active days.",
                f'{clip}<g clip-path="url(#k)">{"".join(body)}</g>', theme, "".join(css))


def main():
    login, out = sys.argv[1], Path(sys.argv[2])
    user = fetch(login, os.environ["GITHUB_TOKEN"])
    out.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (out / f"stats-{name}.svg").write_text(draw_stats(user, theme), encoding="utf-8")
        (out / f"snake-{name}.svg").write_text(draw_snake(user, theme), encoding="utf-8")


if __name__ == "__main__":
    main()
