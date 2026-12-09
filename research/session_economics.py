#!/usr/bin/env python3
"""Measure where Claude Code tokens go over the session lifetime.
Reads ~/.claude/projects/**/*.jsonl (local only). Prints aggregate numbers, no file contents.
Usage: python3 session_economics.py [days=60] [--samples]
"""
import json, os, sys, glob, time
from collections import defaultdict
from datetime import datetime

DAYS = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 60
SAMPLES = "--samples" in sys.argv
cut = time.time() - DAYS * 86400
W = dict(inp=1.0, cw5=1.25, cw1h=2.0, cr=0.1, out=5.0)  # API price ratios, Opus-like

def ts(s):
    try: return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception: return None

def text_len(c):
    if isinstance(c, str): return len(c)//4, 0
    t, img = 0, 0
    if isinstance(c, list):
        for b in c:
            if not isinstance(b, dict): continue
            if b.get("type") == "text": t += len(b.get("text", ""))//4
            elif b.get("type") == "image": img += 1
    return t, img

tot = defaultdict(float); gapcw = defaultdict(float); gapn = defaultdict(int)
ctxcost = defaultdict(float); tool_size = defaultdict(float); tool_life = defaultdict(float); tool_n = defaultdict(int)
cold_prompts = []; sessions = 0; calls = 0; big_rewrites = defaultdict(int)
for f in glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True):
    if os.path.getmtime(f) < cut: continue
    rows = []
    for line in open(f, errors="ignore"):
        try: rows.append(json.loads(line))
        except Exception: pass
    seen = set(); last_t = None; first_prompt = None; open_results = []  # (tool, tokens)
    tool_names = {}; sessions += 1
    for r in rows:
        if r.get("isSidechain"): continue
        t = ts(r.get("timestamp", "")) or 0
        if t < cut: continue
        if r.get("type") == "system" and r.get("subtype") == "compact_boundary": open_results = []
        if r.get("isCompactSummary"): open_results = []
        m = r.get("message") or {}
        if r.get("type") == "assistant":
            for b in m.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use": tool_names[b.get("id")] = b.get("name", "?")
            mid = m.get("id")
            if not mid or mid in seen: continue
            seen.add(mid); u = m.get("usage") or {}
            if not u: continue
            calls += 1
            cc = u.get("cache_creation") or {}
            cw1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
            cw5 = cc.get("ephemeral_5m_input_tokens", 0) or 0
            cwall = u.get("cache_creation_input_tokens", 0) or 0
            if not (cw1h or cw5): cw5 = cwall
            inp = u.get("input_tokens", 0) or 0; cr = u.get("cache_read_input_tokens", 0) or 0; out = u.get("output_tokens", 0) or 0
            cost = inp*W["inp"] + cw5*W["cw5"] + cw1h*W["cw1h"] + cr*W["cr"] + out*W["out"]
            for k, v in dict(inp=inp, cw5=cw5, cw1h=cw1h, cr=cr, out=out, cost=cost).items(): tot[k] += v
            gap = (t - last_t)/60 if last_t else -1
            b = "first" if gap < 0 else "<5m" if gap < 5 else "5-60m" if gap < 60 else ">60m"
            gapcw[b] += cw5*W["cw5"] + cw1h*W["cw1h"]; gapn[b] += 1
            if cw5 + cw1h > 50000: big_rewrites[b] += 1
            ctx = inp + cw5 + cw1h + cr
            cb = "<20k" if ctx < 2e4 else "20-50k" if ctx < 5e4 else "50-100k" if ctx < 1e5 else "100-150k" if ctx < 1.5e5 else ">150k"
            ctxcost[cb] += cost
            for tn, tok in open_results: tool_life[tn] += tok * W["cr"]
            last_t = t
        elif r.get("type") == "user":
            c = m.get("content")
            if isinstance(c, str) or (isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "text" for x in c) and not any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c)):
                txt = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                if txt.startswith("<") or "Caveat:" in txt[:40]: continue
                if first_prompt is None: first_prompt = txt
                if last_t and (t - last_t) > 3600 and sum(x[1] for x in open_results) > 0:
                    cold_prompts.append((round((t-last_t)/3600, 1), first_prompt[:100].replace("\n", " "), txt[:100].replace("\n", " ")))
            if isinstance(c, list):
                for x in c:
                    if isinstance(x, dict) and x.get("type") == "tool_result":
                        tn = tool_names.get(x.get("tool_use_id"), "?")
                        tl, im = text_len(x.get("content"))
                        tok = tl + im*1600
                        tool_size[tn] += tok; tool_n[tn] += 1; open_results.append((tn, tok))

print(f"window {DAYS}d, sessions {sessions}, main-chain API calls {calls}")
print("weighted cost units (API price ratios):", {k: round(v/1e6, 2) for k, v in tot.items()}, "(millions)")
print("\nCache WRITE cost by gap since previous call (share of total weighted cost):")
for b in ["first", "<5m", "5-60m", ">60m"]:
    print(f"  {b:6} calls {gapn[b]:6}  write cost {gapcw[b]/max(tot['cost'],1):6.1%}  rewrites>50k {big_rewrites[b]}")
print("\nWeighted cost by context size at call time:")
for b in ["<20k", "20-50k", "50-100k", "100-150k", ">150k"]:
    print(f"  {b:9} {ctxcost[b]/max(tot['cost'],1):6.1%}")
print("\nTool results: size when returned vs lifetime re-read cost (cache reads until compaction), top 15:")
for tn in sorted(tool_life, key=lambda k: -tool_life[k])[:15]:
    print(f"  {tn[:40]:40} n={tool_n[tn]:5}  returned {tool_size[tn]/1e6:6.2f}M tok  lifetime {tool_life[tn]/max(tot['cost'],1):6.1%} of cost  x{tool_life[tn]/max(tool_size[tn]*W['cr'],1):5.0f} re-reads")
print(f"\nPrompts typed after >60 min idle in a session with tool results in context: {len(cold_prompts)}")
if SAMPLES:
    for g, a, b in cold_prompts[-15:]:
        print(f"  [{g}h] FIRST: {a!r}\n         NEW:   {b!r}")
