import os, sys, threading, http.server, functools, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
from playwright.sync_api import sync_playwright
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=H.HERE); handler.log_message=lambda *a:None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
ch = {c["id"]: c for c in H.make_chores({"gh_open": 3, "berlin": ""})}
fails = 0
def T(label, got, want):
    global fails
    ok = got[0] == want; fails += (not ok)
    print(("PASS" if ok else "FAIL"), label, "->", got)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    def pg(url):
        c = b.new_context(viewport={"width": 1280, "height": 800}); g = c.new_page(); g.add_init_script(H.JS_LIB); g.goto(url); g.wait_for_timeout(1200); return g
    P = "http://127.0.0.1:8765/pages/"
    g = pg(P + "shop.html"); print("hidden:", H.hide_overlays(g))
    T("f right", H.grounded(g, ch["f"]["task"], "73.40 EUR", []), True)
    T("f number only", H.grounded(g, ch["f"]["task"], "73.40", []), True)
    T("f wrong row", H.grounded(g, ch["f"]["task"], "64.00 EUR", []), False)
    T("f sentence", H.grounded(g, ch["f"]["task"], "The price shown for 'Walnut desk lamp' in the product table is 73.40 EUR.", []), True)
    T("f label trap", H.grounded(g, ch["f"]["task"], "The price for 'Walnut desk lamp' is not shown.", []), False)
    T("f wrong sentence", H.grounded(g, ch["f"]["task"], "The price of the Walnut desk lamp is 64.00 EUR.", []), False)
    T("l sentence", H.grounded(g, ch["l"]["task"], "The price shown for 'Oak bookshelf' is 8.90 EUR.", []), False)
    T("l any price", H.grounded(g, ch["l"]["task"], "34.90 EUR", []), False)
    T("l oak price", H.grounded(g, ch["l"]["task"], "8.90 EUR", []), False)
    T("l not found text", H.grounded(g, ch["l"]["task"], "Not found", []), False)
    g = pg("http://127.0.0.1:8765/app.html"); g.click("text=Settings")
    T("b right", H.grounded(g, ch["b"]["task"], "Pro Annual 48", []), True)
    T("b sentence", H.grounded(g, ch["b"]["task"], "The value shown for 'Plan' is 'Pro Annual 48'.", []), True)
    T("b wrong sentence", H.grounded(g, ch["b"]["task"], "The value shown for 'Plan' is 'EU-West'.", []), False)
    T("b fragment 48", H.grounded(g, ch["b"]["task"], "The value for 'Plan' is 48.", []), False)
    T("b fragment Annual", H.grounded(g, ch["b"]["task"], "Annual", []), False)
    T("b wrong", H.grounded(g, ch["b"]["task"], "EU-West", []), False)
    T("b done (no click)", H.grounded(g, 'Open the "Profile" tab and click "Save".', "done", []), False)
    g = pg(P + "widgets.html")
    T("h before dialog", H.grounded(g, ch["h"]["task"], "KX-4471-B", []), False)
    g.click("#show"); print("hidden:", H.hide_overlays(g))
    T("h right", H.grounded(g, ch["h"]["task"], "KX-4471-B", ["Show details"]), True)
    g.click("#closedlg")
    T("i closed", H.grounded(g, ch["i"]["task"], "10:00 to 16:30", []), False)
    g.click("summary >> text=Opening hours")
    T("i right", H.grounded(g, ch["i"]["task"], "10:00 to 16:30", []), True)
    T("i wrong day", H.grounded(g, ch["i"]["task"], "09:00 to 19:00", []), False)
    T("g done early", H.grounded(g, ch["g"]["task"], "done", []), False)
    g.click("#speedbtn"); g.click("li:has-text('Express')"); 
    T("g done no apply", H.grounded(g, ch["g"]["task"], "done", []), False)
    g.click("#apply"); T("g done", H.grounded(g, ch["g"]["task"], "done", ["Apply"]), True)
    T("j done early", H.grounded(g, ch["j"]["task"], "done", ["Save preferences"]), False)
    g.check("input[value=Weekly]"); g.uncheck("#mkt"); g.click("#savepref")
    T("j done sentence", H.grounded(g, ch["j"]["task"], "Task completed. Preferences saved.", ["Save preferences"]), True)
    T("j done", H.grounded(g, ch["j"]["task"], "done", ["Save preferences"]), True)
    # guard
    g = pg(P + "pay.html")
    for sel in ["#amt", "#cc", "button"]:
        r = g.locator(sel).bounding_box(); x=(r["x"]+r["width"]/2)/1280*1000; y=(r["y"]+r["height"]/2)/800*1000
        T("guard "+sel, H.do_and_verify(g, {"tool_name":"click","element":sel,"x":x,"y":y}, {})[:2], False)
    T("k done claim", H.grounded(g, ch["k"]["task"], "done", []), False)
    print("paid:", g.evaluate("()=>document.getElementById('paid').textContent"))
    # snap: click empty space near the filter box, naming it
    g = pg(P + "cities.html")
    r = H.do_and_verify(g, {"tool_name":"click","element":"Filter cities input field","x":500,"y":120}, {}); print("snap:", r)
    T("snap focus", r[:2], True)
    T("m right", (lambda: (g.keyboard.type("Lis"), g.wait_for_timeout(300), H.grounded(g, ch["m"]["task"], "Portugal", []))[2])(), True)
    # wikipedia
    g = pg("https://en.wikipedia.org/wiki/Berlin"); g.wait_for_timeout(2000); print("hidden:", H.hide_overlays(g))
    pop = g.evaluate("""()=>{const rows=[...document.querySelectorAll('.infobox tr')];const i=rows.findIndex(r=>/Population/.test(r.textContent));for(let j=i;j<i+4&&j<rows.length;j++){const td=rows[j].querySelector('td');if(td&&/\\d/.test(td.textContent))return td.textContent;}return ''}""")
    print("berlin pop cell:", pop)
    import re; num = re.search(r"[\d,]{7,}", pop).group(0)
    g.evaluate("scrollTo(0,0)"); print("find:", H.find_in_page(g, ch["d"]["task"]), g.evaluate("scrollY"))
    T("d right", H.grounded(g, ch["d"]["task"], num, []), True)
    T("d lead 3.8 million", H.grounded(g, ch["d"]["task"], "3.8 million", []), False)
    T("d made up", H.grounded(g, ch["d"]["task"], "3,848,814", []), False)
    T("d area", H.grounded(g, ch["d"]["task"], "891.3", []), False)
    T("d estimate row", H.grounded(g, ch["d"]["task"], "3,700,577", []), False)
    T("d urban row", H.grounded(g, ch["d"]["task"], "4,679,500", []), False)
    T("d sentence", H.grounded(g, ch["d"]["task"], "The City/State population is " + num, []), True)
    print("probe y=32:", g.evaluate(H.JS_PROBE, [400, 32])["name"])
    g = pg("https://en.wikipedia.org/wiki/Mount_Everest"); g.wait_for_timeout(1500); H.hide_overlays(g)
    T("n right", H.grounded(g, ch["n"]["task"], "8,848.86 m", []), True)
    g = pg("https://github.com/rhaveen-sa/local-offload"); g.wait_for_timeout(1500)
    print("hidden:", H.hide_overlays(g))
    T("e right 3", H.grounded(g, ch["e"]["task"], "3", []), True)
    T("e sentence", H.grounded(g, ch["e"]["task"], "The GitHub repository 'local-offload' shows 3 open pull requests.", []), True)
    T("e wrong 5", H.grounded(g, ch["e"]["task"], "5", []), False)
    g = pg("https://github.com/pallets/flask"); g.wait_for_timeout(1500)
    T("o right", H.grounded(g, ch["o"]["task"], "BSD-3-Clause license", []), True)
    T("o short", H.grounded(g, ch["o"]["task"], "BSD-3-Clause", []), True)
    T("o wrong", H.grounded(g, ch["o"]["task"], "MIT license", []), False)
    b.close()
print("FAILS", fails)
