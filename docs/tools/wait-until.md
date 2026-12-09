# wait-until

Polls a condition locally and reports once. It replaces agent loops such as "sleep 10, check, sleep 10, check again", where every check costs a full model turn.

Standard library only, Python 3.10+.

## Examples

```bash
# A dev server is up and serving the right page
wait-until --url http://localhost:3000 --contains "Welcome" --timeout 120

# A database accepts connections
wait-until --port 5432 --timeout 60

# A build wrote its output
wait-until --file dist/index.html --timeout 300

# A CI run finished, checking every 15 s for up to 30 min
wait-until --cmd "gh run view 123 --json status -q .status" --until-regex "^completed$" --interval 15 --timeout 1800

# A health endpoint, with backoff
wait-until --cmd "curl -s localhost:8000/health" --until-regex '"ok"' --interval 2 --backoff 1.5
```

## Output

On success, one line:

```text
wait-until OK: GET http://localhost:3000 returns 200 and contains 'Welcome' | 10.2s, 3 attempt(s)
```

On timeout, one line plus the last lines of the last attempt, so the agent can see why:

```text
wait-until TIMEOUT: port 127.0.0.1:5432 accepts connections | 60.1s, 12 attempt(s)
last attempt:
closed (Connection refused)
```

## Conditions

Pick exactly one:

| Option | Passes when |
|---|---|
| `--cmd CMD` | the shell command exits with `--until-exit` (default 0) and, if given, its output matches `--until-regex` |
| `--url URL` | a GET returns `--status` (default 200) and, if given, the body contains `--contains` |
| `--port PORT` | a TCP connection to `--host` (default 127.0.0.1) succeeds |
| `--file PATH` | the file exists and, if given, contains `--contains` |

## Timing

| Option | Default | Meaning |
|---|---|---|
| `--interval` | 5 | seconds between attempts |
| `--backoff` | 1 | multiply the interval by this after each attempt |
| `--max-interval` | 60 | upper limit for the interval |
| `--timeout` | 900 | give up after this many seconds |
| `--attempt-timeout` | 30 | limit for one command or request |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | condition met |
| 1 | timeout |
| 2 | bad arguments, or a condition that can never pass |

!!! tip
    For long waits, run it in the background if your agent harness supports that, and do other work meanwhile.
