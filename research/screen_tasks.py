#!/usr/bin/env python3
"""Which screen tasks does Claude do on this Mac, and what do they cost? Reads ~/.claude/projects locally."""
import json, os, sys, glob, time, re
from collections import defaultdict, Counter
from datetime import datetime
from urllib.parse import urlparse
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 60
cut = time.time() - DAYS*86400
SCREEN = re.compile(r"(browser|computer|chrome|screenshot|playwright|navigate|read_page|get_page_text|find|form_input|tabs_)", re.I)
W = dict(inp=1.0, cw=1.25, cr=0.1, out=5.0)
def ts(s):
    try: return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception: return 0
def urls(x, out):
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(v, str) and k in ("url", "href") and v.startswith("http"): out.append(urlparse(v).hostname or "?")
            else: urls(v, out)
    elif isinstance(x, list):
        for v in x: urls(v, out)
def actions(x, out):
    if isinstance(x, dict):
        a = x.get("action")
        if isinstance(a, str): out.append(a)
        for v in x.values():
            if isinstance(v, (dict, list)): actions(v, out)
    elif isinstance(x, list):
        for v in x: actions(v, out)
sessions = {}; total_cost = 0; hosts = Counter(); acts = Counter(); tools = Counter()
for f in glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True):
    if os.path.getmtime(f) < cut: continue
    seen = set(); first = None; sid = None; s = dict(cost=0.0, calls=0, screen_calls=0, screen_cost=0.0, hosts=Counter())
    for line in open(f, errors="ignore"):
        try: r = json.loads(line)
        except Exception: continue
        if r.get("isSidechain") or ts(r.get("timestamp", "")) < cut: continue
        sid = sid or r.get("sessionId")
        m = r.get("message") or {}
        if r.get("type") == "user" and first is None:
            c = m.get("content")
            t = c if isinstance(c, str) else " ".join(b.get("text", "") for b in (c or []) if isinstance(b, dict) and b.get("type") == "text")
            if t and not t.lstrip().startswith("<"): first = t[:90].replace("\n", " ")
        if r.get("type") == "assistant":
            blocks = [b for b in (m.get("content") or []) if isinstance(b, dict) and b.get("type") == "tool_use" and SCREEN.search(b.get("name", ""))]
            for b in blocks:
                tools[b["name"]] += 1; h = []; urls(b.get("input"), h); a = []; actions(b.get("input"), a)
                for x in h: s["hosts"][x] += 1
                acts.update(a)
            mid = m.get("id"); u = m.get("usage") or {}
            if mid and mid not in seen and u:
                seen.add(mid)
                c = (u.get("input_tokens") or 0)*W["inp"] + (u.get("cache_creation_input_tokens") or 0)*W["cw"] + (u.get("cache_read_input_tokens") or 0)*W["cr"] + (u.get("output_tokens") or 0)*W["out"]
                s["cost"] += c; s["calls"] += 1; total_cost += c
                if blocks: s["screen_calls"] += 1; s["screen_cost"] += c
    if sid and s["calls"] and (sid not in sessions or sessions[sid]["calls"] < s["calls"]):
        s["first"] = first or ""; sessions[sid] = s
tot_screen = sum(s["screen_cost"] for s in sessions.values()); total_cost = sum(s["cost"] for s in sessions.values()) or 1
print(f"{DAYS}d, {len(sessions)} unique sessions. Calls that used a screen tool: {sum(s['screen_calls'] for s in sessions.values())}, cost share {tot_screen/total_cost:.1%}")
print("Screen tools:", tools.most_common(12))
print("Actions:", acts.most_common(15))
for s in sessions.values(): hosts.update(s["hosts"])
print("Hosts (counts):", [(h if h in ("localhost", "127.0.0.1") or h.endswith((".github.io", ".vercel.app")) else h, n) for h, n in hosts.most_common(25)])
print("\nTop 25 sessions by screen cost: share | screen calls | top hosts | first prompt")
for s in sorted(sessions.values(), key=lambda s: -s["screen_cost"])[:25]:
    if not s["screen_calls"]: break
    print(f"  {s['screen_cost']/total_cost:5.1%} | {s['screen_calls']:4} | {','.join(h for h, _ in s['hosts'].most_common(3))[:60]} | {s['first']!r}")
