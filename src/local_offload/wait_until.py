"""wait-until: poll a condition locally and report once.

Replaces agent loops such as "sleep 10; check status; sleep 10; check again",
where every check costs a full model turn. Standard library only.

Exit codes: 0 = condition met, 1 = timeout, 2 = error (bad arguments or a
condition that can never pass).
"""

from __future__ import annotations

import argparse
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

TAIL_LINES = 15


def _tail(text: str, n: int = TAIL_LINES) -> str:
    lines = (text or "").rstrip().splitlines()
    return "\n".join(lines[-n:])


class Check:
    """One attempt returns (ok, detail). detail is kept for the final report."""

    def describe(self) -> str:
        raise NotImplementedError

    def attempt(self) -> tuple[bool, str]:
        raise NotImplementedError


class CmdCheck(Check):
    def __init__(self, cmd: str, until_regex: str | None, until_exit: int | None, cmd_timeout: float):
        self.cmd = cmd
        self.regex = re.compile(until_regex, re.MULTILINE) if until_regex else None
        self.until_exit = until_exit if (until_exit is not None or until_regex) else 0
        self.cmd_timeout = cmd_timeout

    def describe(self) -> str:
        parts = [f"cmd `{self.cmd}`"]
        if self.regex:
            parts.append(f"output matches /{self.regex.pattern}/")
        if self.until_exit is not None:
            parts.append(f"exit code {self.until_exit}")
        return " and ".join(parts)

    def attempt(self) -> tuple[bool, str]:
        try:
            p = subprocess.run(self.cmd, shell=True, capture_output=True, text=True, timeout=self.cmd_timeout)
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or "") if isinstance(e.stdout, str) else ""
            return False, f"command timed out after {self.cmd_timeout:g}s\n{_tail(out)}"
        out = (p.stdout or "") + (p.stderr or "")
        ok = True
        if self.until_exit is not None and p.returncode != self.until_exit:
            ok = False
        if self.regex and not self.regex.search(out):
            ok = False
        return ok, f"exit {p.returncode}\n{_tail(out)}"


class UrlCheck(Check):
    def __init__(self, url: str, status: int, contains: str | None, req_timeout: float):
        if not re.match(r"^https?://", url):
            raise ValueError("--url must start with http:// or https://")
        self.url, self.status, self.contains, self.req_timeout = url, status, contains, req_timeout

    def describe(self) -> str:
        d = f"GET {self.url} returns {self.status}"
        return d + (f" and contains {self.contains!r}" if self.contains else "")

    def attempt(self) -> tuple[bool, str]:
        try:
            req = urllib.request.Request(self.url, headers={"User-Agent": "local-offload-wait-until"})
            with urllib.request.urlopen(req, timeout=self.req_timeout) as r:
                code, body = r.status, r.read(2_000_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            code, body = e.code, e.read(200_000).decode("utf-8", "replace") if e.fp else ""
        except Exception as e:  # connection refused, DNS, timeout
            return False, f"{type(e).__name__}: {e}"
        ok = code == self.status and (self.contains is None or self.contains in body)
        return ok, f"HTTP {code}" + ("" if ok else f"\n{_tail(body, 5)}")


class PortCheck(Check):
    def __init__(self, port: int, host: str):
        self.port, self.host = port, host

    def describe(self) -> str:
        return f"port {self.host}:{self.port} accepts connections"

    def attempt(self) -> tuple[bool, str]:
        try:
            with socket.create_connection((self.host, self.port), timeout=2):
                return True, "open"
        except OSError as e:
            return False, f"closed ({e.strerror or e})"


class FileCheck(Check):
    def __init__(self, path: str, contains: str | None):
        self.path, self.contains = path, contains

    def describe(self) -> str:
        return f"file {self.path} exists" + (f" and contains {self.contains!r}" if self.contains else "")

    def attempt(self) -> tuple[bool, str]:
        if not os.path.exists(self.path):
            return False, "missing"
        if self.contains is None:
            return True, "exists"
        try:
            with open(self.path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError as e:
            return False, f"unreadable: {e}"
        return (self.contains in text), ("found" if self.contains in text else f"text not found\n{_tail(text)}")


def run(check: Check, interval: float, timeout: float, backoff: float, max_interval: float,
        clock=time.monotonic, sleep=time.sleep) -> tuple[str, int, float, str]:
    start = clock()
    attempts, detail, wait = 0, "", interval
    while True:
        attempts += 1
        ok, detail = check.attempt()
        elapsed = clock() - start
        if ok:
            return "OK", attempts, elapsed, detail
        if elapsed + wait > timeout:
            return "TIMEOUT", attempts, elapsed, detail
        sleep(wait)
        wait = min(wait * backoff, max_interval)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="wait-until", description=__doc__.split("\n\n")[0])
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--cmd", help="shell command to run on each attempt")
    mode.add_argument("--url", help="http(s) URL to GET on each attempt")
    mode.add_argument("--port", type=int, help="TCP port that must accept connections")
    mode.add_argument("--file", help="path that must exist")
    p.add_argument("--until-regex", help="--cmd: pass when stdout+stderr matches this regex")
    p.add_argument("--until-exit", type=int, help="--cmd: pass when the exit code equals this (default 0)")
    p.add_argument("--status", type=int, default=200, help="--url: expected HTTP status (default 200)")
    p.add_argument("--contains", help="--url/--file: text that must appear")
    p.add_argument("--host", default="127.0.0.1", help="--port: host (default 127.0.0.1)")
    p.add_argument("--interval", type=float, default=5.0, help="seconds between attempts (default 5)")
    p.add_argument("--backoff", type=float, default=1.0, help="multiply the interval by this after each attempt (default 1)")
    p.add_argument("--max-interval", type=float, default=60.0, help="upper limit for the interval (default 60)")
    p.add_argument("--timeout", type=float, default=900.0, help="give up after this many seconds (default 900)")
    p.add_argument("--attempt-timeout", type=float, default=30.0, help="limit for one command or request (default 30)")
    return p


def main(argv: list[str] | None = None) -> int:
    p = build_parser()
    a = p.parse_args(argv)
    try:
        if a.cmd is not None:
            check: Check = CmdCheck(a.cmd, a.until_regex, a.until_exit, a.attempt_timeout)
        elif a.url is not None:
            check = UrlCheck(a.url, a.status, a.contains, a.attempt_timeout)
        elif a.port is not None:
            check = PortCheck(a.port, a.host)
        else:
            check = FileCheck(a.file, a.contains)
        if a.interval <= 0 or a.timeout <= 0 or a.backoff < 1:
            raise ValueError("--interval and --timeout must be > 0, --backoff must be >= 1")
    except (ValueError, re.error) as e:
        print(f"wait-until FAIL: {e}")
        return 2
    try:
        result, attempts, elapsed, detail = run(check, a.interval, a.timeout, a.backoff, a.max_interval)
    except KeyboardInterrupt:
        print("wait-until FAIL: interrupted")
        return 2
    print(f"wait-until {result}: {check.describe()} | {elapsed:.1f}s, {attempts} attempt(s)")
    if result != "OK" and detail:
        print("last attempt:\n" + _tail(detail))
    return 0 if result == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
