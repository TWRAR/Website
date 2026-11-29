"""Checks the site per environment.

Live (the committed files, published from main by GitHub Pages): robots.txt allows everything and
advertises the sitemap, and no page carries noindex. Local (dev-server.py, the only other copy):
every page, the sitemap and the icon files answer 200, robots.txt has no Sitemap line and no
Disallow, and every response sends noindex, nofollow (header, and a <meta> on pages). There is no
hosted staging or test copy (see CONTRIBUTING.md, "Branches and going live").

Run with: python -m unittest discover -s tests -p "test_*.py"
"""
import importlib.util
import os
import re
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dev_server = load("dev_server", "dev-server.py")
sitemap = load("build_sitemap", "scripts/build-sitemap.py")
BASE = sitemap.BASE_URL


class LiveTests(unittest.TestCase):
    def test_robots_allows_all_and_points_at_the_sitemap(self):
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("User-agent: *", robots)
        self.assertIn("Allow: /", robots)
        self.assertIn("Sitemap: " + BASE + "/sitemap.xml", robots)
        self.assertNotIn("Disallow", robots)

    def test_no_listed_page_is_noindex(self):
        # 404.html keeps its own noindex: it's the error page, not a page of the site
        for _g, _loc, src, _p, _f in sitemap.live_pages():
            self.assertNotIn("noindex", (ROOT / src).read_text(encoding="utf-8").lower(), src)

    def test_generated_files_are_up_to_date(self):
        for rel, text in sitemap.outputs().items():
            strip = lambda t: re.sub(r"\s*<lastmod>[^<]*</lastmod>", "", t.replace("\r\n", "\n"))
            self.assertEqual(strip((ROOT / rel).read_text(encoding="utf-8")), strip(text),
                             rel + " is stale: run python scripts/build-sitemap.py")


class IconTests(unittest.TestCase):
    def test_icon_files_have_the_right_sizes(self):
        import struct

        def png_size(rel):
            b = (ROOT / rel).read_bytes()
            self.assertEqual(b[:8], bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10]), rel)
            return struct.unpack(">II", b[16:24])
        self.assertEqual(png_size("apple-touch-icon.png"), (180, 180))
        self.assertEqual(png_size("assets/icon-32.png"), (32, 32))
        self.assertEqual(png_size("assets/icon-192.png"), (192, 192))
        self.assertEqual(png_size("assets/icon-512.png"), (512, 512))
        self.assertEqual(png_size("assets/icon-maskable-512.png"), (512, 512))
        ico = (ROOT / "favicon.ico").read_bytes()
        count = struct.unpack("<H", ico[4:6])[0]
        self.assertEqual(sorted(ico[6 + 16 * i] for i in range(count)), [16, 32, 48])


class LocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dev_server.DevHandler.log_message = lambda *a: None
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), dev_server.DevHandler)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=10) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_every_listed_page_answers_with_noindex(self):
        for _g, loc, _src, _p, _f in sitemap.live_pages():
            status, headers, body = self.get(loc)
            self.assertEqual(status, 200, loc)
            self.assertEqual(headers["X-Robots-Tag"], "noindex, nofollow", loc)
            self.assertIn(b'<meta name="robots" content="noindex, nofollow">', body, loc)

    def test_sitemap_page_links_every_page(self):
        status, _h, body = self.get("/sitemap")
        self.assertEqual(status, 200)
        page = body.decode("utf-8")
        self.assertIn('href="/sitemap.xml"', page)
        for _g, loc, _src, _p, _f in sitemap.live_pages():
            self.assertIn('href="%s"' % loc, page)
        for group in sitemap.GROUPS:
            self.assertIn(">%s</h2>" % group, page)

    def test_sitemap_xml_lists_every_page_with_absolute_urls(self):
        status, _h, body = self.get("/sitemap.xml")
        self.assertEqual(status, 200)
        locs = re.findall(r"<loc>([^<]*)</loc>", body.decode("utf-8"))
        self.assertEqual(locs, [BASE + loc for _g, loc, _s, _p, _f in sitemap.live_pages()])

    def test_local_robots_has_no_sitemap_and_no_disallow(self):
        status, headers, body = self.get("/robots.txt")
        self.assertEqual(status, 200)
        self.assertNotIn(b"Sitemap", body)
        self.assertNotIn(b"Disallow", body)
        self.assertEqual(headers["X-Robots-Tag"], "noindex, nofollow")

    def test_icon_files_are_served(self):
        for path, kind in [("/favicon.ico", "image/"), ("/apple-touch-icon.png", "image/png"),
                           ("/site.webmanifest", "application/manifest+json"),
                           ("/assets/icon-32.png", "image/png"), ("/assets/icon-192.png", "image/png"),
                           ("/assets/icon-512.png", "image/png"), ("/assets/icon-maskable-512.png", "image/png")]:
            status, headers, _b = self.get(path)
            self.assertEqual(status, 200, path)
            self.assertTrue(headers["Content-Type"].startswith(kind), path + ": " + headers["Content-Type"])

    def test_missing_page_is_the_404_page_with_noindex(self):
        status, headers, body = self.get("/no-such-page")
        self.assertEqual(status, 404)
        self.assertEqual(headers["X-Robots-Tag"], "noindex, nofollow")
        self.assertIn(b'<meta name="robots" content="noindex, nofollow">', body)

    def test_lan_flag_binds_all_interfaces(self):
        self.assertEqual(dev_server.parse_args([])[2], "127.0.0.1")
        self.assertEqual(dev_server.parse_args(["--lan"])[2], "0.0.0.0")


if __name__ == "__main__":
    unittest.main()
