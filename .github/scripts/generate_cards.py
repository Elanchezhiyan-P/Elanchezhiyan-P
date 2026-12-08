"""Generate self-hosted profile cards (repo pins, stats, top languages) as SVG files.

Replaces the public github-readme-stats service, which is frequently unavailable.
Uses only the standard library. Reads GITHUB_TOKEN (optional) and takes the
username and output directory as arguments.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from html import escape

USER = sys.argv[1]
OUT = sys.argv[2]
REPOS = sys.argv[3].split(",")

BG, BORDER, TITLE, TEXT, MUTED, ACCENT = "#1a1b27", "#2a2c3d", "#70a5fd", "#a9b1d6", "#7982a9", "#bf91f3"
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif"
LANG_COLORS = {
    "C#": "#178600", "Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "HTML": "#e34c26", "CSS": "#563d7c", "Java": "#b07219", "PowerShell": "#012456",
    "Shell": "#89e051", "TSQL": "#e38c00", "PLpgSQL": "#336790", "Dockerfile": "#384d54",
}


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-card-generator")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def wrap(text, width):
    words, lines, cur = (text or "").split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines[:2]


def card(w, h, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f'<rect x="0.5" y="0.5" rx="12" width="{w - 1}" height="{h - 1}" fill="{BG}" stroke="{BORDER}"/>'
        f'<g font-family="{FONT}">{body}</g></svg>'
    )


def write(name, svg):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(svg)


def pin(repo):
    d = api(f"/repos/{USER}/{repo}")
    desc = wrap(d.get("description") or "", 58)
    body = f'<text x="24" y="38" font-size="18" font-weight="700" fill="{TITLE}">{escape(d["name"])}</text>'
    for i, line in enumerate(desc):
        body += f'<text x="24" y="{66 + i * 18}" font-size="13" fill="{TEXT}">{escape(line)}</text>'
    lang = d.get("language") or ""
    x = 24
    if lang:
        body += f'<circle cx="{x + 5}" cy="116" r="5" fill="{LANG_COLORS.get(lang, MUTED)}"/>'
        body += f'<text x="{x + 16}" y="120" font-size="12" fill="{MUTED}">{escape(lang)}</text>'
        x += 30 + len(lang) * 7
    body += f'<text x="{x}" y="120" font-size="12" fill="{MUTED}">&#9733; {d["stargazers_count"]}</text>'
    body += f'<text x="{x + 56}" y="120" font-size="12" fill="{MUTED}">forks {d["forks_count"]}</text>'
    write(f"pin-{repo}.svg", card(400, 140, body))


def stats_and_langs():
    user = api(f"/users/{USER}")
    repos = []
    page = 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    repos = [r for r in repos if not r["fork"]]
    stars = sum(r["stargazers_count"] for r in repos)
    prs = api(f"/search/issues?q=author:{USER}+type:pr&per_page=1")["total_count"]
    issues = api(f"/search/issues?q=author:{USER}+type:issue&per_page=1")["total_count"]
    rows = [
        ("Public repositories", user["public_repos"]), ("Total stars earned", stars),
        ("Pull requests", prs), ("Issues opened", issues), ("Followers", user["followers"]),
    ]
    body = f'<text x="24" y="38" font-size="18" font-weight="700" fill="{TITLE}">{escape(user.get("name") or USER)}\'s GitHub Stats</text>'
    for i, (label, val) in enumerate(rows):
        y = 74 + i * 24
        body += f'<text x="24" y="{y}" font-size="14" fill="{TEXT}">{label}</text>'
        body += f'<text x="290" y="{y}" font-size="14" font-weight="700" fill="{ACCENT}" text-anchor="end">{val}</text>'
    write("stats.svg", card(320, 200, body))

    totals = {}
    for r in repos:
        try:
            for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
                totals[k] = totals.get(k, 0) + v
        except Exception as e:  # skip repos whose languages cannot be read
            print("languages skipped for", r["name"], e)
    top = sorted(totals.items(), key=lambda kv: -kv[1])[:6]
    total = sum(v for _, v in top) or 1
    body = f'<text x="24" y="38" font-size="18" font-weight="700" fill="{TITLE}">Most Used Languages</text>'
    x = 24
    for k, v in top:
        wbar = 272 * v / total
        body += f'<rect x="{x:.1f}" y="52" width="{wbar:.1f}" height="8" fill="{LANG_COLORS.get(k, MUTED)}"/>'
        x += wbar
    for i, (k, v) in enumerate(top):
        col, row = i % 2, i // 2
        cx, cy = 24 + col * 140, 90 + row * 24
        body += f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{LANG_COLORS.get(k, MUTED)}"/>'
        body += f'<text x="{cx + 16}" y="{cy}" font-size="13" fill="{TEXT}">{escape(k)} {100 * v / total:.1f}%</text>'
    write("top-langs.svg", card(320, 200, body))


os.makedirs(OUT, exist_ok=True)
for repo in REPOS:
    pin(repo)
stats_and_langs()
print("cards written to", OUT)
