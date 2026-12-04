"""最後に使った種類を円グラフにして起動し、ガントを開くと、サンプルが入っているかを確かめる（別のプロセスで動かす）。"""
import os, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ["APPDATA"] = tempfile.mkdtemp()
import webview, handy_diagram as app
import handy_core.nodialog
api = app.Api()
api.set_prefs({"kind": "pie"})
w = webview.create_window("t", html=app.build_html(), js_api=api, width=1280, height=820)
api._window = w


def drive():
    time.sleep(7)
    w.evaluate_js("document.querySelector('#tabs .tab[data-k=gantt]').click(); null")
    time.sleep(3)
    n = w.evaluate_js("document.getElementById('txt').value.length")
    print("OK" if n > 20 else "NG: 入力が空 (%s)" % n, flush=True)
    os._exit(0)


threading.Thread(target=drive, daemon=True).start()
webview.start()
