"""Draws the profile README's panels as SVG files, with live numbers from the GitHub API.

    GITHUB_TOKEN=... python scripts/build_profile.py

Edit the text and technology lists below, then run it again. A daily GitHub Action
(.github/workflows/stats.yml) reruns it so the numbers stay current. Standard library only.
If GitHub cannot be reached it stops before writing, so the last good images stay.
"""

import base64
import json
import os
import random
import textwrap
import urllib.request
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

LOGIN = "HIMANSHUBISHT7"
NAME = "Himanshu"
ROLE = "AI/LLM Engineer | Generative AI Developer"
TAGLINE = ["I build intelligent, real-world AI systems", "with LLMs, RAG and Agentic AI."]
BADGES = [("chip", "LLMs"), ("layers", "RAG"), ("robot", "AI Agents"), ("code", "Python"), ("cloud", "MLOps")]
ABOUT = ("I build practical Generative AI solutions: enterprise chatbots, RAG applications and "
         "document intelligence and automation. Currently an AI/LLM Engineer Intern at PlanCover.")
GOALS = ["Solve real business problems", "Turn ideas into working AI products", "Continuously learn and share"]
# (name, logo, logo colour). Add only what you actually use.
STACK = [
    ("Languages", [("Python", "python", "#4b8bbe"), ("TypeScript", "typescript", "#3178c6"),
                   ("JavaScript", "javascript", "#f7df1e"), ("Java", "openjdk", "#f89820"), ("C", "c", "#a8b9cc")]),
    ("GenAI / LLM", [("GPT", "openai", "#ffffff"), ("Gemini", "googlegemini", "#8e75b2"), ("RAG", "layers", "#39ff14")]),
    ("Frameworks", [("FastAPI", "fastapi", "#05b3a0"), ("Next.js", "nextdotjs", "#ffffff"), ("React", "react", "#61dafb"),
                    ("Flask", "flask", "#ffffff"), ("Streamlit", "streamlit", "#ff4b4b")]),
    ("Data", [("PostgreSQL", "postgresql", "#6c9bd1"), ("pandas", "pandas", "#e70488"), ("scikit-learn", "scikitlearn", "#f7931e")]),
    ("Tools & Infra", [("Docker", "docker", "#2496ed"), ("Git", "git", "#f05032"), ("GitHub Actions", "githubactions", "#4aa0ff")]),
]
# (icon, headline, caption). Only things you can show proof of.
ACHIEVEMENTS = [("code", "600+", "LeetCode problems solved"), ("globe", "4", "Live browser demos"),
                ("layers", "DevPulse", "Full stack, with tests"), ("briefcase", "AI/LLM", "Intern at PlanCover")]
