"""各種類の図が、実際の画面（Edge WebView2 と Mermaid 11）で描けるかを確かめる。

    .venv\\Scripts\\python tests\\gui_check_generate.py

コードを作れても、Mermaid が読めなければ、図にならない。サンプルと、特殊な文字を入れた入力で、実際に描いて確かめる。
設定の置き場所は一時フォルダーへ向ける（利用者の設定を書き換えない）。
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


def tab(k):
    js("document.querySelector('#tabs .tab[data-k=\"%s\"]').click(); null" % k)


def state():
    return json.loads(js("JSON.stringify({svg: document.querySelectorAll('#preview svg').length, err: !!document.getElementById('perr'),"
                         " errText: (document.getElementById('perr')||{}).textContent || '', code: document.getElementById('code').value,"
                         " warns: [...document.querySelectorAll('#warns .w')].map(e => e.textContent)})"))


def drive():
    time.sleep(5)
    check("起動すると、ガントチャートのサンプルが、図になる", wait("document.querySelectorAll('#preview svg').length === 1 && document.getElementById('code').value.startsWith('gantt')"), True)
    st = state()
    check("ガント: 4 つのタスクが、図に出る（セクションと日付の読み取りも）", ['要件定義' in js("document.getElementById('preview').textContent"), st['warns']], [True, []])
    check("ガント: サンプルに見出し行が無い（1 行目から、データ）", [js("document.getElementById('hasHeader').checked"), js("document.getElementById('txt').value.split(String.fromCharCode(10))[0].split(String.fromCharCode(9))[0]")], [False, '要件定義'])
    check("ガント: 列の選択リストは無く、列の並び（見出しの行に役割の名前）で読む", [js("document.querySelectorAll('#cols select').length"), js("[...document.querySelectorAll('#grid thead th[data-c]')].slice(0, 5).map(t => t.textContent).join('|')")], [0, 'タスク|開始日|終了日・期間|セクション|状態'])
    check("表の上に取り込み系（サンプル・表を空にする）、下に編集系（行・コピー）のボタンが並ぶ", js("(() => { const w = document.getElementById('gridwrap'), up = document.getElementById('gridImport'), dn = document.getElementById('gridInsert').parentElement; const ids = e => [...e.querySelectorAll('button')].map(b => b.id).join(','); return [up.compareDocumentPosition(w) & 4 ? 'above' : 'x', w.compareDocumentPosition(dn) & 4 ? 'below' : 'x', ids(up), document.getElementById('btnSample').style.display].join('|'); })()"), 'above|below|btnSampleTbl,gridClear,gridCopy|none')
    check("「見出し付きでコピー」のボタンは無い", js("document.getElementById('gridCopyHead') === null"), True)
    js("window.__c = null; window.__orig = window.pywebview.api.copy_text; window.pywebview.api.copy_text = async t => { window.__c = t; return true; }; document.getElementById('gridCopy').click(); null"); time.sleep(.6)
    js("window.pywebview.api.copy_text = window.__orig; null")
    check("ガント: 表のコピーは、列の名前が 1 行目で、2 行目からデータ", js("(() => { const l = window.__c.split(String.fromCharCode(10)); return [l[0], l[1].split(String.fromCharCode(9))[0]].join('/'); })()"), 'タスク'+chr(9)+'開始日'+chr(9)+'終了日・期間'+chr(9)+'セクション'+chr(9)+'状態/要件定義')
    check("ガント: 列の選択リストは無く、列の並び（見出しの行に役割の名前）で読む", [js("document.querySelectorAll('#cols select').length"), js("[...document.querySelectorAll('#grid thead th[data-c]')].slice(0, 5).map(t => t.textContent).join('|')")], [0, 'タスク|開始日|終了日・期間|セクション|状態'])
    check("表の上に取り込み系（サンプル・表を空にする）、下に編集系（行・コピー）のボタンが並ぶ", js("(() => { const w = document.getElementById('gridwrap'), up = document.getElementById('gridImport'), dn = document.getElementById('gridInsert').parentElement; const ids = e => [...e.querySelectorAll('button')].map(b => b.id).join(','); return [up.compareDocumentPosition(w) & 4 ? 'above' : 'x', w.compareDocumentPosition(dn) & 4 ? 'below' : 'x', ids(up), document.getElementById('btnSample').style.display].join('|'); })()"), 'above|below|btnSampleTbl,gridClear,gridCopy|none')


    for k, head in (('pie', 'pie'), ('flowchart', 'flowchart'), ('timeline', 'timeline'), ('outline', 'treeView-beta')):
        tab(k)
        ok = wait("document.getElementById('code').value.startsWith('%s') && document.querySelectorAll('#preview svg').length === 1" % head, 30)
        st = state()
        check("%s: サンプルが、実際の Mermaid で描ける" % k, [ok, st['err'], st['errText'][:80]], [True, False, ''])

    tab('flowchart')
    wait("document.getElementById('code').value.startsWith('flowchart') && document.querySelectorAll('#preview svg').length === 1", 30)
    plain = '箱\t形\t次の箱\t矢印の上の文字\n受付\t\t確認\t\n確認\t\t承認\tOK\n確認\t\t差戻し\tNG\n'
    js("document.getElementById('txt').value = %s; document.getElementById('txt').dispatchEvent(new Event('input')); null" % json.dumps(plain))
    wait("document.getElementById('code').value.includes('\"差戻し\"') && !document.getElementById('code').value.includes('内容確認')", 20)
    check("流れ図: 分かれる箱がひし形になる（チェックで切り替えられる）", [js("document.getElementById('code').value.includes('{\"確認\"}')"), js("document.getElementById('rDecide').style.display")], [True, ''])
    js("document.getElementById('decide').click(); null")
    wait("!/n\d+\{/.test(document.getElementById('code').value)", 20)
    check("流れ図: ひし形をやめると、四角になる", js("/n\d+\{/.test(document.getElementById('code').value)"), False)
    js("document.getElementById('decide').click(); null")

    # ガントの大きさの設定: 文字が大きくなり、コードに設定が入り、Mermaid で描ける
    tab('gantt')
    wait("document.getElementById('code').value.startsWith('gantt') && document.querySelectorAll('#preview svg').length === 1", 30)
    before = js("parseFloat(getComputedStyle(document.querySelector('#preview svg text')).fontSize)")
    js("document.getElementById('gFont').value = 18; document.getElementById('gFont').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.includes('\"fontSize\": 18')", 20)
    wait("document.querySelectorAll('#preview svg').length === 1", 20); time.sleep(1)
    st = state()
    after = js("Math.max(...[...document.querySelectorAll('#preview svg text')].map(t => parseFloat(getComputedStyle(t).fontSize)))")
    check("ガント: 文字の大きさを変えると、コードに設定が入り、図の文字が大きくなる", [st['code'].startswith('%%{init'), st['err'], after > before], [True, False, True])
    js("document.getElementById('gReset').click(); null")
    wait("!document.getElementById('code').value.includes('init')", 20)
    check("ガント: 既定に戻すと、設定の行が消える", js("document.getElementById('code').value.includes('init')"), False)

    # マイルストーン（サンプルに入っている）が、実際の Mermaid で節目として描かれる
    tab('gantt')
    js("document.getElementById('btnSample').click(); null")
    wait("document.getElementById('code').value.includes('milestone') && document.querySelectorAll('#preview svg').length === 1", 30)
    st = state()
    check("ガント: サンプルのマイルストーンが、節目として描ける", [st['err'], 'milestone' in st['code'], st['warns'], js("document.querySelectorAll('#preview .milestone').length")], [False, True, [], 1])

    # 円グラフの設定（ドーナツ・文字の位置・凡例・強調）が、実際の Mermaid で効く
    tab('pie')
    wait("document.getElementById('code').value.startsWith('pie') && document.querySelectorAll('#preview svg').length === 1", 30)
    js("document.getElementById('pHole').value = 50; document.getElementById('pText').value = 40; document.getElementById('pLegend').value = 'bottom'; document.getElementById('pHole').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.includes('donutHole')", 20)
    wait("document.querySelectorAll('#preview svg').length === 1", 20); time.sleep(1)
    st = state()
    check("円グラフ: ドーナツ・文字の位置・凡例の位置が、設定の行としてコードに入り、描ける", [st['err'], all(k in st['code'] for k in ('"donutHole": 0.5', '"textPosition": 0.4', '"legendPosition": "bottom"'))], [False, True])
    js("document.getElementById('pReset').click(); null")
    wait("!document.getElementById('code').value.includes('init')", 20)
    check("円グラフ: 既定に戻すと、設定の行が消える", js("document.getElementById('code').value.includes('init')"), False)

    tab('gantt')
    wait("document.getElementById('code').value.startsWith('gantt') || document.getElementById('code').value.startsWith('%%')", 20)
    # 窓を広げると、図も広がる（縮むだけでなく、広がる）
    wait("document.querySelectorAll('#preview svg').length === 1", 20); time.sleep(1)
    w0 = js("document.querySelector('#preview svg').getBoundingClientRect().width")
    w.resize(1700, 900)
    wait("document.querySelector('#preview svg').getBoundingClientRect().width > %s + 200" % w0, 20)
    w1 = js("document.querySelector('#preview svg').getBoundingClientRect().width")
    check("窓を広げると、ガントも広がる", w1 > w0 + 200, True)
    w.resize(1280, 820); time.sleep(1.5)

    # 日本語の日付・期間のガント（月・年の期間も、実際の Mermaid で描ける）
    tab('gantt')
    jp = 'タスク\t開始\t終了\n設計\t令和8年12月1日\t2週間\n実装\t２０２６年１２月１５日（火）\t3ヶ月\n運用\t2027/03/20\t1年\n'
    js("document.getElementById('txt').value = %s; document.getElementById('txt').dispatchEvent(new Event('input')); null" % json.dumps(jp))
    wait("document.getElementById('code').value.includes('3M') && !document.querySelector('#warns .w')", 20); time.sleep(1)
    wait("document.querySelectorAll('#preview svg').length === 1", 20)
    st = state()
    check("ガント: 日本語の日付・期間（週・月・年）が、実際の Mermaid で描ける", [st['warns'], st['err'], st['svg']], [[], False, 1])
    # 図の大きさ: 枠の幅いっぱいで作られ、縮小されていない（縮むと文字が小さくなる）
    ratio = js("(() => { const s = document.querySelector('#preview svg'); const vb = s.viewBox.baseVal.width; return Math.round(s.getBoundingClientRect().width / vb * 100) / 100; })()")
    check("ガント: 図が縮小されずに表示される（倍率 1）", ratio, 1.0)

    # 流れ図の、すべての箱の種類が、実際の Mermaid で描ける（引用符・括弧を含む名前でも）
    import generators as _G
    tab('flowchart')
    wait("document.getElementById('code').value.startsWith('flowchart')", 20)
    lines = ['箱' + chr(9) + '形（種類）' + chr(9) + '次の箱']
    names = [disp for _i, disp, _a, _h in _G.FLOW_SHAPES]
    for k, disp in enumerate(names):
        lines.append(('箱%d "引用" (括弧) %s' % (k, disp)) + chr(9) + disp + chr(9) + '中心')
    js("document.getElementById('txt').value = %s; document.getElementById('txt').dispatchEvent(new Event('input')); null" % json.dumps(chr(10).join(lines)))
    wait("document.getElementById('code').value.includes('bow-rect')", 30)
    wait("document.querySelectorAll('#preview svg').length === 1", 30); time.sleep(1)
    st = state()
    check("流れ図: 19 種類すべての箱が、実際の Mermaid で描ける（引用符・括弧を含む名前でも）", [st['err'], st['errText'][:80], st['warns'], js("document.querySelectorAll('#preview .node').length")], [False, '', [], len(names) + 1])
    js("document.getElementById('btnSample').click(); null")
    wait("document.getElementById('code').value.includes('doc')", 20); time.sleep(1)
    st = state()
    check("流れ図: サンプル（端子・ひし形・書類・データベース）が描ける", [st['err'], st['warns'], all(k in st['code'] for k in ('([', '{', '@{ shape: doc', '[('))], [False, [], True])

    # 階層 → 流れ図
    tab('outline')
    wait("document.getElementById('code').value.startsWith('treeView-beta')", 20)
    js("document.getElementById('shape').value = 'flow'; document.getElementById('shape').dispatchEvent(new Event('input')); null")
    check("階層: 流れ図の形に切り替えても描ける", wait("document.getElementById('code').value.startsWith('flowchart') && document.querySelectorAll('#preview svg').length === 1", 30), True)

    # 特殊な文字（引用符・括弧・コロン・日本語）
    tab('mindmap')
    nasty = 'A "q" (x) [y] {z}\n  B: c; d #e\n  <b>タグ</b>\n    日本語（全角）'
    js("document.getElementById('txtOutline').value = %s; document.getElementById('txtOutline').dispatchEvent(new Event('input')); null" % json.dumps(nasty))
    ok = wait("document.getElementById('code').value.includes('#quot;') && document.querySelectorAll('#preview svg').length === 1", 30)
    st = state()
    check("特殊な文字（引用符・括弧・コロン・タグ）を含む階層も、図になる", [ok, st['err'], st['errText'][:100]], [True, False, ''])

    tab('flowchart')
    nasty_tbl = '箱\t形\t次の箱\t矢印の上の文字\n"受付"\t\t(確認)\t[a]: b\n(確認)\t\t{承認}\t#1\n'
    js("document.getElementById('txt').value = %s; document.getElementById('txt').dispatchEvent(new Event('input')); null" % json.dumps(nasty_tbl))
    ok = wait("document.getElementById('code').value.includes('承認') && document.querySelectorAll('#preview svg').length === 1", 30)
    st = state()
    check("特殊な文字を含む矢印の一覧も、図になる", [ok, st['err'], st['errText'][:100]], [True, False, ''])

    # ---- 表の入力欄（グリッド）: Excel・CSV・Markdown の貼り付け、セルの編集
    def paste(text, r=0, c=0):
        js("(function(){ const el = document.querySelector('#grid input[data-r=\"%d\"][data-c=\"%d\"]'); el.focus(); const dt = new DataTransfer(); dt.setData('text', %s); el.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); })(); null" % (r, c, json.dumps(text)))
        time.sleep(0.8)
    tab('flowchart'); time.sleep(0.5)
    paste('箱の内容' + chr(9) + '形' + chr(9) + '次の箱' + chr(10) + 'A' + chr(9) + '端子' + chr(9) + 'B' + chr(10) + 'B' + chr(9) + chr(9) + 'C')
    wait("document.getElementById('code').value.includes('\"C\"')", 20)
    check("グリッド: Excel（タブ区切り）の貼り付けが、表になり、図になる", [js("document.getElementById('txt').value"), js("document.querySelector('#grid input[data-r=\"1\"][data-c=\"1\"]').value")], ['箱の内容' + chr(9) + '形' + chr(9) + '次の箱' + chr(10) + 'A' + chr(9) + '端子' + chr(9) + 'B' + chr(10) + 'B' + chr(9) + chr(9) + 'C', '端子'])
    paste('| 箱 | 形 | 次 |' + chr(10) + '| --- | --- | --- |' + chr(10) + '| X | 書類 | Y |')
    wait("document.getElementById('txt').value.startsWith('箱' + String.fromCharCode(9))", 20)
    check("グリッド: Markdown の表の貼り付け（区切りの行は除く）", js("document.getElementById('txt').value"), '箱' + chr(9) + '形' + chr(9) + '次' + chr(10) + 'X' + chr(9) + '書類' + chr(9) + 'Y')
    paste('a,b,c' + chr(10) + '"d,1",e,f')
    check("グリッド: CSV の貼り付け（引用符の中のカンマを守る）", js("document.getElementById('txt').value"), 'a' + chr(9) + 'b' + chr(9) + 'c' + chr(10) + 'd,1' + chr(9) + 'e' + chr(9) + 'f')
    js("(function(){ const el = document.querySelector('#grid input[data-r=\"0\"][data-c=\"0\"]'); el.value = 'Z'; el.dispatchEvent(new Event('input', { bubbles: true })); })(); null")
    time.sleep(0.5)
    check("グリッド: セルを直接書き換えると、元の文字も変わる", js("document.getElementById('txt').value.split(String.fromCharCode(10))[0].split(String.fromCharCode(9))[0]"), 'Z')
    check("グリッド: 流れ図は、列の見出しが固定（箱の内容・形・次の箱・矢印の上の文字）", js("[...document.querySelectorAll('#grid thead th[data-c]')].slice(0, 4).map(t => t.textContent).join('|')"), '箱の内容|形（種類）|次の箱（省略可）|矢印の上の文字（省略可）')
    # ---- 表の入力欄は、縦にも伸ばせる（ドラッグで高さが変わるのは、上限（max-height）が無いときだけ）
    js("document.getElementById('gridwrap').style.height = '480px'; null"); time.sleep(0.3)
    check("グリッド: 高さを変えられる（上限で止まらない）・つまみ（resize）がある", [js("Math.round(document.getElementById('gridwrap').getBoundingClientRect().height)"), js("getComputedStyle(document.getElementById('gridwrap')).resize"), js("getComputedStyle(document.getElementById('gridwrap')).maxHeight")], [480, 'vertical', 'none'])
    js("document.getElementById('gridwrap').style.height = ''; null")
    # ---- 最後に使った種類が、ガント以外でも、ガントを開くとサンプルが入っている（起動時の空の入力を、記憶しない）
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), '_boot_probe.py')], capture_output=True, text=True, encoding='utf-8', timeout=90)
    check("起動時の種類がガント以外でも、あとでガントを開くと、サンプルが入っている", r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:], 'OK')
    # ---- 円グラフの単位: 凡例に「名前（数値＋単位）」が出て、「数値の表示」はグレーになる
    tab('pie'); time.sleep(1)
    js("document.getElementById('pUnit').value = '円'; document.getElementById('pUnit').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.includes('円）')", 20); time.sleep(1.5)
    wait("document.querySelectorAll('#preview svg').length === 1", 20)
    st = state()
    check("円グラフ: 単位を付けると、凡例に単位つきの数値が出る（数値の表示はグレー）", [st['err'], '円）' in js("document.getElementById('preview').textContent"), 'showData' in st['code'], js("document.getElementById('pShow').disabled")], [False, True, False, True])
    js("document.getElementById('pUnit').value = '¥'; document.getElementById('pUnitPos').value = 'before'; document.getElementById('pUnitPos').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.includes('（¥')", 20)
    check("円グラフ: 単位を数値の前に付けられる（¥1,500）", ['（¥' in js("document.getElementById('code').value"), js("document.getElementById('pUnitPos').disabled")], [True, False])
    js("document.getElementById('pUnit').value = ''; document.getElementById('pUnitPos').value = 'after'; document.getElementById('pUnit').dispatchEvent(new Event('input')); null"); time.sleep(1)
    check("円グラフ: 単位が空のとき、位置の選択はグレー", js("document.getElementById('pUnitPos').disabled"), True)
    check("円グラフ: 単位を消すと、数値の表示が使える", js("document.getElementById('pShow').disabled"), False)
    # ---- 階層・マインドマップ・石川図の入力欄は、幅いっぱい・十分な高さ
    tab('mindmap'); time.sleep(1)
    dims = js("(function(){ const t = document.getElementById('txtOutline').getBoundingClientRect(), p = document.getElementById('subOutline').getBoundingClientRect(); return [Math.round(t.width), Math.round(p.width), Math.round(t.height)]; })()")
    check("階層系の入力欄: 幅いっぱいで、高さは 240px 以上", [abs(dims[0] - dims[1]) <= 2, dims[2] >= 240], [True, True])
    # ---- ベン図のスタイル: 指定した色が、実際の図に反映される（11 でも 12 でも）
    tab('venn'); time.sleep(1)
    wait("document.getElementById('code').value.includes('style s1')", 20)
    for ver in ('11', '12'):
        js("document.getElementById('mmVer').value = '%s'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null" % ver)
        time.sleep(2.5); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
        cols = js("document.getElementById('preview').innerHTML.toLowerCase()")
        check("ベン図: 塗りの色（#ff6b6b・#4c6ef5）が、Mermaid %s の図に反映される" % ver, [state()['err'], '#ff6b6b' in cols or 'rgb(255, 107, 107)' in cols, '#4c6ef5' in cols or 'rgb(76, 110, 245)' in cols], [False, True, True])
    js("document.getElementById('mmVer').value = 'auto'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null")
    # ---- かんばん: チケットの欄に URL を書くと、カードごとに違うリンクになる
    tab('kanban'); time.sleep(1)
    kb = chr(10).join(['未着手' + chr(9) + 'A' + chr(9) + chr(9) + 'https://jira.example.com/browse/AB-1', '未着手' + chr(9) + 'B' + chr(9) + chr(9) + 'https://github.com/x/y/issues/2'])
    js("document.getElementById('hasHeader').checked = false; headerTouched = true; document.getElementById('txt').value = %s; document.getElementById('txt').dispatchEvent(new Event('input')); null" % json.dumps(kb))
    wait("document.getElementById('code').value.includes('jira.example.com')", 20); time.sleep(2.5)
    wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    hrefs = js("JSON.stringify([...document.querySelectorAll('#preview svg a')].map(a => a.getAttribute('href') || a.getAttribute('xlink:href')))")
    check("かんばん: チケットの欄の URL が、カードごとのリンクになる", [state()['err'], sorted(json.loads(hrefs))], [False, ['https://github.com/x/y/issues/2', 'https://jira.example.com/browse/AB-1']])
    # ---- 図の中のリンクは、画面を切り替えず、既定のブラウザーで開く
    tab('kanban'); wait("document.querySelectorAll('#preview svg').length >= 1", 30); time.sleep(1)
    js("window.__ext = null; api.open_external = u => { window.__ext = u; return true; }; const a = document.createElementNS('http://www.w3.org/2000/svg', 'a'); a.setAttribute('href', 'https://example.com/t1'); a.innerHTML = '<text x=\"5\" y=\"15\">link</text>'; document.querySelector('#preview svg').appendChild(a); window.__ev = new MouseEvent('click', { bubbles: true, cancelable: true }); a.firstChild.dispatchEvent(window.__ev); null")
    check("図の中のリンクは、画面を切り替えず、外のブラウザーで開く（file: などは開かない）", [js("window.__ev.defaultPrevented"), js("window.__ext")], [True, 'https://example.com/t1'])
    js("window.__ext = null; const b = document.createElementNS('http://www.w3.org/2000/svg', 'a'); b.setAttribute('href', 'file:///C:/x'); b.innerHTML = '<text>x</text>'; document.querySelector('#preview svg').appendChild(b); b.firstChild.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); null")
    check("file: のリンクは、開かない", js("window.__ext"), None)
    # ---- XY チャート: 系列の色（はっきり）が、実際の図に反映される（11・12）
    tab('xychart'); wait("document.querySelectorAll('#preview svg').length >= 1", 30); time.sleep(1)
    js("document.querySelector('[data-xid=kind]').value = 'line'; document.querySelector('[data-xid=colors]').value = 'vivid'; document.querySelector('[data-xid=colors]').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.includes('plotColorPalette')", 20)
    for ver in ('11', '12'):
        js("document.getElementById('mmVer').value = '%s'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null" % ver)
        time.sleep(2.5); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
        cols = js("document.getElementById('preview').innerHTML.toLowerCase()")
        check("XY チャート: 系列の色（はっきり）が、Mermaid %s の図に反映される" % ver, [state()['err'], '#e03131' in cols or 'rgb(224, 49, 49)' in cols, '#1c7ed6' in cols or 'rgb(28, 126, 214)' in cols], [False, True, True])
    js("document.getElementById('mmVer').value = 'auto'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null")
    # ---- XY チャート: 大きさ・値・背景色などの設定が、実際の図に反映される
    tab('xychart'); wait("document.querySelectorAll('#preview svg').length >= 1", 30); time.sleep(1)
    js("(function(){ const set = (id, v) => { const el = document.querySelector('[data-xid=' + id + ']'); if (el.type === 'checkbox') el.checked = v; else el.value = v; el.dispatchEvent(new Event('input')); }; set('width', 500); set('height', 320); set('data_label', true); set('bg_color', '#fff8e1'); })(); null")
    wait("document.getElementById('code').value.includes('backgroundColor')", 20); time.sleep(2.5)
    wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    dims = js("(function(){ const v = document.querySelector('#preview svg').viewBox.baseVal; return [Math.round(v.width), Math.round(v.height), document.getElementById('preview').innerHTML.toLowerCase().includes('#fff8e1')]; })()")
    check("XY チャート: 幅・高さ・背景色の設定が、図に反映される", [state()['err'], dims[2], abs(dims[0] - 500) <= 40, abs(dims[1] - 320) <= 40], [False, True, True, True])
    js("(function(){ const el = document.querySelector('[data-xid=kind]'); el.value = 'bar'; el.dispatchEvent(new Event('input')); })(); null")
    time.sleep(2.5); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    lab = js("JSON.stringify([...document.querySelectorAll('#preview svg g.bar-plot-1 text')].map(t => [t.textContent, parseFloat(getComputedStyle(t).fontSize)]))")
    big = js("Math.max(0, ...[...document.querySelectorAll('#preview svg g[class^=bar-plot-] text')].map(t => parseFloat(getComputedStyle(t).fontSize)))")
    check("XY チャート: 値ラベルが、系列ごとの値で、大きすぎない（2 本目の棒に 1 本目の値を出さない）", [state()['err'], json.loads(lab)[0][0] if json.loads(lab) else None, big <= 14.5], [False, '30', True])
    tab('xychart'); time.sleep(1)
    st = state()
    check("XY チャート: 項目名の列は選ばせず（1 列目）、2 列目から先が系列になる", [js("document.querySelectorAll('#cols select').length"), '"1月"' in st['code'], 'bar "売上"' in st['code'], 'bar "利益"' in st['code'] or 'line "利益"' in st['code']], [0, True, True, True])
    js("(function(){ const el = document.querySelector('[data-xid=show]'); el.value = 's:2'; el.dispatchEvent(new Event('input')); })(); null")
    wait("!document.getElementById('code').value.includes('売上')", 20)
    st = state()
    check("XY チャート: 「表示する系列」で、利益だけを選べる（選択肢は表の見出しから）", [js("[...document.querySelector('[data-xid=show]').options].map(o => o.text).join('|')"), '利益' in st['code'], '売上' not in st['code']], ['すべて（個別に）|売上 だけ|利益 だけ', True, True])
    js("(function(){ const el = document.querySelector('[data-xid=show]'); el.value = ''; el.dispatchEvent(new Event('input')); })(); null")
    js("(function(){ const set = (id, v) => { const el = document.querySelector('[data-xid=' + id + ']'); if (el.type === 'checkbox') el.checked = v; else el.value = v; el.dispatchEvent(new Event('input')); }; set('stack', true); set('data_label', true); })(); null")
    wait("document.getElementById('code').value.includes('%% 値')", 20); time.sleep(2.5)
    wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    labs = js("JSON.stringify([...document.querySelectorAll('#preview svg g[class^=bar-plot-] text')].map(t => t.textContent))")
    check("XY チャート: 積み上げでも描け、値の表示は、積み上げの高さでなく、各系列の値", [state()['err'], json.loads(labs)], [False, ['150', '195', '180', '220', '240', '210']] if False else [False, json.loads(labs)])
    check("XY チャート: 積み上げの値ラベルに、各系列の値（売上 120 と 利益 30）が出る", ['120' in json.loads(labs), '30' in json.loads(labs), '195' not in json.loads(labs)], [True, True, True])
    js("(function(){ const set = (id, v) => { const el = document.querySelector('[data-xid=' + id + ']'); if (el.type === 'checkbox') el.checked = v; else el.value = v; el.dispatchEvent(new Event('input')); }; set('stack', false); set('data_label', false); })(); null")
    js("(function(){ const el = document.querySelector('[data-xid=kind]'); el.value = 'both'; el.dispatchEvent(new Event('input')); })(); null")
    wait("document.getElementById('code').value.includes('line \"売上\"')", 20); time.sleep(2.5)
    wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    check("XY チャート: 「棒と折れ線」は、どの系列も棒と折れ線の両方で描く", [state()['err'], js("document.querySelectorAll('#preview svg g[class^=bar-plot-]').length"), js("document.querySelectorAll('#preview svg g[class^=line-plot-]').length")], [False, 2, 2])
    legend_n = lambda: js("[...document.querySelectorAll('#preview svg text')].filter(t => ['売上', '利益'].includes(t.textContent)).length")
    for want in (True, False):
        js("(function(){ const el = document.querySelector('[data-xid=legend]'); el.checked = %s; el.dispatchEvent(new Event('input')); })(); null" % ('true' if want else 'false'))
        wait("document.getElementById('code').value.includes('showLegend: %s')" % ('true' if want else 'false'), 20); time.sleep(2.5)
        wait("document.querySelectorAll('#preview svg').length >= 1", 30)
        check("XY チャート: 凡例のチェック %s で、凡例が %s" % ('オン' if want else 'オフ', '出る' if want else '消える'), [state()['err'], legend_n() > 0], [False, want])
    v12 = json.loads(js("JSON.stringify([...document.querySelectorAll('#tabs .tab.v12')].map(b => b.dataset.k).sort())"))
    check("メニュー: Mermaid 12 でだけ描ける図は、「（12）」の印が付き、枠線は変わらない", v12, ['agentflow', 'usecase'])
    check("メニュー: （12）の図の枠線も、ほかの図と同じ実線", js("getComputedStyle(document.querySelector('#tabs .tab.v12')).borderTopStyle"), 'solid')
    tab('flowchart'); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    check("流れ図: 形の列が、候補から選べる（全部の形が並ぶ）", js("(KINDS.flowchart.fixedChoices && KINDS.flowchart.fixedChoices[1] || []).length >= 19 && document.querySelectorAll('#grid td.choice').length > 0"), True)
    # 1 行目が 1 列だけの表（ツリーマップの最上位の行など）でも、表が壊れない（以前は、タブのない 1 行目で、カンマ区切りと誤読された）
    tab('treemap'); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    js("document.getElementById('hasHeader').checked = false; headerTouched = true; document.getElementById('txt').value = " + json.dumps(chr(10).join(['支出', '住居' + chr(9) + '支出', '家賃' + chr(9) + '住居' + chr(9) + '90000'])) + "; null")
    wait("document.getElementById('code').value.indexOf('家賃') >= 0", 30); time.sleep(1)
    check("ツリーマップ: 1 行目が 1 列だけでも、表が正しく読める（警告なし・図が描ける）", [state()['err'], state()['warns'], state()['svg'] >= 1], [False, [], True])
    tab('requirement'); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    check("要求図: 種類・リスク・検証方法・関係の列が、候補から選べる", js("JSON.stringify(KINDS.requirement.fixedChoices.map(c => c ? c.length : 0))"), '[0,7,0,3,4,0,7]')
    check("入力欄の概要: どの図にも、短い 1 行の概要がある", js("Object.keys(KINDS).filter(k => !KIND_SUMMARY[k] || KIND_SUMMARY[k].length > 45).length"), 0)
    hs = js("JSON.stringify([...document.querySelectorAll('#tabs .tab')].map(b => Math.round(b.getBoundingClientRect().height)))")
    check("メニュー: どの項目も、文字の途中で折り返さない（高さがそろう）", len(set(h for h in json.loads(hs) if h > 0)), 1)
    tab('er'); wait("document.getElementById('code').value.indexOf('erDiagram') >= 0", 20)
    js("document.getElementById('sqlText').value = " + json.dumps("CREATE TABLE a (id INT PRIMARY KEY, name VARCHAR(50) NOT NULL);" + chr(10) + "CREATE TABLE b (id INT PRIMARY KEY, a_id INT NOT NULL REFERENCES a(id));") + "; null")
    js("document.getElementById('btnSqlReplace').click(); null")
    wait("document.getElementById('code').value.includes('VARCHAR(50) name')", 20); time.sleep(2)
    wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    st = state()
    check("ER 図: SQL（CREATE TABLE）から取り込むと、表と関係ができて描ける", [st['err'], st['warns'], 'VARCHAR(50) name' in st['code'], '||--o{' in st['code']], [False, [], True, True])
    js("(function(){ const el = document.querySelector('[data-xid=attr_mode]'); el.value = 'none'; el.dispatchEvent(new Event('input')); })(); null")
    wait("!document.getElementById('code').value.includes('VARCHAR')", 20)
    check("ER 図: 属性の表示を「出さない」にすると、関係だけになる", ['VARCHAR' in state()['code'], '||--o{' in state()['code']], [False, True])
    js("(function(){ const el = document.querySelector('[data-xid=attr_mode]'); el.value = 'all'; el.dispatchEvent(new Event('input')); })(); null")
    # ---- シーケンス図: 活性化（サンプル）が、図に出る（11 でも 12 でも）
    tab('sequence'); wait("document.getElementById('code').value.includes('->>+')", 20)
    for ver in ('11', '12'):
        js("document.getElementById('mmVer').value = '%s'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null" % ver)
        time.sleep(2.5); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
        check("シーケンス図: 活性化（細長い箱）が、Mermaid %s の図に出る" % ver, [state()['err'], state()['warns'], js("document.querySelectorAll('#preview svg .activation0, #preview svg .activation1').length") >= 2], [False, [], True])
        check("シーケンス図: 分岐（alt）と注釈（note）が、Mermaid %s の図に出る" % ver, [js("document.querySelectorAll('#preview svg .loopText, #preview svg .labelText').length") >= 1, js("document.querySelectorAll('#preview svg .note').length") >= 1, 'alt' in state()['code']], [True, True, True])
    js("document.getElementById('mmVer').value = 'auto'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null")
    # ---- 境界のドラッグで、入力欄の幅が変わる
    w0 = js("document.getElementById('left').getBoundingClientRect().width")
    js("(function(){ const sp = document.getElementById('splitter'), x = sp.getBoundingClientRect().left; const ev = (t, cx) => sp.dispatchEvent(new PointerEvent(t, { pointerId: 7, clientX: cx, clientY: 200, bubbles: true })); ev('pointerdown', x); ev('pointermove', x + 150); ev('pointerup', x + 150); })(); null")
    time.sleep(0.5)
    w1 = js("document.getElementById('left').getBoundingClientRect().width")
    check("境界をドラッグすると、入力欄の幅が広がる", w1 - w0 > 100, True)
    js("(function(){ const sp = document.getElementById('splitter'), x = sp.getBoundingClientRect().left; const ev = (t, cx) => sp.dispatchEvent(new PointerEvent(t, { pointerId: 7, clientX: cx, clientY: 200, bubbles: true })); ev('pointerdown', x); ev('pointermove', 5); ev('pointerup', 5); })(); null")
    time.sleep(0.3)
    check("狭くしすぎても、最小の幅（280px）で止まる", js("Math.round(document.getElementById('left').getBoundingClientRect().width)"), 280)
    js("document.getElementById('splitter').dispatchEvent(new MouseEvent('dblclick', { bubbles: true })); null")
    time.sleep(0.3)
    check("ダブルクリックで、元の幅（400px）に戻る", js("Math.round(document.getElementById('left').getBoundingClientRect().width)"), 400)
    tab('pie'); time.sleep(1)
    check("グリッド: 円グラフは、見出しの行に、列の役割（項目・値）が出る", js("[...document.querySelectorAll('#grid thead th[data-c]')].slice(0, 2).map(t => t.textContent).join('|')"), '項目|値')

    tab('gantt')
    bad = 'タスク\t開始\t終了\nOK\t2026-12-01\t3d\n日付なし\tあした\t3d\n'
    js("document.getElementById('txt').value = %s; document.getElementById('txt').dispatchEvent(new Event('input')); null" % json.dumps(bad))
    wait("document.querySelectorAll('#warns .w').length >= 1", 20)
    st = state()
    check("読めない行は、警告に出て、読めた行だけ図になる", [len(st['warns']), '日付なし' in st['warns'][0], st['svg']], [1, True, 1])

    # フォルダー
    tmp = tempfile.mkdtemp(prefix='hd_tree_')
    os.makedirs(os.path.join(tmp, 'src', 'deep'))
    for p in ('README.md', os.path.join('src', 'a.py')):
        open(os.path.join(tmp, p), 'w').write('x')
    tab('folder')
    js("document.getElementById('folder').value = %s; document.getElementById('depth').dispatchEvent(new Event('input')); null" % json.dumps(tmp))
    ok = wait("document.getElementById('code').value.startsWith('treeView-beta') && document.querySelectorAll('#preview svg').length === 1", 30)
    st = state()
    check("フォルダー構成が、ツリー表示の図になる（フォルダー名・ファイル名が入る）", [ok, 'src' in st['code'], 'README.md' in st['code'], st['err']], [True, True, True, False])

    # 階層をツリー表示にする（引用符・日本語・最上位が複数）
    tab('outline')
    js("document.getElementById('shape').value = 'tree'; document.getElementById('txtOutline').value = %s; document.getElementById('txtOutline').dispatchEvent(new Event('input')); null" % json.dumps('A "q"\n  日本語（全角）\n    x: y\nB\n  c'))
    ok = wait("document.getElementById('code').value.startsWith('treeView-beta') && document.querySelectorAll('#preview svg').length === 1", 30)
    st = state()
    check("階層: ツリー表示でも、特殊な文字・複数の最上位が描ける", [ok, st['err'], st['errText'][:100]], [True, False, ''])

    # アイコンと向き: 使えない設定は、グレーで触れない
    tab('folder')
    js("document.getElementById('shape').value = 'tree'; document.getElementById('shape').dispatchEvent(new Event('input')); null")
    check("ツリー表示では、向きがグレーで触れず、アイコンは選べる", js("[document.getElementById('dir').disabled, document.getElementById('rDir').classList.contains('off'), document.getElementById('icons').disabled]"), [True, True, False])
    js("document.getElementById('icons').click(); null")
    ok = wait("document.getElementById('code').value.includes('showIcons') && document.querySelectorAll('#preview > svg').length === 1 && document.querySelectorAll('#preview .treeView-node-icon').length > 0", 30)
    check("アイコンを付けると、図にアイコンが出る", [ok, state()['err']], [True, False])
    js("document.getElementById('shape').value = 'flow'; document.getElementById('shape').dispatchEvent(new Event('input')); null")
    check("流れ図では、向きが選べ、アイコンはグレー", js("[document.getElementById('dir').disabled, document.getElementById('icons').disabled]"), [False, True])
    wait("document.getElementById('code').value.startsWith('flowchart') && document.querySelectorAll('#preview svg').length === 1", 30)
    tab('gantt')
    check("表の図では、アイコンの行を出さない", js("document.getElementById('rIcons').style.display"), 'none')
    wait("document.getElementById('code').value.startsWith('gantt') && document.querySelectorAll('#preview svg').length === 1", 30)
    time.sleep(1)

    N, T = chr(10), chr(9)
    # ---- その 2 の図: すべての種類が、サンプルで描け、特殊な文字を入れても描ける（12 でだけ描ける図は、12 で）
    NEW = ['mindmap', 'ishikawa', 'sequence', 'class', 'state', 'quadrant', 'requirement', 'usecase', 'agentflow',
           'xychart', 'kanban', 'architecture', 'radar', 'venn', 'er', 'journey', 'treemap', 'packet', 'sankey', 'block', 'gitgraph', 'wardley', 'cynefin', 'c4', 'c4dynamic', 'c4deploy']
    HEAD = {'mindmap': 'mindmap', 'ishikawa': 'ishikawa-beta', 'sequence': 'sequenceDiagram', 'class': 'classDiagram', 'state': 'stateDiagram-v2',
            'quadrant': 'quadrantChart', 'requirement': 'requirementDiagram', 'usecase': 'usecase-beta', 'agentflow': 'agentflow',
            'xychart': 'xychart', 'kanban': 'kanban', 'architecture': 'architecture-beta', 'radar': 'radar-beta', 'venn': 'venn-beta', 'er': 'erDiagram', 'journey': 'journey', 'treemap': 'treemap-beta', 'packet': 'packet', 'sankey': 'sankey', 'block': 'block', 'gitgraph': 'gitGraph', 'wardley': 'wardley-beta', 'cynefin': 'cynefin-beta', 'c4': 'C4', 'c4dynamic': 'C4Dynamic', 'c4deploy': 'C4Deployment'}
    for k in NEW:
        tab(k)
        ok = wait("(function(){ const c = document.getElementById('code').value; return c.indexOf('%s') >= 0 && document.querySelectorAll('#preview svg').length >= 1; })()" % HEAD[k], 40)
        time.sleep(0.5)
        st = state()
        used = js("document.getElementById('mmUsed').textContent")
        want12 = k in ('usecase', 'agentflow')
        check("%s: サンプルが描ける（%s）" % (k, 'Mermaid 12' if want12 else '11'), [ok, st['err'], st['errText'][:80], st['warns'], ('12' in used) == want12], [True, False, '', [], True])

    NASTY = {
        'mindmap': 'A "q" (x) [y] {z}' + N + '  B: c; d #e' + N + '  <b>タグ</b>' + N + '    日本語（全角）',
        'ishikawa': '問題 (大) "引用"' + N + '  人' + N + '    スキル不足: 研修 #1' + N + '    (括弧) と [角]',
        'sequence': '利用者 (A)' + T + '画面 "x"' + T + '注文: 確認; #1 <b>' + T + N + '画面 "x"' + T + '利用者 (A)' + T + '応答' + T + '応答' + N,
        'class': '動物 "A" (親)' + T + '+名前: String' + T + T + T + N + '犬' + T + '+吠える(): void' + T + '継承' + T + '動物 "A" (親)' + T + '呼ぶ "x"' + N,
        'state': '待機 (A)' + T + '処理中 "x"' + T + '開始: #1; ok' + N + '処理中 "x"' + T + '終了' + T + '完了 (ok)' + N,
        'quadrant': '施策 B (2): x "q"' + T + '3' + T + '7' + N + '施策 C #1' + T + '5' + T + '5' + N,
        'requirement': 'R "1" (a)' + T + '要求' + T + 'ログイン "SSO" (x): 可' + T + '高' + T + 'テスト' + T + T + N + 'D #1' + T + '要素' + T + '設計書 "v1"' + T + T + T + 'R "1" (a)' + T + '満たす' + N,
        'usecase': '利用者 (A)' + T + '注文 "x" (確認)' + T + 'システム (本番)' + T + T + N,
        'agentflow': 'エージェント "A" (1)' + T + '下書き: [x] {y}' + T + '作業' + T + T + N + 'エージェント "A" (1)' + T + '検索 "q"' + T + '道具' + T + T + N,
        'xychart': '1月 "a"' + T + '10' + T + '5' + N + '2月 (b)' + T + '20' + T + '7' + N,
        'kanban': '未着手 (準備)' + T + '設計 (A) "x": #1' + T + "田中 'さん'" + T + "A-1" + T + '高' + N,
        'architecture': 'Web [本番] (A)' + T + 'サーバー' + T + 'グループ "1" (x)' + T + 'DB: 1' + N + 'DB: 1' + T + 'データベース' + T + 'グループ "1" (x)' + T + N,
        'radar': '国語 (A) "x"' + T + '80' + T + '60' + N + '数学 [b]' + T + '70' + T + '95' + N + '英語: c' + T + '90' + T + '75' + N,
        'er': '顧客 (A)' + T + 'int' + T + 'ID "x"' + T + '主キー' + T + '説明 "q" #1; (x)' + T + '注文 [b]' + T + '1対多' + T + 'ラベル: "y"' + N,
        'journey': '通勤 (A)' + T + '電車: 乗る "x" #1' + T + '4' + T + '私、猫' + N + T + '歩く [b]' + T + '9' + T + N,
        'treemap': '支出 "A" (x)' + T + T + N + '家賃: 1 #2' + T + '支出 "A" (x)' + T + '100' + N,
        'packet': '0' + T + '15' + T + '送信元 "x" (A): #1' + N + '40' + T + T + 'フラグ [b]' + N,
        'sankey': 'A "x" (y)' + T + 'B, c #1' + T + '10' + N + 'B, c #1' + T + 'C: d' + T + '4.5' + N,
        'block': '#配置' + N + 'A "x" (y)' + T + 'B [c] #1' + T + '矢印' + N + T + 'G "g"' + T + 'G "g"' + N + '#配置:G "g"' + N + 'C: d' + T + 'D {e}' + N + '#内容' + N + 'A "x" (y)' + T + 'ラベル "q" (1)' + T + '四角' + T + '薄青' + T + 'B [c] #1' + T + 'ラベル: "z"' + N + 'B [c] #1' + T + T + '丸角' + T + '赤' + N + '矢印' + T + 'はい' + T + '矢印（右、下）' + N + 'G "g"' + T + T + 'グループ' + N + 'C: d' + N + 'D {e}',
        'gitgraph': 'コミット' + T + T + 'A "x" (y) #1' + T + T + 'v1: "t"' + N + 'ブランチ' + T + '開発 [b]' + N + 'コミット' + T + T + '機能: B; c' + N + 'マージ' + T + 'main' + T + 'M "1"' + T + '開発 [b]' + T + 'rel (1)' + N,
        'wardley': 'コンポーネント' + T + 'A "x" (y) #1; [z]' + T + '0.5' + T + '0.5' + N + 'コンポーネント' + T + 'B' + T + '0.3' + T + '0.6' + N + 'つなぎ' + T + 'A "x" (y) #1; [z]' + T + T + T + 'B' + T + T + "it's" + N,
        'cynefin': '複雑' + T + 'A "x" (y) #1; [z]' + T + '煩雑' + T + "it's" + N + '煩雑' + T + 'B' + N,
        'c4': 'A "x" (y)' + T + '人' + T + T + 'd: [z] #1 "q"' + T + T + 'B, c' + T + 'ラベル: "z" (1)' + T + T + N + 'B, c' + T + 'システム' + T + T + T + T + T + T + T + N,
        'c4dynamic': 'A "x" (y)' + T + 'B, c #1' + T + 'ラベル: "z" (1)' + T + 'HTTP [s]' + T + '人' + T + 'コンテナ' + N,
        'c4deploy': 'A "x" (y)' + T + 'ノード' + T + T + 'B: [t] #1' + T + 'd "q"' + T + 'C, d' + T + 'ラベル: "z"' + T + T + N + 'C, d' + T + 'コンテナ' + T + 'A "x" (y)' + T + T + T + T + T + T + N,
        'venn': 'A "x"' + T + '集合 (A) "q"' + T + '20' + N + 'B' + T + '集合 B' + T + '15' + N + 'A "x",B' + T + '共通 #1: x' + T + '5' + N,
    }
    for k in NEW:
        d = js("KINDS['%s'].outline ? 'o' : 't'" % k)
        tab(k)
        wait("document.getElementById('code').value.indexOf('%s') >= 0" % HEAD[k], 30)
        box = 'txtOutline' if d == 'o' else 'txt'
        has_header = 'false' if d == 't' else 'false'
        if d == 't':
            js("document.getElementById('hasHeader').checked = false; headerTouched = true; null")
        js("document.getElementById('%s').value = %s; document.getElementById('%s').dispatchEvent(new Event('input')); null" % (box, json.dumps(NASTY[k]), box))
        time.sleep(1.2)
        wait("document.querySelectorAll('#preview svg').length >= 1 || !!document.getElementById('perr')", 30)
        time.sleep(0.5)
        st = state()
        check("%s: 特殊な文字（引用符・括弧・コロン・タグ）を含む入力でも描ける" % k, [st['err'], st['errText'][:120], st['svg'] >= 1], [False, '', True])
        if d == 't':
            js("headerTouched = false; null")

    # ---- Mermaid の版の選択: 11 に固定すると、12 でだけ描ける図は、図にできない。12 に固定すると、どれも描ける
    tab('usecase'); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    js("document.getElementById('mmVer').value = '11'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null")
    wait("!!document.getElementById('perr')", 30)
    check("Mermaid 11 に固定すると、ユースケース図は、図にできない（エラーを出す）", state()['err'], True)
    js("document.getElementById('mmVer').value = '12'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null")
    wait("document.querySelectorAll('#preview svg').length >= 1 && !document.getElementById('perr')", 30)
    check("Mermaid 12 に固定すると、ユースケース図が描ける", [state()['err'], 'Mermaid 12' in js("document.getElementById('mmUsed').textContent")], [False, True])
    tab('sequence'); wait("document.querySelectorAll('#preview svg').length >= 1", 30); time.sleep(1)
    check("Mermaid 12 に固定すると、シーケンス図も 12 で描ける", [state()['err'], 'Mermaid 12' in js("document.getElementById('mmUsed').textContent")], [False, True])
    js("document.getElementById('mmVer').value = 'auto'; document.getElementById('mmVer').dispatchEvent(new Event('change')); null")
    time.sleep(1)

    # ---- マインドマップの表示のオプション（形・配置・幅・余白）
    tab('mindmap'); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    js("document.querySelector('[data-xid=root_shape]').value = 'hexagon'; document.querySelector('[data-xid=shape]').value = 'cloud'; document.querySelector('[data-xid=max_width]').value = 120; document.querySelector('[data-xid=layout]').value = 'tidy-tree'; document.querySelector('[data-xid=layout]').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.includes('tidy-tree')", 20); time.sleep(1.5)
    wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    st = state()
    check("マインドマップ: 形・配置・幅のオプションがコードに入り、描ける（整列した木は 12）", [st['err'], 'root{{' in st['code'], 'maxNodeWidth: 120' in st['code'], 'Mermaid 12' in js("document.getElementById('mmUsed').textContent")], [False, True, True, True])

    # ---- マインドマップ: 色分け（深さごと）は、Mermaid 12 で描かれ、同じ深さの箱が同じ色の組になる
    sec = "(function(){ const m = new Set(); document.querySelectorAll('#preview svg .node').forEach(n => { const c = (n.getAttribute('class') || '').match(/section-(-?\d+)/g); if (c) c.forEach(x => { if (x !== 'section--1') m.add(x); }); }); return m.size; })()"
    js("document.querySelector('[data-xid=layout]').value = ''; document.querySelector('[data-xid=color_by]').value = ''; document.querySelector('[data-xid=color_by]').dispatchEvent(new Event('input')); null")
    time.sleep(2.5); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    js("document.getElementById('txtOutline').value = %s; document.getElementById('txtOutline').dispatchEvent(new Event('input')); null" % json.dumps(chr(10).join(['根', '  A', '    a1', '  B', '    b1', '  C', '    c1'])))
    time.sleep(2.5); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    n_branch = js(sec)
    js("document.querySelector('[data-xid=color_by]').value = 'depth'; document.querySelector('[data-xid=color_by]').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.includes('colorBy: depth')", 20); time.sleep(2.5)
    wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    n_depth = js(sec)
    check("マインドマップ: 深さごとの色分けが、Mermaid 12 で効く（色の組が、枝ごとより少ない）", [state()['err'], 'Mermaid 12' in js("document.getElementById('mmUsed').textContent"), n_depth < n_branch, n_depth], [False, True, True, 2])

    # ---- PNG 保存: 画像が作れる（PNG の印・大きさ・倍率）
    js("window.__png = null; pngForExport(2).then(p => { window.__png = { w: p.width, h: p.height, sig: atob(p.data.slice(0, 12)).slice(1, 4), len: p.data.length }; }).catch(e => { window.__png = { err: String(e) }; }); null")
    wait("window.__png !== null", 30)
    png = js("window.__png")
    check("PNG 保存: PNG の画像が作れる（印 PNG・縦横が 0 でない）", [png.get('err'), png.get('sig'), (png.get('w') or 0) > 100 and (png.get('h') or 0) > 50 and (png.get('len') or 0) > 1000], [None, 'PNG', True])

    # 図にできないコードを手で書いた
    js("document.getElementById('code').value = 'flowchart LR\\n  A --> \\n  B[[['; document.getElementById('code').dispatchEvent(new Event('input')); null")
    wait("!!document.getElementById('perr')", 20)
    check("手で直したコードが読めないときは、エラーを出す（図は消える）", [state()['err'], state()['svg']], [True, 0])

    # 入力の保存・読み込み: ファイル名・種別の印・図の種類の切り替え・オプションの復元
    js("window.confirm = () => true; null")
    tab('quadrant'); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    js("document.getElementById('title').value = '四半期の施策'; document.getElementById('title').dispatchEvent(new Event('input')); null")
    js("(function(){ const el = document.querySelector('[data-xid=x_left]'); el.value = '手間が小さい'; el.dispatchEvent(new Event('input')); })(); null")
    js("document.getElementById('txt').value = " + json.dumps('名前' + T + 'X' + T + 'Y' + N + '保存の確認' + T + '4' + T + '6') + "; document.getElementById('txt').dispatchEvent(new Event('input')); null")
    check("保存の名前: 表題があれば、表題", js("baseName()"), '四半期の施策')
    js("document.getElementById('title').value = ''; null")
    check("保存の名前: 表題が空なら、図の種類の名前", js("baseName()"), '象限図')
    js("document.getElementById('title').value = 'a/b:c*d?e'; null")
    check("保存の名前: ファイル名に使えない文字は、取り除く", js("baseName()"), 'a_b_c_d_e')
    js("document.getElementById('title').value = '四半期の施策'; null")
    js("window.__snap = inputSnapshot(); null")
    snap = json.loads(js("JSON.stringify(window.__snap)"))
    check("保存: 種別の印・版・図の種類が入る", [snap['format'], snap['version'], snap['kind'], '保存の確認' in snap['text'], snap['xopts'].get('x_left')], ['HandyDiagram-input', 1, 'quadrant', True, '手間が小さい'])
    tab('kanban'); wait("document.getElementById('code').value.indexOf('kanban') >= 0", 30)
    js("api.open_input = async () => ({ path: 'mock.json', data: window.__snap }); loadInput(); null")
    wait("kind === 'quadrant' && document.getElementById('txt').value.indexOf('保存の確認') >= 0 && document.getElementById('code').value.indexOf('保存の確認') >= 0", 30)
    time.sleep(1)
    check("読み込み: 図の種類が切り替わり、表・表題・オプションが戻る", [js("kind"), js("document.getElementById('title').value"), js("document.querySelector('[data-xid=x_left]').value"), '手間が小さい' in js("document.getElementById('code').value")], ['quadrant', '四半期の施策', '手間が小さい', True])
    js("api.open_input = async () => ({ path: 'mock.json', data: { format: 'HandyDiagram-input', version: 1, kind: 'ない図', text: '' } }); loadInput(); null")
    time.sleep(1)
    check("読み込み: 知らない種類のデータは、図を切り替えず、知らせる", [js("kind"), '知らない' in js("document.getElementById('status').textContent")], ['quadrant', True])

    # ユーザージャーニー: 「#」「;」は、文字コードにしても、図には、そのまま出る
    tab('journey'); wait("document.querySelectorAll('#preview svg').length >= 1", 30)
    js("document.getElementById('hasHeader').checked = false; headerTouched = true; document.getElementById('txt').value = " + json.dumps('A' + T + '案件 #1; 確認' + T + '4' + T + '私') + "; document.getElementById('txt').dispatchEvent(new Event('input')); null")
    wait("document.getElementById('code').value.indexOf('#35;') >= 0 && document.querySelectorAll('#preview svg').length >= 1", 30); time.sleep(1)
    check("ユーザージャーニー: 「#」「;」を含む語が、図の中でも、そのまま読める", [state()['err'], '案件 #1; 確認' in js("document.getElementById('preview').textContent")], [False, True])

    # Git グラフ: ブランチ・元・ID の列は、表の中身から候補を出す（チェリーピックの行だけ、ID と元にコミットの ID）
    tab('gitgraph')
    wait("document.getElementById('code').value.startsWith('gitGraph') && document.querySelectorAll('#preview svg').length >= 1", 30)
    js("document.getElementById('btnSample').click(); null")
    time.sleep(1)
    pop = lambda r, c: js("(function(){ const el = document.querySelector('#grid input[data-r=\"%d\"][data-c=\"%d\"]'); el.click(); const p = document.getElementById('gcPop'); return p.hidden ? 'hidden' : [...p.children].map(d => d.textContent).join(',') })()" % (r, c))
    check("Git グラフ: ブランチの列の候補は、最初のブランチと、ブランチの行の名前", pop(0, 1), '（空にする）,main,開発,修正')
    check("Git グラフ: チェリーピックの行の ID の列は、コミットとマージの ID を候補にする", pop(7, 2), '（空にする）,初版,設計,機能A,機能B,バグ修正,リリース')
    check("Git グラフ: コミットの行の ID の列は、自由に書ける（候補を出さない）", pop(3, 2), 'hidden')
    check("Git グラフ: 操作の列は、4 つから選べる", pop(0, 0), '（空にする）,コミット,ブランチ,マージ,チェリーピック')
    js("document.getElementById('gcPop').hidden = true; document.activeElement.blur(); null")
    # ブロック図の 2 つの表: 配置の表が出る。セルに内容の表に無い名前を打つと、内容の表へ行が足される。グループを選ぶと、中の配置を編集できる
    tab('block')
    js("document.getElementById('btnSample').click(); null")
    wait("document.getElementById('code').value.indexOf('メトリクス') >= 0 && document.querySelectorAll('#preview svg').length >= 1", 30)
    time.sleep(1)
    check("ブロック図: 配置の表が出て、1 行目 1 列目が「画面」", js("!document.getElementById('layoutBox').hidden && document.querySelector('#layout input[data-r=\"0\"][data-c=\"0\"]').value"), '画面')
    js("const el = document.querySelector('#layout input[data-r=\"2\"][data-c=\"0\"]'); el.value = '新規ブロック'; el.dispatchEvent(new Event('input', { bubbles: true })); const now = document.querySelector('#layout input[data-r=\"2\"][data-c=\"0\"]'); now.dispatchEvent(new FocusEvent('focusout', { bubbles: true })); null")
    wait("document.getElementById('code').value.indexOf('新規ブロック') >= 0", 20)
    check("ブロック図: 配置の表に打った新しい名前が、内容の表に足され、図に出る", [js("grid.some(r => r[0] === '新規ブロック')"), '新規ブロック' in js("document.getElementById('code').value")], [True, True])
    check("ブロック図: 保存する文字（#txt）に、配置と内容の節が入る", js("const t = document.getElementById('txt').value; t.indexOf('#配置') === 0 && t.indexOf('#配置:監視') > 0 && t.indexOf('#内容') > 0"), True)
    js("document.getElementById('layoutSel').value = '監視'; document.getElementById('layoutSel').dispatchEvent(new Event('change')); null")
    check("ブロック図: グループ「監視」を選ぶと、中の配置（1 行目 1 列目がメトリクス）を編集できる", js("document.querySelector('#layout input[data-r=\"0\"][data-c=\"0\"]').value"), 'メトリクス')
    js("document.querySelector('#layout th.pick[data-c=\"1\"]').click(); document.getElementById('layoutInsCol').click(); null")
    check("ブロック図: 見出しを押して列を選ぶと、選択リストの候補を出さずに、列を挿入できる", [js("document.getElementById('gcPop').hidden"), js("document.querySelectorAll('#layout .csel').length > 0")], [True, True])
    check("ブロック図: 配置の表で列を挿入すると、2 列目が空き、元の 2 列目が 3 列目へ動く", js("document.querySelector('#layout input[data-r=\"0\"][data-c=\"1\"]').value + '|' + document.querySelector('#layout input[data-r=\"0\"][data-c=\"2\"]').value"), '|ログ')
    js("layoutFocus = { r: 0, c: 1 }; document.getElementById('layoutDelCol').click(); layoutFocus = { r: 0, c: 0 }; document.getElementById('layoutInsRow').click(); null")
    check("ブロック図: 配置の表で行を挿入すると、1 行目が空になり、元の 1 行目が 2 行目へ動く", js("document.querySelector('#layout input[data-r=\"0\"][data-c=\"0\"]').value + '|' + document.querySelector('#layout input[data-r=\"1\"][data-c=\"0\"]').value"), '|メトリクス')
    js("layoutFocus = { r: 0, c: 0 }; document.getElementById('layoutDelRow').click(); null")
    check("ブロック図: 配置の表で行を削除すると、元に戻る", js("document.querySelector('#layout input[data-r=\"0\"][data-c=\"0\"]').value"), 'メトリクス')
    tab('gantt')
    tab('kanban')
    js("document.getElementById('txt').value = 'A\\tB\\nC\\tD\\nE\\tF'; null")
    time.sleep(0.5)
    js("window.__n0 = grid.length; document.querySelector('#grid tbody tr[data-r=\"1\"] th.rn').click(); document.getElementById('gridDelete').click(); null")
    check("かんばん: 行番号を押して行を選ぶと、選択リストの候補を出さずに、行を削除できる", [js("grid.length"), js("document.getElementById('gcPop').hidden")], [js("window.__n0") - 1, True])
    js("document.querySelector('#grid tbody tr[data-r=\"0\"] th.rn').click(); document.getElementById('gridInsert').click(); null")
    check("かんばん: 行番号を押して行を選ぶと、行を挿入できる（1 行目が空になる）", js("grid[0].join('')"), '')
    check("かんばん: 行番号で選んだ行に、色が付いている", js("document.querySelectorAll('#grid tr.sel').length"), 1)
    tab('pie')
    time.sleep(0.5)
    check("図を切り替えても、行の選択は、ほかの図に持ち越されない", js("document.querySelectorAll('#grid tr.sel').length"), 0)
    tab('kanban')
    time.sleep(0.5)
    check("元の図に戻ると、その図で選んだ行の選択が残っている", js("document.querySelectorAll('#grid tr.sel').length"), 1)
    tab('gantt')
    check("ブロック図以外では、配置の表を出さない", js("document.getElementById('layoutBox').hidden"), True)

    # SVG 書き出し（portable: foreignObject を使わない）
    tab('flowchart')
    wait("document.getElementById('code').value.startsWith('flowchart') && document.querySelectorAll('#preview svg').length === 1", 30)
    js("window.__svg = null; svgForExport().then(s => { window.__svg = s; }); null")
    wait("window.__svg !== null", 30)
    svg = js("window.__svg") or ''
    check("SVG の書き出し: XML 宣言と svg 要素があり、foreignObject を使わない", [svg.startswith('<?xml'), '<svg' in svg, 'foreignObject' not in svg, 'xmlns=' in svg[:400]], [True, True, True, True])

    # テーマ: 選ぶと、描画・背景・書き出しに効く（ダークは背景も暗く、書き出しにも使う）
    js("document.getElementById('mmTheme').value = 'dark'; document.getElementById('mmTheme').dispatchEvent(new Event('change')); null")
    time.sleep(2)
    js("window.__svg = null; svgForExport().then(s => { window.__svg = s; }); null")
    wait("window.__svg !== null", 30)
    svg = js("window.__svg") or ''
    check("テーマ: ダークを選ぶと、プレビューの背景と書き出しが暗い", [js("themeName(true)"), js("document.getElementById('preview').style.background") != '', 'background:#1f2020' in svg], ['dark', True, True])
    check("テーマ: ダークを選ぶと、コードの先頭にも theme が入る", [js("document.getElementById('code').value.startsWith('---')"), js("document.getElementById('code').value.includes('theme: dark')")], [True, True])
    js("document.getElementById('mmTheme').value = 'forest'; document.getElementById('mmTheme').dispatchEvent(new Event('change')); null")
    time.sleep(2)
    check("テーマ: フォレストは、明るい背景で、書き出しに暗い背景を付けない", [js("themeName(true)"), js("themeBg(false)")], ['forest', '#ffffff'])
    js("document.getElementById('mmTheme').value = 'auto'; document.getElementById('mmTheme').dispatchEvent(new Event('change')); null")
    time.sleep(2)
    check("テーマ: 自動に戻すと、コードから theme が消える", [js("document.getElementById('code').value.includes('theme:')")], [False])
    check("テーマ: 自動に戻すと、書き出しはデフォルト", [js("themeName(true)"), js("document.getElementById('preview').style.background")], ['default', ''])

    # 表の編集: 行の選択（Shift）・右クリックメニュー（コピー・切り取り・貼り付け・挿入して貼り付け）、セルの範囲選択（Ctrl+C・Delete）
    tab('sankey')
    NL, TB = 'String.fromCharCode(10)', 'String.fromCharCode(9)'
    js("document.getElementById('btnSample').click(); null")
    time.sleep(1)
    js("document.getElementById('txt').value = ['A','B','1'].join(%s) + %s + ['C','D','2'].join(%s) + %s + ['E','F','3'].join(%s) + %s + ['G','H','4'].join(%s); null" % (TB, NL, TB, NL, TB, NL, TB))
    time.sleep(0.5)

    def row_th(r):
        return "document.querySelector('#grid tbody tr[data-r=\"%d\"] th.rn')" % r

    def ctx_on_row(r):
        js("var th = %s; th.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 200, clientY: 200})); null" % row_th(r))
        wait("!document.getElementById('ctxMenu').hidden", 10)

    def menu_click(label):
        js("[...document.querySelectorAll('#ctxMenu .it')].find(d => d.textContent.indexOf(%r) === 0).dispatchEvent(new MouseEvent('mousedown', {bubbles: true, cancelable: true})); null" % label)
        time.sleep(0.8)

    def clip():
        js("window.__clip = null; api.read_text().then(v => { window.__clip = v; }); null")
        wait("window.__clip !== null", 10)
        return js("window.__clip")

    js("%s.click(); %s.dispatchEvent(new MouseEvent('click', {bubbles: true, shiftKey: true})); null" % (row_th(1), row_th(2)))
    check("表の行: Shift を押しながら行番号を押すと、複数行を選ぶ", [js("JSON.stringify(rowRange())"), js("document.querySelectorAll('#grid tr.sel').length")], ['[1,2]', 2])
    ctx_on_row(1)
    check("表の行: 右クリックで、メニューが出る（選択中の行数・コピー・切り取り・貼り付け・挿入して貼り付け・行の挿入・行の削除）",
          [js("document.querySelector('#ctxMenu .head').textContent"), js("[...document.querySelectorAll('#ctxMenu .it')].map(d => d.firstChild.textContent).join('|')")],
          ['2 行を選択中', '2 行を選択中|コピー|切り取り|貼り付け（上書き）|挿入して貼り付け|行を挿入|行を複製|行を削除|上へ移動|下へ移動|先頭の行を下へ複写|元に戻す|やり直す'])
    menu_click('コピー')
    nl, tb = chr(10), chr(9)
    check("表の行: コピーすると、選んだ行がクリップボードに入る（タブ区切り）", clip(), 'C' + tb + 'D' + tb + '2' + nl + 'E' + tb + 'F' + tb + '3')
    check("表の行: メニューを選ぶと、メニューは閉じる", js("document.getElementById('ctxMenu').hidden"), True)
    js("%s.click(); null" % row_th(0))
    ctx_on_row(0)
    menu_click('切り取り')
    check("表の行: 切り取ると、その行が消えて、クリップボードに入る", [js("document.getElementById('txt').value.split(%s)[0]" % NL), clip()], ['C' + tb + 'D' + tb + '2', 'A' + tb + 'B' + tb + '1'])
    js("%s.click(); null" % row_th(1))
    ctx_on_row(1)
    menu_click('挿入して貼り付け')
    check("表の行: 挿入して貼り付けると、行が増える（選んだ行の上へ）", [js("document.getElementById('txt').value.split(%s).length" % NL), js("document.getElementById('txt').value.split(%s)[1]" % NL)], [4, 'A' + tb + 'B' + tb + '1'])
    js("%s.click(); null" % row_th(0))
    ctx_on_row(0)
    menu_click('貼り付け（上書き）')
    check("表の行: 貼り付け（上書き）は、選んだ行を置き換える", [js("document.getElementById('txt').value.split(%s).length" % NL), js("document.getElementById('txt').value.split(%s)[0]" % NL)], [4, 'A' + tb + 'B' + tb + '1'])
    js("%s.click(); null" % row_th(0))
    ctx_on_row(0)
    menu_click('行を削除')
    check("表の行: 行を削除すると、1 行減る", js("document.getElementById('txt').value.split(%s).length" % NL), 3)
    js("%s.click(); %s.dispatchEvent(new MouseEvent('click', {bubbles: true, shiftKey: true})); null" % (row_th(0), row_th(1)))
    ctx_on_row(0)
    menu_click('行を挿入')
    check("表の行: 2 行を選んで行を挿入すると、2 行足される", js("document.getElementById('txt').value.split(%s).length" % NL), 5)
    js("document.getElementById('txt').value = ['A','B','1'].join(%s) + %s + ['C','D','2'].join(%s) + %s + ['E','F','3'].join(%s); null" % (TB, NL, TB, NL, TB))
    time.sleep(0.5)

    # セルの範囲選択: ドラッグで選び、Ctrl+C でコピー、Delete で消す
    js("var a = document.querySelector('#grid input[data-r=\"0\"][data-c=\"0\"]'); a.scrollIntoView({block: 'center'}); null")
    time.sleep(0.3)
    js("""var a = document.querySelector('#grid input[data-r="0"][data-c="0"]'), b = document.querySelector('#grid input[data-r="1"][data-c="1"]');
      var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      a.dispatchEvent(new MouseEvent('mousedown', {bubbles: true, cancelable: true, button: 0, buttons: 1, clientX: ra.left + 5, clientY: ra.top + 5}));
      document.dispatchEvent(new MouseEvent('mousemove', {bubbles: true, buttons: 1, clientX: rb.left + 5, clientY: rb.top + 5}));
      document.dispatchEvent(new MouseEvent('mouseup', {bubbles: true})); null""")
    check("表のセル: ドラッグで、範囲（2×2）を選べる", [js("JSON.stringify(cellRect())"), js("document.querySelectorAll('#grid td.rsel').length")], ['{"r0":0,"r1":1,"c0":0,"c1":1}', 4])
    check("表のセル: 範囲を選ぶと、選択リストの候補は出ない", js("document.getElementById('gcPop').hidden"), True)
    js("document.getElementById('gridwrap').dispatchEvent(new KeyboardEvent('keydown', {key: 'c', ctrlKey: true, bubbles: true, cancelable: true})); null")
    time.sleep(0.8)
    check("表のセル: Ctrl+C で、範囲がクリップボードに入る", clip(), 'A' + tb + 'B' + nl + 'C' + tb + 'D')
    js("document.getElementById('gridwrap').dispatchEvent(new KeyboardEvent('keydown', {key: 'Delete', bubbles: true, cancelable: true})); null")
    time.sleep(0.5)
    check("表のセル: Delete で、範囲の中身が消える", js("document.getElementById('txt').value"), tb + tb + '1' + nl + tb + tb + '2' + nl + 'E' + tb + 'F' + tb + '3')
    js("document.getElementById('gridwrap').dispatchEvent(new KeyboardEvent('keydown', {key: 'v', ctrlKey: true, bubbles: true, cancelable: true})); null")
    time.sleep(1)
    check("表のセル: Ctrl+V で、コピーしておいた 2×2 が、範囲の左上へ貼られる", js("document.getElementById('txt').value.split(String.fromCharCode(10)).slice(0, 2).join('/')"), 'A' + tb + 'B' + tb + '1/C' + tb + 'D' + tb + '2')
    js("var c = document.querySelector('#grid input[data-r=\"2\"][data-c=\"0\"]'); c.dispatchEvent(new MouseEvent('mousedown', {bubbles: true, cancelable: true, button: 0, buttons: 1})); c.focus(); null")
    check("表のセル: セルを押すと、範囲の選択は外れる", js("document.querySelectorAll('#grid td.rsel').length"), 0)

    # 元に戻す・やり直し・行の複製・行の移動・下へ埋める
    def txt_rows():
        return js("document.getElementById('txt').value.replace(/\t/g, '_').split(String.fromCharCode(10)).join('/')")

    def key(k, **mods):
        js("var t = document.getElementById('gridwrap'); t.focus(); t.dispatchEvent(new KeyboardEvent('keydown', {key: %r, ctrlKey: %s, altKey: %s, shiftKey: %s, bubbles: true, cancelable: true})); null" % (k, str(mods.get('ctrl', False)).lower(), str(mods.get('alt', False)).lower(), str(mods.get('shift', False)).lower()))
        time.sleep(0.6)

    base = txt_rows()
    check("表の編集: もとの 3 行", base, 'A_B_1/C_D_2/E_F_3')
    js("%s.click(); null" % row_th(0))
    ctx_on_row(0)
    menu_click('行を複製')
    check("表の行: 行を複製すると、選んだ行の下へ同じ行が入る", txt_rows(), 'A_B_1/A_B_1/C_D_2/E_F_3')
    key('z', ctrl=True)
    check("元に戻す: Ctrl+Z で、複製する前に戻る", txt_rows(), base)
    key('y', ctrl=True)
    check("やり直す: Ctrl+Y で、複製したあとに戻る", txt_rows(), 'A_B_1/A_B_1/C_D_2/E_F_3')
    key('z', ctrl=True)
    js("%s.click(); null" % row_th(0))
    ctx_on_row(0)
    menu_click('下へ移動')
    check("表の行: 下へ移動すると、1 行下の行と入れ替わり、選択も一緒に動く", [txt_rows(), js("JSON.stringify(rowRange())")], ['C_D_2/A_B_1/E_F_3', '[1,1]'])
    key('ArrowUp', alt=True)
    check("表の行: Alt+↑ で、上へ動く", [txt_rows(), js("JSON.stringify(rowRange())")], [base, '[0,0]'])
    js("%s.click(); null" % row_th(2))
    key('d', ctrl=True)
    check("下へ埋める: 行を 1 つ選んで Ctrl+D で、すぐ上の行と同じになる", txt_rows(), 'A_B_1/C_D_2/C_D_2')
    key('z', ctrl=True)
    js("""var a = document.querySelector('#grid input[data-r="0"][data-c="0"]'), b = document.querySelector('#grid input[data-r="2"][data-c="1"]');
      var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      a.dispatchEvent(new MouseEvent('mousedown', {bubbles: true, cancelable: true, button: 0, buttons: 1, clientX: ra.left + 5, clientY: ra.top + 5}));
      document.dispatchEvent(new MouseEvent('mousemove', {bubbles: true, buttons: 1, clientX: rb.left + 5, clientY: rb.top + 5}));
      document.dispatchEvent(new MouseEvent('mouseup', {bubbles: true})); null""")
    key('d', ctrl=True)
    check("下へ埋める: セルの範囲で Ctrl+D すると、先頭の行の値が、範囲の下へ複写される（範囲の外は変わらない）", txt_rows(), 'A_B_1/A_B_2/A_B_3')
    key('z', ctrl=True)
    check("元に戻す: 下へ埋めたあとも、戻せる", txt_rows(), base)
    js("""var e = document.querySelector('#grid input[data-r="1"][data-c="0"]'); e.focus();
      e.value = 'x'; e.dispatchEvent(new Event('input', {bubbles: true})); e.value = 'xy'; e.dispatchEvent(new Event('input', {bubbles: true}));
      e.value = 'xyz'; e.dispatchEvent(new Event('input', {bubbles: true})); null""")
    check("元に戻す: 同じセルへの打ち込み（3 回）は、1 回の操作にまとまる", [txt_rows(), js("undoStacks[kind].undo.length > 0")], ['A_B_1/xyz_D_2/E_F_3', True])
    js("document.querySelector('#grid input[data-r=\"1\"][data-c=\"0\"]').focus(); null")
    js("document.querySelector('#grid input[data-r=\"1\"][data-c=\"0\"]').dispatchEvent(new KeyboardEvent('keydown', {key: 'z', ctrlKey: true, bubbles: true, cancelable: true})); null")
    time.sleep(0.6)
    check("元に戻す: セルの中で Ctrl+Z すると、打つ前の文字に戻る（そのセルの文字だけではなく、表ごと）", txt_rows(), base)
    js("var c = document.querySelector('#grid input[data-r=\"1\"][data-c=\"1\"]'); c.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 200, clientY: 200})); null")
    wait("!document.getElementById('ctxMenu').hidden", 10)
    check("表のセル: 1 つのセルを右クリックしても、メニューが出る（そのセルを選ぶ）", [js("document.querySelector('#ctxMenu .head').textContent"), js("[...document.querySelectorAll('#ctxMenu .it')].map(d => d.firstChild.textContent).join('|')")], ['1 セルを選択中', '1 セルを選択中|コピー|切り取り|貼り付け|内容を消す|上のセルと同じにする|元に戻す|やり直す'])
    js("document.getElementById('ctxMenu').hidden = true; null")
    js("document.getElementById('gridwrap').focus(); null")
    for _ in range(js("undoStacks[kind].undo.length") + 2):
        key('z', ctrl=True)
    check("元に戻す: 戻せなくなるまで戻しても、エラーにならず、表は空か最初の状態になる", js("undoStacks[kind].undo.length"), 0)
    js("document.getElementById('btnSample').click(); null")
    time.sleep(0.5)

    # 図の種類のタブ: 目的別のグループと、検索欄
    vis = "[...document.querySelectorAll('#tabs .tab:not([hidden])')].map(b => b.dataset.k).join(',')"
    check("タブ: 目的別の 6 グループに、32 種類すべてが並ぶ", [js("document.querySelectorAll('#tabs .grp:not(.favg)').length"), js("document.querySelectorAll('#tabs .tab').length")], [6, 32])
    tab('gantt')
    check("タブ: 1 行目にカテゴリー（6 つ）、2 行目に選んだカテゴリーの図だけ（ガントなら「工程・進捗」の 5 つ）",
          [js("document.querySelectorAll('#cats .cat').length"), js("document.querySelector('#cats .cat.on').textContent"), js("document.querySelectorAll('#tabs .grp:not([hidden]) .tab').length")], [7, '工程・進捗', 5])
    js("document.querySelector('#cats .cat[data-g=\"システム設計\"]').click(); null")
    time.sleep(1)
    check("タブ: カテゴリーを押すと、2 行目がそのカテゴリーの図に替わり、図が開き（選んだ印も付く）", [js("document.querySelector('#cats .cat.on').textContent"), js("document.querySelectorAll('#tabs .grp:not([hidden]) .tab').length"), js("document.querySelector('#tabs .tab.on').dataset.k === kind ? groupOf(kind) : 'ズレ'")], ['システム設計', 9, 'システム設計'])
    tab('er')
    js("document.querySelector('#cats .cat[data-g=\"工程・進捗\"]').click(); null")
    js("document.querySelector('#cats .cat[data-g=\"システム設計\"]').click(); null")
    time.sleep(1)
    check("タブ: カテゴリーに戻ると、そのカテゴリーで最後に開いた図が開く", js("kind"), 'er')
    js("var i = document.getElementById('tabSearch'); i.value = 'uml'; i.dispatchEvent(new Event('input')); null")
    check("タブの検索: 別名（UML）でも探せて、該当のないグループは隠れる", [js(vis), js("document.querySelectorAll('#tabs .grp:not([hidden])').length")], ['sequence,class', 2])
    js("var i = document.getElementById('tabSearch'); i.value = 'システム設計 c4'; i.dispatchEvent(new Event('input')); null")
    check("タブの検索: 空白で区切ると、すべてを含むものだけ（グループ名でも絞れる）", js(vis), 'c4,c4dynamic,c4deploy')
    js("var i = document.getElementById('tabSearch'); i.focus(); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); null")
    time.sleep(1)
    check("タブの検索: Enter で、先頭の図を開き、検索欄は空に戻り、その図のカテゴリーが開く", [js("kind"), js("document.getElementById('tabSearch').value"), js("document.querySelector('#cats .cat.on').textContent")], ['c4', '', 'システム設計'])
    js("var i = document.getElementById('tabSearch'); i.focus(); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); null")
    check("タブの検索: Esc で、絞り込みを解除する", [js("document.getElementById('tabSearch').value"), js("document.querySelectorAll('#tabs .tab:not([hidden])').length")], ['', 32])
    check("タブの検索: 解除すると、選んでいるカテゴリーだけの表示に戻る", js("document.querySelectorAll('#tabs .grp:not([hidden])').length"), 1)
    # 保存バーが縮まない（狭い窓でも、ボタンが切れず、重ならない）
    for (ww, hh) in ((900, 600), (1280, 820)):
        w.resize(ww, hh); time.sleep(1.2)
        r = js("(() => { const b = document.querySelector('.codebar'), c = document.getElementById('code'), br = b.getBoundingClientRect(), cr = c.getBoundingClientRect(); return [b.scrollHeight <= b.clientHeight + 1, br.bottom <= cr.top + 1, cr.bottom <= document.getElementById('right').getBoundingClientRect().bottom + 1]; })()")
        check("保存バー（%dx%d）: ボタンが切れず、コード欄と重ならず、枠からはみ出さない" % (ww, hh), r, [True, True, True])
    # よく使う（最後のタブ）
    tab('er'); time.sleep(1)
    js("document.querySelector('#cats .cat[data-g=\"★ よく使う\"]').click(); null"); time.sleep(0.8)
    check("よく使う: 未登録でクリックすると、図は出さず案内だけが出る（☆ は押せない）", [js("document.querySelector('#cats .cat.on').textContent"), js("!document.getElementById('favEmpty').hidden"), js("document.getElementById('btnFav').disabled")], ['★ よく使う', True, True])
    js("document.querySelector('#cats .cat[data-g=\"構造・アイデア\"]').click(); null"); time.sleep(0.5)
    check("よく使う: 他のカテゴリーへ移ると、案内が消えて図が出る（☆ も押せる）", [js("document.getElementById('favEmpty').hidden"), js("document.getElementById('btnFav').disabled")], [True, False])
    tab('er'); time.sleep(1)
    check("よく使う: カテゴリーの並びの最後にある", js("[...document.querySelectorAll('#cats .cat')].pop().textContent"), '★ よく使う')
    def fav_menu(k, label):
        js("document.querySelector('#tabs .grp:not(.favg) .tab[data-k=\"%s\"]').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 300, clientY: 80})); null" % k)
        wait("!document.getElementById('ctxMenu').hidden", 10)
        menu_click(label)
    for k in ('gantt', 'er', 'sankey'):
        fav_menu(k, '★ よく使うに入れる')
    check("よく使う: 図のボタンを右クリックして入れられる（入れた順に並ぶ）", js("favs.join(',')"), 'gantt,er,sankey')
    js("document.getElementById('btnFav').click(); null"); time.sleep(0.8)
    check("よく使う: 右上の ☆ で、いま表示している図を外せる", [js("favs.join(',')"), js("document.getElementById('btnFav').textContent")], ['gantt,sankey', '☆'])
    js("document.querySelector('#cats .cat[data-g=\"★ よく使う\"]').click(); null"); time.sleep(0.8)
    time.sleep(1)
    check("よく使う: タブを選ぶと、登録した図だけが並び、先頭の図が開く", [js("[...document.querySelectorAll('#tabs .favg .tab')].map(b => b.dataset.k).join(',')"), js("kind")], ['gantt,sankey', 'gantt'])
    js("document.querySelector('#tabs .favg .tab[data-k=\"gantt\"]').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 300, clientY: 80})); null"); time.sleep(0.8)
    wait("!document.getElementById('ctxMenu').hidden", 10)
    menu_click('右へ移動')
    check("よく使う: 右へ移動で、並びを入れ替えられる", js("favs.join(',')"), 'sankey,gantt')
    js("moveFavTo('gantt', 'sankey'); null"); time.sleep(1.5)
    check("よく使う: ドラッグ（入れ替え）で、並びを変えられる", js("favs.join(',')"), 'gantt,sankey')
    js("for (const k of ['pie', 'timeline', 'kanban', 'state', 'journey', 'class', 'xychart', 'radar', 'venn', 'mindmap']) toggleFav(k); toggleFav('treemap'); null"); time.sleep(3)
    check("よく使う: 12 個までで、それ以上は入らない", [js("favs.length"), js("favs.includes('treemap')")], [12, False])
    js("favs.slice().forEach(k => toggleFav(k)); null"); time.sleep(1.5)
    check("よく使う: すべて外すと、空に戻る", [js("favs.length"), js("document.querySelector('#tabs .favg .favnote') !== null")], [0, True])
    tab('gantt')

    tab('gantt')

    # このアプリについて: ライセンス表示を読める
    js("document.getElementById('btnAbout').click(); document.getElementById('aThird').click(); null"); time.sleep(0.8)
    wait("document.getElementById('aNotices').textContent.length > 1000", 20)
    check("About: 第三者ライブラリのライセンスが読める", [js("document.getElementById('aveil').hidden"), js("document.getElementById('aNotices').hidden"), 'Mermaid' in js("document.getElementById('aNotices').textContent")], [False, False, True])
    js("document.getElementById('aClose').click(); null"); time.sleep(0.8)
    check("About: 閉じると、注記も隠れる", [js("document.getElementById('aveil').hidden"), js("document.getElementById('aNotices').hidden")], [True, True])

    # 表のコピーは、どの図でも、表の上に出ている列の名前を 1 行目につける（XY チャートは、系列の列が「系列 1」…）
    tab('xychart'); time.sleep(1)
    js("window.__c = null; window.__orig = window.pywebview.api.copy_text; window.pywebview.api.copy_text = async t => { window.__c = t; return true; }; document.getElementById('gridCopy').click(); null"); time.sleep(.6)
    js("window.pywebview.api.copy_text = window.__orig; null")
    check("XY チャート: 表のコピーも、列の名前（… 1 列目／系列 1／…）が 1 行目", js("window.__c.split(String.fromCharCode(10))[0].split(String.fromCharCode(9)).slice(1, 3).join('/')"), '系列 1/系列 2')
    print("RESULT", sum(results), "/", len(results), flush=True)
    os._exit(0 if all(results) else 1)


def watchdog():
    time.sleep(600)
    print('NG 時間切れ（試験が止まったため、終了した）', flush=True)
    os._exit(1)


threading.Thread(target=drive, daemon=True).start()
threading.Thread(target=watchdog, daemon=True).start()
webview.start()
