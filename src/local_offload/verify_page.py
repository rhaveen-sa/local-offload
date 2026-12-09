"""verify-page: check a web page with Playwright and print one compact result.

Replaces agent loops such as "take a screenshot, look at it, wait, take
another one" for questions a browser can answer without a model: did the page
load, is this text or element there, were there console errors or failed
requests, did the layout change against a baseline. A screenshot is saved only
when a check fails, downscaled, so the agent looks at an image only when it
must.

Exit codes: 0 = all checks passed, 1 = a check failed, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

MAX_SHOT_WIDTH = 800
MAX_MSG = 160


def _short(s: str, n: int = MAX_MSG) -> str:
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def pixel_diff_pct(png_a: bytes | str, png_b: bytes | str) -> float:
    """Percent of pixels that differ (any channel diff > 16). Sizes must match."""
    import io

    from PIL import Image, ImageChops

    def load(x):
        return Image.open(io.BytesIO(x) if isinstance(x, (bytes, bytearray)) else x).convert("RGB")

    a, b = load(png_a), load(png_b)
    if a.size != b.size:
        b = b.resize(a.size)
    diff = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 16 else 0)
    hist = diff.histogram()
    changed = hist[255]
    return 100.0 * changed / (a.size[0] * a.size[1])


def save_small_png(png: bytes, path: str) -> str:
    import io

    from PIL import Image

    img = Image.open(io.BytesIO(png))
    if img.width > MAX_SHOT_WIDTH:
        img = img.resize((MAX_SHOT_WIDTH, round(img.height * MAX_SHOT_WIDTH / img.width)))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    img.save(path, optimize=True)
    return path


def verify(url: str, texts=(), selectors=(), no_console_errors=False, no_failed_requests=False,
           timeout_s: float = 30.0, baseline: str | None = None, max_diff_pct: float = 1.0,
           screenshot_on_fail: str | None = None, viewport=(1280, 800), full_page=False) -> dict:
    from playwright.sync_api import Error as PWError
    from playwright.sync_api import sync_playwright

    t0 = time.monotonic()
    res: dict = {"url": url, "pass": False, "checks": {}}
    console_errors: list[str] = []
    failed: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": viewport[0], "height": viewport[1]})
            page.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
            page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))
            page.on("requestfailed", lambda r: failed.append(f"{r.method} {r.url} ({r.failure})"))
            page.on("response", lambda r: r.status >= 400 and failed.append(f"{r.status} {r.url}"))
            ms = int(timeout_s * 1000)
            try:
                resp = page.goto(url, wait_until="load", timeout=ms)
                res["checks"]["load"] = bool(resp is None or resp.ok)
                res["status"] = resp.status if resp else None
            except PWError as e:
                res["checks"]["load"] = False
                res["error"] = _short(e)
            if res["checks"]["load"]:
                try:
                    page.wait_for_load_state("networkidle", timeout=min(ms, 10_000))
                except PWError:
                    pass  # long-polling pages never go idle; the other checks still run
                for t in texts:
                    try:
                        page.get_by_text(t).first.wait_for(state="visible", timeout=ms)
                        res["checks"][f"text:{_short(t, 40)}"] = True
                    except PWError:
                        res["checks"][f"text:{_short(t, 40)}"] = False
                for s in selectors:
                    try:
                        page.wait_for_selector(s, state="visible", timeout=ms)
                        res["checks"][f"selector:{_short(s, 40)}"] = True
                    except PWError:
                        res["checks"][f"selector:{_short(s, 40)}"] = False
            if no_console_errors:
                res["checks"]["no_console_errors"] = not console_errors
            if no_failed_requests:
                res["checks"]["no_failed_requests"] = not failed
            shot = None
            if baseline:
                shot = page.screenshot(full_page=full_page)
                if os.path.exists(baseline):
                    pct = pixel_diff_pct(shot, baseline)
                    res["diff_pct"] = round(pct, 3)
                    res["checks"]["pixel_diff"] = pct <= max_diff_pct
                else:
                    with open(baseline, "wb") as f:
                        f.write(shot)
                    res["baseline_created"] = baseline
            res["pass"] = all(res["checks"].values())
            if not res["pass"] and screenshot_on_fail:
                try:
                    shot = shot or page.screenshot(full_page=full_page)
                    res["screenshot"] = save_small_png(shot, screenshot_on_fail)
                except PWError as e:
                    res["screenshot_error"] = _short(e)
        finally:
            browser.close()
    if console_errors:
        res["console_errors"] = {"count": len(console_errors), "first": [_short(m) for m in console_errors[:3]]}
    if failed:
        res["failed_requests"] = {"count": len(failed), "first": [_short(m) for m in failed[:3]]}
    res["seconds"] = round(time.monotonic() - t0, 2)
    return res


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="verify-page", description=__doc__.split("\n\n")[0])
    p.add_argument("--url", required=True)
    p.add_argument("--wait-for-text", action="append", default=[], metavar="TEXT", help="visible text that must appear (repeatable)")
    p.add_argument("--selector", action="append", default=[], metavar="CSS", help="CSS selector that must be visible (repeatable)")
    p.add_argument("--no-console-errors", action="store_true", help="fail on console errors or uncaught page errors")
    p.add_argument("--no-failed-requests", action="store_true", help="fail on failed requests or HTTP status >= 400")
    p.add_argument("--timeout", type=float, default=30.0, help="seconds per wait (default 30)")
    p.add_argument("--baseline", help="PNG to compare against; created if missing")
    p.add_argument("--max-diff-pct", type=float, default=1.0, help="allowed changed pixels in percent (default 1)")
    p.add_argument("--screenshot-on-fail", metavar="PATH", help=f"save a screenshot (max {MAX_SHOT_WIDTH}px wide) only if a check fails")
    p.add_argument("--viewport", default="1280x800", help="WIDTHxHEIGHT (default 1280x800)")
    p.add_argument("--full-page", action="store_true", help="screenshots cover the full page")
    p.add_argument("--json", action="store_true", help="print the full JSON result instead of the summary line")
    return p


def summary_line(r: dict) -> str:
    bits = [("PASS" if r["pass"] else "FAIL"), r["url"]]
    bits.append(", ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in r["checks"].items()))
    if "diff_pct" in r:
        bits.append(f"diff={r['diff_pct']}%")
    if "console_errors" in r:
        bits.append(f"console_errors={r['console_errors']['count']}: " + " | ".join(r["console_errors"]["first"]))
    if "failed_requests" in r:
        bits.append(f"failed_requests={r['failed_requests']['count']}: " + " | ".join(r["failed_requests"]["first"]))
    for k in ("error", "baseline_created", "screenshot", "screenshot_error"):
        if k in r:
            bits.append(f"{k}={r[k]}")
    bits.append(f"{r['seconds']}s")
    return "verify-page " + " · ".join(bits)


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        w, h = (int(x) for x in a.viewport.lower().split("x"))
    except ValueError:
        print("verify-page FAIL: --viewport must look like 1280x800")
        return 2
    try:
        r = verify(a.url, a.wait_for_text, a.selector, a.no_console_errors, a.no_failed_requests, a.timeout,
                   a.baseline, a.max_diff_pct, a.screenshot_on_fail, (w, h), a.full_page)
    except ImportError as e:
        print(f"verify-page FAIL: missing dependency ({e}). Install with: pip install 'local-offload[page]' && playwright install chromium")
        return 2
    except Exception as e:
        print(f"verify-page FAIL: {type(e).__name__}: {_short(e)}")
        return 2
    print(json.dumps(r, ensure_ascii=False) if a.json else summary_line(r))
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
