"""表・テキスト・フォルダーから、Mermaid の図のコードを作る。

画面に依存しない（文字列を受け取り、文字列を返す）。試験は tests/test_generators.py と、実際の Mermaid で描けるかの
画面テスト（tests/gui_check_generate.py）。

どの関数も (コード, 警告の一覧) を返す。**読み取れない行は、黙って捨てず、警告に出す**（図から消えたことに、気づけるように）。
"""
import csv
import io
import os
import re
import unicodedata

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".idea", ".vscode", "dist", "build"}


# ---------------------------------------------------------------- 表の読み取り
def parse_table(text):
    """タブ区切り（Excel からの貼り付け）またはカンマ区切りの文字列を、行の一覧にする。空行は除く。"""
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    if not text.strip():
        return []
    first = next((ln for ln in text.split("\n") if ln.strip()), "")
    delim = "\t" if "\t" in first else ","
    rows = []
    for row in csv.reader(io.StringIO(text), delimiter=delim):
        cells = [c.strip() for c in row]
        if any(cells):
            rows.append(cells)
    return rows


_NUM = re.compile(r"^[-+]?\d[\d,]*(\.\d+)?%?$")
_DATE = re.compile(r"^\d{4}[-/.年]\d{1,2}([-/.月]\d{1,2}日?)?$|^\d{1,2}[/月]\d{1,2}日?$")


def guess_header(rows):
    """1 行目が見出しか。1 行目に数値・日付が 1 つも無く、(2 行目に有る、または、1 行目が「元」「開始」のような見出しの語で、
    しかも、その語が下の行に出てこない)なら、見出しとみなす。文字だけの表（矢印の一覧など）でも、見出しを見つけるため。"""
    if len(rows) < 2:
        return False

    def has_value(row):
        return any(_NUM.match(c) or _DATE.match(c) for c in row if c)
    if has_value(rows[0]):
        return False
    if has_value(rows[1]):
        return True
    hints = re.compile("|".join(p for d in _COLUMN_HINTS.values() for p in d.values()), re.I)
    cells = [c for c in rows[0] if c]
    below = {c for r in rows[1:] for c in r}
    return bool(cells) and any(len(c) <= 8 and hints.search(c) for c in cells) and not any(c in below for c in cells)


def column_types(rows, has_header):
    """列ごとに、本文の値のうち、日付・期間・数値として読めるものの数を返す（列の選びで、使えない列を外すため）。

    [{"filled": 空でない値の数, "date": ..., "duration": ..., "number": ...}, ...]
    """
    body = rows[1:] if has_header else rows
    n = max((len(r) for r in rows), default=0)
    out = []
    for i in range(n):
        vals = [_cell(r, i) for r in body]
        vals = [v for v in vals if v]
        out.append({"filled": len(vals),
                    "date": sum(1 for v in vals if norm_date(v) is not None),
                    "duration": sum(1 for v in vals if norm_duration(v)),
                    "number": sum(1 for v in vals if _NUM.match(v))})
    return out


def split_header(rows, has_header):
    if has_header and rows:
        return rows[0], rows[1:]
    return None, rows


def column_names(rows, has_header):
    """列の名前（見出しがあれば、それ。なければ「列 1」…）。"""
    n = max((len(r) for r in rows), default=0)
    head = rows[0] if has_header and rows else []
    return [head[i] if i < len(head) and head[i] else "列 %d" % (i + 1) for i in range(n)]


# ---------------------------------------------------------------- 文字の扱い
def label(text):
    """ノードの文字。引用符・改行・先頭末尾の空白を、Mermaid が読める形にする（#quot; で引用符を表す）。"""
    s = re.sub(r"\s+", " ", str(text)).strip()
    return s.replace('"', "#quot;")


def plain(text):
    """ガント・タイムラインの文字（':' ';' '#' が構文になるので、全角にする）。"""
    s = re.sub(r"\s+", " ", str(text)).strip()
    return s.replace(":", "：").replace(";", "；").replace("#", "＃")


def _cell(row, i):
    return row[i].strip() if i is not None and 0 <= i < len(row) else ""


# ---------------------------------------------------------------- 日付
_ERA = {"令和": 2018, "平成": 1988, "昭和": 1925, "R": 2018, "H": 1988, "S": 1925}


