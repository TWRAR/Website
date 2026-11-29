#!/usr/bin/env python3
"""Regenerate sitemap.xml, sitemap/index.html and robots.txt for this static site.

Run from anywhere: python scripts/build-sitemap.py
             python scripts/build-sitemap.py --check   (exit 1 if the committed files are stale;
                                                        <lastmod> dates aren't compared)
PAGES below lists every public page (group, path, source file); it is the one list both the XML
sitemap and the /sitemap page are built from, so they can't drift apart. Labels and descriptions
come from each page's own <title> and meta description, and each page's <lastmod> is the date of
the last git commit that touched its source file (today if it has uncommitted changes, left out if it has no history yet). URLs
always use BASE_URL, the site's own address (from CNAME). Redirect stubs (changelog.html), the
404 page and dev-only files are deliberately not listed.

robots.txt is the live site's: only main is published (GitHub Pages), so the committed copy
always advertises the sitemap and carries no noindex. A local copy (dev-server.py) serves its own
robots.txt without the Sitemap line and sends noindex, nofollow on every response instead.

Copyright (c) StuxieDev. All Rights Reserved.
"""
import datetime
import html
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://" + (ROOT / "CNAME").read_text(encoding="utf-8").strip()

# Groups, in the order the sitemap page shows them.
GROUPS = ["The site", "Guides", "About", "Boring Legal Stuff", "Finding your way"]

# (group, path, source file, priority, changefreq); every file that exists is listed
PAGES = [
    ("The site", "/", "index.html", "1.0", "weekly"),
    ("The site", "/releases", "releases.html", "0.9", "weekly"),
    ("The site", "/engine", "engine.html", "0.8", "monthly"),
    ("The site", "/steam", "steam.html", "0.5", "monthly"),
    ("The site", "/assets/steam", "assets/steam.html", "0.4", "monthly"),
    ("Guides", "/guides", "guides/index.html", "0.8", "monthly"),
    ("Guides", "/guides/install", "guides/install.html", "0.7", "monthly"),
    ("Guides", "/guides/windows", "guides/windows.html", "0.7", "monthly"),
    ("Guides", "/guides/linux", "guides/linux.html", "0.7", "monthly"),
    ("Guides", "/guides/macos", "guides/macos.html", "0.7", "monthly"),
    ("Guides", "/guides/steam", "guides/steam.html", "0.6", "monthly"),
    ("Guides", "/guides/developer", "guides/developer.html", "0.6", "monthly"),
    ("About", "/changelogs", "changelogs.html", "0.5", "weekly"),
    ("Boring Legal Stuff", "/legal", "legal/index.html", "0.3", "yearly"),
    ("Boring Legal Stuff", "/legal/privacy", "legal/privacy.html", "0.2", "yearly"),
    ("Boring Legal Stuff", "/legal/terms", "legal/terms.html", "0.2", "yearly"),
    ("Boring Legal Stuff", "/legal/cookies", "legal/cookies.html", "0.2", "yearly"),
    ("Boring Legal Stuff", "/legal/imprint", "legal/imprint.html", "0.2", "yearly"),
    ("Boring Legal Stuff", "/legal/disclaimer", "legal/disclaimer.html", "0.2", "yearly"),
    ("Boring Legal Stuff", "/legal/opt-out", "legal/opt-out.html", "0.2", "yearly"),
    ("Finding your way", "/sitemap", "sitemap/index.html", "0.1", "monthly"),
]
SITEMAP_DESC = "Every page on this site, with a link to the XML version."


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def meta(text: str, pattern: str) -> str:
    m = re.search(pattern, text)
    return html.unescape(m.group(1)).strip() if m else ""


def describe(path: str, src: str):
    if path == "/sitemap":
        return "Sitemap", SITEMAP_DESC
    text = read(src)
    title = meta(text, r"<title>([^<]*)</title>")
    label = "Home" if path == "/" else re.split(r" [|—] ", title)[0].strip()
    if path == "/legal":
        label = "Boring Legal Stuff"
    desc = meta(text, r'<meta name="description" content="([^"]*)"')
    return label, desc


