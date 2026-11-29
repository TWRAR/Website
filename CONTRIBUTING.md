<p align="center">
  <img src="assets/logo.png" width="500" alt="TWRAR — The Website Recorder And Replayer">
</p>

# Contributing to TWRAR Website

This repo is the static site for https://twrar.stuxie.dev. It's plain
HTML/CSS/JS with no build step - edit the files directly and preview with
`./dev-server.sh` (or `dev-server.bat`).

For the actual TWRAR tool (the GUI/CLI), see the
[Engine](https://github.com/TWRAR/Engine) repo and its own
`CONTRIBUTING.md` instead.

## Adding a legal page

The six pages under `legal/` are each their own `.html` file, linked from
`legal/index.html`'s hub grid and from every page's footer. Keep
new/edited copy in the same plain-English tone as the existing pages.

## Sitemap

`sitemap.xml`, `sitemap/index.html` and `robots.txt` are generated from one list, `PAGES` in `scripts/build-sitemap.py`, so the XML and the page can't drift apart. A new public page goes in that list (with its group) as well as in the nav/footer: then run `python scripts/build-sitemap.py` and commit the result. `python -m unittest discover -s tests` checks them, and that every listed page answers locally with noindex.

## Branches and going live

- **`main` is what's live.** Nothing is pushed to it directly: it only changes when a pull request from `staging` is merged, and every push to `main` deploys https://twrar.stuxie.dev (`.github/workflows/pages.yml`).
- **`staging` is the last check before live.** It only changes when a pull request from `test` is merged. It has no hosted copy of its own (GitHub Pages publishes one branch per repo, and that's `main`), so checking staging means CI on the pull request plus a local run of `./dev-server.sh` on the `staging` branch.
- **Work happens on `test`**, or on a feature branch off `test` that's merged back into it. Releases are made on `test` too; `commit.sh` / `commit.bat` refuse to run on `staging` or `main`.
- **Going live:** push `test` with its tag (`git push origin test --tags`), open a pull request into staging (`gh pr create --base staging --head test`), check staging once it's merged, then open one from staging into main (`gh pr create --base main --head staging`). Merging that last one is what publishes the site.
- **Environments:** the live site is the committed site files as they are (`scripts/build-site.py` collects them into `_site` for Pages, leaving the scripts, tests and docs out): `robots.txt` advertises the sitemap and no page carries noindex. The only other copy is a local one from `dev-server.sh`/`.bat`, which sends `noindex, nofollow` on every response (an `X-Robots-Tag` header and a `<meta name="robots">`) and serves its own `robots.txt` without the Sitemap line.

## Versioning

This project uses [Date Versioning](https://datevers.ing). To release (on `test`):

1. Add a `## vYY.MM.DD` entry at the top of `CHANGELOG.md`, with its sections in this order: Added, Changed, Fixed, Removed, Security, Deprecated.
2. Set `VERSION.md` to the same bare version (no `v`): today's **UTC** date as `YY.MM.DD`, or `YY.MM.DD-1`, `-2`… for later releases the same UTC day. Never a future date. Use UTC, not local time: just after midnight in the UK it is still the previous day in UTC.
3. Bump the `?v=` stamps on the pages' `logo.png`/`icon.png` references to the new version, then run `python scripts/build-head.py` (the icon tags carry `?v=<version>`) and `python scripts/build-sitemap.py`.
4. Update `README.md` if the structure changed.
5. Run the tests: `node --test`, `python -m unittest discover -s tests -p "test_*.py"`, `python scripts/build-site.py --check` and `bash tests/version.sh`.
6. Run `./commit.sh` (or `commit.bat` on Windows). It checks the branch and the version, commits and tags `vYY.MM.DD`, and never pushes; then follow "Going live" above.

## Icons

`assets/icon-512.png` is the source of the icon set. After changing it, run `php scripts/make-icons.php` (needs PHP's GD extension) to rebuild `favicon.ico` (16, 32 and 48px), `apple-touch-icon.png` (180px on the dark background) and the 32, 192 and maskable 512px PNGs. Every page's `<head>` carries the same five icon tags (`/favicon.ico`, the 32 and 192px PNGs, `/apple-touch-icon.png`, `/site.webmanifest`, each with `?v=<version>`) in the favicon block `python scripts/build-head.py` writes: run it after adding a page and after bumping `VERSION.md`.
