#!/usr/bin/env python3
"""Turn organize-test/labels.json (+ inventory.json) into one local, private HTML page.
Usage: python3 make_view.py <organize-test folder> [mac home, default /Users/rhaveen]  -> writes organize.html there."""
import json, sys, os, html, pathlib
d = pathlib.Path(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/Claude Code/organize-test"))
HOME = sys.argv[2] if len(sys.argv) > 2 else "/Users/rhaveen"
labels = json.load(open(d / ("labels_v2.json" if (d / "labels_v2.json").exists() else "labels.json")))
inv = json.load(open(d / "inventory.json")) if (d / "inventory.json").exists() else {}
if isinstance(labels, dict):
    labels = labels.get("items") or labels.get("labels") or [dict(v, id=k) for k, v in labels.items()]
def pick(x, *keys, default=""):
    for k in keys:
        if isinstance(x, dict) and x.get(k) not in (None, ""): return x[k]
    return default
inv_items = {}
if isinstance(inv, dict):
    for src, arr in inv.items():
        if isinstance(arr, list):
            for i, it in enumerate(arr):
                if isinstance(it, dict): inv_items[pick(it, "id", default=f"{src}:{i}")] = dict(it, _src=src)
rows = []
for i, L in enumerate(labels):
    base = inv_items.get(pick(L, "id", "item_id"), {})
    item = {**base, **{k: v for k, v in L.items() if not isinstance(v, (dict, list))}}
    lab = L.get("label") if isinstance(L.get("label"), dict) else {}
    src = str(pick(item, "source", "_src", "kind", default="?")).lower()
    title = pick(item, "title", "name", "filename", "first_prompt", default="(untitled)")
    link = pick(item, "url", "href", default="")
    path = pick(item, "path", "file", default="")
    if not link and path: link = "file://" + str(path).replace(" ", "%20")
    if not link and src.startswith("download"):
        link = "file://" + HOME + "/Downloads/" + str(pick(item, "name", "filename") or title).replace(" ", "%20")
    action = str(pick(lab, "action") or pick(item, "action", default="?")).replace("quarantine_candidate", "maybe delete")
    group = str(pick(lab, "group") or pick(item, "group", default="other"))
    why = str(pick(lab, "why") or pick(item, "why", "reason", default=""))
    age = pick(item, "age_days", "days_since_modified", "days_since_last_activity", "days_since_activity", default="")
    size = pick(item, "size", "size_bytes", default="")
    app = "Chrome" if "tab" in src or "chrome" in src else "Claude" if "session" in src or "claude" in src else "Downloads" if "download" in src or "file" in src else src.title()
    rows.append(dict(i=i, app=app, src=src, title=str(title)[:160], link=link, action=action, group=group.strip()[:1].upper() + group.strip()[1:], why=why, age=age, size=size))
def score(r):
    a = {"finish": 0, "maybe delete": 1, "archive": 2, "learn": 3, "reference": 4}.get(r["action"], 5)
    try: age = float(r["age"])
    except Exception: age = 999
    return (a, age if r["action"] == "finish" else -age)
top = sorted(rows, key=score)[:10]
data = json.dumps(dict(rows=rows, top=[r["i"] for r in top]))
page = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Organize</title>
<style>
:root{--bg:#f6f5f1;--card:#fff;--fg:#1d1d1b;--mut:#6b6b66;--line:#e4e3df;--finish:#c2501f;--learn:#2d5fa8;--reference:#5d7a2f;--archive:#8a7656;--maybe:#9b2347;--ok:#2f7d4f}
@media(prefers-color-scheme:dark){:root{--bg:#141413;--card:#1e1e1c;--fg:#ecebe6;--mut:#9a9a93;--line:#2e2e2b}}
*{box-sizing:border-box}body{font:15px/1.45 -apple-system,system-ui,sans-serif;background:var(--bg);color:var(--fg);max-width:1040px;margin:0 auto;padding:24px}
h1{font-size:24px;margin:0}h2{font-size:15px;margin:0 0 10px;color:var(--mut);font-weight:600;text-transform:uppercase;letter-spacing:.04em}.mut{color:var(--mut)}
.top{display:flex;justify-content:space-between;align-items:end;gap:16px;flex-wrap:wrap}
.prog{flex:1;min-width:260px}.track{height:12px;background:var(--line);border-radius:99px;overflow:hidden;display:flex}.track span{display:block;height:100%}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:20px 0}@media(max-width:760px){.grid{grid-template-columns:1fr}}
.panel{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}
.bars div{display:grid;grid-template-columns:120px 1fr 34px;gap:8px;align-items:center;margin:5px 0;font-size:13px;cursor:pointer}
.bars i{display:block;height:14px;border-radius:4px}.bars .sel{font-weight:700}
.tri{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px;margin:20px 0;min-height:190px}
.tri .t{font-size:19px;font-weight:600;margin:8px 0}.tri a{color:inherit}.btns{display:flex;gap:10px;margin-top:16px;flex-wrap:wrap}
button{font:inherit;border:1px solid var(--line);border-radius:10px;padding:8px 16px;background:var(--card);color:inherit;cursor:pointer}
button.p{background:var(--ok);color:#fff;border-color:var(--ok)}button.p kbd{color:#fff;border-color:#fff8}kbd{font-size:11px;border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-left:6px;color:var(--mut)}
.tag{font-size:12px;padding:2px 9px;border-radius:6px;color:#fff;white-space:nowrap}
.finish{background:var(--finish)}.learn{background:var(--learn)}.reference{background:var(--reference)}.archive{background:var(--archive)}.maybe{background:var(--maybe)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.gc{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px}.gc h3{font-size:15px;margin:0 0 6px;display:flex;justify-content:space-between}
.it{display:flex;gap:6px;align-items:flex-start;font-size:13px;padding:4px 0;border-top:1px solid var(--line)}.it a{color:inherit}.it.st{opacity:.4;text-decoration:line-through}
.dot{width:8px;height:8px;border-radius:50%;margin-top:6px;flex:none}
.apps{display:flex;gap:10px;margin:18px 0 0;flex-wrap:wrap}.apps button{padding:10px 18px;border-radius:12px;font-weight:600}.apps button.on{background:var(--fg);color:var(--bg)}.apps small{font-weight:400;opacity:.7;margin-left:6px}
.filters{display:flex;gap:8px;margin:0 0 12px;flex-wrap:wrap}input[type=search]{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:inherit;flex:1;min-width:200px}
</style>
<div class=top><div><h1>Organize</h1><div class=mut id=sub></div></div>
<div class=prog><div class=track id=track></div><div class=mut id=ptext style="font-size:13px;margin-top:4px"></div></div></div>
<div class=apps id=apps></div>
<div class=tri id=tri></div>
<div class=grid><div class=panel><h2>By action</h2><div class=bars id=ba></div></div><div class=panel><h2>Biggest groups</h2><div class=bars id=bg></div></div></div>
<div class=filters><input type=search id=q placeholder="Search"><button id=clr>Show all</button></div>
<div class=cards id=cards></div>
<p class=mut style="font-size:13px">Nothing here changes your tabs or files. Your choices are saved in this browser only. "maybe delete" means move to a holding folder after you look.</p>
<script>
const D=__DATA__,K='organize-state-v2',S=JSON.parse(localStorage.getItem(K)||'{}');
const C={finish:'var(--finish)',learn:'var(--learn)',reference:'var(--reference)',archive:'var(--archive)','maybe delete':'var(--maybe)'};
const cls=a=>a.startsWith('maybe')?'maybe':a, esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let fA='',fG='',fApp='';const order=[...D.top,...D.rows.map(r=>r.i).filter(i=>!D.top.includes(i))];
const save=()=>localStorage.setItem(K,JSON.stringify(S));
const title=r=>r.link?`<a href="${esc(r.link)}" target=_blank rel=noopener>${esc(r.title)}</a>`:esc(r.title);
function next(){return order.find(i=>!S[i]&&(!fApp||D.rows[i].app===fApp))}
function set(i,v){if(i===undefined)return;S[i]=v;save();render()}
function render(){
 const n=D.rows.length,c={done:0,later:0,skip:0};Object.values(S).forEach(v=>c[v]++);const acted=c.done+c.later+c.skip;
 document.getElementById('sub').textContent=`${n} items from tabs, downloads and Claude sessions`;
 document.getElementById('track').innerHTML=`<span style="width:${c.done/n*100}%;background:var(--ok)"></span><span style="width:${c.later/n*100}%;background:var(--learn)"></span><span style="width:${c.skip/n*100}%;background:var(--mut)"></span>`;
 document.getElementById('ptext').textContent=`${acted} of ${n} triaged · ${c.done} done · ${c.later} later · ${c.skip} skipped`;
 const i=next(),r=D.rows[i],pos=D.top.indexOf(i);
 document.getElementById('tri').innerHTML=r?`<div class=mut style="font-size:13px">${pos>=0?`Top 10 · ${pos+1} of 10`:'Next item'} · ${esc(r.app)} · ${esc(r.group)}${r.age!==''?' · '+esc(r.age)+' days old':''}</div>
 <div class=t>${title(r)}</div><span class="tag ${cls(r.action)}">${esc(r.action)}</span> <span class=mut>${esc(r.why)}</span>
 <div class=btns><button class=p onclick="set(${i},'done')">Done<kbd>D</kbd></button><button onclick="set(${i},'later')">Later<kbd>L</kbd></button><button onclick="set(${i},'skip')">Skip<kbd>S</kbd></button>${r.link?`<button onclick="window.open('${esc(r.link)}','_blank')">Open<kbd>O</kbd></button>`:''}<button onclick="undo()">Undo<kbd>U</kbd></button></div>`
 :'<div class=t>All triaged. Nice.</div><div class=btns><button onclick="undo()">Undo last</button></div>';
 const ac={},gc={},apc={};D.rows.forEach(r=>apc[r.app]=(apc[r.app]||0)+1);
 document.getElementById('apps').innerHTML=[['','All',D.rows.length],...Object.entries(apc).sort((a,b)=>b[1]-a[1]).map(([k,v])=>[k,k,v])].map(([k,l,v])=>`<button data-app="${esc(k)}" class="${fApp===k?'on':''}">${esc(l)}<small>${v}</small></button>`).join('');
 D.rows.filter(r=>!fApp||r.app===fApp).forEach(r=>{ac[r.action]=(ac[r.action]||0)+1;gc[r.group]=(gc[r.group]||0)+1});
 const bars=(o,el,col,key)=>{const m=Math.max(...Object.values(o));document.getElementById(el).innerHTML=Object.entries(o).sort((a,b)=>b[1]-a[1]).slice(0,8).map(([k,v])=>`<div data-k="${esc(k)}" class="${(key==='a'?fA:fG)===k?'sel':''}"><span>${esc(k)}</span><i style="width:${v/m*100}%;background:${col(k)}"></i><span>${v}</span></div>`).join('')};
 bars(ac,'ba',k=>C[k]||'var(--mut)','a');bars(gc,'bg',()=>'var(--fg)','g');
 const q=document.getElementById('q').value.toLowerCase(),g={};
 D.rows.filter(r=>(!fApp||r.app===fApp)&&(!fA||r.action===fA)&&(!fG||r.group===fG)&&(!q||(r.title+' '+r.group+' '+r.why).toLowerCase().includes(q))).forEach(r=>(g[r.group]=g[r.group]||[]).push(r));
 document.getElementById('cards').innerHTML=Object.entries(g).sort((a,b)=>b[1].length-a[1].length).map(([k,v])=>`<div class=gc><h3><span>${esc(k)}</span><span class=mut>${v.length}</span></h3>${v.map(r=>`<div class="it ${S[r.i]?'st':''}" title="${esc(r.why)}"><span class=dot style="background:${C[r.action]||'var(--mut)'}"></span><span>${title(r)}</span></div>`).join('')}</div>`).join('')||'<p class=mut>Nothing matches.</p>';
}
const hist=[];const _set=set;set=(i,v)=>{hist.push(i);_set(i,v)};
function undo(){const i=hist.pop();if(i!==undefined){delete S[i];save();render()}}
document.getElementById('ba').onclick=e=>{const d=e.target.closest('[data-k]');if(d){fA=fA===d.dataset.k?'':d.dataset.k;render()}};
document.getElementById('bg').onclick=e=>{const d=e.target.closest('[data-k]');if(d){fG=fG===d.dataset.k?'':d.dataset.k;render()}};
document.getElementById('apps').onclick=e=>{const b=e.target.closest('[data-app]');if(b){fApp=b.dataset.app;fG='';render()}};
document.getElementById('q').oninput=render;document.getElementById('clr').onclick=()=>{fA=fG=fApp='';document.getElementById('q').value='';render()};
document.addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;const i=next(),k=e.key.toLowerCase();
 if(k==='d')set(i,'done');else if(k==='l')set(i,'later');else if(k==='s')set(i,'skip');else if(k==='u')undo();else if(k==='o'&&i!==undefined&&D.rows[i].link)window.open(D.rows[i].link,'_blank')});
render();
</script>"""
out = d / "organize.html"
out.write_text(page.replace("__DATA__", data.replace("</", "<\\/")))
print(out, len(rows), "items")