def lastmod(rel: str) -> str:
    """The date of the last commit that touched rel, or today if it has changes not committed yet."""
    dirty = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        return datetime.date.today().isoformat()
    return subprocess.run(["git", "log", "-1", "--format=%cs", "--", rel], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip()


def live_pages():
    return [p for p in PAGES if p[1] == "/sitemap" or (ROOT / p[2]).is_file()]


def build_xml(pages) -> str:
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for _group, loc, src, priority, freq in pages:
        lines.append("  <url>")
        lines.append(f"    <loc>{html.escape(BASE_URL + loc)}</loc>")
        mod = lastmod(src)
        if mod:
            lines.append(f"    <lastmod>{mod}</lastmod>")
        lines.append(f"    <changefreq>{freq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def with_head_blocks(page: str) -> str:
    """The page with its favicon and Discord blocks rewritten the way scripts/build-head.py writes them."""
    spec = importlib.util.spec_from_file_location("build_head", ROOT / "scripts" / "build-head.py")
    bh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bh)
    return bh.build_page("sitemap/index.html", page)


def build_html(pages) -> str:
    """The sitemap page, in the legal hub's layout (header, theme, footer, banner)."""
    legal = read("legal/index.html")
    head_end = legal.index('<main id="top">')
    main_end = legal.index("</main>") + len("</main>")
    shell_head, shell_foot = legal[:head_end], legal[main_end:]
    site = meta(read("index.html"), r'<meta property="og:site_name" content="([^"]*)"') or "this site"
    title = f"Sitemap — {site}"
    url = BASE_URL + "/sitemap"
    shell_head = re.sub(r"<title>[^<]*</title>", lambda m: f"<title>{html.escape(title)}</title>", shell_head, count=1)
    shell_head = re.sub(r'(<meta name="description" content=")[^"]*"', lambda m: m.group(1) + html.escape(SITEMAP_DESC) + '"', shell_head, count=1)
    shell_head = re.sub(r'(<meta property="og:description" content=")[^"]*"', lambda m: m.group(1) + html.escape(SITEMAP_DESC) + '"', shell_head, count=1)
    shell_head = re.sub(r'(<meta name="twitter:description" content=")[^"]*"', lambda m: m.group(1) + html.escape(SITEMAP_DESC) + '"', shell_head, count=1)
    shell_head = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*"', lambda m: m.group(1) + html.escape(title) + '"', shell_head)
    shell_head = re.sub(r'(<link rel="canonical" href=")[^"]*"', lambda m: m.group(1) + url + '"', shell_head, count=1)
    shell_head = re.sub(r'(<meta property="og:url" content=")[^"]*"', lambda m: m.group(1) + url + '"', shell_head, count=1)
    sections = []
    for group in GROUPS:
        cards = []
        for g, loc, src, _p, _f in pages:
            if g != group:
                continue
            label, desc = describe(loc, src)
            cards.append(f"""        <a href="{html.escape(loc)}" class="legal-card">
          <span class="url">{html.escape(BASE_URL + loc)}</span>
          <h3>{html.escape(label)}</h3>
          <p>{html.escape(desc)}</p>
        </a>""")
        if cards:
            sections.append(f"""      <h2 class="sitemap-group">{html.escape(group)}</h2>
      <div class="legal-grid">
{chr(10).join(cards)}
      </div>""")
    main = f"""<main id="top">

  <section class="hero profiles-hero">
    <div class="container hero-inner">
      <h1 class="page-title">Sitemap</h1>
      <p class="hero-sub">Every page on this site. Looking for the XML version? <a href="/sitemap.xml">sitemap.xml</a></p>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <a href="/" class="legal-back">&larr; Home</a>
{chr(10).join(sections)}
    </div>
  </section>

</main>"""
    notice = "<!-- Generated by scripts/build-sitemap.py; edit the PAGES list there, then re-run it. -->\n"
    return with_head_blocks(shell_head.replace("<body>\n", "<body>\n" + notice, 1) + main + shell_foot)


def build_robots() -> str:
    return ("# The live site: crawl everything. Local copies (dev-server.py) serve their own robots.txt\n"
            "# without the Sitemap line, and send noindex, nofollow on every response.\n"
            "User-agent: *\nAllow: /\n\n"
            f"Sitemap: {BASE_URL}/sitemap.xml\n")


def outputs() -> dict:
    pages = live_pages()
    return {
        "sitemap/index.html": build_html(pages),
        "sitemap.xml": build_xml(pages),
        "robots.txt": build_robots(),
    }


def main() -> None:
    check = "--check" in sys.argv[1:]
    stale = []
    for rel, text in outputs().items():
        path = ROOT / rel
        current = path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.exists() else None
        if check:  # <lastmod> follows git history, which a shallow CI checkout doesn't have
            current, text = (re.sub(r"\s*<lastmod>[^<]*</lastmod>", "", t) if t else t for t in (current, text))
        if current != text:
            stale.append(rel)
            if not check:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(text.encode("utf-8"))
    if check:
        if stale:
            print("Out of date (run python scripts/build-sitemap.py): " + ", ".join(stale))
            sys.exit(1)
        print("sitemap.xml, sitemap/index.html and robots.txt are up to date.")
    else:
        print(f"Wrote sitemap.xml, sitemap/index.html and robots.txt for {BASE_URL} ({len(live_pages())} pages)")


if __name__ == "__main__":
    main()
