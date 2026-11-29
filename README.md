<p align="center">
  <img src="assets/logo.png" width="300" alt="TWRAR — The Website Recorder And Replayer">
</p>

# TWRAR Website

Source for [twrar.stuxie.dev](https://twrar.stuxie.dev), the landing site
for [TWRAR](https://github.com/TWRAR) (The Website Recorder And Replayer).

See [CHANGELOG.md](CHANGELOG.md) for release history.

Website: https://twrar.stuxie.dev  
Repository: https://github.com/TWRAR/Website  
License: [GPL-3.0-or-later](LICENSE.md)

---

## Structure

Plain HTML/CSS/JS, no build step, deployed via GitHub Pages (see `CNAME`):

```
index.html               # landing page — what TWRAR is, features, how it works, get started
engine.html               # install/usage docs for the Engine
changelogs.html           # tabbed changelog viewer (Engine / Website)
changelogs.js             # fetches and renders CHANGELOG.md from each repo for changelogs.html
changelog.html            # redirect alias for /changelogs (singular → plural)
releases.html             # TWRAR Engine releases, fetched live from the GitHub Releases API
releases.js               # fetches and renders TWRAR/Engine's GitHub releases for releases.html
steam.html                # Steam library artwork landing hub (no sub-pages, so no /steam folder)
404.html                  # custom error page, served automatically by GitHub Pages
favicon.ico               # site-root copy browsers fall back to regardless of <link rel="icon">
style.css                 # shared styles
script.js                 # mobile nav toggle and the light/dark theme toggle
versions.js               # fetches VERSION.md from Engine/Website on load, populates version badges
CNAME                     # custom domain (twrar.stuxie.dev) for GitHub Pages

legal/index.html          # "Boring Legal Stuff" hub, linking to legal/*.html
legal/privacy.html
legal/terms.html
legal/cookies.html
legal/imprint.html
legal/disclaimer.html
legal/opt-out.html

guides/index.html         # setup guides hub, linking to guides/*.html
guides/windows.html
guides/macos.html
guides/linux.html
guides/steam.html         # full "add TWRAR to Steam" artwork guide
guides/install.html       # deploying a copy of this site (see Deploying below)
guides/developer.html     # running this site locally (see Local development below)

assets/icon.png           # copied from the Engine repo's assets/
assets/logo.png
assets/favicon.ico
assets/icon-32.png, icon-192.png, icon-512.png, icon-maskable-512.png   # tab and manifest icons (icon-512 is the source)
favicon.ico / apple-touch-icon.png / site.webmanifest   # favicon set, linked from every page
assets/steam.html         # /assets/steam — redirects to the Engine's TWRAR Steam assets zip
assets/steam/*.png        # generated Steam library artwork (6 files), copied from the
                          # Engine's scripts/steam_asset_builder.py output
assets/fontawesome/       # Font Awesome Free (vendored, self-hosted — see its own LICENSE.txt)

tests/changelogs.test.js  # node:test unit tests for changelogs.js
tests/releases.test.js    # node:test unit tests for releases.js
tests/versions.test.js    # node:test unit tests for versions.js
tests/test_head.py         # checks the five icon tags and Discord embed in every page's <head>
tests/test_environments.py # live robots/no noindex; local copy: pages, sitemap, icons, noindex; icon sizes
tests/version.sh           # checks VERSION.md is a valid Date Version
scripts/build-head.py      # writes the icon tags (?v=<version>) + Discord embed into every page's <head>
scripts/build-sitemap.py   # PAGES list -> sitemap.xml, sitemap/index.html, robots.txt
scripts/build-site.py      # copies only the live site's files into _site for pages.yml; --check in CI
scripts/make-icons.php     # builds favicon.ico, apple-touch-icon.png and the PNG icons from icon-512.png
sitemap/index.html         # /sitemap: every public page in groups, as cards (generated)
sitemap.xml / robots.txt   # sitemaps.org sitemap; the live site's robots.txt (generated)
.github/workflows/ci.yml  # runs the Node and Python tests, the generated-file checks and html-validate on every push/PR
.github/workflows/pages.yml # deploys main to GitHub Pages (only what scripts/build-site.py collects)
.htmlvalidate.json        # html-validate config (allows the Discord embed id)

dev-server.py             # local dev server shared by dev-server.sh/.bat (see Local development below)
dev-server.sh             # Unix wrapper for dev-server.py
dev-server.bat            # Windows wrapper for dev-server.py

CHANGELOG.md / VERSION.md / CONTRIBUTING.md / LICENSE.md
commit.sh / commit.bat    # commit + tag a release, reading the version from VERSION.md
.gitignore
```

## Local development

See [/guides/developer](https://twrar.stuxie.dev/guides/developer) to run
the site locally.

```
./dev-server.sh       # or dev-server.bat on Windows
```

Serves this folder at `http://127.0.0.1:8000` with a dev banner injected
into every page, so it's obvious you're not looking at production. Pass
`--no-dev-mode` to serve pages untouched instead, and `--lan` to open it
from a phone or another device on your network (the addresses are printed
at startup):

```
./dev-server.sh --no-dev-mode
./dev-server.sh --lan
```

A local copy is never indexed: it sends `noindex, nofollow` on every
response and its `robots.txt` has no sitemap.

## Deploying

GitHub Pages deploys `main` (`.github/workflows/pages.yml`), which only
changes through pull requests: work and releases happen on `test`, which goes
to `staging` and then `main` (see
[CONTRIBUTING.md](CONTRIBUTING.md#branches-and-going-live)). `staging` has no
hosted copy of its own. The `CNAME` file points the custom domain at GitHub Pages; don't
remove it unless the domain setup is changing too. See
[/guides/install](https://twrar.stuxie.dev/guides/install) for
self-hosting elsewhere.

Only the site itself is published: `scripts/build-site.py` copies the pages, their scripts, styles and
assets, and the root files Pages and browsers ask for (`CNAME`, `robots.txt`, `sitemap.xml`, the icons,
`site.webmanifest`) into `_site`, and the workflow uploads that folder. The commit and dev scripts,
`scripts/`, `tests/`, the Markdown docs and the rest of the tooling stay in the repo. CI runs
`python3 scripts/build-site.py --check`, which fails if a page in the sitemap's list or any file a
page links to is missing from the build, or if a tooling file got in.

## Testing

The parsing/formatting logic in `changelogs.js`, `releases.js`, and
`versions.js` (changelog Markdown parsing, release-notes formatting and
asset labeling/sorting, version-string handling) has unit tests under
`tests/`, using Node's built-in test runner — no extra dependencies
required:

```
node --test
python -m unittest discover -s tests -p "test_*.py"
bash tests/version.sh
```

The Python tests check every page's icon tags and Discord embed, the icon
files, the sitemap (page and XML, from the one `PAGES` list), and each
environment: the committed (live) `robots.txt` advertises the sitemap with no
noindex on any listed page, while a local copy served by `dev-server.py`
answers every page with `noindex, nofollow` and a `robots.txt` without a
sitemap.

CI (`.github/workflows/ci.yml`) runs these tests and validates the
top-level HTML pages with [html-validate](https://html-validate.org/) on
every push and pull request.

## Versioning

This project is past its first stable release and uses [Date Versioning](https://datevers.ing): each release is numbered by its UTC release date as `YY.MM.DD` (for example `26.10.23`), with `-1`, `-2`… for later releases the same day. See [CHANGELOG.md](CHANGELOG.md) for what changed in each release.

---

*Written & Maintained by <img src="https://global.media.stuxie.dev/icon.png" height="14" alt="StuxieDev" valign="middle"> [StuxieDev](https://stuxie.dev).*

*[A StuxieDev Project](https://projects.stuxie.dev)*
