"""動作の記録（ログ）の、書き込みと、「情報」の窓のオン／オフを、実際の画面で確かめる。

    .venv\\Scripts\\python tests\\gui_check_log.py

設定とログの置き場所は、一時フォルダーへ向ける。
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


def text():
    p = api.log_info()["path"]
    return open(p, encoding="utf-8").read() if p and os.path.exists(p) else ""


def drive():
    check("画面が起動する", wait("window.__ready === true || document.querySelectorAll('#tabs .tab').length > 10"), True)
    time.sleep(1)
    check("ログに、起動の経過が残る", "起動が完了しました" in text(), True)
    js("document.getElementById('btnAbout').click(); null"); time.sleep(.8)
    check("「情報」の窓に、ログの欄がある（オン）", js("[!!document.getElementById('aLog'), document.getElementById('aLog').checked, !!document.getElementById('aLogOpen')]"), [True, True, True])
    js("var c = document.getElementById('aLog'); c.checked = false; c.dispatchEvent(new Event('change')); null"); time.sleep(.6)
    check("オフにすると、設定に保存される", [api.get_prefs().get('log'), api.log_info()['on']], [False, False])
    n = len(text())
    api.log("止めたあとの記録"); time.sleep(.3)
    check("オフの間は、書かれない", len(text()), n)
    js("var c = document.getElementById('aLog'); c.checked = true; c.dispatchEvent(new Event('change')); null"); time.sleep(.6)
    check("オンへ戻すと、また書かれる", ["ログを、オンにしました" in text(), api.log_info()['on']], [True, True])
    js("setTimeout(() => { throw new Error('テスト用の例外'); }, 0); null"); time.sleep(.8)
    check("画面の例外が、ログに残る", "テスト用の例外" in text(), True)
    print('RESULT %d / %d' % (sum(results), len(results)), flush=True)
    w.destroy()


threading.Thread(target=drive, daemon=True).start()
webview.start()
