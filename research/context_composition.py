#!/usr/bin/env python3
"""What fills the context of long Claude Code sessions? Lifetime cost by content kind.
Reads ~/.claude/projects/**/*.jsonl locally, prints aggregates only."""
import json, os, sys, glob, time
from collections import defaultdict
from datetime import datetime
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 60
cut = time.time() - DAYS*86400
def ts(s):
    try: return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception: return 0
def tok(x): return len(x)//4 if isinstance(x, str) else len(json.dumps(x))//4
life = defaultdict(float); born = defaultdict(float); first_ctx = []; ctx_sum = 0; ncalls = 0
sess_peak = []; tool_in = defaultdict(float)
for f in glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True):
    if os.path.getmtime(f) < cut: continue
    resident = defaultdict(float); seen = set(); first = True; peak = 0; calls_here = 0
    for line in open(f, errors="ignore"):
        try: r = json.loads(line)
        except Exception: continue
        if r.get("isSidechain") or ts(r.get("timestamp", "")) < cut: continue
        if (r.get("type") == "system" and r.get("subtype") == "compact_boundary") or r.get("isCompactSummary"):
            resident = defaultdict(float)
        m = r.get("message") or {}
        kind_adds = []
        if r.get("type") == "attachment" and (r.get("attachment") or {}).get("type") == "prompt_snapshot":
            continue  # log copy of the system prompt, already inside the context size
        if r.get("type") == "attachment" or (r.get("type") == "system" and r.get("subtype") != "compact_boundary"):
            kind_adds.append(("system/attachment rows", tok(r.get("attachment") or r.get("content") or "")))
        if r.get("type") == "user":
            c = m.get("content")
            if isinstance(c, str):
                kind_adds.append(("user: injected tags/reminders" if c.lstrip().startswith("<") else "user: typed prompt", tok(c)))
            elif isinstance(c, list):
                for b in c:
                    if not isinstance(b, dict): continue
                    if b.get("type") == "tool_result":
                        cc = b.get("content"); n = 0
                        if isinstance(cc, str): n = tok(cc)
                        elif isinstance(cc, list):
                            for y in cc:
                                if isinstance(y, dict): n += 1600 if y.get("type") == "image" else tok(y.get("text", ""))
                        kind_adds.append(("tool results", n))
                    elif b.get("type") == "text":
                        t = b.get("text", "")
                        kind_adds.append(("user: injected tags/reminders" if t.lstrip().startswith("<") else "user: typed prompt", tok(t)))
                    elif b.get("type") == "image": kind_adds.append(("user: images", 1600))
        if r.get("type") == "assistant":
            for b in m.get("content") or []:
                if not isinstance(b, dict): continue
                t = b.get("type")
                if t == "text": kind_adds.append(("assistant: text", tok(b.get("text", ""))))
                elif t == "thinking": kind_adds.append(("assistant: thinking", tok(b.get("thinking", ""))))
                elif t == "tool_use":
                    n = tok(b.get("input", {})); kind_adds.append(("assistant: tool call inputs", n)); tool_in[b.get("name", "?")] += n
            mid = m.get("id"); u = m.get("usage") or {}
            if mid and mid not in seen and u:
                seen.add(mid)
                ctx = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                if first: first_ctx.append(ctx); first = False
                for k, v in resident.items(): life[k] += v
                ctx_sum += ctx; ncalls += 1; peak = max(peak, ctx); calls_here += 1
                life["(unexplained: system prompt, tool/skill defs, memory, other)"] += max(0, ctx - sum(resident.values()))
        for k, n in kind_adds: resident[k] += n; born[k] += n
    if calls_here: sess_peak.append((peak, calls_here))
T = sum(life.values()) or 1
print(f"{DAYS}d: {ncalls} main calls, mean context {ctx_sum/max(ncalls,1)/1000:.0f}k, median first-call context {sorted(first_ctx)[len(first_ctx)//2]/1000 if first_ctx else 0:.0f}k")
print("Share of re-sent context (token-calls) by kind:")
for k in sorted(life, key=lambda k: -life[k]): print(f"  {k:62} {life[k]/T:6.1%}   created {born[k]/1e6:6.2f}M tok")
print("Tool-call input size by tool (top 8, M tok):", {k: round(v/1e6, 2) for k, v in sorted(tool_in.items(), key=lambda x: -x[1])[:8]})
big = [p for p in sess_peak if p[0] > 150000]
print(f"Sessions: {len(sess_peak)}, peaked >150k: {len(big)}, >400k: {sum(1 for p in sess_peak if p[0] > 400000)}; calls in >150k sessions: {sum(c for _, c in big)}")