def norm_date(s):
    """日付を YYYY-MM-DD にする。読めなければ None。

    2026/12/1・2026-12-01・2026.12.1・2026年12月1日（全角の数字も、曜日の（月）つきも可）、令和8年12月1日・R8.12.1 など。
    """
    t = unicodedata.normalize("NFKC", str(s)).strip()
    t = re.sub(r"[(（][^)）]*[)）]$", "", t).strip()                 # 末尾の（月）などの曜日
    m = re.match(r"^(令和|平成|昭和|[RHS])\s*(\d{1,2}|元)[-/.年]\s*(\d{1,2})[-/.月]\s*(\d{1,2})日?$", t)
    if m:
        y = _ERA[m.group(1)] + (1 if m.group(2) == "元" else int(m.group(2)))
        mo, d = int(m.group(3)), int(m.group(4))
    else:
        m = re.match(r"^(\d{4})[-/.年]\s*(\d{1,2})[-/.月]\s*(\d{1,2})日?$", t)
        if not m:
            return None
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    return "%04d-%02d-%02d" % (y, mo, d)


# 期間: 5d・2w のような Mermaid の書き方と、5日・2週間・3ヶ月 のような日本語の書き方
_DUR_UNITS = {"日": "d", "週": "w", "時間": "h", "分": "m", "秒": "s", "年": "y",
              "ヶ月": "M", "か月": "M", "カ月": "M", "ヵ月": "M", "ケ月": "M", "ヵ月": "M", "箇月": "M", "ヶ月": "M"}
_DUR_JA = re.compile(r"^(\d+)\s*(日|週|時間|分|秒|年|[ヶかカヵケ箇]月)間?$")
_DURATION = re.compile(r"^\d+\s*[dwhmsMy]$")


def norm_duration(s):
    """期間を Mermaid の書き方（5d・2w・3M など）にする。期間として読めなければ None。"""
    t = unicodedata.normalize("NFKC", str(s)).strip()
    if _DURATION.match(t):
        return t.replace(" ", "")
    m = _DUR_JA.match(t)
    if m:
        unit = m.group(2)
        return m.group(1) + _DUR_UNITS.get(unit, _DUR_UNITS.get(unit[-2:] if len(unit) > 1 else unit, "d"))
    return None


STATUS = {"完了": "done", "済": "done", "done": "done", "進行中": "active", "着手": "active", "active": "active",
          "重要": "crit", "遅延": "crit", "crit": "crit"}
# マイルストーン（日付だけの節目。長さの無い、ひし形）。状態の列、または終了の列に、この語を書く
MILESTONE = {"マイルストーン", "ﾏｲﾙｽﾄｰﾝ", "milestone", "ms", "節目", "◆", "◇"}


def _tags(text):
    """状態の欄の文字から、Mermaid の印（done・active・crit）と、マイルストーンかを返す。「完了 マイルストーン」のように並べてもよい。"""
    tags, ms = [], False
    for w in re.split(r"[、,，/／・\s]+", unicodedata.normalize("NFKC", str(text)).strip().lower()):
        if w in MILESTONE or w in {m.lower() for m in MILESTONE}:
            ms = True
        elif w in STATUS and STATUS[w] not in tags:
            tags.append(STATUS[w])
    return tags, ms


# ---------------------------------------------------------------- ガントチャート
GANTT_DEFAULT = {"font": 11, "bar": 20, "gap": 4}          # Mermaid の既定（Handy Markdown Editor の表示と同じ）
GANTT_RANGE = {"font": (8, 40), "bar": (10, 80), "gap": (0, 30)}


def gantt_style(font=None, bar=None, gap=None):
    """ガントの文字・棒の大きさを、範囲に収めて返す。既定と同じなら、設定の行（init）は要らない。"""
    given = {"font": font, "bar": bar, "gap": gap}
    v = {}
    for k, d in GANTT_DEFAULT.items():
        lo, hi = GANTT_RANGE[k]
        try:
            n = int(given[k])
        except (TypeError, ValueError):
            n = d
        v[k] = min(hi, max(lo, n))
    return v


