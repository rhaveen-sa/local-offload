import http.server
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from local_offload import wait_until as wu  # noqa: E402

BIN = os.path.join(ROOT, "bin", "wait-until")


def cli(*args):
    p = subprocess.run([sys.executable, BIN, *args], capture_output=True, text=True, timeout=60)
    return p.returncode, p.stdout


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ready":
            body, code = b"status: ready", 200
        else:
            body, code = b"not here", 404
        self.send_response(code)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class WaitUntilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_url_ok_with_contains(self):
        code, out = cli("--url", f"http://127.0.0.1:{self.port}/ready", "--contains", "ready", "--interval", "0.1", "--timeout", "3")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("wait-until OK"))

    def test_url_timeout_on_404(self):
        code, out = cli("--url", f"http://127.0.0.1:{self.port}/nope", "--interval", "0.1", "--timeout", "0.5")
        self.assertEqual(code, 1, out)
        self.assertIn("TIMEOUT", out)
        self.assertIn("HTTP 404", out)

    def test_port_open_and_closed(self):
        self.assertEqual(cli("--port", str(self.port), "--timeout", "2")[0], 0)
        s = socket.socket(); s.bind(("127.0.0.1", 0)); free = s.getsockname()[1]; s.close()
        self.assertEqual(cli("--port", str(free), "--interval", "0.1", "--timeout", "0.4")[0], 1)

    def test_file_appears_later(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "done.txt")
            def write():
                with open(path, "w") as f:
                    f.write("build finished")
            threading.Timer(0.4, write).start()
            code, out = cli("--file", path, "--contains", "finished", "--interval", "0.1", "--timeout", "5")
            self.assertEqual(code, 0, out)
            self.assertIn("attempt", out)

    def test_cmd_regex_and_exit(self):
        with tempfile.TemporaryDirectory() as d:
            counter = os.path.join(d, "n")
            # A fake job that reports "running" twice and then "completed".
            cmd = (f"n=$(cat {counter} 2>/dev/null || echo 0); n=$((n+1)); echo $n > {counter}; "
                   f"if [ $n -ge 3 ]; then echo completed; else echo running; fi")
            code, out = cli("--cmd", cmd, "--until-regex", "^completed$", "--interval", "0.05", "--timeout", "5")
            self.assertEqual(code, 0, out)
            self.assertIn("3 attempt(s)", out)

    def test_cmd_failure_shows_only_tail(self):
        cmd = "for i in $(seq 1 40); do echo line$i; done; exit 3"
        code, out = cli("--cmd", cmd, "--interval", "0.05", "--timeout", "0.2")
        self.assertEqual(code, 1)
        self.assertIn("line40", out)
        self.assertNotIn("line10\n", out)  # only the last lines are printed

    def test_bad_args(self):
        self.assertEqual(cli("--url", "localhost:1", "--timeout", "1")[0], 2)
        self.assertEqual(cli("--cmd", "true", "--until-regex", "(", "--timeout", "1")[0], 2)

    def test_backoff_and_timeout_logic(self):
        t = [0.0]
        waits = []

        class Never(wu.Check):
            def attempt(self):
                return False, "no"

        def sleep(s):
            waits.append(s); t[0] += s

        result, attempts, _, _ = wu.run(Never(), 1, 20, 2, 5, clock=lambda: t[0], sleep=sleep)
        self.assertEqual(result, "TIMEOUT")
        self.assertEqual(waits[:4], [1, 2, 4, 5])

    def test_no_env_echo(self):
        os.environ["LO_TEST_SECRET"] = "s3cr3t-value"
        code, out = cli("--cmd", "true", "--timeout", "1")
        self.assertNotIn("s3cr3t-value", out)


if __name__ == "__main__":
    unittest.main()
