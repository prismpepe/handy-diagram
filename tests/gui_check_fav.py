"""「★ よく使う」の登録・並べ替え・保存と、複数のウィンドウでの取り込みを、実際の画面で確かめる。

    .venv\\Scripts\\python tests\\gui_check_fav.py

ほかのウィンドウの変更は、設定を直接書き換えて真似る。設定の置き場所は一時フォルダーへ向ける（利用者の設定を書き換えない）。
"""
import json
import os
import sys
import tempfile
import threading
import time

sys.path.insert(0, '.')
sys.path.insert(0, 'tests')
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='hd_appdata_')
import webview
import handy_diagram as app
import handy_core.nodialog  # noqa: F401  OS のダイアログを出さない

api = app.Api()
w = webview.create_window('t', html=app.build_html(), js_api=api, width=1280, height=820, x=20, y=20)
api._window = w
results = []


def js(code):
    return w.evaluate_js(code)


def check(name, got, want):
    ok = got == want
    results.append(ok)
    print(('OK ' if ok else 'NG ') + name + ('' if ok else '\n    実際: %r\n    期待: %r' % (got, want)), flush=True)


def wait(code, timeout=40):
    t = time.time()
    while time.time() - t < timeout:
        try:
            if js(code):
                return True
        except Exception:
            pass
        time.sleep(.2)
    return False


favs = lambda: js("JSON.stringify(favs)")
favtabs = lambda: js("JSON.stringify(Array.from(document.querySelectorAll('#tabs .favg .tab')).map(b => b.dataset.k))")
star = lambda: js("document.getElementById('btnFav').textContent")


def drive():
    time.sleep(6)
    js("selectKind('flowchart'); null"); time.sleep(.5)
    check("登録前は ☆ で、よく使うは空", [star(), favs()], ['☆', '[]'])
    js("document.getElementById('btnFav').click(); null"); time.sleep(.6)
    check("☆ を押すと ★ になり、設定にも保存される", [star(), favtabs(), api.get_prefs().get('favs')], ['★', '["flowchart"]', 'flowchart'])
    js("selectKind('gantt'); toggleFav('gantt'); selectKind('er'); toggleFav('er'); null"); time.sleep(.8)
    check("登録した順に並ぶ", favtabs(), '["flowchart","gantt","er"]')
    js("moveFav('er', -1); null"); time.sleep(.5)
    check("並びを変えられる（保存もされる）", [favtabs(), api.get_prefs().get('favs')], ['["flowchart","er","gantt"]', 'flowchart,er,gantt'])
    for k in ('sequence', 'class', 'state', 'mindmap', 'timeline', 'pie', 'radar', 'quadrant', 'kanban'):
        js("toggleFav('%s'); null" % k)
    time.sleep(1.0)
    n = len(json.loads(favs()))
    js("toggleFav('journey'); null"); time.sleep(.4)
    check("登録は 12 個まで（超えては入らない）", [n, len(json.loads(favs()))], [12, 12])
    # 複数のウィンドウ
    api.set_prefs({'favs': 'pie,mindmap'}); time.sleep(.2)
    js("toggleFav('radar'); null"); time.sleep(.6)
    check("ほかのウィンドウで登録した図を消さずに、自分の変更を重ねる", [favs(), api.get_prefs().get('favs')], ['["pie","mindmap","radar"]', 'pie,mindmap,radar'])
    api.set_prefs({'favs': 'gantt,er'}); time.sleep(.2)
    js("window.dispatchEvent(new Event('focus')); null"); time.sleep(.6)
    check("ウィンドウが前面に戻ると、ほかのウィンドウの変更が、画面に出る", [favs(), favtabs()], ['["gantt","er"]', '["gantt","er"]'])
    api.set_prefs({'favs': 'sequence'}); time.sleep(.2)
    js("Array.from(document.querySelectorAll('#cats .cat')).pop().click(); null"); time.sleep(.8)
    check("「よく使う」を開くと、保存されている最新の内容を読み直す", [favs(), js("kind")], ['["sequence"]', 'sequence'])
    print('RESULT %d / %d' % (sum(results), len(results)), flush=True)
    w.destroy()


threading.Thread(target=drive, daemon=True).start()
webview.start()