def gantt(rows, task, start, end, section=None, status=None, title="", font=None, bar=None, gap=None):
    """rows: 見出しを除いた行。task・start・end・section・status は列の番号（無ければ None）。
    end は、終了日、または期間（5d・2w など）。"""
    warns = []
    out = ["gantt"]
    st = gantt_style(font, bar, gap)
    if st != GANTT_DEFAULT:
        # 設定は、コードの先頭に書く。コードだけを貼っても（Handy Markdown Editor でも）、同じ大きさで描ける。
        # 左側の幅（セクション名の欄）は、文字の大きさに合わせて広げる
        pad = round(75 * st["font"] / GANTT_DEFAULT["font"])
        out.insert(0, '%%{init: {"gantt": {"fontSize": ' + str(st["font"]) + ', "sectionFontSize": ' + str(st["font"]) + ', "barHeight": ' + str(st["bar"])
                   + ', "barGap": ' + str(st["gap"]) + ', "leftPadding": ' + str(pad) + '}}}%%')
    if title.strip():
        out.append("    title " + plain(title))
    out += ["    dateFormat YYYY-MM-DD", "    axisFormat %m/%d"]
    last_section = None
    n = 0
    for no, row in enumerate(rows, 1):
        name = _cell(row, task)
        if not name:
            warns.append("%d 行目: タスク名が空なので、読み飛ばしました" % no)
            continue
        s = norm_date(_cell(row, start))
        e_raw = _cell(row, end)
        if s is None:
            warns.append("%d 行目（%s）: 開始日を読めないので、読み飛ばしました（%s）" % (no, name, _cell(row, start) or "空"))
            continue
        tags, ms = _tags(_cell(row, status))
        if unicodedata.normalize("NFKC", e_raw).strip().lower() in {m.lower() for m in MILESTONE}:
            ms = True
        dur = norm_duration(e_raw)
        if ms:
            e = "0d"                                  # マイルストーンは、長さを持たない（終了の欄は、空でも、何が書いてあっても使わない）
        elif dur:
            e = dur
        else:
            e = norm_date(e_raw)
            if e is None:
                warns.append("%d 行目（%s）: 終了日（期間）を読めないので、読み飛ばしました（%s）" % (no, name, e_raw or "空"))
                continue
            if e < s:
                warns.append("%d 行目（%s）: 終了日が開始日より前です（そのまま出します）" % (no, name))
        sec = _cell(row, section)
        if section is not None and sec != last_section:
            out.append("    section " + plain(sec or "（未分類）"))
            last_section = sec
        n += 1
        if ms:
            tags.append("milestone")
        out.append("    %s :%s%s, %s, %s" % (plain(name), "".join(t + ", " for t in tags), "t%d" % n, s, e))
    if n == 0:
        warns.append("描けるタスクがありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- 円グラフ
def _pct(v, default, lo, hi):
    try:
        n = float(v)
    except (TypeError, ValueError):
        n = default
    return min(hi, max(lo, n))


def pie(rows, name, value, title="", show_data=True, hole=0, text_pos=75, legend="right", highlight=""):
    """円グラフ。hole は中央の穴の大きさ（0〜90 %。0 なら円、それ以上でドーナツ）、text_pos は割合の文字を置く位置
    （0〜100 %。円の中心 0、外周 100）、legend は凡例の位置（right・bottom）、highlight は強調する項目の名前。
    既定と違うものだけを、コードの先頭の設定の行（init）に書く（コードだけを貼っても、同じ見た目になる）。"""
    warns = []
    cfg = []
    h, tp = _pct(hole, 0, 0, 90), _pct(text_pos, 75, 0, 100)
    if h:
        cfg.append('"donutHole": %g' % (h / 100))
    if tp != 75:
        cfg.append('"textPosition": %g' % (tp / 100))
    if legend == "bottom":
        cfg.append('"legendPosition": "bottom"')
    hl = str(highlight or "").strip()
    if hl:
        cfg.append('"highlightSlice": "%s"' % hl.replace("\\", "\\\\").replace('"', "'"))
    out = (['%%{init: {"pie": {' + ", ".join(cfg) + '}}}%%'] if cfg else []) + [("pie showData" if show_data else "pie") + ((" title " + plain(title)) if title.strip() else "")]
    n = 0
    for no, row in enumerate(rows, 1):
        nm = _cell(row, name)
        v = _cell(row, value).replace(",", "").rstrip("%")
        try:
            num = float(v)
        except ValueError:
            warns.append("%d 行目（%s）: 数値を読めないので、読み飛ばしました（%s）" % (no, nm or "空", _cell(row, value) or "空"))
            continue
        if not nm or num <= 0:
            warns.append("%d 行目: 名前が空、または 0 以下なので、読み飛ばしました" % no)
            continue
        n += 1
        out.append('    "%s" : %s' % (label(nm), ("%g" % num)))
    if n == 0:
        warns.append("描けるデータがありません")
    elif hl and not any(l.startswith('    "%s" :' % label(hl)) for l in out):
        warns.append("強調する項目「%s」が、データの中にありません" % hl)
    return "\n".join(out), warns


# ---------------------------------------------------------------- フローチャート（辺の一覧）
# 流れ図の箱の種類: (識別名, 表示名, 別名の一覧, 書き方)。書き方は、("[", "]") のような括りか、("@", 図形の名前)。
# 「@」は、Mermaid 11.3 以降の書き方（n1@{ shape: doc, label: "…" }）。11 と 12 のどちらでも描ける
FLOW_SHAPES = [
    ("rect", "四角", ["長方形", "箱", "処理", "rect", "box", "process"], ("[", "]")),
    ("round", "角丸", ["丸角", "round", "rounded"], ("(", ")")),
    ("stadium", "端子（開始・終了）", ["端子", "開始終了", "楕円", "stadium", "terminal"], ("([", "])")),
    ("subroutine", "サブルーチン", ["定義済み処理", "subroutine"], ("[[", "]]")),
    ("cylinder", "円柱（データベース）", ["円柱", "データベース", "db", "database", "cylinder"], ("[(", ")]")),
    ("circle", "円", ["丸", "circle"], ("((", "))")),
    ("doublecircle", "二重丸", ["二重円", "doublecircle"], ("(((", ")))")),
    ("diamond", "ひし形（判定）", ["ひし形", "菱形", "判定", "条件", "分岐", "diamond", "decision"], ("{", "}")),
    ("hexagon", "六角形（準備）", ["六角形", "準備", "hexagon", "prepare"], ("{{", "}}")),
    ("parallel", "平行四辺形（入出力）", ["平行四辺形", "入出力", "データ", "parallelogram", "io"], ("[/", "/]")),
    ("parallel_alt", "平行四辺形（逆向き）", ["平行四辺形逆", "入出力逆", "parallelogramalt"], ("[\\", "\\]")),
    ("trapezoid", "台形", ["trapezoid"], ("[/", "\\]")),
    ("trapezoid_alt", "逆台形（手作業）", ["逆台形", "手作業", "trapezoidalt"], ("[\\", "/]")),
    ("doc", "書類", ["文書", "帳票", "document", "doc"], ("@", "doc")),
    ("docs", "複数書類", ["複数文書", "複数帳票", "documents", "docs"], ("@", "docs")),
    ("delay", "遅延（待ち）", ["遅延", "待ち", "保留", "delay"], ("@", "delay")),
    ("manual_input", "手入力", ["手入力", "キー入力", "manualinput"], ("@", "sl-rect")),
    ("display", "表示", ["画面", "表示", "display"], ("@", "curv-trap")),
    ("stored", "保存データ", ["保存", "ストレージ", "storeddata", "stored"], ("@", "bow-rect")),
]


def _shape_key(text):
    return re.sub(r"[\s・_\-（）()　]+", "", unicodedata.normalize("NFKC", str(text)).strip().lower())


_SHAPE_BY_NAME = {}
for _id, _disp, _aliases, _how in FLOW_SHAPES:
    for _n in [_id, _disp] + _aliases:                  # 表示名そのもの（かっこつき）も、名前として読める
        _SHAPE_BY_NAME.setdefault(_shape_key(_n), _id)
for _id, _disp, _aliases, _how in FLOW_SHAPES:
    _SHAPE_BY_NAME.setdefault(_shape_key(_disp.split("（")[0]), _id)      # かっこの前だけ（「ひし形」「円柱」など）は、あいているものだけ
_SHAPE_HOW = {sid: how for sid, _d, _a, how in FLOW_SHAPES}
_TERMINALS = {"開始", "終了", "終わり", "スタート", "ゴール", "start", "end", "begin", "finish"}


def shape_of(text):
    """箱の種類を表す文字（四角・ひし形・円柱・書類 など）から、識別名を返す。読めなければ None。"""
    return _SHAPE_BY_NAME.get(_shape_key(text))


def flow_shape_list():
    """画面に見せる、箱の種類の一覧: [(表示名, 別名をまとめた文字)]。"""
    return [(disp, "、".join(a for a in aliases if not re.fullmatch(r"[A-Za-z_ ]+", a))) for _i, disp, aliases, _h in FLOW_SHAPES]


def _node_text(nid, shape, text):
    how = _SHAPE_HOW[shape]
    t = label(text)
    if how[0] == "@":
        return '    %s@{ shape: %s, label: "%s" }' % (nid, how[1], t)
    return '    %s%s"%s"%s' % (nid, how[0], t, how[1])


def flowchart(rows, src, dst, edge=None, direction="LR", decisions=True, src_shape=None, dst_shape=None, terminals=True, node_shapes=None):
    """各行が 1 本の矢印（元 → 先、ラベルは任意）。同じ名前の箱は 1 つにまとめる。

    箱の種類は、src_shape・dst_shape の列（四角・ひし形・円柱・書類 など）で指定する。同じ名前の箱は、最初に書いた種類を使う。
    指定の無い箱は、次の順で決める。decisions なら、名前が ？ で終わる箱、または、ラベルつきの矢印が 2 本以上出ていく
    箱（「はい」「いいえ」に分かれる箱）を、ひし形にする。terminals なら、「開始」「終了」などを端子（角丸）にする。それ以外は四角。
    """
    warns = []
    ids = {}
    nodes = []
    edges = []

    pairs = []
    for row in rows:
        a, b = _cell(row, src), _cell(row, dst)
        if a and b:
            pairs.append((a, _cell(row, edge)))
    labeled = {}
    for a, lab in pairs:
        if lab:
            labeled[a] = labeled.get(a, 0) + 1
    decision = {a for a, n in labeled.items() if n >= 2} | {a for a, _ in pairs if str(a).endswith(("?", "？"))} if decisions else set()

    explicit = {}                                   # 名前 → 指定された箱の種類（最初に書いたもの）

    def note(no, name, spec):
        if not spec:
            return
        sh = shape_of(spec)
        if sh is None:
            warns.append("%d 行目（%s）: 箱の種類「%s」を読めないので、無視しました" % (no, name, spec))
        elif name not in explicit:
            explicit[name] = sh
        elif explicit[name] != sh:
            warns.append("%d 行目（%s）: 箱の種類「%s」は、前の指定と違うので、前の指定を使います" % (no, name, spec))
    for no, row in enumerate(rows, 1):
        a, b = _cell(row, src), _cell(row, dst)
        if a and b:
            note(no, a, _cell(row, src_shape))
            note(no, b, _cell(row, dst_shape))

    for name, spec in (node_shapes or {}).items():   # 画面で箱ごとに選んだ種類は、列の指定より優先する
        sh = shape_of(spec) if spec else None
        if sh is not None:
            explicit[name] = sh

    def pick(text):
        if text in explicit:
            return explicit[text]
        if text in decision:
            return "diamond"
        if terminals and unicodedata.normalize("NFKC", text).strip().lower() in _TERMINALS:
            return "stadium"
        return "rect"

    def node(text):
        if text not in ids:
            ids[text] = "n%d" % (len(ids) + 1)
            nodes.append(_node_text(ids[text], pick(text), text))
        return ids[text]

    for no, row in enumerate(rows, 1):
        a, b = _cell(row, src), _cell(row, dst)
        if not a or not b:
            warns.append("%d 行目: 元か先が空なので、読み飛ばしました" % no)
            continue
        lab = _cell(row, edge)
        ia, ib = node(a), node(b)
        edges.append("    %s -->%s %s" % (ia, ('|"%s"|' % label(lab)) if lab else "", ib))
    if not edges:
        warns.append("描ける矢印がありません")
    d = direction if direction in ("LR", "TD", "RL", "BT") else "LR"
    return "\n".join(["flowchart " + d] + nodes + edges), warns


# ---------------------------------------------------------------- タイムライン
def timeline(rows, when, what, section=None, title=""):
    warns = []
    out = ["timeline"]
    if title.strip():
        out.append("    title " + plain(title))
    last_sec = None
    last_when = None
    n = 0
    for no, row in enumerate(rows, 1):
        w, t = _cell(row, when), _cell(row, what)
        if not w or not t:
            warns.append("%d 行目: 日付か内容が空なので、読み飛ばしました" % no)
            continue
        sec = _cell(row, section)
        if section is not None and sec and sec != last_sec:
            out.append("    section " + plain(sec))
            last_sec = sec
            last_when = None
        n += 1
        if w == last_when:
            out.append("         : " + plain(t))
        else:
            out.append("        %s : %s" % (plain(w), plain(t)))
            last_when = w
    if n == 0:
        warns.append("描ける行がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- 階層（インデントしたテキスト・フォルダー）
def parse_outline(text):
    """インデントした箇条書きを (深さ, 文字) の一覧にする。タブ 1 つ、または空白 2 つ（以上）が 1 段。'- ' '* ' '・' は取り除く。"""
    items = []
    unit = None
    for raw in (text or "").replace("\r\n", "\n").split("\n"):
        if not raw.strip():
            continue
        m = re.match(r"^([ \t]*)", raw)
        indent = m.group(1)
        body = re.sub(r"^([-*+・●]|\d+[.)])\s+", "", raw[len(indent):].strip())
        if not body:
            continue
        width = len(indent.replace("\t", "    "))
        if width and unit is None:
            unit = width
        items.append((width, body))
    unit = unit or 1
    # 幅を段に直す（飛び越えた深さは、1 段だけ深いものとして扱う）
    out = []
    stack = []
    for width, body in items:
        while stack and stack[-1] >= width:
            stack.pop()
        depth = len(stack)
        stack.append(width)
        out.append((depth, body))
    return out


def mindmap(items, title="", warn_limit=400):
    """items: (深さ, 文字) の一覧。最上位が複数あれば、title（無ければ「全体」）を根にする。"""
    warns = []
    if not items:
        return "mindmap\n  root((空))", ["内容がありません"]
    tops = [i for i in items if i[0] == 0]
    out = ["mindmap"]
    if len(tops) == 1 and items[0][0] == 0:
        out.append('  root(("%s"))' % label(items[0][1]))
        body, shift = items[1:], 1          # 根の子は、深さ 1 から。インデントは 4 つ
    else:
        out.append('  root(("%s"))' % label(title or "全体"))
        body, shift = items, 2              # 最上位が複数なら、表題を根にして、全部をその下へ
    for k, (depth, text) in enumerate(body, 1):
        out.append('%sn%d["%s"]' % ("  " * (depth + shift), k, label(text)))
    if len(items) > warn_limit:
        warns.append("%d 個あります。図が大きくなりすぎるので、減らすことをおすすめします" % len(items))
    return "\n".join(out), warns


def tree_view(items, title="", warn_limit=400, icons=False):
    """(深さ, 文字) の一覧を、Mermaid の treeView-beta（フォルダーの木の表示）にする。

    フォルダーは、名前の末尾の / で見分ける。/ が無くても、下に子がある項目はフォルダーにする。icons なら、
    アイコンを付ける設定を、コードの先頭に書く（コードだけを貼っても、同じ見た目になる）。
    名前は引用符で囲む。treeView は引用符を逃がせないので、引用符は ' にする。最上位が複数でもそのまま並べる。
    """
    if not items:
        return 'treeView-beta\n    "（空）"', ["内容がありません"]
    out = ["treeView-beta"]
    if icons:
        out.insert(0, '%%{init: {"treeView": {"showIcons": true}}}%%')
    for k, (depth, text) in enumerate(items):
        s = re.sub(r"\s+", " ", str(text)).strip().replace('"', "'").rstrip("/")
        has_child = k + 1 < len(items) and items[k + 1][0] > depth
        isdir = has_child or str(text).strip().endswith("/")
        out.append('%s"%s%s"' % ("    " * (depth + 1), s, "/" if isdir else ""))
    warns = []
    if len(items) > warn_limit:
        warns.append("%d 個あります。図が大きくなりすぎるので、減らすことをおすすめします" % len(items))
    return "\n".join(out), warns


def tree_flowchart(items, title="", direction="TD"):
    """(深さ, 文字) の一覧を、親 --> 子 の流れ図にする。"""
    if not items:
        return "flowchart TD\n    n1[\"空\"]", ["内容がありません"]
    d = direction if direction in ("LR", "TD", "RL", "BT") else "TD"
    out = ["flowchart " + d]
    stack = []          # (深さ, id)
    root_needed = len([i for i in items if i[0] == 0]) != 1
    n = 0
    if root_needed:
        n += 1
        out.append('    n%d["%s"]' % (n, label(title or "全体")))
        stack.append((-1, "n%d" % n))
    for depth, text in items:
        n += 1
        nid = "n%d" % n
        out.append('    %s["%s"]' % (nid, label(text)))
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if stack:
            out.append("    %s --> %s" % (stack[-1][1], nid))
        stack.append((depth, nid))
    return "\n".join(out), []


def scan_folder(path, depth=3, max_nodes=300, dirs_only=False, mark_dirs=False):
    """フォルダーを (深さ, 名前) の一覧にする。先頭は、そのフォルダー自身。(一覧, 警告の一覧)。

    mark_dirs なら、フォルダーの名前の末尾に / を付ける（treeView が、フォルダーと見分けるため）。
    """
    warns = []
    path = os.path.abspath(path)
    items = [(0, (os.path.basename(path.rstrip("\\/")) or path) + ("/" if mark_dirs else ""))]
    count = 1

    def walk(folder, d):
        nonlocal count
        if d > depth:
            return
        try:
            entries = sorted(os.scandir(folder), key=lambda e: (not e.is_dir(), e.name.lower()))
        except OSError as e:
            warns.append("読めないフォルダー: %s" % folder)
            return
        for e in entries:
            if e.name.startswith(".") or e.name in SKIP_DIRS:
                continue
            isd = e.is_dir(follow_symlinks=False)
            if dirs_only and not isd:
                continue
            if count >= max_nodes:
                if not any("上限" in w for w in warns):
                    warns.append("%d 個で打ち切りました（上限）。深さを浅くするか、フォルダーだけにしてください" % max_nodes)
                return
            count += 1
            items.append((d, e.name + ("/" if mark_dirs and isd else "")))
            if isd:
                walk(e.path, d + 1)

    walk(path, 1)
    return items, warns


# ---------------------------------------------------------------- 列の自動選び
_COLUMN_HINTS = {
    "gantt": {"task": r"タスク|作業|名前|項目|task|name", "start": r"開始|着手|start|from",
              "end": r"終了|完了|期限|期間|end|to|duration", "section": r"セクション|担当|分類|工程|フェーズ|section|phase|group",
              "status": r"状態|状況|進捗|status"},
    "pie": {"name": r"名前|項目|分類|ラベル|name|label|category", "value": r"値|数|量|額|売上|件数|割合|value|count|amount"},
    "flowchart": {"src_shape": r"元の?(形|種類|箱|図形)|(from|src|source).?shape", "dst_shape": r"先の?(形|種類|箱|図形)|(to|dst|target).?shape", "src": r"元|から|前|from|src|source", "dst": r"先|へ|次|to|dst|target", "edge": r"ラベル|条件|内容|label|edge"},
    "timeline": {"when": r"日付|時期|年月|年|日|when|date|year", "what": r"内容|出来事|イベント|事項|what|event|title", "section": r"期|区分|分類|section|phase"},
}
_DEFAULT_ORDER = {
    "gantt": ["task", "start", "end"], "pie": ["name", "value"], "flowchart": ["src", "dst"], "timeline": ["when", "what"],
}

# その 2（generators2.py の図）の列の見出しの語。役割の順に、先に当てたものが優先する（「関係先」を「関係」より先に、など）
_COLUMN_HINTS.update({
    "sequence": {"src": r"送信元|元|から|from|src|source", "dst": r"送信先|先|へ|to|dst|target", "msg": r"メッセージ|内容|message|msg|text", "kind": r"種類|矢印|種別|type|kind"},
    "class": {"cls": r"クラス|名前|class|name", "member": r"メンバー|属性|操作|フィールド|メソッド|member|attribute|method", "target": r"関係の先|関係先|相手|target",
              "rel": r"関係|relation|rel", "label": r"ラベル|説明|label"},
    "state": {"src": r"元|から|前|from|src|source", "dst": r"先|へ|次|to|dst|target", "label": r"きっかけ|イベント|条件|ラベル|label|event|trigger"},
    "quadrant": {"name": r"名前|項目|施策|name|label", "x": r"^x|x軸|横|手間|コスト", "y": r"^y|y軸|縦|効果|重要|影響"},
    "requirement": {"id": r"^id|名前|番号", "type": r"種類|type|種別", "text": r"内容|本文|テキスト|説明|text", "risk": r"リスク|risk", "verify": r"検証|verif",
                    "target": r"関係先|先|target", "relkind": r"関係|relation|rel"},
    "usecase": {"actor": r"アクター|利用者|ユーザー|actor", "case": r"ユースケース|機能|case", "system": r"システム|境界|system", "include": r"含む|include", "extend": r"拡張|extend"},
    "agentflow": {"flow": r"フロー|エージェント|flow|agent", "name": r"名前|部品|name|part", "shape": r"形|種類|shape|type", "next": r"次|next", "ref": r"参照|ref"},
    "xychart": {"label": r"項目|名前|ラベル|月|カテゴリ|label|name|category"},
    "kanban": {"column": r"列|ステータス|状態|column|status|lane", "card": r"カード|タスク|名前|内容|card|task|title", "assigned": r"担当|assign|owner",
               "ticket": r"チケット|ticket", "priority": r"優先|priority"},
    "architecture": {"name": r"名前|部品|サービス|name|service", "icon": r"アイコン|種類|icon|type", "group": r"グループ|系|group", "to": r"つなぎ先|接続先|先|to|target|link"},
    "radar": {"axis": r"軸|項目|名前|科目|axis|name|label"},
    "venn": {"sets": r"集合|名前|set|name", "label": r"ラベル|表示|label", "size": r"大きさ|サイズ|数|size|count"},
})
_DEFAULT_ORDER.update({
    "sequence": ["src", "dst", "msg"], "class": ["cls"], "state": ["src", "dst"], "quadrant": ["name", "x", "y"], "requirement": ["id"],
    "usecase": ["actor", "case"], "agentflow": ["name"], "xychart": ["label"], "kanban": ["column", "card"], "architecture": ["name"],
    "radar": ["axis"], "venn": ["sets"],
})


def default_columns(kind, names):
    """列の名前から、各役割（task・start など）に当てる列の番号を選ぶ。見つからなければ、先頭から順に当てる（任意の役割は None）。"""
    hints = _COLUMN_HINTS.get(kind, {})
    result = {}
    used = set()
    for role, pattern in hints.items():
        for i, n in enumerate(names):
            if i not in used and re.search(pattern, n, re.I):
                result[role] = i
                used.add(i)
                break
    for pos, role in enumerate(_DEFAULT_ORDER.get(kind, [])):         # 必須の役割は、見つからなければ、順番どおりに
        if role not in result:
            for i in range(len(names)):
                if i not in used:
                    result[role] = i
                    used.add(i)
                    break
    for role in hints:
        result.setdefault(role, None)
    return result


def flowchart_boxes(rows, src, dst, edge=None, decisions=True, terminals=True):
    """流れ図に出る箱の名前と、自動で決まる種類の識別名: [(名前, 識別名)]。画面の「箱ごとの種類」の一覧に使う。"""
    seen, pairs = [], []
    for row in rows:
        a, b = _cell(row, src), _cell(row, dst)
        if a and b:
            pairs.append((a, _cell(row, edge)))
            for t in (a, b):
                if t not in seen:
                    seen.append(t)
    labeled = {}
    for a, lab in pairs:
        if lab:
            labeled[a] = labeled.get(a, 0) + 1
    decision = ({a for a, n in labeled.items() if n >= 2} | {a for a, _ in pairs if str(a).endswith(("?", "？"))}) if decisions else set()
    out = []
    for t in seen:
        if t in decision:
            k = "diamond"
        elif terminals and unicodedata.normalize("NFKC", t).strip().lower() in _TERMINALS:
            k = "stadium"
        else:
            k = "rect"
        out.append((t, k))
    return out


def flow_shape_choices():
    """箱の種類の選択肢: [(識別名, 表示名)]。"""
    return [(i, disp) for i, disp, _a, _h in FLOW_SHAPES]