# Restro-Maker's code was written by Replit Agent, so it is left out of "most used languages".
EXCLUDE_REPOS = {"Restro-Maker"}
NOT_PROGRAMMING = {"HTML", "CSS", "Jupyter Notebook", "Mako"}

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BG, GREEN, TEXT, DIM = "#010701", "#39ff14", "#eef7ee", "#9fb8a0"
MONO = "ui-monospace,'Cascadia Code',Consolas,'DejaVu Sans Mono',Menlo,monospace"
CHAR = 0.6  # width of one monospace character, as a share of the font size
# Small line icons drawn on a 24x24 grid
LINES = {
    "trophy": "M8 4h8v6a4 4 0 01-8 0zM8 6H5a3 3 0 003 4M16 6h3a3 3 0 01-3 4M12 14v5M8 20h8",
    "globe": "M12 3a9 9 0 100 18 9 9 0 000-18zM3 12h18M12 3c3.5 4 3.5 14 0 18M12 3c-3.5 4-3.5 14 0 18",
    "briefcase": "M4 8h16v11H4zM9 8V5h6v3M4 13h16",
    "chip": "M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4",
    "layers": "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5M3 17l9 5 9-5",
    "robot": "M5 9h14v10H5zM12 5v4M11 4h2M9 13v1M15 13v1M9 17h6M2 12v4M22 12v4",
    "code": "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16",
    "cloud": "M7 18a4 4 0 010-8 6 6 0 0111.5 1.5A3.5 3.5 0 0118 18z",
    "user": "M12 12a4 4 0 100-8 4 4 0 000 8zM4 21c0-4 4-6 8-6s8 2 8 6",
    "tools": "M4 4l6 6M20 4l-6 6-10 10M14 14l6 6M4 4l3 0 0 3",
    "chart": "M4 4v16h16M7 15l4-5 3 3 5-7M15 6h4v4",
    "star": "M12 3l2.8 5.8 6.2.9-4.5 4.4 1.1 6.2L12 17.4 6.4 20.3l1.1-6.2L3 9.7l6.2-.9z",
    "commit": "M12 15a3 3 0 100-6 3 3 0 000 6zM3 12h6M15 12h6",
    "people": "M9 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7zM2 20c0-4 3-6 7-6s7 2 7 6M16 4a3.5 3.5 0 010 7M18 14c2.500.500 4 2.500 4 6",
    "heart": "M12 20S3 14.5 3 8.8A4.8 4.8 0 0112 6a4.8 4.8 0 019 2.8C21 14.5 12 20 12 20z",
}
LOGOS = json.loads((ASSETS / "icons.json").read_text(encoding="utf-8"))


def text(x, y, content, size=13, fill=TEXT, bold=False, anchor="start", extra=""):
    weight = ' font-weight="700"' if bold else ""
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{weight}{extra}>'
            f"{escape(content, quote=False)}</text>")


