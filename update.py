"""Keeps this profile up to date.

Every public project gets its own pattern, drawn from the letters of its name.
Runs once a day on GitHub, so new projects appear without any editing.
"""
import colorsys
import hashlib
import html
import json
import math
import os
import pathlib
import re
import urllib.request

USER = "miloni0731"
HIDE = {USER.lower(), f"{USER}.github.io".lower()}  # this page and the website
SHOW = 12  # newest first
ROOT = pathlib.Path(__file__).parent
ART = ROOT / "assets" / "projects"
FONT = (ROOT / "assets" / "lettering.txt").read_text().strip()
SHORT = {"ai": "AI", "wc": "WC", "llm": "LLM", "nlp": "NLP", "api": "API", "ml": "ML", "rag": "RAG", "crm": "CRM"}


def projects():
    """All public projects, newest first. Copies of other people's work are left out."""
    if os.environ.get("PROJECTS_FILE"):  # for testing
        repos = json.loads(pathlib.Path(os.environ["PROJECTS_FILE"]).read_text(encoding="utf8"))
    else:
        repos, page = [], 1
        while True:
            url = f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}"
            headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-page"}
            if os.environ.get("GITHUB_TOKEN"):
                headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
            batch = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30))
            repos += batch
            page += 1
            if len(batch) < 100:
                break
    repos = [r for r in repos if not r["fork"] and not r["private"] and r["name"].lower() not in HIDE]
    return sorted(repos, key=lambda r: r["created_at"], reverse=True)


def title(name):
    """career--guidance-ai becomes Career guidance AI"""
    words = [SHORT.get(w.lower(), w) for w in re.split(r"[-_]+", name) if w]
    words = [w if w in SHORT.values() or i == 0 or not w.istitle() else w.lower() for i, w in enumerate(words)]
    text = " ".join(words)
    return text[0].upper() + text[1:]


def two_lines(text, room=21):
    lines = [""]
    for word in text.split():
        if len(lines[-1]) + len(word) + 1 > room and lines[-1]:
            lines.append("")
        lines[-1] = (lines[-1] + " " + word).strip()
    if len(lines) > 2:
        lines = [lines[0], lines[1][: room - 1] + "\u2026"]
    return lines


def hexa(h, l, s):
    return "#%02x%02x%02x" % tuple(round(255 * c) for c in colorsys.hls_to_rgb(h % 1, l, s))


def pattern(repo):
    """The name decides the symmetry, the curves and the colours, so the drawing never changes."""
    d = hashlib.sha256(repo["name"].encode()).digest()
    pick = lambda i, a, b: a + (b - a) * d[i] / 255
    n = 3 + d[0] % 7  # how many arms
    a, b, c = pick(1, 0.30, 0.72), pick(2, 0.12, 0.46), pick(3, 0.0, 0.2)
    k1, k2 = 1 + n * (1 + d[4] % 2), 1 - n * (1 + d[5] % 3)
    hue = pick(6, 0.72, 1.16)  # violet, pink, coral, gold
    one, two = hexa(hue, 0.68, 0.95), hexa(hue + pick(7, 0.12, 0.3), 0.66, 0.9)
    size, layers, steps = 128 / (1 + a + b + c), 16, 260
    twist = pick(8, 0.6, 1.5) * math.pi / n
    curves = ""
    for j in range(layers):
        f = j / (layers - 1)
        scale, turn, bend = size * (1 - 0.74 * f), twist * f, 1 - 0.55 * f
        pts = []
        for i in range(steps):
            t = 2 * math.pi * i / steps
            x = math.cos(t) + a * bend * math.cos(k1 * t) + b * math.cos(k2 * t) + c * math.cos((1 + 3 * n) * t)
            y = math.sin(t) + a * bend * math.sin(k1 * t) + b * math.sin(k2 * t) + c * math.sin((1 + 3 * n) * t)
            pts.append(f"{scale * (x * math.cos(turn) - y * math.sin(turn)):.1f} {scale * (x * math.sin(turn) + y * math.cos(turn)):.1f}")
        curves += f'<path d="M{"L".join(pts)}Z" stroke-opacity="{0.35 + 0.55 * (1 - abs(2 * f - 1)):.2f}"/>'
    lines = two_lines(title(repo["name"]))
    label = html.escape(title(repo["name"]))
    words = "".join(f'<text x="28" y="{362 + 32 * i - 32 * (len(lines) - 1)}" font-size="28" fill="#FFF0E6" letter-spacing="-.6">{html.escape(l)}</text>' for i, l in enumerate(lines))
    lang = html.escape(repo.get("language") or "")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 420" width="400" height="420" role="img" aria-label="{label}"><defs><style>@font-face{{font-family:B;src:url(data:font/woff2;base64,{FONT})}}text{{font-family:B,system-ui,sans-serif;font-weight:700}}</style><linearGradient id="l" gradientUnits="userSpaceOnUse" x1="-120" y1="-120" x2="120" y2="120"><stop stop-color="{one}"/><stop offset="1" stop-color="{two}"/></linearGradient><radialGradient id="g" gradientUnits="userSpaceOnUse" cx="200" cy="160" r="230"><stop stop-color="{one}" stop-opacity=".26"/><stop offset="1" stop-color="{one}" stop-opacity="0"/></radialGradient></defs><rect width="400" height="420" rx="24" fill="#0C0714"/><rect width="400" height="420" rx="24" fill="url(#g)"/><g transform="translate(200 160)"><g fill="none" stroke="url(#l)" stroke-width="1.25" stroke-linejoin="round">{curves}</g></g>{words}<text x="28" y="394" font-size="18" fill="{one}">{lang}</text></svg>"""


def main():
    repos = projects()
    if not repos:
        raise SystemExit("No projects found, so nothing was changed.")
    ART.mkdir(parents=True, exist_ok=True)
    shown, wanted = repos[:SHOW], set()
    cells = []
    for r in shown:
        file = f'{r["name"]}.svg'
        wanted.add(file)
        (ART / file).write_text(pattern(r), encoding="utf8", newline="\n")
        cells.append(f'<a href="https://github.com/{USER}/{r["name"]}"><img src="assets/projects/{file}" width="32%" alt="{html.escape(title(r["name"]))}"></a>')
    for old in ART.glob("*.svg"):  # a project that was removed or renamed
        if old.name not in wanted:
            old.unlink()
    wall = '<p align="center">\n' + "\n".join(cells) + "\n</p>"
    if len(repos) > SHOW:
        wall += f'\n\n<p align="center"><a href="https://github.com/{USER}?tab=repositories">See all {len(repos)} projects</a></p>'
    page = ROOT / "README.md"
    text = page.read_text(encoding="utf8")
    new, found = re.subn(r"(<!-- projects -->\n).*?(\n<!-- end -->)", lambda m: m[1] + wall + m[2], text, flags=re.S)
    if found != 1:
        raise SystemExit("The project markers are missing from README.md.")
    page.write_text(new, encoding="utf8", newline="\n")
    print(len(shown), "projects drawn")


if __name__ == "__main__":
    main()
