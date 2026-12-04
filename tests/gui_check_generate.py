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
    check("ガント: 見出し行を、自動で判定している", js("document.getElementById('hasHeader').checked"), True)
    check("ガント: 列の選びが、自動で当たっている", js("[...document.querySelectorAll('#cols select')].map(s => s.dataset.role + '=' + s.value).join(',')"), 'task=0,start=1,end=2,section=3,status=4')

    check("ガント: 開始日・終了日の選択肢から、日付として読めない列（タスク・担当・状態）が選べなくなっている",
          js("[...document.querySelectorAll('#cols select')].filter(s => s.dataset.role === 'start' || s.dataset.role === 'end').map(s => [...s.options].filter(o => o.disabled).map(o => o.textContent.split('（')[0]).join('/')).join(' | ')"),
          'タスク/担当/状態 | タスク/担当/状態')

    for k, head in (('pie', 'pie'), ('flowchart', 'flowchart'), ('timeline', 'timeline'), ('outline', 'mindmap')):
        tab(k)
        ok = wait("document.getElementById('code').value.startsWith('%s') && document.querySelectorAll('#preview svg').length === 1" % head, 30)
        st = state()
        check("%s: サンプルが、実際の Mermaid で描ける" % k, [ok, st['err'], st['errText'][:80]], [True, False, ''])

    tab('flowchart')
    wait("document.getElementById('code').value.startsWith('flowchart') && document.querySelectorAll('#preview svg').length === 1", 30)
    check("流れ図: 分かれる箱がひし形になる（チェックで切り替えられる）", [js("document.getElementById('code').value.includes('{\"内容確認\"}')"), js("document.getElementById('rDecide').style.display")], [True, ''])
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
    wait("document.getElementById('code').value.includes('3M')", 20)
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
    lines = ['元' + chr(9) + '先' + chr(9) + '元の形' + chr(9) + '先の形']
    names = [disp for _i, disp, _a, _h in _G.FLOW_SHAPES]
    for k, disp in enumerate(names):
        lines.append('中心' + chr(9) + ('箱%d "引用" (括弧) %s' % (k, disp)) + chr(9) + '四角' + chr(9) + disp)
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
    wait("document.getElementById('code').value.startsWith('mindmap')", 20)
    js("document.getElementById('shape').value = 'flow'; document.getElementById('shape').dispatchEvent(new Event('input')); null")
    check("階層: 流れ図の形に切り替えても描ける", wait("document.getElementById('code').value.startsWith('flowchart') && document.querySelectorAll('#preview svg').length === 1", 30), True)

    # 特殊な文字（引用符・括弧・コロン・日本語）
    tab('outline')
    nasty = 'A "q" (x) [y] {z}\n  B: c; d #e\n  <b>タグ</b>\n    日本語（全角）'
    js("document.getElementById('shape').value = 'mind'; document.getElementById('txtOutline').value = %s; document.getElementById('txtOutline').dispatchEvent(new Event('input')); null" % json.dumps(nasty))
    ok = wait("document.getElementById('code').value.includes('#quot;') && document.querySelectorAll('#preview svg').length === 1", 30)
    st = state()
    check("特殊な文字（引用符・括弧・コロン・タグ）を含む階層も、図になる", [ok, st['err'], st['errText'][:100]], [True, False, ''])

    tab('flowchart')
    nasty_tbl = '元\t先\t条件\n"受付"\t(確認)\t[a]: b\n(確認)\t{承認}\t#1\n'
    js("document.getElementById('txt').value = %s; document.getElementById('txt').dispatchEvent(new Event('input')); null" % json.dumps(nasty_tbl))
    ok = wait("document.getElementById('code').value.includes('承認') && document.querySelectorAll('#preview svg').length === 1", 30)
    st = state()
    check("特殊な文字を含む矢印の一覧も、図になる", [ok, st['err'], st['errText'][:100]], [True, False, ''])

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

    # 図にできないコードを手で書いた
    js("document.getElementById('code').value = 'flowchart LR\\n  A --> \\n  B[[['; document.getElementById('code').dispatchEvent(new Event('input')); null")
    wait("!!document.getElementById('perr')", 20)
    check("手で直したコードが読めないときは、エラーを出す（図は消える）", [state()['err'], state()['svg']], [True, 0])

    # SVG 書き出し（portable: foreignObject を使わない）
    tab('flowchart')
    wait("document.getElementById('code').value.startsWith('flowchart') && document.querySelectorAll('#preview svg').length === 1", 30)
    js("window.__svg = null; svgForExport().then(s => { window.__svg = s; }); null")
    wait("window.__svg !== null", 30)
    svg = js("window.__svg") or ''
    check("SVG の書き出し: XML 宣言と svg 要素があり、foreignObject を使わない", [svg.startswith('<?xml'), '<svg' in svg, 'foreignObject' not in svg, 'xmlns=' in svg[:400]], [True, True, True, True])

    # このアプリについて: ライセンス表示を読める
    js("document.getElementById('btnAbout').click(); document.getElementById('aThird').click(); null")
    wait("document.getElementById('aNotices').textContent.length > 1000", 20)
    check("About: 第三者ライブラリのライセンスが読める", [js("document.getElementById('aveil').hidden"), js("document.getElementById('aNotices').hidden"), 'Mermaid' in js("document.getElementById('aNotices').textContent")], [False, False, True])
    js("document.getElementById('aClose').click(); null")
    check("About: 閉じると、注記も隠れる", [js("document.getElementById('aveil').hidden"), js("document.getElementById('aNotices').hidden")], [True, True])

    print("RESULT", sum(results), "/", len(results), flush=True)
    os._exit(0 if all(results) else 1)


def watchdog():
    time.sleep(300)
    print('NG 時間切れ（試験が止まったため、終了した）', flush=True)
    os._exit(1)


threading.Thread(target=drive, daemon=True).start()
threading.Thread(target=watchdog, daemon=True).start()
webview.start()
