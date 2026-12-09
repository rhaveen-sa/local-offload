import functools
import http.server
import os
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

try:
    import playwright  # noqa: F401
    import PIL  # noqa: F401
    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False

GOOD = "<html><body><h1 id='t'>Dashboard</h1><nav>menu</nav></body></html>"
BAD = "<html><body><h1>Oops</h1><script>console.error('boom: x is undefined')</script><img src='/missing.png'></body></html>"
MOVED = "<html><body style='background:#000'><h1 id='t' style='color:#fff'>Dashboard</h1><nav>menu</nav></body></html>"


@unittest.skipUnless(HAVE_DEPS, "playwright and pillow not installed")
class VerifyPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from local_offload import verify_page
        cls.vp = verify_page
        cls.dir = tempfile.TemporaryDirectory()
        for name, html in {"good.html": GOOD, "bad.html": BAD, "moved.html": MOVED}.items():
            with open(os.path.join(cls.dir.name, name), "w") as f:
                f.write(html)
        handler = functools.partial(QuietHandler, directory=cls.dir.name)
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.dir.cleanup()

    def test_pass(self):
        r = self.vp.verify(f"{self.base}/good.html", texts=["Dashboard"], selectors=["nav"],
                           no_console_errors=True, no_failed_requests=True, timeout_s=5)
        self.assertTrue(r["pass"], r)
        self.assertNotIn("screenshot", r)

    def test_fail_reports_errors_and_saves_small_screenshot(self):
        shot = os.path.join(self.dir.name, "fail.png")
        r = self.vp.verify(f"{self.base}/bad.html", texts=["Dashboard"], no_console_errors=True,
                           no_failed_requests=True, timeout_s=2, screenshot_on_fail=shot)
        self.assertFalse(r["pass"])
        self.assertFalse(r["checks"]["text:Dashboard"])
        self.assertTrue(any("boom" in m for m in r["console_errors"]["first"]), r)
        self.assertGreaterEqual(r["failed_requests"]["count"], 1)
        from PIL import Image
        self.assertLessEqual(Image.open(r["screenshot"]).width, 800)

    def test_pixel_diff_baseline(self):
        base = os.path.join(self.dir.name, "baseline.png")
        r1 = self.vp.verify(f"{self.base}/good.html", baseline=base, timeout_s=5)
        self.assertEqual(r1.get("baseline_created"), base)
        r2 = self.vp.verify(f"{self.base}/good.html", baseline=base, timeout_s=5)
        self.assertTrue(r2["checks"]["pixel_diff"], r2)
        r3 = self.vp.verify(f"{self.base}/moved.html", baseline=base, max_diff_pct=1.0, timeout_s=5)
        self.assertFalse(r3["checks"]["pixel_diff"])
        self.assertGreater(r3["diff_pct"], 50)

    def test_unreachable(self):
        r = self.vp.verify("http://127.0.0.1:9/", timeout_s=2)
        self.assertFalse(r["pass"])
        self.assertFalse(r["checks"]["load"])

    def test_summary_line_is_short(self):
        r = self.vp.verify(f"{self.base}/bad.html", no_console_errors=True, timeout_s=2)
        line = self.vp.summary_line(r)
        self.assertTrue(line.startswith("verify-page FAIL"))
        self.assertLess(len(line), 600)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


if __name__ == "__main__":
    unittest.main()