def icon(name, x, y, size, colour):
    scale = size / 24
    if name in LINES:
        return (f'<path transform="translate({x:.1f} {y:.1f}) scale({scale:.3f})" d="{LINES[name]}" fill="none" '
                f'stroke="{colour}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({scale:.3f})" d="{LOGOS[name]}" fill="{colour}"/>'


def box(x, y, width, height, radius=10, stroke=GREEN, fill=BG, opacity=1.0):
    return (f'<rect x="{x:.0f}" y="{y:.0f}" width="{width:.0f}" height="{height:.0f}" rx="{radius}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5" stroke-opacity="{opacity}"/>')


def panel(x, y, width, height, glyph, title):
    """A bordered card whose title sits in a slanted tab."""
    tab = 56 + len(title) * 17 * CHAR
    return (box(x, y, width, height, 12) + icon(glyph, x + 16, y + 10, 20, GREEN)
            + text(x + 44, y + 26, title, 17, bold=True)
            + f'<path d="M{x + 1} {y + 38}H{x + tab:.0f}L{x + tab + 24:.0f} {y + 1}" fill="none" stroke="{GREEN}" stroke-width="1.5"/>')


def document(width, height, body, label):
    style = (f"text{{font-family:{MONO}}}.cursor{{animation:blink 1.1s steps(1) infinite}}"
             "@keyframes blink{50%{opacity:0}}@media(prefers-reduced-motion:reduce){.cursor{animation:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:.0f}" viewBox="0 0 {width} {height:.0f}" '
            f'role="img" aria-label="{escape(label)}"><style>{style}</style>'
            f'<rect width="{width}" height="{height:.0f}" rx="14" fill="{BG}"/>{body}</svg>\n')


def rain(width, height):
    """Faint columns of digits. Seeded, so the file only changes when the text does."""
    rng = random.Random(7)
    columns = []
    for x in range(8, width, 15):
        y = rng.randint(-60, 20)
        for _ in range(rng.randint(6, 18)):
            y += 13
            if 0 < y < height:
                columns.append(f'<tspan x="{x}" y="{y}" fill-opacity="{rng.choice((0.05, 0.08, 0.12, 0.18))}">{rng.choice("01{}/=+*ABKXZ")}</tspan>')
    return f'<text font-size="11" fill="{GREEN}">{"".join(columns)}</text>'


def header(mobile):
    art = base64.b64encode((ASSETS / "art" / "character.png").read_bytes()).decode()
    width = 420 if mobile else 850
    pill = f"> {NAME.lower()}.exe"
    body = [box(14, 14, len(pill) * 13 * CHAR + 24, 28, 8), text(26, 33, pill, 13, GREEN, bold=True)]
    for i, mark in enumerate(("M5 16h12", "M5 5h12v12H5z", "M5 5l12 12M17 5L5 17")):
        x = width - 110 + i * 33
        body += [box(x, 15, 26, 26, 6), f'<path transform="translate({x + 2} 17)" d="{mark}" fill="none" stroke="{GREEN}" stroke-width="2"/>']

    art_x, art_y, art_w = (20, 52, 380) if mobile else (8, 50, 366)
    art_h = art_w * 387 / 645
    body.append(
        '<linearGradient id="fade"><stop offset="0" stop-color="#000"/><stop offset=".07" stop-color="#fff"/>'
        '<stop offset=".95" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
        f'<mask id="edges" maskUnits="userSpaceOnUse" x="{art_x}" y="{art_y}" width="{art_w}" height="{art_h:.0f}">'
        f'<rect x="{art_x}" y="{art_y}" width="{art_w}" height="{art_h:.0f}" fill="url(#fade)"/></mask>'
        f'<image x="{art_x}" y="{art_y}" width="{art_w}" height="{art_h:.0f}" mask="url(#edges)" href="data:image/png;base64,{art}"/>')

    greeting = (f'Hi, I\'m <tspan fill="{GREEN}">{NAME}</tspan> 👋')
    if mobile:
        top = art_y + art_h + 44
        body.append(f'<text x="210" y="{top:.0f}" font-size="30" font-weight="700" fill="{TEXT}" text-anchor="middle">{greeting}</text>')
        first, second = ROLE.split(" | ")
        body += [text(210, top + 32, first, 17, bold=True, anchor="middle"),
                 text(210, top + 55, second, 17, bold=True, anchor="middle")]
        lines, left, line_y = textwrap.wrap(" ".join(TAGLINE), 40), 48, top + 92
    else:
        body.append(f'<text x="392" y="110" font-size="36" font-weight="700" fill="{TEXT}">{greeting}</text>')
        body.append(text(392, 148, ROLE, 17, bold=True))
        lines, left, line_y = TAGLINE, 412, 188
    body.append(text(left - 20, line_y, ">", 15, GREEN, bold=True))
    for i, line in enumerate(lines):
        body.append(text(left, line_y + i * 23, line, 15))
    cursor_x = left + len(lines[-1]) * 15 * CHAR + 8
    body.append(f'<rect class="cursor" x="{cursor_x:.0f}" y="{line_y + (len(lines) - 1) * 23 - 13:.0f}" width="9" height="17" fill="{GREEN}"/>')

    per_row, badge_w, gap = (3, 126, 10) if mobile else (5, 152, 14)
    badge_y = line_y + len(lines) * 23 + 8 if mobile else art_y + art_h + 8
    for i, (glyph, label) in enumerate(BADGES):
        row, column = divmod(i, per_row)
        count = min(per_row, len(BADGES) - row * per_row)
        x = (width - count * badge_w - (count - 1) * gap) / 2 + column * (badge_w + gap)
        y = badge_y + row * 54
        content = 22 + 8 + len(label) * 14 * CHAR
        start = x + (badge_w - content) / 2
        body += [box(x, y, badge_w, 44), icon(glyph, start, y + 11, 22, GREEN), text(start + 30, y + 27, label, 14)]
    height = badge_y + ((len(BADGES) - 1) // per_row + 1) * 54 + 6
    alt = f"Hi, I'm {NAME}. {ROLE}. {' '.join(TAGLINE)} {', '.join(label for _, label in BADGES)}."
    return document(width, height, rain(width, int(height - 60)) + "".join(body), alt)


def about_lines(x, y, width):
    """About Me text; returns the drawing and the y below it."""
    columns = int((width - 32) / (13 * CHAR))
    out = []
    for line in textwrap.wrap(ABOUT, columns):
        out.append(text(x + 16, y, line))
        y += 20
    y += 12
    for goal in GOALS:
        out.append(text(x + 16, y, ">", 13, GREEN, bold=True))
        for line in textwrap.wrap(goal, columns - 2):
            out.append(text(x + 32, y, line))
            y += 20
    return "".join(out), y


def stack_rows(x, y, width, label_width):
    """Technology rows that wrap to the card's width; returns the drawing and the y below it."""
    out = []
    for i, (group, items) in enumerate(STACK):
        if i:
            out.append(f'<path d="M{x + 14} {y - 17}H{x + width - 14}" stroke="{GREEN}" stroke-opacity="0.22"/>')
        out.append(text(x + 16, y + 4, group, 12, GREEN, bold=True))
        left = x + 16 + label_width
        cursor = left
        for name, logo, colour in items:
            wide = 21 + len(name) * 12 * CHAR
            if cursor + wide > x + width - 10:
                cursor, y = left, y + 24
            out += [icon(logo, cursor, y - 8, 16, colour), text(cursor + 21, y + 4, name, 12)]
            cursor += wide + 8
        y += 34
    return "".join(out), y


def about_stack(mobile):
    if mobile:
        about, about_end = about_lines(8, 66, 404)
        stack_top = about_end + 4
        rows, stack_end = stack_rows(8, stack_top + 60, 404, 112)
        body = (panel(8, 8, 404, about_end - 8, "user", "About Me") + about
                + panel(8, stack_top, 404, stack_end - stack_top - 8, "tools", "Tech Stack") + rows)
        width, height = 420, stack_end + 2
    else:
        about, about_end = about_lines(8, 70, 316)
        rows, stack_end = stack_rows(336, 70, 506, 104)
        height = max(about_end, stack_end - 8) + 8
        body = (panel(8, 8, 316, height - 16, "user", "About Me") + about
                + panel(336, 8, 506, height - 16, "tools", "Tech Stack") + rows)
        width = 850
    stack = "; ".join(f"{group}: {', '.join(n for n, _, _ in items)}" for group, items in STACK)
    return document(width, height, body, f"About me: {ABOUT} Tech stack: {stack}.")


def achievements(mobile):
    body = []
    for i, (glyph, value, label) in enumerate(ACHIEVEMENTS):
        row, column = divmod(i, 2 if mobile else 4)
        step, card = (192, 184) if mobile else (203, 193)
        body.append(stat_card(22 + column * step, 58 + row * 104, card, glyph, value, label))
    width, height = (420, 276) if mobile else (850, 172)
    alt = "Achievements: " + "; ".join(f"{value} {label}" for _, value, label in ACHIEVEMENTS) + "."
    return document(width, height, panel(8, 8, width - 16, height - 16, "trophy", "Achievements") + "".join(body), alt)


def languages(repos):
    """Top three programming languages by code size across my own repos, plus Other."""
    sizes = {}
    for repo in repos:
        if repo["isFork"] or repo["name"] in EXCLUDE_REPOS:
            continue
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in NOT_PROGRAMMING:
                sizes[name] = sizes.get(name, 0) + edge["size"]
    total = sum(sizes.values())
    if not total:
        return []
    top = sorted(sizes.items(), key=lambda item: -item[1])[:3]
    shares = [(name, round(size * 100 / total)) for name, size in top]
    if len(sizes) > 3:
        shares.append(("Other", 100 - sum(share for _, share in shares)))
    return shares


def fetch_stats():
    query = """query($login: String!) { user(login: $login) {
      followers { totalCount } following { totalCount }
      contributionsCollection { contributionCalendar { totalContributions } }
      repositories(privacy: PUBLIC, ownerAffiliations: OWNER, first: 100) {
        totalCount nodes { name isFork languages(first: 20) { edges { size node { name } } } } } } }"""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errors"):
        raise SystemExit(f"GitHub API error: {reply['errors'][0].get('message')}")
    user = reply["data"]["user"]
    cards = [("star", user["repositories"]["totalCount"], "Repositories"),
             ("commit", user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "Contributions/yr"),
             ("people", user["followers"]["totalCount"], "Followers"),
             ("heart", user["following"]["totalCount"], "Following")]
    return cards, languages(user["repositories"]["nodes"])


def stats(cards, shares, mobile):
    body = []
    if mobile:
        for i, (glyph, value, label) in enumerate(cards):
            row, column = divmod(i, 2)
            body.append(stat_card(22 + column * 192, 58 + row * 104, 184, glyph, value, label))
        lang_x, lang_y, lang_w, height, width = 22, 290, 376, 456, 420
    else:
        for i, (glyph, value, label) in enumerate(cards):
            body.append(stat_card(22 + i * 122, 62, 112, glyph, value, label))
        body.append(f'<path d="M520 24V176" stroke="{GREEN}" stroke-opacity="0.6" stroke-width="1.5"/>')
        lang_x, lang_y, lang_w, height, width = 540, 34, 290, 200, 850
    body.append(text(lang_x, lang_y, "🔥 Most Used Languages", 15, bold=True))
    for i, (name, share) in enumerate(shares):
        y = lang_y + 30 + i * 27
        track = lang_w - 100 - 42
        body += [text(lang_x, y, name, 12),
                 f'<rect x="{lang_x + 96}" y="{y - 9}" width="{track}" height="9" rx="4.5" fill="#12331a"/>',
                 f'<rect x="{lang_x + 96}" y="{y - 9}" width="{track * share / 100:.0f}" height="9" rx="4.5" fill="{GREEN}"/>',
                 text(lang_x + lang_w, y, f"{share}%", 12, anchor="end")]
    body.append(text(lang_x, lang_y + 36 + len(shares) * 27, "My own code; notebooks and AI-generated app excluded", 9, DIM))
    frame = panel(8, 8, width - 16, height - 16, "chart", "GitHub Stats")
    alt = "GitHub stats: " + ", ".join(f"{label} {value}" for _, value, label in cards) + ". Most used languages: " + ", ".join(
        f"{name} {share}%" for name, share in shares) + "."
    return document(width, height, frame + "".join(body), alt)


def stat_card(x, y, width, glyph, value, label):
    middle = x + width / 2
    return (box(x, y, width, 96, opacity=0.65) + icon(glyph, middle - 11, y + 12, 22, GREEN)
            + text(middle, y + 62, value if isinstance(value, str) else f"{value:,}", 22, bold=True, anchor="middle")
            + text(middle, y + 82, label, 11, DIM, anchor="middle"))


def self_check():
    edges = lambda **sizes: {"edges": [{"size": v, "node": {"name": k}} for k, v in sizes.items()]}
    repos = [{"name": "a", "isFork": False, "languages": edges(Python=60, C=20, HTML=500)},
             {"name": "b", "isFork": False, "languages": edges(Java=10, Shell=10)},
             {"name": "c", "isFork": True, "languages": edges(Go=999)}]
    assert languages(repos) == [("Python", 60), ("C", 20), ("Java", 10), ("Other", 10)]


def main():
    self_check()
    cards, shares = fetch_stats()  # first, so a failed call leaves every file as it was
    files = {}
    for suffix, mobile in (("", False), ("-mobile", True)):
        files[f"header{suffix}.svg"] = header(mobile)
        files[f"about-stack{suffix}.svg"] = about_stack(mobile)
        files[f"achievements{suffix}.svg"] = achievements(mobile)
        files[f"stats{suffix}.svg"] = stats(cards, shares, mobile)
    for name, svg in files.items():
        ET.fromstring(svg)  # a broken file would show as a broken image on the profile
        (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")
    print("wrote", ", ".join(files), "|", ", ".join(f"{label} {value}" for _, value, label in cards), "|", shares)


if __name__ == "__main__":
    main()
