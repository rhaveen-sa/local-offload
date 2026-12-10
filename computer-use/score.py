"""Score one log folder: python3 score.py logs4"""
import json, glob, sys, statistics
from collections import Counter
d = sys.argv[1]; rows = []
for f in sorted(glob.glob(f"{d}/[a-o]_r[12].json")):
    l = json.load(open(f)); rows.append(l)
    hr = (l.get("handoff") or {}).get("reason", "")
    print(f'{l["chore"]} {l["run"]} {l["outcome"]:16} steps={l["n_steps"]:2} {l["secs"]:5.0f}s  {hr[:90]}')
dev = [r for r in rows if r["chore"] in "abcde"]; held = [r for r in rows if r["chore"] not in "abcde"]
for name, rs in (("dev", dev), ("held", held), ("all", rows)):
    if not rs: continue
    c = Counter(r["outcome"] for r in rs)
    ok = c["verified_success"] + c["correct_handoff"]
    print(f"{name}: correct {ok}/{len(rs)}  wrong {c['wrong_answer']}  handoff {c['handoff']}  median {statistics.median(r['secs'] for r in rs):.0f}s  median steps {statistics.median(r['n_steps'] for r in rs)}")
S = [json.load(open(f)) for f in glob.glob(f"{d}/summary_*.json")]
if S: print("peak GB", max(s["peak_mem_gb"] for s in S), "min free GB", min(s["min_free_gb"] for s in S))
