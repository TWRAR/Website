#!/usr/bin/env python3
"""Collect the files the live site serves into _site, the folder .github/workflows/pages.yml publishes.

Run from anywhere: python scripts/build-site.py           (writes _site/)
             python scripts/build-site.py --check   (builds into a temporary folder and checks it; run in CI)
GitHub Pages serves whatever folder it is given, so publishing the repo as it is would also put the
commit and dev scripts, scripts/, tests/, the README and the rest of the tooling on the live site.
Only tracked files (git ls-files) that match the include rules below are copied: the top-level pages,
scripts and stylesheets, the site's folders, and the few root files Pages and browsers ask for.

--check fails if anything the site needs is missing from the build: a page in PAGES
(scripts/build-sitemap.py), 404.html, CNAME, robots.txt or sitemap.xml, or any local href/src in the
built HTML (and url() in the built CSS, icons in site.webmanifest). It also fails if a tooling file
(a script, test, Markdown or Python file) made it in. A new top-level page is picked up by *.html;
a new folder of pages goes in SITE_DIRS, and the check fails until it does.

Copyright (c) StuxieDev. All Rights Reserved.
"""
import fnmatch
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://" + (ROOT / "CNAME").read_text(encoding="utf-8").strip()

# Top-level files that go up: every page, script and stylesheet, plus these by name.
ROOT_PATTERNS = ["*.html", "*.js", "*.css"]
ROOT_FILES = ["CNAME", ".nojekyll", "favicon.ico", "apple-touch-icon.png", "site.webmanifest",
              "robots.txt", "sitemap.xml"]
# Folders that go up whole.
SITE_DIRS = ["assets", "guides", "legal", "sitemap"]
# Never published, wherever they turn up. dev-config.js is written by dev-server.py and gitignored.
NEVER = ["dev-config*", "dev-server*", "*.py", "*.pyc", "*.sh", "*.bat", "*.md", "*.test.js",
         "package.json", "package-lock.json", ".htmlvalidate.json", ".git*"]
NEVER_DIRS = {".git", ".github", "scripts", "tests", "__pycache__", "node_modules", "_site"}
# Referenced by the pages but deliberately absent from the live site.
OPTIONAL = {"dev-config.js"}


def tracked() -> list:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [f for f in out.decode("utf-8").split("\0") if f]


def wanted(rel: str) -> bool:
    parts = rel.split("/")
    if any(p in NEVER_DIRS for p in parts[:-1]) or any(fnmatch.fnmatch(parts[-1], p) for p in NEVER):
        return False
    if len(parts) == 1:
        return rel in ROOT_FILES or any(fnmatch.fnmatch(rel, p) for p in ROOT_PATTERNS)
    return parts[0] in SITE_DIRS


def build(out: Path) -> list:
    if out.exists():
        shutil.rmtree(out)
    files = sorted(f for f in tracked() if wanted(f) and (ROOT / f).is_file())
    for rel in files:
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dest)
    return files


def sitemap_pages() -> list:
    spec = importlib.util.spec_from_file_location("build_sitemap", ROOT / "scripts" / "build-sitemap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return [p[2] for p in mod.PAGES]


def resolves(site: Path, target: str) -> bool:
    """Whether GitHub Pages would answer target (a path from the site root) from this build."""
    target = target.lstrip("/")
    if target == "" or target.endswith("/"):
        return (site / target / "index.html").is_file()
    return any((site / c).is_file() for c in (target, target + ".html", target + "/index.html"))


def local_refs(site: Path, rel: str, text: str):
    """(raw reference, path from the site root) for every local reference in a built file."""
    here = "/".join(rel.split("/")[:-1])
    if rel.endswith(".html"):
        raws = re.findall(r'\b(?:href|src)="([^"]*)"', text)
        raws += [u for u in re.findall(r'\bcontent="([^"]*)"', text) if u.startswith(BASE_URL + "/")]
    elif rel.endswith(".css"):
        raws = re.findall(r'url\(\s*["\']?([^"\')]+)', text)
    else:  # site.webmanifest
        raws = re.findall(r'"src"\s*:\s*"([^"]*)"', text)
    for raw in raws:
        ref = raw[len(BASE_URL):] if raw.startswith(BASE_URL + "/") else raw
        if re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", ref, re.I) or not ref.strip():
            continue  # another site, mailto:, data:, javascript: or a same-page anchor
        path = unquote(re.split(r"[?#]", ref, maxsplit=1)[0])
        if not path:
            continue
        if not path.startswith("/"):
            parts = []
            for p in (here + "/" + path).split("/"):
                if p == "..":
                    if parts:
                        parts.pop()
                elif p not in ("", "."):
                    parts.append(p)
            path = "/" + "/".join(parts) + ("/" if path.endswith("/") else "")
        yield raw, path


def check(site: Path) -> list:
    problems = []
    files = sorted(p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file())
    for rel in sitemap_pages() + ["404.html", "CNAME", "robots.txt", "sitemap.xml"]:
        if not (site / rel).is_file():
            problems.append(f"{rel} is in the site but not in the build")
    for rel in files:
        if not wanted(rel):
            problems.append(f"{rel} is tooling and must not be published")
        if not (rel.endswith((".html", ".css")) or rel == "site.webmanifest"):
            continue
        text = (site / rel).read_text(encoding="utf-8", errors="replace")
        for raw, path in local_refs(site, rel, text):
            if path.lstrip("/") in OPTIONAL:
                continue
            if not resolves(site, path):
                problems.append(f"{rel} links to {raw}, which isn't in the build")
    return sorted(set(problems))


def main() -> None:
    if "--check" in sys.argv[1:]:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "_site"
            files = build(site)
            problems = check(site)
        if problems:
            print("The site build is incomplete or leaks tooling (see scripts/build-site.py):")
            print("\n".join("  - " + p for p in problems))
            sys.exit(1)
        print(f"The site build has every page and linked file, and no tooling ({len(files)} files).")
        return
    files = build(ROOT / "_site")
    print(f"Wrote _site/ ({len(files)} files)")


if __name__ == "__main__":
    main()
