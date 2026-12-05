"""Mermaid の書き方を、実際に描いて確かめる道具（試験ではない）。

    .venv\Scripts\python tests\render_probe.py 12 cases.json     # {"名前": "コード", ...}

結果は、名前ごとに OK / NG（エラー文）で出す。構文を、推測でなく、描いて確かめるために使う。
"""
import json
import os
import sys
import tempfile
import threading
import time

import webview

ver, cases_path = sys.argv[1], sys.argv[2]
cases = json.load(open(cases_path, encoding="utf-8"))
js = open(os.path.join("vendor", "mermaid12.min.js" if ver == "12" else "mermaid.min.js"), encoding="utf-8").read()
html = "<html><body><script>" + js + "</script><div id=out></div></body></html>"
path = os.path.join(tempfile.mkdtemp(), "p.html")
open(path, "w", encoding="utf-8").write(html)
w = webview.create_window("probe", url=path, width=900, height=600)


def drive():
    time.sleep(4)
    w.evaluate_js("window.__res = null; (async () => { mermaid.initialize({startOnLoad:false, securityLevel:'strict', suppressErrorRendering:true}); const cases = %s; const res = {}; let i = 0;"
                  " for (const [k, v] of Object.entries(cases)) { try { await mermaid.parse(v); const r = await mermaid.render('p' + (++i), v); res[k] = 'OK ' + [...new Set(r.svg.match(/usecase-[a-z-]+/g) || [])].filter(x => /actor-(normal|hollow|awesome|icon)|business|ellipse|rect|boundary/.test(x)).join(',') + ' vb=' + ((r.svg.match(/viewBox=.([0-9. -]*)/) || [])[1]); } catch (e) { res[k] = 'NG ' + String((e && (e.message || e.str)) || e).split(String.fromCharCode(10))[0].slice(0, 160); } } window.__res = res; })(); null" % json.dumps(cases))
    for _ in range(120):
        r = w.evaluate_js("JSON.stringify(window.__res)")
        if r and r != "null":
            for k, v in json.loads(r).items():
                print(k, "->", v, flush=True)
            break
        time.sleep(.5)
    os._exit(0)


threading.Thread(target=drive, daemon=True).start()
webview.start()
