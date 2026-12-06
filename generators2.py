"""表・箇条書きから、Mermaid の図のコードを作る（その 2: マインドマップ・シーケンス・クラスなど）。

どの関数も、(コード, 警告の一覧) を返す。読めない行は、黙って捨てず、警告に出す（generators.py と同じ方針）。
画面に依存しない。Mermaid の書き方は、実際に Mermaid 11・12 で描いて確かめてある（tests/render_probe.py）。
"""
import re
import unicodedata

from generators import _cell, label, norm_date, plain  # noqa: F401  同じ文字の扱いを使う


def _norm(s):
    """比較用: 全角半角・大小文字・空白・中点をそろえる。"""
    return re.sub(r"[\s・_\-]+", "", unicodedata.normalize("NFKC", str(s)).strip().lower())


def _q(text):
    """引用符で囲む文字の中身。改行を空白にし、引用符を #quot; にする。"""
    return label(text)


def _wrap_px(text, width):
    """文字の幅の目安（全角 16px・半角 8.5px）で、width を超えるところに <br/> を入れる。
    Mermaid の折り返しは空白でしか割らないので、日本語は、最大の幅を変えても折り返されない。そこで、こちらで割る。"""
    s = label(text)
    if width <= 0:
        return s
    lines, cur, w, last_sp = [], "", 0.0, -1
    toks = re.findall(r"#quot;|.", s)
    for t in toks:
        cw = 8.5 if (t == "#quot;" or ord(t[0]) < 256) else 16.0
        if w + cw > width and cur:
            if last_sp > 0:                                 # 空白があれば、そこで割る
                lines.append(cur[:last_sp].rstrip()); cur = cur[last_sp:].lstrip()
                w = sum(8.5 if (u == "#quot;" or ord(u[0]) < 256) else 16.0 for u in re.findall(r"#quot;|.", cur))
            else:
                lines.append(cur); cur, w = "", 0.0
            last_sp = -1
        if t == " ":
            last_sp = len(cur)
        cur += t; w += cw
    if cur:
        lines.append(cur)
    return "<br/>".join(lines)


def _opt(x, key, default=""):
    v = (x or {}).get(key, default)
    return default if v is None else v


def _int(v, default, lo, hi):
    try:
        n = int(float(v))
    except (TypeError, ValueError):
        n = default
    return min(hi, max(lo, n))


def _num(s):
    """数値の文字（1,234・30%・全角）を数にする。読めなければ None。"""
    t = unicodedata.normalize("NFKC", str(s)).strip().replace(",", "").rstrip("%")
    try:
        return float(t)
    except ValueError:
        return None


def _fmt(n):
    return ("%g" % n)


# ---------------------------------------------------------------- マインドマップ（独立）
MM_SHAPES = {                       # 名前 → (前, 後)。引用符で囲めば、どの文字でも書ける
    "round": ('("', '")'), "square": ('["', '"]'), "circle": ('(("', '"))'),
    "bang": ('))"', '"(('), "cloud": (')"', '"('), "hexagon": ('{{"', '"}}'),
}


def mindmap(items, title="", x=None):
    """(深さ, 文字) の一覧から、マインドマップ。最上位が 1 つなら、それが根。複数なら、表題（無ければ「全体」）が根。

    x: root_shape（根の形）・l1_shape（1 段目の形）・shape（2 段目以降の形）・layout（tidy-tree は Mermaid 12 だけ）・
       max_width（1 つの文字の最大の幅）・padding（余白）・color_by（depth なら、枝ごとでなく、深さごとに色分け。Mermaid 12 だけ）。既定と違うものだけ、コードの先頭の設定（front matter）に書く。
    """
    if not items:
        return 'mindmap\n  root(("（空）"))', ["内容がありません"]
    rs = _opt(x, "root_shape", "circle")
    l1 = _opt(x, "l1_shape", "round")
    sh = _opt(x, "shape", "round")
    l3 = _opt(x, "l3_shape", "") or sh                  # 3 段目（空なら 2 段目と同じ）
    l4 = _opt(x, "l4_shape", "") or l3                  # 4 段目以降（空なら 3 段目と同じ）
    shapes = {k: MM_SHAPES.get(v, MM_SHAPES["round"]) for k, v in (("l1", l1), ("n", sh), ("l3", l3), ("l4", l4))}
    shapes["root"] = MM_SHAPES.get(rs, MM_SHAPES["circle"])
    cfg = []
    layout = _opt(x, "layout", "")
    if layout == "tidy-tree":
        cfg.append("  layout: tidy-tree")
    mw, pad = _int(_opt(x, "max_width", 200), 200, 20, 800), _int(_opt(x, "padding", 10), 10, 0, 100)
    sub = []
    if _opt(x, "color_by", "") == "depth":
        sub.append("    colorBy: depth")
    if mw != 200:
        sub.append("    maxNodeWidth: %d" % mw)
    if pad != 10:
        sub.append("    padding: %d" % pad)
    if sub:
        cfg += ["  mindmap:"] + sub
    out = (["---", "config:"] + cfg + ["---"]) if cfg else []
    out.append("mindmap")
    tops = [i for i in items if i[0] == 0]
    if len(tops) == 1 and items[0][0] == 0:
        root, body, shift = items[0][1], items[1:], 1
    else:
        root, body, shift = (title or "全体"), items, 2
    a, b = shapes["root"]
    out.append("  root%s%s%s" % (a, _q(root), b))
    for k, (depth, text) in enumerate(body, 1):
        level = depth + shift - 1                        # 根の子 = 1 段目
        a, b = shapes["l1"] if level <= 1 else shapes["n"] if level == 2 else shapes["l3"] if level == 3 else shapes["l4"]
        out.append("%sn%d%s%s%s" % ("  " * (depth + shift), k, a, _wrap_px(text, mw), b))
    warns = []
    if len(items) > 400:
        warns.append("%d 個あります。図が大きくなりすぎるので、減らすことをおすすめします" % len(items))
    return "\n".join(out), warns


# ---------------------------------------------------------------- 石川図（特性要因図）
def ishikawa(items, title=""):
    """(深さ, 文字) の一覧から、石川図。最上位（結果・問題）が 1 つなら、それが頭。複数なら、表題（無ければ「結果」）が頭。"""
    if not items:
        return "ishikawa-beta\n    （空）", ["内容がありません"]
    tops = [i for i in items if i[0] == 0]
    single = len(tops) == 1 and items[0][0] == 0
    out = ["ishikawa-beta"]
    if not single:
        out.append("    " + _line(title or "結果"))
    for depth, text in items:
        out.append("    " * (depth + (1 if single else 2)) + _line(text))
    warns = []
    if single and len(items) == 1:
        warns.append("原因がありません（結果だけです）")
    return "\n".join(out), warns


def _plain_title(title):
    """引用符なしの表題（象限図・レーダー・ベン図は、引用符で囲むと、引用符ごと表示される）。改行・空白は 1 つの空白に。"""
    return " ".join(str(title).split())


def _line(text):
    return re.sub(r"\s+", " ", str(text)).strip()


# ---------------------------------------------------------------- シーケンス図
SEQ_ARROWS = {"同期": "->>", "呼び出し": "->>", "呼出": "->>", "要求": "->>", "応答": "-->>", "戻り": "-->>", "返答": "-->>", "返信": "-->>",
              "非同期": "-)", "通知": "-)", "非同期の応答": "--)", "失敗": "-x", "消失": "-x", "線": "->", "実線": "->", "破線": "-->",
              "sync": "->>", "reply": "-->>", "return": "-->>", "async": "-)", "lost": "-x"}


def seq_arrow(text):
    t = unicodedata.normalize("NFKC", str(text)).strip()
    if not t:
        return "->>"
    if t in ("->>", "-->>", "->", "-->", "-)", "--)", "-x", "--x"):
        return t
    return SEQ_ARROWS.get(_norm(t))


SEQ_SHAPES = {"四角": "participant", "箱": "participant", "participant": "participant", "人": "actor", "人の形": "actor", "アクター": "actor", "actor": "actor",
              "境界": "boundary", "boundary": "boundary", "制御": "control", "コントロール": "control", "control": "control",
              "エンティティ": "entity", "実体": "entity", "entity": "entity", "データベース": "database", "db": "database", "database": "database",
              "コレクション": "collections", "collections": "collections", "キュー": "queue", "queue": "queue"}


SEQ_ACTIVATE = {"開始": "+", "活性化": "+", "オン": "+", "+": "+", "＋": "+", "activate": "+", "on": "+",
                "終了": "-", "非活性化": "-", "オフ": "-", "-": "-", "－": "-", "deactivate": "-", "off": "-"}


# 特殊な行（メッセージではなく、ブロックの始まり・区切り・終わり、または注釈）の言葉
SEQ_BLOCKS = {"ループ": "loop", "繰り返し": "loop", "loop": "loop",
              "分岐": "alt", "条件分岐": "alt", "alt": "alt",
              "並行": "par", "並列": "par", "par": "par",
              "任意": "opt", "オプション": "opt", "opt": "opt",
              "重要": "critical", "critical": "critical",
              "中断": "break", "break": "break",
              "背景": "rect", "rect": "rect",
              # 区切りと終わりは「種類/動作」の 1 通りだけ（言い方が何通りもあると混乱するので）
              "分岐/それ以外": "else", "並行/次": "and", "重要/失敗時": "option",
              "ループ/終わり": "end:loop", "分岐/終わり": "end:alt", "並行/終わり": "end:par", "任意/終わり": "end:opt",
              "重要/終わり": "end:critical", "中断/終わり": "end:break", "背景/終わり": "end:rect"}
# 別名（繰り返し・条件分岐・並列・オプション・英語）でも、「種類/動作」の書き方は同じ。リストには出さないが、読める
_SEQ_ENDS = {"loop": "end:loop", "alt": "end:alt", "par": "end:par", "opt": "end:opt", "critical": "end:critical", "break": "end:break", "rect": "end:rect"}
_SEQ_MIDS = {"alt": ("それ以外", "else"), "par": ("次", "and"), "critical": ("失敗時", "option")}
_SEQ_ENDWORDS = ("終わり", "end")
for _w, _k in list(SEQ_BLOCKS.items()):
    if "/" in _w or _k not in _SEQ_ENDS:
        continue
    for _e in _SEQ_ENDWORDS:
        SEQ_BLOCKS.setdefault(_w + "/" + _e, _SEQ_ENDS[_k])
    for _m in _SEQ_MIDS.get(_k, ()):
        SEQ_BLOCKS.setdefault(_w + "/" + _m, {"それ以外": "else", "else": "else", "次": "and", "and": "and", "失敗時": "option", "option": "option"}[_m])
SEQ_NOTES = {"注釈右": "right of", "注釈(右)": "right of", "ノート右": "right of", "メモ右": "right of", "noterightof": "right of", "noteright": "right of",
             "注釈左": "left of", "注釈(左)": "left of", "ノート左": "left of", "メモ左": "left of", "noteleftof": "left of", "noteleft": "left of",
             "注釈": "over", "注釈(上)": "over", "ノート": "over", "メモ": "over", "noteover": "over", "note": "over"}
_SEQ_CLOSERS = {"else": ("alt",), "and": ("par",), "option": ("critical",)}          # 区切りが使える、囲みの種類
_SEQ_OPENERS = ("loop", "alt", "par", "opt", "critical", "break", "rect")


def seq_act_word(text):
    """特殊な行の列に書かれた活性化（「活性化/開始」「活性化/終了」。開始・終了だけでもよい）。活性化の書き方でなければ None。"""
    k = _norm(text)
    if k.startswith("活性化/"):
        return k[4:] or "?"
    return k if k in ("開始", "終了") else None


def seq_special(text):
    """特殊な行の言葉から、("block", 種類) か ("note", 位置)。空は None、読めなければ False。"""
    t = unicodedata.normalize("NFKC", str(text)).strip()
    if not t:
        return None
    k = _norm(t).replace("（", "(").replace("）", ")")
    if k in SEQ_BLOCKS:
        return ("block", SEQ_BLOCKS[k])
    if k in SEQ_NOTES:
        return ("note", SEQ_NOTES[k])
    return False


def _rect_color(text, warns, no):
    c = _color(text)
    if c is None:
        warns.append("%d 行目: 背景の色「%s」を読めないので、無視しました（#ff0000・青 のように書きます）" % (no, text))
        return ""
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", c or "")
    if m:
        h = m.group(1)
        return "rgb(%d, %d, %d)" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    m = re.fullmatch(r"#([0-9a-fA-F]{3})", c or "")
    if m:
        h = m.group(1)
        return "rgb(%d, %d, %d)" % tuple(int(ch * 2, 16) for ch in h)
    return c


def seq_shape(text):
    t = unicodedata.normalize("NFKC", str(text)).strip()
    return SEQ_SHAPES.get(_norm(t)) if t else "participant"


def sequence(rows, src, dst, msg, kind=None, autonumber=False, shape=None, activation=None, auto_activate=False, special=None):
    """各行が 1 本のメッセージ。参加者は、出てきた順に並べる。kind は矢印の種類（同期・応答・非同期・失敗 など）。

    shape は、その行の送信元の形（四角・人・境界・制御・エンティティ・データベース・コレクション・キュー）。同じ参加者は、最初に書いた形を使う。
    送信先が空の行は、メッセージを引かずに、参加者だけを置く。"""
    warns, ids, parts, lines, shapes = [], {}, [], [], {}
    active = {}                                             # 参加者 → 活性化の深さ
    for no, row in enumerate(rows, 1):                      # 先に、形を集める（最初に書いたものを使う）
        a, spec = _cell(row, src), _cell(row, shape)
        if a and spec:
            sh = seq_shape(spec)
            if sh is None:
                warns.append("%d 行目（%s）: 形「%s」を読めないので、四角にしました" % (no, a, spec))
            elif a not in shapes:
                shapes[a] = sh

    def pid(name):
        if name not in ids:
            ids[name] = "p%d" % (len(ids) + 1)
            label = plain(name).replace('"', "'")
            sh = shapes.get(name, "participant")
            if sh in ("participant", "actor"):
                parts.append("  %s %s as %s" % (sh, ids[name], label))
            else:
                parts.append('  participant %s@{ "type": "%s" } as %s' % (ids[name], sh, label))
        return ids[name]
    stack = []                                              # 開いている囲み（loop・alt など）

    def ind(extra=0):
        return "  " * (1 + len(stack) + extra)
    for no, row in enumerate(rows, 1):
        a, b, m = _cell(row, src), _cell(row, dst), _cell(row, msg)
        sp_act = seq_act_word(_cell(row, special)) if special is not None else None
        sp = seq_special(_cell(row, special)) if special is not None and sp_act is None else None
        if sp is False:
            warns.append("%d 行目: 行の指定「%s」を読めないので、無視しました（ループ・分岐・それ以外・並行・並行の次・任意・重要・失敗時・中断・背景・〜終わり・注釈・活性化/開始・活性化/終了）" % (no, _cell(row, special)))
            sp = None
        if sp and sp[0] == "block":
            kind_ = sp[1]
            txt = plain(m).replace('"', "'")
            if kind_ in _SEQ_OPENERS:
                if kind_ == "rect":
                    txt = _rect_color(m, warns, no) or "rgb(200, 220, 255)"
                lines.append("%s%s%s" % (ind(), kind_, (" " + txt) if txt else ""))
                stack.append(kind_)
            elif kind_ in _SEQ_CLOSERS:
                if stack and stack[-1] == "rect" and any(k in _SEQ_CLOSERS[kind_] for k in stack):
                    while stack[-1] == "rect":              # 背景の「終わり」を書き忘れたまま区切りが来たら、背景だけ先に閉じる
                        stack.pop()
                        lines.append("%send" % ind())
                        warns.append("%d 行目: 背景に「終わり」が無かったので、ここで閉じました" % no)
                if stack and stack[-1] in _SEQ_CLOSERS[kind_]:
                    lines.append("%s%s%s" % (ind(-1), kind_, (" " + txt) if txt else ""))
                else:
                    warns.append("%d 行目: 「%s」は、%s の中でしか使えないので、無視しました" % (no, _cell(row, special), "・".join(_SEQ_CLOSERS[kind_])))
            elif kind_.startswith("end:"):                  # 「ループ終わり」など。名指しした囲みまで閉じる（内側の閉じ忘れも閉じる）
                want = kind_[4:]
                if want not in stack:
                    warns.append("%d 行目: 「%s」を閉じる相手（開いている %s）が無いので、無視しました" % (no, _cell(row, special), re.sub(r"[/／]?終わり$", "", _cell(row, special))))
                else:
                    while True:
                        top = stack.pop()
                        lines.append("%send" % ind())
                        if top == want:
                            break
                        warns.append("%d 行目: 内側の %s に「終わり」が無かったので、ここで閉じました" % (no, top))
            continue
        if sp and sp[0] == "note":
            if not a:
                warns.append("%d 行目: 注釈には、送信元（注釈を付ける参加者）が必要なので、読み飛ばしました" % no)
                continue
            target = pid(a) + (("," + pid(b)) if (sp[1] == "over" and b) else "")
            lines.append("%snote %s %s: %s" % (ind(), sp[1], target, plain(m).replace('"', "'") or "　"))
            continue
        if a and not b:
            pid(a)                                          # 送信先が空の行は、参加者だけを置く
            continue
        if not a:
            warns.append("%d 行目: 送信元が空なので、読み飛ばしました" % no)
            continue
        arrow = seq_arrow(_cell(row, kind))
        if arrow is None:
            warns.append("%d 行目: 矢印の種類「%s」を読めないので、同期（->>）にしました" % (no, _cell(row, kind)))
            arrow = "->>"
        mark = ""
        acell = _cell(row, activation) or (_cell(row, special) if sp_act else "")      # 活性化の列か、特殊な行の列（活性化/開始）
        act = SEQ_ACTIVATE.get(_norm(sp_act if (sp_act and not _cell(row, activation)) else acell)) if acell else None
        if acell and act is None:
            warns.append("%d 行目: 活性化「%s」を読めないので、無視しました（活性化/開始・活性化/終了）" % (no, acell))
        if act is None and auto_activate and not acell:
            act = "+" if arrow in ("->>", "->", "-)") else ("-" if arrow in ("-->>", "-->", "--)") else None)
            if act == "-" and not active.get(a):
                act = None                                  # 自動のときは、活性化していない送信元の応答は、黙って何もしない
        if act and arrow in ("-x", "--x"):
            warns.append("%d 行目: 失敗の矢印（%s）には、活性化を付けられないので、無視しました" % (no, arrow))
            act = None
        if act == "-" and not active.get(a):
            warns.append("%d 行目: 「%s」は活性化していないので、終了を無視しました（先に、開始が必要です）" % (no, a))
            act = None
        if act == "+":
            active[b] = active.get(b, 0) + 1
            mark = "+"
        elif act == "-":
            active[a] -= 1
            mark = "-"
        lines.append("%s%s%s%s%s: %s" % (ind(), pid(a), arrow, mark, pid(b), plain(m).replace('"', "'") or "　"))
    if stack:
        warns.append("%s の「終わり」が足りないので、最後に閉じました" % "・".join(stack))
        while stack:
            stack.pop()
            lines.append("%send" % ind())
    if not lines:
        warns.append("描けるメッセージがありません")
    return "\n".join(["sequenceDiagram"] + (["  autonumber"] if autonumber else []) + parts + lines), warns


# ---------------------------------------------------------------- クラス図
CLASS_RELS = {"継承": "inherit", "汎化": "inherit", "実現": "realize", "実装": "realize", "関連": "-->", "依存": "..>", "集約": "o--",
              "コンポジション": "*--", "合成": "*--", "リンク": "--", "線": "--", "点線": "..", "点線リンク": ".."}
_RAW_REL = re.compile(r"^(<\|--|--\|>|\.\.\|>|<\|\.\.|\*--|--\*|o--|--o|-->|<--|\.\.>|<\.\.|--|\.\.)$")


def _class_rel(word):
    t = unicodedata.normalize("NFKC", str(word)).strip()
    if _RAW_REL.match(t):
        return ("raw", t)
    v = CLASS_RELS.get(_norm(t))
    return ("word", v) if v else None


def class_diagram(rows, cls, member=None, rel=None, target=None, rlabel=None, direction="TB", mtype=None):
    """各行は、クラスの属性・操作（member と、その型 mtype）か、関係（rel と target）か、その両方。

    関係の言葉: 継承（元が先を継ぎます）・実現・関連・依存・集約・コンポジション・リンク。記号（<|-- など）も使えます。
    """
    warns, ids, order, members, rels = [], {}, [], {}, []

    def cid(name):
        if name not in ids:
            ids[name] = "C%d" % (len(ids) + 1)
            order.append(name)
            members[name] = []
        return ids[name]
    for no, row in enumerate(rows, 1):
        c = _cell(row, cls)
        if not c:
            warns.append("%d 行目: クラス名が空なので、読み飛ばしました" % no)
            continue
        cid(c)
        m = _cell(row, member)
        if m:
            m = re.sub(r"\s+", " ", m).replace("{", "（").replace("}", "）")
            ty = re.sub(r"\s+", " ", _cell(row, mtype)).replace("{", "（").replace("}", "）")
            if ty:                                          # 型: 操作（末尾が ")"）は「名前() 型」、属性は「名前: 型」
                m = "%s %s" % (m, ty) if m.endswith(")") else "%s: %s" % (m, ty)
            members[c].append(m)
        r, t = _cell(row, rel), _cell(row, target)
        if r or t:
            kind = _class_rel(r) if r else ("word", "-->")
            if not t or kind is None:
                warns.append("%d 行目（%s）: %s" % (no, c, "関係の先が空です" if not t else "関係「%s」を読めません" % r))
                continue
            cid(t)
            rels.append((c, t, kind, _cell(row, rlabel)))
    out = ["classDiagram"] + (["  direction %s" % direction] if direction in ("TB", "LR", "RL", "BT") else [])
    for name in order:
        out.append('  class %s["%s"]' % (ids[name], _q(name)) + (" {" if members[name] else ""))
        for m in members[name]:
            out.append("    " + m)
        if members[name]:
            out.append("  }")
    for c, t, (k, v), lab in rels:
        a, b = ids[c], ids[t]
        if k == "raw":
            line = "%s %s %s" % (a, v, b)
        elif v == "inherit":
            line = "%s <|-- %s" % (b, a)                     # 元が先を継ぐ: 親 <|-- 子
        elif v == "realize":
            line = "%s ..|> %s" % (a, b)
        else:
            line = "%s %s %s" % (a, v, b)
        out.append("  " + line + ((" : " + plain(lab).replace('"', "'")) if lab else ""))
    if not order:
        warns.append("描けるクラスがありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- 状態遷移図
_START_END = {"開始", "終了", "スタート", "ゴール", "start", "end", "[*]"}


def state(rows, src, dst, lab=None, direction="LR", terminals=True):
    """各行が 1 本の遷移（元 → 先、きっかけは任意）。「開始」「終了」は、[*] にする。"""
    warns, ids, decl, lines = [], {}, [], []

    def sid(name):
        if terminals and _norm(name) in {_norm(s) for s in _START_END}:
            return "[*]"
        if name not in ids:
            ids[name] = "s%d" % (len(ids) + 1)
            decl.append('  state "%s" as %s' % (_q(name), ids[name]))
        return ids[name]
    for no, row in enumerate(rows, 1):
        a, b = _cell(row, src), _cell(row, dst)
        if not a or not b:
            warns.append("%d 行目: 元か先が空なので、読み飛ばしました" % no)
            continue
        t = _cell(row, lab)
        lines.append("  %s --> %s%s" % (sid(a), sid(b), (" : " + plain(t).replace('"', "'")) if t else ""))
    if not lines:
        warns.append("描ける遷移がありません")
    d = direction if direction in ("LR", "TB", "RL", "BT") else "LR"
    return "\n".join(["stateDiagram-v2", "  direction " + d] + decl + lines), warns


# ---------------------------------------------------------------- 象限図
def quadrant(rows, name, xcol, ycol, title="", x=None):
    """各行が 1 つの点（名前・X・Y）。X・Y は、0〜1、または 0〜10・0〜100 などで、範囲は自動（scale で固定もできる）。"""
    warns, pts = [], []
    for no, row in enumerate(rows, 1):
        n, vx, vy = _cell(row, name), _num(_cell(row, xcol)), _num(_cell(row, ycol))
        if not n or vx is None or vy is None:
            warns.append("%d 行目（%s）: 名前か X・Y の数値を読めないので、読み飛ばしました" % (no, n or "空"))
            continue
        pts.append((no, n, vx, vy))
    scale = _opt(x, "scale", "auto")
    if scale == "auto":
        top = max([max(vx, vy) for _, _, vx, vy in pts] or [1])
        scale = 1 if top <= 1 else 10 if top <= 10 else 100 if top <= 100 else top
    else:
        scale = _num(scale) or 1
    out = ["quadrantChart"]
    if str(title).strip():
        out.append("  title " + _plain_title(title))      # 引用符で囲むと、囲んだまま表示される
    q = lambda k, default: str(_opt(x, k, default)).replace('"', "'") or default           # noqa: E731
    out.append('  x-axis "%s" --> "%s"' % (q("x_left", "低"), q("x_right", "高")))
    out.append('  y-axis "%s" --> "%s"' % (q("y_bottom", "低"), q("y_top", "高")))
    for i, d in ((1, "右上"), (2, "左上"), (3, "左下"), (4, "右下")):
        t = str(_opt(x, "q%d" % i, "")).replace('"', "'").strip()
        if t:
            out.append('  quadrant-%d "%s"' % (i, t))
    n = 0
    for no, nm, vx, vy in pts:
        fx, fy = vx / scale, vy / scale
        if not (0 <= fx <= 1 and 0 <= fy <= 1):
            warns.append("%d 行目（%s）: 値が範囲（0〜%s）の外なので、読み飛ばしました" % (no, nm, _fmt(scale)))
            continue
        n += 1
        out.append('  "%s": [%s, %s]' % (nm.replace('"', "'"), _fmt(round(fx, 4)), _fmt(round(fy, 4))))
    if n == 0:
        warns.append("描ける点がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- 要求図
REQ_TYPES = {"要求": "requirement", "requirement": "requirement", "機能要求": "functionalRequirement", "機能": "functionalRequirement",
             "インターフェース要求": "interfaceRequirement", "インターフェース": "interfaceRequirement", "性能要求": "performanceRequirement",
             "性能": "performanceRequirement", "物理要求": "physicalRequirement", "物理": "physicalRequirement",
             "設計制約": "designConstraint", "制約": "designConstraint"}
REQ_RISK = {"低": "low", "中": "medium", "高": "high", "low": "low", "medium": "medium", "high": "high"}
REQ_VERIFY = {"分析": "analysis", "検査": "inspection", "テスト": "test", "試験": "test", "実演": "demonstration", "デモ": "demonstration",
              "analysis": "analysis", "inspection": "inspection", "test": "test", "demonstration": "demonstration"}
REQ_RELS = {"含む": "contains", "複製": "copies", "派生": "derives", "満たす": "satisfies", "検証": "verifies", "洗練": "refines", "追跡": "traces",
            "contains": "contains", "copies": "copies", "derives": "derives", "satisfies": "satisfies", "verifies": "verifies",
            "refines": "refines", "traces": "traces"}
_REQ_KIND = {**{_norm(k): v for k, v in REQ_TYPES.items()}, "要素": "element", "element": "element", "設計要素": "element"}


def requirement(rows, rid, rtype, text, risk=None, verify=None, target=None, relkind=None):
    """各行が 1 つの要求（または要素）。種類が「要素」なら、内容の欄がその種類（simulation など）になる。
    関係先と関係の種類（含む・複製・派生・満たす・検証・洗練・追跡）を書くと、この行から先へ矢印を引く。"""
    warns, out, rels, names = [], ["requirementDiagram"], [], set()
    for no, row in enumerate(rows, 1):
        i = _cell(row, rid)
        if not i:
            warns.append("%d 行目: ID（名前）が空なので、読み飛ばしました" % no)
            continue
        k = _REQ_KIND.get(_norm(_cell(row, rtype)) or "要求")
        if k is None:
            warns.append("%d 行目（%s）: 種類「%s」を読めないので、「要求」にしました" % (no, i, _cell(row, rtype)))
            k = "requirement"
        if i in names:
            warns.append("%d 行目（%s）: 同じ名前が 2 回出てきます（後のほうを読み飛ばしました）" % (no, i))
            continue
        names.add(i)
        t = _cell(row, text).replace('"', "'")
        if k == "element":
            out += ['  element "%s" {' % _q(i), '    type: "%s"' % (t or "要素"), "  }"]
        else:
            rk, vm = REQ_RISK.get(_norm(_cell(row, risk))), REQ_VERIFY.get(_norm(_cell(row, verify)))
            out += ['  %s "%s" {' % (k, _q(i)), '    id: "%s"' % _q(i), '    text: "%s"' % (t or _q(i))]
            out += ["    risk: " + (rk or "medium"), "    verifymethod: " + (vm or "test"), "  }"]
        tg, rl = _cell(row, target), _cell(row, relkind)
        if tg:
            r = REQ_RELS.get(_norm(rl) or "満たす")
            if r is None:
                warns.append("%d 行目（%s）: 関係の種類「%s」を読めないので、読み飛ばしました" % (no, i, rl))
            else:
                rels.append((i, r, tg))
    for a, r, b in rels:
        if b not in names:
            warns.append("関係の先「%s」が、表の中にありません（矢印を読み飛ばしました）" % b)
            continue
        out.append('  "%s" - %s -> "%s"' % (_q(a), r, _q(b)))
    if not names:
        warns.append("描ける要求がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- ユースケース図（Mermaid 12）
UC_LINKS = {"矢印": "-->", "→": "-->", "arrow": "-->", "線": "---", "line": "---", "逆矢印": "<--", "逆": "<--", "←": "<--",
            "丸": "--o", "丸付き": "--o", "o": "--o", "ばつ": "--x", "バツ": "--x", "ばつ付き": "--x", "x": "--x"}
UC_ACTORS = {"標準": ("normal", False), "人": ("normal", False), "normal": ("normal", False), "中抜き": ("hollow", False), "hollow": ("hollow", False),
             "シルエット": ("awesome", False), "影": ("awesome", False), "awesome": ("awesome", False),
             "ビジネス": ("normal", True), "business": ("normal", True), "ビジネス中抜き": ("hollow", True), "ビジネスhollow": ("hollow", True)}
UC_CASES = {"楕円": ("ellipse", False), "標準": ("ellipse", False), "ellipse": ("ellipse", False), "四角": ("rect", False), "矩形": ("rect", False), "rect": ("rect", False),
            "ビジネス": ("ellipse", True), "business": ("ellipse", True)}


UC_RELS = {"含む": ("include", False), "include": ("include", False), "拡張": ("extend", False), "拡張する": ("extend", False), "extend": ("extend", False),
           "拡張される": ("extend", True), "被拡張": ("extend", True), "extended": ("extend", True), "extendedby": ("extend", True)}


def usecase(rows, actor, case, system=None, rel=None, target=None, shape=None, note=None, ltype=None, llabel=None):
    """各行は、アクターとユースケースの対（線で結ぶ）。システム名を書くと、その境界の中に置く。
    関係（含む・拡張する・拡張される）と関係先に別のユースケースを書くと、その関係を点線で引く（含む／拡張する は、この行のユースケース→関係先、拡張される は、関係先→この行）。
    ID は自動で付ける（日本語の ID は使えないため）。
    形とノートは、アクターが書いてある行ではアクターに、アクターが空の行ではユースケースに付ける。
    アクターの形は、標準・中抜き・シルエット・ビジネス・ビジネス中抜き、ユースケースの形は、楕円・四角・ビジネス。同じものは、最初に書いた形を使う。
    ltype はアクターとユースケースを結ぶ線（矢印・線・逆矢印・丸・ばつ。空なら矢印）、llabel はその線の文字。同じものに違うノートを書くと、すべて付ける。"""
    warns, aid, cid, cases_sys, edges, rels = [], {}, {}, {}, [], []
    a_form, c_form, a_notes, c_notes = {}, {}, {}, {}

    inferred = set()                                        # 関係先として初めて出て、システムを行き先の行から借りているもの

    def case_id(name, sysname="", explicit=False):
        """ユースケースの ID。システムは、そのユースケース自身の行で指定したものを優先する（関係先として先に出ていても、後の行で決まる）。"""
        if name not in cid:
            cid[name] = "u%d" % (len(cid) + 1)
            cases_sys[name] = sysname
            if not explicit:
                inferred.add(name)
        elif explicit and sysname:
            if name in inferred:
                cases_sys[name] = sysname
                inferred.discard(name)
            elif cases_sys[name] != sysname:
                warns.append("ユースケース「%s」に、違うシステム（%s と %s）が書かれています（最初の %s にしました）" % (name, cases_sys[name] or "なし", sysname, cases_sys[name] or "なし"))
        elif explicit:
            inferred.discard(name)
        return cid[name]
    for no, row in enumerate(rows, 1):
        a, c, s = _cell(row, actor), _cell(row, case), _cell(row, system)
        if not c:
            warns.append("%d 行目: ユースケースが空なので、読み飛ばしました" % no)
            continue
        u = case_id(c, s, True)
        if a:
            if a not in aid:
                aid[a] = "a%d" % (len(aid) + 1)
            lt = _cell(row, ltype)
            op = UC_LINKS.get(_norm(lt), "-->") if lt else "-->"
            if lt and _norm(lt) not in UC_LINKS:
                warns.append("%d 行目: 関連の線「%s」を読めないので、矢印にしました（矢印・線・逆矢印・丸・ばつ）" % (no, lt))
            edges.append((aid[a], u, op, _cell(row, llabel)))
        n, t = _cell(row, note), _cell(row, shape)
        if a:                                               # 形とノートは、アクターがあればアクター、なければユースケースのもの
            if n and n not in a_notes.setdefault(a, []):
                a_notes[a].append(n)
            if t and a not in a_form:
                f = UC_ACTORS.get(_norm(t))
                if f is None:
                    warns.append("%d 行目: アクターの形「%s」を読めないので、標準にしました（標準・中抜き・シルエット・ビジネス・ビジネス中抜き。ユースケースの形は、アクターを空にした行に書きます）" % (no, t))
                else:
                    a_form[a] = f
        else:
            if n and n not in c_notes.setdefault(c, []):
                c_notes[c].append(n)
            if t and c not in c_form:
                f = UC_CASES.get(_norm(t))
                if f is None:
                    warns.append("%d 行目: ユースケースの形「%s」を読めないので、楕円にしました（楕円・四角・ビジネス）" % (no, t))
                else:
                    c_form[c] = f
        rl, tg = _cell(row, rel), _cell(row, target)
        if rl or tg:
            r = UC_RELS.get(_norm(rl).replace(" ", "")) if rl else None
            if not tg:
                warns.append("%d 行目: 関係「%s」の関係先が空なので、読み飛ばしました" % (no, rl))
            elif r is None:
                warns.append("%d 行目: 関係「%s」を読めないので、読み飛ばしました（含む・拡張する・拡張される）" % (no, rl) if rl else "%d 行目: 関係先「%s」の関係が空なので、読み飛ばしました（含む・拡張する・拡張される）" % (no, tg))
            else:
                v = case_id(tg, cases_sys[c])
                rels.append((v, r[0], u) if r[1] else (u, r[0], v))
    out = ["usecase-beta"]
    for a, i in aid.items():
        out.append('  actor %s("%s")' % (i, _q(a)))
    bounds = {}
    for c, s in cases_sys.items():
        bounds.setdefault(s, []).append(c)
    for s, cs in bounds.items():
        if s:
            out.append('  systemBoundary b%d("%s")' % (list(bounds).index(s) + 1, _q(s)))
        for c in cs:
            br = ('[', ']') if c_form.get(c, ("ellipse", False))[0] == "rect" else ('(', ')')
            out.append('  %s%s%s"%s"%s' % ("    " if s else "  ", cid[c], br[0], _q(c), br[1]))
        if s:
            out.append("  end")
    for a, (t, biz) in a_form.items():                      # 形は、宣言のあとの別の行で指定する
        if t != "normal" or biz:
            props = ['"type": "%s"' % t] if t != "normal" else []
            if biz:
                props.append('"business": true')
            out.append("  %s@{ %s }" % (aid[a], ", ".join(props)))
    for c, (t, biz) in c_form.items():
        if biz and t != "rect":
            out.append('  %s@{ "business": true }' % cid[c])
        elif biz:
            warns.append("四角のユースケース「%s」は、ビジネスにできないので、四角のままにしました" % c)
    for a, ns in a_notes.items():
        out += ['  note for %s "%s"' % (aid[a], _q(n)) for n in ns]
    for c, ns in c_notes.items():
        out += ['  note for %s "%s"' % (cid[c], _q(n)) for n in ns]
    for a, u, op, lab in edges:
        if not lab:
            out.append("  %s %s %s" % (a, op, u))
        elif op == "<--":
            out.append('  %s <-- "%s" -- %s' % (a, _q(lab), u))
        else:
            out.append('  %s -- "%s" %s %s' % (a, _q(lab), op, u))
    for u, word, v in rels:
        out.append("  %s ..> : %s %s" % (u, word, v))
    if not cid:
        warns.append("描けるユースケースがありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- エージェントフロー（Mermaid 12）
AGENT_SHAPES = {"入力": "input", "作業": "task", "タスク": "task", "道具": "tool", "ツール": "tool", "判断": "decision", "分岐": "decision",
                "資料": "refdoc", "参照": "refdoc", "実行": "action", "操作": "action", "input": "input", "task": "task", "tool": "tool",
                "decision": "decision", "refdoc": "refdoc", "action": "action"}


def agentflow(rows, flow, name, shape=None, nxt=None, ref=None, direction="TB", fail=None):
    """各行が 1 つのノード（フロー（エージェント）・名前・形）。次（-->）・失敗時（--x）・参照（-.-）に、別のノードかフローの名前を書くと、線で結ぶ。"""
    warns, parts, flows, links = [], {}, {}, []
    fid = {}
    for no, row in enumerate(rows, 1):
        n = _cell(row, name)
        if not n:
            warns.append("%d 行目: 名前が空なので、読み飛ばしました" % no)
            continue
        sh = _cell(row, shape)
        k = AGENT_SHAPES.get(_norm(sh)) if sh else "task"
        if k is None:
            warns.append("%d 行目（%s）: 形「%s」を読めないので、作業（task）にしました" % (no, n, sh))
            k = "task"
        f = _cell(row, flow)
        if n in parts:
            warns.append("%d 行目（%s）: 同じ名前のノードが 2 回出てきます（後のほうを読み飛ばしました）" % (no, n))
            continue
        parts[n] = {"id": "p%d" % (len(parts) + 1), "shape": k, "flow": f}
        if f and f not in fid:
            fid[f] = "f%d" % (len(fid) + 1)
            flows[f] = []
        if f:
            flows[f].append(n)
        for sym, cell in (("-->", _cell(row, nxt)), ("--x", _cell(row, fail)), ("-.-", _cell(row, ref))):
            if cell:
                links.append((n, sym, cell))
    out = ["agentflow " + (direction if direction in ("TB", "LR") else "TB")]

    def part_line(n, ind):
        p = parts[n]
        return '%s%s["%s"]@{ shape: %s }' % (ind, p["id"], _q(n), p["shape"])
    for n, p in parts.items():
        if not p["flow"]:
            out.append(part_line(n, "  "))
    def ref_of(n):
        return parts[n]["id"] if n in parts else fid.get(n)
    inner, outer = {}, []
    for a, sym, b in links:
        ia, ib = ref_of(a), ref_of(b)
        if ib is None:
            warns.append("つなぎ先「%s」が、表の中にありません（線を読み飛ばしました）" % b)
            continue
        fa = parts[a]["flow"] if a in parts else ""
        fb = parts[b]["flow"] if b in parts else None
        if fa and fa == fb:
            inner.setdefault(fa, []).append("    %s %s %s" % (ia, sym, ib))
        else:
            outer.append("  %s %s %s" % (ia, sym, ib))
    for f, ns in flows.items():
        out.append('  flow %s["%s"]' % (fid[f], _q(f)))
        for n in ns:
            out.append(part_line(n, "    "))
        out += inner.get(f, [])
        out.append("  end")
    out += outer
    if not parts:
        warns.append("描けるノードがありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- XY チャート
XY_PALETTES = {"vivid": ["#e03131", "#1c7ed6", "#2f9e44", "#f08c00", "#7048e8", "#0c8599", "#d6336c", "#495057"],
               "dark": ["#a61e4d", "#1864ab", "#2b8a3e", "#e67700", "#5f3dc4", "#0b7285", "#c2255c", "#212529"]}


def _xy_palette(mode, custom, warns):
    """系列の色（Mermaid 既定は淡い色）。mode: vivid（はっきり）・dark（濃い）・custom（自分で指定。カンマ・読点区切り）。空なら既定のまま（None）。"""
    if mode in XY_PALETTES:
        return ",".join(XY_PALETTES[mode])
    if mode == "custom":
        cols = []
        for t in re.split(r"[,、，]", str(custom)):
            if not t.strip():
                continue
            c = _color(t)
            if c:
                cols.append(c)
            else:
                warns.append("色「%s」を読めないので、無視しました（#ff0000・red・赤 のように書きます）" % t.strip())
        return ",".join(cols) or None
    return None


def _tint(color, f):
    """色を白に近づける（f: 0〜1。大きいほど淡い）。#rrggbb 以外は、そのまま。"""
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", color.strip())
    if not m:
        return color
    v = int(m.group(1), 16)
    ch = [(v >> 16) & 255, (v >> 8) & 255, v & 255]
    return "#%02x%02x%02x" % tuple(round(c + (255 - c) * f) for c in ch)


def _xy_front_matter(x, warns, order=None):
    """XY チャートの設定（大きさ・データの値・凡例・軸の文字の角度・各部の色・系列の色）。指定したものだけを、コードの先頭（front matter）に書く。"""
    cfg, theme = [], []
    for key, lo, hi in (("width", 200, 3000), ("height", 150, 3000)):
        v = str(_opt(x, key, "")).strip()
        if v:
            cfg.append("    %s: %d" % (key, _int(v, 0, lo, hi)))
    for key, name in (("data_label", "showDataLabel"), ("legend", "showLegend")):
        if _opt(x, key, False) in (True, "true", "1", 1):
            cfg.append("    %s: true" % name)
        elif key == "legend" and x and key in x:        # 凡例は Mermaid の既定が「出す」なので、外したときは false と書く
            cfg.append("    %s: false" % name)
    rot = _int(_opt(x, "label_rotation", 0), 0, 0, 90)
    if rot:
        cfg += ["    xAxis:", "      labelRotation: %d" % rot]
    for key, names in (("bg_color", ("backgroundColor",)), ("title_color", ("titleColor",)),
                       ("label_color", ("xAxisLabelColor", "yAxisLabelColor")),
                       ("axis_color", ("xAxisLineColor", "yAxisLineColor", "xAxisTickColor", "yAxisTickColor"))):
        raw = str(_opt(x, key, "")).strip()
        if not raw:
            continue
        c = _color(raw)
        if c is None:
            warns.append("色「%s」を読めないので、無視しました（#ff0000・red・赤 のように書きます）" % raw)
        elif c:
            theme += ['      %s: "%s"' % (n, c) for n in names]
    palette = _xy_palette(_opt(x, "colors", ""), _opt(x, "custom_colors", ""), warns)
    chosen = bool(palette)
    if order:
        has_bar, has_line = any(t == "bar" for _, t in order), any(t == "line" for _, t in order)
        reordered = [k for k, _ in order] != list(range(len(order)))
        if not chosen and (reordered or (has_bar and has_line)):      # 描く順が入れ替わる・棒と折れ線なのに色が既定だと、同じ系列の色がそろわない
            palette = ",".join(XY_PALETTES["vivid"])
        if palette:
            cols = palette.split(",")
            # 同じ系列は、同じ色の系統にする。棒と折れ線を重ねるときは、棒を淡くして、折れ線を見えるようにする。既定のままの積み上げも、淡くする
            pale = (has_bar and has_line) or not chosen
            palette = ",".join([_tint(cols[k % len(cols)], 0.5 if chosen else 0.7) if (t == "bar" and pale) else cols[k % len(cols)] for k, t in order] + cols[len(order):])
    if palette:
        theme.append('      plotColorPalette: "%s"' % palette)
    if not cfg and not theme:
        return []
    out = ["---", "config:"]
    if cfg:
        out += ["  xyChart:"] + cfg
    if theme:
        out += ["  themeVariables:", "    xyChart:"] + theme
    return out + ["---"]


def xychart(rows, header, labelcol, title="", x=None):
    """先頭（labelcol）の列が項目名、ほかの数値の列が、それぞれ 1 つの系列。x: show（空＝すべて・s:列番号＝その系列だけ）・kind（bar・line・both＝どの系列も棒と折れ線の両方）・horizontal・x_title・y_title・y_min・y_max・colors（vivid・dark・custom）・custom_colors・width・height・data_label・legend・label_rotation・bg_color・title_color・label_color・axis_color。"""
    warns = []
    ncols = max((len(r) for r in rows), default=0)
    cats = [_cell(r, labelcol) or "（空）" for r in rows]
    series = []
    for i in range(ncols):
        if i == labelcol:
            continue
        vals = [_num(_cell(r, i)) for r in rows]
        name = (header[i] if header and i < len(header) and header[i] else "列 %d" % (i + 1))
        if sum(v is not None for v in vals) == 0:
            if header and i < len(header) and header[i]:
                warns.append("「%s」の列に数値がありません。数値を入れると、グラフに出ます" % name)
            continue
        bad = [n + 1 for n, (v, r) in enumerate(zip(vals, rows)) if v is None and _cell(r, i)]
        if bad:
            warns.append("「%s」の %s 行目: 数値を読めないので、0 にしました" % (name, "・".join(map(str, bad[:5]))))
        series.append((name, [0 if v is None else v for v in vals], i))
    show = str(_opt(x, "show", "") or "")
    if show.startswith("s:"):                       # 1 つの系列だけ（s:列番号）
        series = [t for t in series if str(t[2]) == show[2:]] or series
    cols_of = [t[2] for t in series]
    series = [(nm, vals) for nm, vals, _ in series]
    kind = _opt(x, "kind", "bar")
    # 「棒と折れ線」は、どの系列も、棒と折れ線の両方で描く
    plots = [(t, nm, vals, vals, k) for t in (("bar", "line") if kind == "both" else (kind if kind in ("bar", "line") else "bar",))
             for k, (nm, vals) in enumerate(series)]       # （種類・名前・描く値・もとの値・系列の番号）
    bars = [p for p in plots if p[0] == "bar"]
    stack = _opt(x, "stack", False) in (True, "true", "1", 1) and len(bars) >= 2
    if stack:
        # 積み上げ: Mermaid に積み上げは無いので、累計の棒を、大きいほうから重ねて描く（あとの棒が手前に出る）
        if any(v < 0 for p in bars for v in p[3]):
            warns.append("マイナスの値があるので、積み上げの高さが正しく出ません")
        acc, cum = [0] * len(rows), {}
        for t, nm, vals, orig, k in [p for p in plots if p[0] == "bar"]:
            acc = [a + v for a, v in zip(acc, vals)]
            cum[k] = list(acc)
        # 棒は大きいほうから、折れ線は、積み上げた高さの上をたどる
        plots = [("bar", nm, cum[k], orig, k) for t, nm, vals, orig, k in plots[:len(series)]][::-1] +                 [("line", nm, cum[k], orig, k) for t, nm, vals, orig, k in plots[len(series):]] if kind == "both" else                 [(t, nm, cum[k] if t == "bar" else vals, orig, k) for t, nm, vals, orig, k in plots][::-1]
    out = _xy_front_matter(x, warns, [(p[4], p[0]) for p in plots]) + ["xychart" + (" horizontal" if _opt(x, "horizontal", False) in (True, "true", "1", 1) else "")]
    if str(title).strip():
        out.append('  title "%s"' % str(title).replace('"', "'"))
    xt = str(_opt(x, "x_title", "")).replace('"', "'")
    out.append("  x-axis%s [%s]" % ((' "%s"' % xt) if xt else "", ", ".join('"%s"' % c.replace('"', "'") for c in cats)))
    yt = str(_opt(x, "y_title", "")).replace('"', "'")
    ymin, ymax = _num(_opt(x, "y_min", "")), _num(_opt(x, "y_max", ""))
    allv = [v for p in plots for v in p[2]]
    # Mermaid は、最小と最大の両方を書かないと、縦軸の指定が効かない。片方だけ指定されたら、もう片方はデータから補う
    if allv and (ymin is None) != (ymax is None):
        if ymax is None:
            top = max(allv)
            step = 10 ** (len(str(int(abs(top)))) - 1) / 2 if abs(top) >= 1 else 0
            ymax = (-(-top // step) * step) if step else None
        else:
            ymin = min(0, min(allv)) if min(allv) >= 0 else min(allv)
    rng = (" %s --> %s" % (_fmt(ymin), _fmt(ymax))) if ymin is not None and ymax is not None else ""
    if rng or yt:
        out.append("  y-axis%s%s" % ((' "%s"' % yt) if yt else "", rng))
    for t, nm, vals, orig, k in plots:
        if stack and t == "bar":
            out.append("  %%%% 値 [%s]" % ", ".join(_fmt(v) for v in orig))          # 積み上げの高さではなく、その系列の値（値の表示に使う）
        out.append('  %s "%s" [%s]' % (t, str(nm).replace('"', "'"), ", ".join(_fmt(v) for v in vals)))
    if not series:
        warns.append("描ける数値の列がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- ER 図
ER_RELS = {"1対1": "||--||", "0または1対1": "|o--||", "1対0または1": "||--o|", "0または1対0または1": "|o--o|", "1対多": "||--o{", "1対多（1以上）": "||--|{", "0または1対多": "|o--o{", "多対多": "}o--o{"}
ER_KEYS = {"主キー": "PK", "pk": "PK", "外部キー": "FK", "fk": "FK", "一意": "UK", "一意キー": "UK", "uk": "UK"}


def _er_rel(word):
    w = re.sub(r"\s+", "", word or "").replace("(", "（").replace(")", "）")
    if w in ER_RELS:
        return ER_RELS[w]
    if re.fullmatch(r"[|}o{]{2}(--|\.\.)[|}o{]{2}", w):        # 記号そのまま
        return w
    return None


def er_diagram(rows, ent, atype=None, aname=None, key=None, comment=None, target=None, rel=None, rlabel=None, direction="TB", x=None):
    """各行は、エンティティの属性（型・名前・キー・説明）か、関係（関係の先・関係・ラベル）か、その両方。
    関係の言葉: 1対1・0または1対1・1対多・1対多（1以上）・0または1対多・多対多。記号（||--o{ など）も使えます。"""
    warns, ids, order, attrs, rels = [], {}, [], {}, []
    mode = str(_opt(x, "attr_mode", "all") or "all")           # all（全部）・keys（キーの属性だけ）・none（属性は出さない）

    def eid(name):
        if name not in ids:
            ids[name] = "E%d" % (len(ids) + 1)
            order.append(name)
            attrs[name] = []
        return ids[name]
    for no, row in enumerate(rows, 1):
        e = _cell(row, ent)
        if not e:
            warns.append("%d 行目: エンティティ名が空なので、読み飛ばしました" % no)
            continue
        eid(e)
        n, t = _cell(row, aname), _cell(row, atype)
        if (n or t) and mode != "none":
            if not n or not t:
                warns.append("%d 行目（%s）: 属性は、型と名前の両方が要るので、読み飛ばしました" % (no, e))
            else:
                ks = [ER_KEYS.get(k.lower()) or ER_KEYS.get(k) for k in re.split(r"[,、，/\s]+", _cell(row, key)) if k]
                bad = [k for k, v in zip([k for k in re.split(r"[,、，/\s]+", _cell(row, key)) if k], ks) if v is None]
                if bad:
                    warns.append("%d 行目（%s）: キー「%s」を読めません（主キー・外部キー・一意）" % (no, e, "・".join(bad)))
                line = "%s %s" % (re.sub(r"[^\w\-\[\]()]", "_", t), re.sub(r"[^\w\-]", "_", n))      # Mermaid の属性は、型・名前に使える文字が限られる
                ks = [k for k in ks if k]
                if ks:
                    line += " " + ", ".join(ks)
                cm = _cell(row, comment)
                if cm and _opt(x, "show_comment", True) in (True, "true", "1", 1):
                    line += ' "%s"' % _q(cm)
                if mode == "keys" and not ks:
                    continue
                attrs[e].append(line)
        r, tg = _cell(row, rel), _cell(row, target)
        if r or tg:
            sym = _er_rel(r) if r else "||--o{"
            if not tg or sym is None:
                warns.append("%d 行目（%s）: %s" % (no, e, "関係の先が空です" if not tg else "関係「%s」を読めません（1対1・1対多・多対多 など）" % r))
                continue
            eid(tg)
            rels.append((e, tg, sym, _cell(row, rlabel)))
    out = ["erDiagram"] + (["  direction %s" % direction] if direction in ("TB", "LR", "RL", "BT") else [])
    for name in order:
        out.append('  %s["%s"]' % (ids[name], _q(name)) + (" {" if attrs[name] else ""))
        out += ["    " + a for a in attrs[name]]
        if attrs[name]:
            out.append("  }")
    for a, b, sym, lab in rels:
        out.append('  %s %s %s : "%s"' % (ids[a], sym, ids[b], _q(lab)))
    if not order:
        warns.append("描ける行がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- かんばん
KANBAN_PRI = {"最高": "Very High", "高": "High", "低": "Low", "最低": "Very Low", "veryhigh": "Very High", "high": "High", "low": "Low",
              "verylow": "Very Low"}


def kanban(rows, column, card, assigned=None, ticket=None, priority=None, x=None):
    """各行が 1 枚のカード（列・カード名・担当・チケット・優先度）。列は、出てきた順に左から並べる。

    チケットのリンクは、Mermaid の仕組み上、「共通の URL（#TICKET# をチケットの番号に置き換える）」が 1 つだけ。
    カードごとに違う URL にしたいときは、チケットの欄に URL をそのまま書く（番号だけの行は、共通の URL で URL にする）。"""
    warns, cols, order = [], {}, []
    base = str(_opt(x, "ticket_url", "")).strip()
    is_url = lambda t: bool(re.match(r"https?://", t, re.I))
    per_card = any(is_url(_cell(r, ticket)) for r in rows)         # チケットの欄に、URL をそのまま書いた行がある
    for no, row in enumerate(rows, 1):
        c, k = _cell(row, column), _cell(row, card)
        if not c or not k:
            warns.append("%d 行目: 列かカードが空なので、読み飛ばしました" % no)
            continue
        if c not in cols:
            cols[c] = []
            order.append(c)
        meta = []
        a, t, p = _cell(row, assigned), _cell(row, ticket), _cell(row, priority)
        if a:
            meta.append("assigned: '%s'" % a.replace("'", "’"))
        if t:
            if per_card and not is_url(t):                          # URL と、ただの番号が混ざるときは、番号を「共通の URL」で URL にする
                if base and "#TICKET#" in base:
                    t = base.replace("#TICKET#", t)
                else:
                    warns.append("%d 行目（%s）: チケット「%s」は URL でなく、共通の URL（#TICKET# を含む）も無いので、リンクになりません" % (no, k, t))
            meta.append("ticket: '%s'" % t.replace("'", "’"))
        if p:
            pv = KANBAN_PRI.get(_norm(p))
            if pv:
                meta.append("priority: '%s'" % pv)
            elif _norm(p) not in ("中", "普通", "medium", "normal"):
                warns.append("%d 行目（%s）: 優先度「%s」を読めないので、無視しました（最高・高・低・最低）" % (no, k, p))
        cols[c].append((k, meta))
    out = []
    if per_card:
        out += ["---", "config:", "  kanban:", "    ticketBaseUrl: '#TICKET#'", "---"]          # チケットの欄の URL が、そのままリンク先になる
    elif base:
        out += ["---", "config:", "  kanban:", "    ticketBaseUrl: '%s'" % base.replace("'", ""), "---"]
    out.append("kanban")
    for i, c in enumerate(order, 1):
        out.append('  c%d["%s"]' % (i, _q(c)))
        for j, (k, meta) in enumerate(cols[c], 1):
            out.append('    c%dk%d["%s"]%s' % (i, j, _q(k), (("@{ " + ", ".join(meta) + " }") if meta else "")))
    if not order:
        warns.append("描けるカードがありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- アーキテクチャ図
ARCH_ICONS = {"クラウド": "cloud", "cloud": "cloud", "データベース": "database", "db": "database", "database": "database", "ディスク": "disk",
              "disk": "disk", "インターネット": "internet", "internet": "internet", "サーバー": "server", "サーバ": "server", "server": "server"}


def architecture(rows, name, icon=None, group=None, to=None, x=None):
    """各行が 1 つの部品（名前・アイコン・所属グループ・つなぎ先）。つなぎ先の名前を書くと、線で結ぶ。
    x: direction（lr: 左から右へ・tb: 上から下へ）・arrow（矢印を付ける）。"""
    warns, svc, groups, links = [], {}, {}, []
    for no, row in enumerate(rows, 1):
        n = _cell(row, name)
        if not n:
            warns.append("%d 行目: 名前が空なので、読み飛ばしました" % no)
            continue
        ic = _cell(row, icon)
        k = ARCH_ICONS.get(_norm(ic)) if ic else "server"
        if k is None:
            warns.append("%d 行目（%s）: アイコン「%s」を読めないので、サーバーにしました（クラウド・データベース・ディスク・インターネット・サーバー）" % (no, n, ic))
            k = "server"
        g = _cell(row, group)
        if n in svc:
            warns.append("%d 行目（%s）: 同じ名前が 2 回出てきます（後のほうを読み飛ばしました）" % (no, n))
            continue
        svc[n] = {"id": "s%d" % (len(svc) + 1), "icon": k, "group": g}
        if g and g not in groups:
            groups[g] = "g%d" % (len(groups) + 1)
        for t in re.split(r"[、,，]", _cell(row, to)):
            if t.strip():
                links.append((n, t.strip()))
    out = ["architecture-beta"]
    for g, gi in groups.items():
        out.append('  group %s(cloud)[%s]' % (gi, _arch_text(g)))
    for n, s in svc.items():
        out.append('  service %s(%s)[%s]%s' % (s["id"], s["icon"], _arch_text(n), (" in " + groups[s["group"]]) if s["group"] else ""))
    tb = _opt(x, "direction", "lr") == "tb"
    a_side, b_side = ("B", "T") if tb else ("R", "L")
    arrow = "-->" if _opt(x, "arrow", False) in (True, "true", "1", 1) else "--"
    seen = set()
    for a, b in links:
        if b not in svc:
            warns.append("つなぎ先「%s」が、表の中にありません（線を読み飛ばしました）" % b)
            continue
        key = frozenset((a, b))
        if a == b or key in seen:
            warns.append("「%s」と「%s」の線は、すでにあるので、1 本にまとめました" % (a, b) if a != b else "「%s」から自分自身への線は、描けないので読み飛ばしました" % a)
            continue
        seen.add(key)
        out.append("  %s:%s %s %s:%s" % (svc[a]["id"], a_side, arrow, b_side, svc[b]["id"]))
    if not svc:
        warns.append("描ける部品がありません")
    return "\n".join(out), warns


def _arch_text(t):
    """[ ] の中の名前。角括弧は使えないので、全角にする。"""
    return re.sub(r"\s+", " ", str(t)).strip().replace("[", "［").replace("]", "］")


# ---------------------------------------------------------------- レーダー
def radar(rows, header, axiscol, title="", x=None):
    """先頭（axiscol）の列が軸の名前、ほかの数値の列が、それぞれ 1 つの系列。x: min・max（空なら自動）・graticule（circle・polygon）・ticks・legend。"""
    warns = []
    ncols = max((len(r) for r in rows), default=0)
    axes = [_cell(r, axiscol) or "軸%d" % (i + 1) for i, r in enumerate(rows)]
    series = []
    for i in range(ncols):
        if i == axiscol:
            continue
        vals = [_num(_cell(r, i)) for r in rows]
        if sum(v is not None for v in vals) == 0:
            continue
        name = header[i] if header and i < len(header) and header[i] else "系列%d" % (len(series) + 1)
        if any(v is None for v in vals):
            warns.append("「%s」: 数値を読めない行があるので、0 にしました" % name)
        series.append((name, [0 if v is None else v for v in vals]))
    if len(axes) < 3:
        warns.append("軸（行）は 3 つ以上あると、レーダーらしくなります（いま %d 個）" % len(axes))
    out = ["radar-beta"]
    if str(title).strip():
        out.append("  title " + _plain_title(title))      # 引用符で囲むと、囲んだまま表示される
    out.append("  axis " + ", ".join('a%d["%s"]' % (i + 1, _q(a)) for i, a in enumerate(axes)))
    for i, (nm, vals) in enumerate(series, 1):
        out.append('  curve c%d["%s"]{%s}' % (i, _q(nm), ", ".join(_fmt(v) for v in vals)))
    mn, mx = _num(_opt(x, "min", "")), _num(_opt(x, "max", ""))
    if mx is None and series:
        top = max(max(v) for _, v in series)
        mx = None if top <= 0 else top
    if mn is not None:
        out.append("  min " + _fmt(mn))
    if mx is not None:
        out.append("  max " + _fmt(mx))
    out.append("  graticule " + ("circle" if _opt(x, "graticule", "polygon") == "circle" else "polygon"))
    out.append("  ticks %d" % _int(_opt(x, "ticks", 5), 5, 1, 20))
    out.append("  showLegend " + ("false" if _opt(x, "legend", True) in (False, "false", "0", 0) else "true"))
    if not series:
        warns.append("描ける数値の列がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- ベン図
JP_COLORS = {"赤": "#e03131", "青": "#1c7ed6", "緑": "#2f9e44", "黄": "#fcc419", "黄色": "#fcc419", "橙": "#f76707", "オレンジ": "#f76707", "紫": "#7048e8",
             "ピンク": "#f06595", "桃": "#f06595", "水色": "#74c0fc", "茶": "#8d6e63", "灰": "#868e96", "グレー": "#868e96", "黒": "#212529", "白": "#ffffff",
             "薄赤": "#ffa8a8", "薄紫": "#d0bfff", "薄橙": "#ffd8a8", "薄灰": "#dee2e6", "薄青": "#a5d8ff", "薄緑": "#b2f2bb", "薄黄": "#ffec99"}


def _color(text):
    """色（#rgb・#rrggbb・英語の色名・日本語の色名）を、CSS の書き方にする。読めなければ None（空は ""）。"""
    t = unicodedata.normalize("NFKC", str(text)).strip()
    if not t:
        return ""
    if t in JP_COLORS:
        return JP_COLORS[t]
    if re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", t):
        return t
    if re.fullmatch(r"[A-Za-z]{3,20}", t):
        return t.lower()
    return None


def venn(rows, sets, name_label=None, size=None, title="", fill=None, stroke=None, color=None, x=None):
    """各行が 1 つの集合、または重なり。「A,B」（読点・カンマ・∩ 区切り）と書くと、A と B の重なりになる。ラベル・大きさは任意。

    fill・stroke・color は、塗りの色・線の色・文字の色の列。x の fill_opacity（塗りの濃さ 0〜100 %）・stroke_width（線の太さ）は、色を指定した行に当てる。"""
    warns, ids, singles, unions, styles = [], {}, [], [], []

    def sid(n):
        if n not in ids:
            ids[n] = "s%d" % (len(ids) + 1)
        return ids[n]
    for no, row in enumerate(rows, 1):
        cell = _cell(row, sets)
        names = [t.strip() for t in re.split(r"[、,，∩]", cell) if t.strip()]
        if not names:
            warns.append("%d 行目: 集合の名前が空なので、読み飛ばしました" % no)
            continue
        lab, sz = _cell(row, name_label), _num(_cell(row, size))
        if _cell(row, size) and sz is None:
            warns.append("%d 行目（%s）: 大きさ「%s」を読めないので、無視しました" % (no, cell, _cell(row, size)))
        if sz is not None and sz <= 0:
            warns.append("%d 行目（%s）: 大きさが 0 以下なので、無視しました" % (no, cell))
            sz = None
        css = []
        for key, col in (("fill", fill), ("stroke", stroke), ("color", color)):
            raw = _cell(row, col)
            c = _color(raw)
            if c is None:
                warns.append("%d 行目（%s）: 色「%s」を読めないので、無視しました（#ff0000・red・赤 のように書きます）" % (no, cell, raw))
            elif c:
                css.append("%s:%s" % (key, c))
        if css:
            op = _opt(x, "fill_opacity", "")
            sw = _opt(x, "stroke_width", "")
            if any(k.startswith("fill:") for k in css) and str(op).strip() != "":
                css.append("fill-opacity:%g" % (_int(op, 100, 0, 100) / 100))
            if any(k.startswith("stroke:") for k in css) and str(sw).strip() != "":
                css.append("stroke-width:%d" % _int(sw, 1, 0, 20))
        if css:
            styles.append((names, css))
        (singles if len(names) == 1 else unions).append((names, lab, sz))
    for names, _l, _s in unions:
        for n in names:
            sid(n)
    for names, _l, _s in singles:
        sid(names[0])
    out = ["venn-beta"]
    if str(title).strip():
        out.append("  title " + _plain_title(title))      # 引用符で囲むと、囲んだまま表示される
    defined = set()
    for names, lab, sz in singles:
        n = names[0]
        if n in defined:
            warns.append("集合「%s」が 2 回出てきます（後のほうを読み飛ばしました）" % n)
            continue
        defined.add(n)
        out.append('  set %s["%s"]%s' % (ids[n], _q(lab or n), (":" + _fmt(sz)) if sz else ""))
    for n, i in ids.items():
        if n not in defined:
            defined.add(n)
            out.append('  set %s["%s"]' % (i, _q(n)))
    for names, lab, sz in unions:
        out.append('  union %s["%s"]%s' % (",".join(ids[n] for n in names), _q(lab or "∩".join(names)), (":" + _fmt(sz)) if sz else ""))
    for names, css in styles:
        if all(n in ids for n in names):
            out.append("  style %s %s" % (",".join(ids[n] for n in names), ", ".join(css)))
    if not ids:
        warns.append("描ける集合がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- ユーザージャーニー
def _one_line(text):
    return re.sub(r"\s+", " ", str(text)).strip()


def _jtext(text):
    """ユーザージャーニーの文字。「:」は区切りなので全角にし、「#」「;」は構文を壊すので、文字コード（#35; #59;）にする（図には、そのまま出る）。"""
    return re.sub(r"[#;]", lambda m: "#%d;" % ord(m.group()), _one_line(text).replace(":", "："))


def journey(rows, section, task, score=None, actors=None, title=""):
    """各行が 1 つの場面（タスク）。満足度は 1〜5（空・読めない値は 3、範囲外は丸める）。担当者は、読点・カンマで区切る。
    セクションの欄が空なら、直前のセクションの続き。"""
    warns, out, last = [], ["journey"], None
    t = _jtext(title)
    if t:
        out.append("  title " + t)
    n = 0
    for no, row in enumerate(rows, 1):
        k = _jtext(_cell(row, task))
        if not k:
            warns.append("%d 行目: タスクが空なので、読み飛ばしました" % no)
            continue
        sec = _jtext(_cell(row, section))
        if sec and sec != last:
            out.append("  section " + sec)
            last = sec
        raw = _cell(row, score)
        v = _num(raw) if raw else None
        if v is None:
            warns.append("%d 行目（%s）: 満足度%s、3 にしました（1〜5 の数）" % (no, k, "「%s」を読めないので" % raw if raw else "が空なので"))
            v = 3
        elif not 1 <= v <= 5:
            warns.append("%d 行目（%s）: 満足度「%s」は 1〜5 の範囲外なので、丸めました" % (no, k, raw))
        v = min(5, max(1, int(round(v))))
        who = [_jtext(w) for w in re.split(r"[、,，;；/／]", _cell(row, actors)) if w.strip()]
        out.append("    %s: %d%s" % (k, v, (": " + ", ".join(who)) if who else ""))
        n += 1
    if not n:
        warns.append("描けるタスクがありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- ツリーマップ
def treemap(rows, name, parent=None, value=None, title=""):
    """各行が 1 つの項目（名前・親・値）。親が空なら最上位。値は、いちばん下の項目に書く（面積になる）。
    親の項目は、別の行に書く（親の項目の行は、値を空にする）。"""
    warns, order, par, val = [], [], {}, {}
    for no, row in enumerate(rows, 1):
        n = _one_line(_cell(row, name))
        if not n:
            warns.append("%d 行目: 名前が空なので、読み飛ばしました" % no)
            continue
        if n in par:
            warns.append("%d 行目（%s）: 同じ名前が 2 回出てきます（後のほうを読み飛ばしました）" % (no, n))
            continue
        par[n] = _one_line(_cell(row, parent))
        order.append(n)
        raw = _cell(row, value)
        if raw:
            v = _num(raw)
            if v is None or v < 0:
                warns.append("%d 行目（%s）: 値「%s」を読めないので、値なしにしました（0 以上の数）" % (no, n, raw))
            else:
                val[n] = v
    kids = {}
    for n in order:
        p = par[n]
        if p and p not in par:
            warns.append("「%s」の親「%s」が、表の中にありません（最上位にしました）" % (n, p))
            p = ""
        par[n] = p
        kids.setdefault(p, []).append(n)
    # 親をたどって輪になるもの（A の親が B、B の親が A）は描けない
    seen_ok, loop = set(), set()
    for n in order:
        path, cur = [], n
        while cur and cur not in seen_ok and cur not in path:
            path.append(cur)
            cur = par[cur]
        if cur and cur in path:
            loop.update(path[path.index(cur):])
        seen_ok.update(path)
    for n in order:
        if n in loop:
            warns.append("「%s」は、親をたどると輪になるので、読み飛ばしました" % n)
    out = ["treemap-beta"]
    t = _one_line(title)
    if t:
        out.append("  title " + t)

    def q(s):
        return '"%s"' % s.replace('"', "'")

    def emit(n, depth):
        pad = "  " * (depth + 1)
        ch = [c for c in kids.get(n, []) if c not in loop]
        if ch:
            if n in val:
                warns.append("「%s」は、中に項目があるので、値を使いません（値は、いちばん下の項目に書きます）" % n)
            out.append(pad + q(n))
            for c in ch:
                emit(c, depth + 1)
        else:
            if n in val:
                v = val[n]
                out.append("%s%s: %s" % (pad, q(n), ("%d" % v) if v == int(v) else ("%g" % v)))
            else:
                warns.append("「%s」は、値がありません（面積が決まりません）" % n)
                out.append(pad + q(n))
    tops = [c for c in kids.get("", []) if c not in loop]
    has_leaf = any(not [c for c in kids.get(n, []) if c not in loop] for n in tops)
    has_sec = any([c for c in kids.get(n, []) if c not in loop] for n in tops)
    if has_leaf and has_sec:      # 最上位に「中身のある項目」と「値だけの項目」が混ざると、Mermaid は後者を描き損なう（面積が消える）。全体の親を足す
        root = "全体"
        while root in par:
            root += "_"
        warns.append("最上位に、中身のある項目と値だけの項目が混ざっていて、そのままでは正しく描けないので、親「%s」を足しました（表の 1 行目に親を書くと、この表示になりません）" % root)
        out.append("  " + q(root))
        for n in tops:
            emit(n, 1)
    else:
        for n in tops:
            emit(n, 0)
    if not tops:
        warns.append("描ける項目がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- ブロック図
BLOCK_SHAPES = {"四角": ('[', ']'), "丸角": ('(', ')'), "スタジアム": ('([', '])'), "サブルーチン": ('[[', ']]'), "データベース": ('[(', ')]'),
                "円": ('((', '))'), "ひし形": ('{', '}'), "六角": ('{{', '}}'), "旗": ('>', ']'),
                "矢印（右）": ('<[', ']>(right)'), "矢印（左）": ('<[', ']>(left)'), "矢印（上）": ('<[', ']>(up)'), "矢印（下）": ('<[', ']>(down)'),
                "矢印（左右）": ('<[', ']>(x)'), "矢印（上下）": ('<[', ']>(y)')}
BLOCK_GROUP = "グループ"
BLOCK_DIRS = {"右": "right", "左": "left", "上": "up", "下": "down", "左右": "x", "上下": "y", "x": "x", "y": "y"}


def _block_arrow(key):
    """「矢印（右）」「矢印（右、下）」「矢印（左右）」のような形を、Mermaid の向き（right, down など）にする。読めなければ None。"""
    m = re.fullmatch(r"矢印[（(](.+)[）)]", unicodedata.normalize("NFKC", key).replace("（", "(").replace("）", ")").strip()) if key.startswith("矢印") else None
    if not m:
        return None
    dirs = []
    for d in re.split(r"[、,，・/／\s]+", m.group(1).strip().lower()):
        if d not in BLOCK_DIRS:
            return None
        if BLOCK_DIRS[d] not in dirs:
            dirs.append(BLOCK_DIRS[d])
    return ("<[", "]>(%s)" % ", ".join(dirs)) if dirs else None
BLOCK_SHAPE_ALIAS = {"箱": "四角", "長方形": "四角", "角丸": "丸角", "丸": "円", "db": "データベース", "六角形": "六角", "菱形": "ひし形", "判断": "ひし形",
                     "矢印右": "矢印（右）", "矢印左": "矢印（左）", "矢印上": "矢印（上）", "矢印下": "矢印（下）", "枠": BLOCK_GROUP, "まとまり": BLOCK_GROUP}


BLOCK_LAYOUT, BLOCK_CONTENT = "#配置", "#内容"           # 入力の文字は、この印の行で区切った節（配置の表・グループごとの配置の表・内容の表）
BLOCK_MAX_COLS = 12


def parse_block_text(text):
    """ブロック図の入力（画面の 2 つの表をつなげた文字）を、(配置の表の辞書, 内容の表の行) にする。
    「#配置」の節がいちばん外側の配置、「#配置:グループ名」がそのグループの中の配置、「#内容」が内容の表。印が 1 つも無ければ、全体を内容の表とみなす。"""
    layouts, rows, cur = {}, [], ("C",)
    for ln in str(text).replace("\r", "").split(chr(10)):
        s = ln.strip()
        if s.startswith(BLOCK_LAYOUT):
            rest = s[len(BLOCK_LAYOUT):]
            key = rest[1:].strip() if rest[:1] in (":", "：") else rest.strip()
            cur = ("L", key)
            layouts.setdefault(key, [])
            continue
        if s.startswith(BLOCK_CONTENT):
            cur = ("C",)
            continue
        cells = ln.split(chr(9))
        if cur[0] == "L":
            layouts[cur[1]].append(cells)
        elif any(c.strip() for c in cells):
            rows.append(cells)
    return layouts, rows


def block(text, x=None):
    """ブロック図。入力は 2 つの表: 配置の表（セルが、図の格子そのもの。同じ名前が横に続けば、その幅になる。空のセルは空き）と、
    内容の表（名前・表示文字・形・色・つなぎ先・矢印のラベル）。形が「グループ」のブロックは、その中の配置を「#配置:グループ名」の節に書く。
    形が矢印のブロックは、向きのある太い矢印になる（文字は表示文字、空なら名前）。つなぎ先の名前を書くと、細い矢印で結ぶ（複数は読点で区切る）。"""
    layouts, rows = parse_block_text(text)
    warns, recs, shapes = [], {}, dict(BLOCK_SHAPES)          # shapes: 組み合わせの矢印をここに足す（共通の表は変えない）
    for no, row in enumerate(rows, 1):
        n, lab, sh, col = _one_line(_cell(row, 0)), _one_line(_cell(row, 1)), _cell(row, 2), _cell(row, 3)
        to, el = _cell(row, 4), _one_line(_cell(row, 5))
        if not n:
            warns.append("内容の表の %d 行目: 名前が空なので、読み飛ばしました" % no)
            continue
        if n in recs:
            warns.append("内容の表の %d 行目（%s）: 同じ名前が 2 回出てきます（後のほうを読み飛ばしました）" % (no, n))
            continue
        key = BLOCK_SHAPE_ALIAS.get(sh, BLOCK_SHAPE_ALIAS.get(sh.lower(), sh)) if sh else "四角"
        if key != BLOCK_GROUP and key not in shapes and _block_arrow(key):
            shapes[key] = _block_arrow(key)                       # 「矢印（右、下）」など、組み合わせの向き
        if key != BLOCK_GROUP and key not in shapes:
            warns.append("内容の表の %d 行目（%s）: 形「%s」を読めないので、四角にしました（%s・%s）" % (no, n, sh, "・".join(shapes), BLOCK_GROUP))
            key = "四角"
        recs[n] = {"name": n, "label": lab, "key": key, "group": key == BLOCK_GROUP, "color": col, "to": to, "elabel": el, "id": "b%d" % (len(recs) + 1)}

    def rec_of(n):
        if n not in recs:                                         # 内容の表に無い名前は、四角のブロックとして扱う（配置の表に打つだけでも置ける）
            recs[n] = {"name": n, "label": "", "key": "四角", "group": False, "color": "", "to": "", "elabel": "", "id": "b%d" % (len(recs) + 1)}
        return recs[n]

    def cols_of(key):
        w = 0
        for r in layouts.get(key, []):
            for i, c in enumerate(r):
                if c.strip():
                    w = max(w, i + 1)
        if w > BLOCK_MAX_COLS:
            warns.append("%s: 列が %d を超えているので、右の分は使いません（1 行に並べられるのは %d 列まで）" % (("グループ「%s」の配置" % key) if key else "配置の表", BLOCK_MAX_COLS, BLOCK_MAX_COLS))
        return min(w, BLOCK_MAX_COLS)

    pos, placed, inner_ids = {}, set(), []
    out = ["block"]

    def lay(key, pad, chain):
        cols = cols_of(key)
        rows_l = layouts.get(key, [])
        last = max([i for i, r in enumerate(rows_l) if any(c.strip() for c in r[:BLOCK_MAX_COLS])] or [-1])
        for ri, row in enumerate(rows_l[:last + 1]):
            cells = [_one_line(row[i]) if i < len(row) else "" for i in range(cols)]
            i = 0
            while i < cols:
                n, j = cells[i], i
                while j < cols and cells[j] == n:
                    j += 1
                w, i0, i = j - i, i, j
                wsuffix = (":%d" % w) if w > 1 else ""
                if not n:
                    out.append(pad + "space" + wsuffix)
                    continue
                if n in recs and recs[n]["group"] and (n in chain or n == key):
                    warns.append("グループ「%s」が、自分の中に置かれているので、空きにしました" % n)
                    out.append(pad + "space" + wsuffix)
                    continue
                if n in placed:
                    warns.append("「%s」が配置の表に 2 回置かれています（後のほうは空きにしました。縦に結合はできません。1 つの名前は、1 か所だけに置きます）" % n)
                    out.append(pad + "space" + wsuffix)
                    continue
                rec = rec_of(n)
                if rec["group"]:
                    if not cols_of(n):
                        warns.append("グループ「%s」の配置が空です（グループ名を選んで、中のブロックを置いてください。空きにしました）" % n)
                        out.append(pad + "space" + wsuffix)
                        continue
                    placed.add(n)
                    pos[n] = (key, ri, i0, w)
                    out.append("%sblock:%s%s" % (pad, rec["id"], wsuffix))
                    if w >= 3:
                        # Mermaid の不具合: 幅が 3 以上のグループの中では、幅 2 以上のブロックが広がらない。
                        # 幅の無い内側のグループ（枠を消す）で包むと、広がる
                        inner_id = rec["id"] + "i"
                        inner_ids.append(inner_id)
                        out.append("%s  columns 1" % pad)
                        out.append("%s  block:%s" % (pad, inner_id))
                        out.append("%s    columns %d" % (pad, cols_of(n)))
                        lay(n, pad + "    ", chain + (key,))
                        out.append(pad + "  end")
                    else:
                        out.append("%s  columns %d" % (pad, cols_of(n)))
                        lay(n, pad + "  ", chain + (key,))
                    out.append(pad + "end")
                    continue
                placed.add(n)
                pos[n] = (key, ri, i0, w)
                o, c = shapes[rec["key"]]
                out.append('%s%s%s"%s"%s%s' % (pad, rec["id"], o, label(rec["label"] or n), c, wsuffix))

    top = cols_of("")
    if top:
        out.append("  columns %d" % top)
    lay("", "  ", ())
    for k in layouts:
        if k and k not in placed:
            if k not in recs or not recs[k]["group"]:
                warns.append("「#配置:%s」の節は、内容の表にグループとして無いので、使いません" % k)
    for n, rec in list(recs.items()):
        if n not in placed:
            warns.append("「%s」は、配置の表に置かれていないので、図に出していません" % n)
    for n, rec in recs.items():
        if n not in placed:
            continue
        if rec["elabel"] and not rec["to"]:
            warns.append("%s: 矢印のラベルは、つなぎ先がないと使われません" % n)
        for t in re.split(r"[、,，]", rec["to"]):
            t = t.strip()
            if not t:
                continue
            if t not in recs or t not in placed:
                warns.append("つなぎ先「%s」が、%s（矢印を読み飛ばしました）" % (t, "内容の表にありません" if t not in recs else "配置の表に置かれていません"))
                continue
            if t == n:
                warns.append("「%s」から自分自身への矢印は、描けないので読み飛ばしました" % n)
                continue
            pa, pb = pos.get(n), pos.get(t)
            if rec["elabel"] and pa and pb and pa[0] == pb[0] and pa[1] == pb[1] and (pb[2] == pa[2] + pa[3] or pa[2] == pb[2] + pb[3]):
                warns.append("「%s」と「%s」は隣り合っていて、矢印のラベルが重なります。間に空きのセルを入れてください" % (n, t))
            out.append('  %s -- "%s" --> %s' % (rec["id"], label(rec["elabel"]), recs[t]["id"]) if rec["elabel"] else "  %s --> %s" % (rec["id"], recs[t]["id"]))
    for n, rec in recs.items():
        if rec["color"] and n in placed:
            c = _color(rec["color"])
            if not c:
                warns.append("%s: 色「%s」を読めないので、付けませんでした（色の名前・#rrggbb）" % (n, rec["color"]))
            else:
                out.append("  style %s fill:%s,stroke:#333" % (rec["id"], c))
    for i in inner_ids:
        out.append("  style %s fill:none,stroke:none" % i)
    if not any(not recs[n]["group"] for n in placed):
        warns.append("描けるブロックがありません（配置の表に、ブロックの名前を置いてください）")
    return chr(10).join(out), warns


# ---------------------------------------------------------------- C4 図
C4_KINDS = {"人": ("Person", False), "外部の人": ("Person_Ext", False), "システム": ("System", False), "外部システム": ("System_Ext", False),
            "システムdb": ("SystemDb", False), "外部システムdb": ("SystemDb_Ext", False),
            "コンテナ": ("Container", True), "外部コンテナ": ("Container_Ext", True), "コンテナdb": ("ContainerDb", True), "外部コンテナdb": ("ContainerDb_Ext", True),
            "コンポーネント": ("Component", True), "外部コンポーネント": ("Component_Ext", True), "コンポーネントdb": ("ComponentDb", True)}
C4_KIND_NAMES = ["人", "外部の人", "システム", "外部システム", "システムDB", "外部システムDB", "コンテナ", "外部コンテナ", "コンテナDB", "外部コンテナDB",
                 "コンポーネント", "外部コンポーネント", "コンポーネントDB"]


def c4(rows, name, kind=None, tech=None, desc=None, boundary=None, to=None, rlabel=None, rtech=None, title=""):
    """各行が 1 つの要素（名前・種類・技術・説明・囲み・つなぎ先・関係のラベル・関係の技術）。
    図の種類は、要素から決める（コンポーネントがあればコンポーネント図、コンテナがあればコンテナ図、なければコンテキスト図）。"""
    warns, els, links = [], {}, []
    for no, row in enumerate(rows, 1):
        n = _one_line(_cell(row, name))
        if not n:
            warns.append("%d 行目: 名前が空なので、読み飛ばしました" % no)
            continue
        if n in els:
            warns.append("%d 行目（%s）: 同じ名前が 2 回出てきます（後のほうを読み飛ばしました）" % (no, n))
            continue
        k = _cell(row, kind)
        fn, has_tech = C4_KINDS.get(_norm(k), (None, False)) if k else ("System", False)
        if fn is None:
            warns.append("%d 行目（%s）: 種類「%s」を読めないので、システムにしました（%s）" % (no, n, k, "・".join(C4_KIND_NAMES)))
            fn, has_tech = "System", False
        tc = _one_line(_cell(row, tech))
        if tc and not has_tech:
            warns.append("%d 行目（%s）: 「%s」には技術を書けないので、無視しました（コンテナ・コンポーネントのみ）" % (no, n, k or "システム"))
            tc = ""
        els[n] = {"id": "e%d" % (len(els) + 1), "fn": fn, "tech": tc, "has_tech": has_tech, "desc": _one_line(_cell(row, desc)), "boundary": _one_line(_cell(row, boundary))}
        for t in re.split(r"[、,，]", _cell(row, to)):
            if t.strip():
                links.append((n, t.strip(), _one_line(_cell(row, rlabel)), _one_line(_cell(row, rtech))))
    fns = {e["fn"] for e in els.values()}
    head = "C4Component" if any(f.startswith("Component") for f in fns) else ("C4Container" if any(f.startswith("Container") for f in fns) else "C4Context")
    out = [head]
    t = _one_line(title)
    if t:
        out.append('  title "%s"' % label(t))

    def line(n, e, pad):
        args = [e["id"], label(n)] + ([label(e["tech"])] if e["has_tech"] else []) + [label(e["desc"])]
        return '%s%s(%s)' % (pad, e["fn"], ", ".join(a if a == e["id"] else '"%s"' % a for a in args))
    bounds = {}
    for n, e in els.items():
        if e["boundary"]:
            bounds.setdefault(e["boundary"], []).append(n)
        else:
            out.append(line(n, e, "  "))
    for i, (b, members) in enumerate(bounds.items(), 1):
        out.append('  Boundary(b%d, "%s") {' % (i, label(b)))
        out += [line(n, els[n], "    ") for n in members]
        out.append("  }")
    for a, b, lb, rt in links:
        if b not in els:
            warns.append("つなぎ先「%s」が、表の中にありません（関係を読み飛ばしました）" % b)
            continue
        if a == b:
            warns.append("「%s」から自分自身への関係は、描けないので読み飛ばしました" % a)
            continue
        out.append('  Rel(%s, %s, "%s"%s)' % (els[a]["id"], els[b]["id"], label(lb), (', "%s"' % label(rt)) if rt else ""))
    if not els:
        warns.append("描ける要素がありません")
    return chr(10).join(out), warns


def _c4_el(fn, eid, name, tech, desc, has_tech, pad):
    """C4 の 1 要素の行。技術は、コンテナ・コンポーネント・ノードだけにある引数。"""
    args = [eid, name] + ([tech] if has_tech else []) + [desc]
    return "%s%s(%s)" % (pad, fn, ", ".join(a if a == eid else '"%s"' % label(a) for a in args))


def c4_dynamic(rows, src, dst, rlabel=None, rtech=None, skind=None, dkind=None, title=""):
    """各行が 1 つの手順（元の要素・先の要素・ラベル・技術）。上の行から順に、1・2・3…と番号が付く。
    要素の種類は、元の種類・先の種類の列に書く（同じ名前は、最初に書いた種類を使う。空ならシステム）。"""
    warns, els, steps = [], {}, []

    def reg(n, k, no):
        if not n:
            return False
        fn, has_tech = C4_KINDS.get(_norm(k), (None, False)) if k else (None, False)
        if k and fn is None:
            warns.append("%d 行目（%s）: 種類「%s」を読めないので、無視しました（%s）" % (no, n, k, "・".join(C4_KIND_NAMES)))
        if n not in els:
            els[n] = {"id": "e%d" % (len(els) + 1), "fn": fn, "tech": has_tech}
        elif fn and not els[n]["fn"]:
            els[n].update(fn=fn, tech=has_tech)
        elif fn and els[n]["fn"] != fn:
            warns.append("%d 行目（%s）: 先に書いた種類と違うので、先の種類を使います" % (no, n))
        return True
    for no, row in enumerate(rows, 1):
        a, b = _one_line(_cell(row, src)), _one_line(_cell(row, dst))
        if not a or not b:
            warns.append("%d 行目: 元か先が空なので、読み飛ばしました" % no)
            continue
        if a == b:
            warns.append("%d 行目（%s）: 自分自身への手順は、描けないので読み飛ばしました" % (no, a))
            continue
        reg(a, _cell(row, skind), no)
        reg(b, _cell(row, dkind), no)
        steps.append((a, b, _one_line(_cell(row, rlabel)), _one_line(_cell(row, rtech))))
    out = ["C4Dynamic"]
    t = _one_line(title)
    if t:
        out.append('  title "%s"' % label(t))
    for n, e in els.items():
        out.append(_c4_el(e["fn"] or "System", e["id"], n, "", "", e["tech"], "  "))
    for i, (a, b, lb, rt) in enumerate(steps, 1):
        out.append('  RelIndex(%d, %s, %s, "%s"%s)' % (i, els[a]["id"], els[b]["id"], label(lb), (', "%s"' % label(rt)) if rt else ""))
    if not steps:
        warns.append("描ける手順がありません")
    return chr(10).join(out), warns


C4_NODE = "ノード"


def c4_deployment(rows, name, kind=None, parent=None, tech=None, desc=None, to=None, rlabel=None, rtech=None, title=""):
    """各行が 1 つの要素（名前・種類・入れ物のノード・技術・説明・つなぎ先・関係のラベル・関係の技術）。
    種類が「ノード」の行は、入れ物になれる（ノードの中にノード、コンテナなどを入れられる）。「入れ物」に、ノードの名前を書く。"""
    warns, els, links = [], {}, []
    for no, row in enumerate(rows, 1):
        n = _one_line(_cell(row, name))
        if not n:
            warns.append("%d 行目: 名前が空なので、読み飛ばしました" % no)
            continue
        if n in els:
            warns.append("%d 行目（%s）: 同じ名前が 2 回出てきます（後のほうを読み飛ばしました）" % (no, n))
            continue
        k = _cell(row, kind)
        if not k or _norm(k) == _norm(C4_NODE):
            fn, has_tech, is_node = "Deployment_Node", True, True
        else:
            fn, has_tech = C4_KINDS.get(_norm(k), (None, False))
            is_node = False
            if fn is None:
                warns.append("%d 行目（%s）: 種類「%s」を読めないので、ノードにしました（%s・%s）" % (no, n, k, C4_NODE, "・".join(C4_KIND_NAMES)))
                fn, has_tech, is_node = "Deployment_Node", True, True
        tc = _one_line(_cell(row, tech))
        if tc and not has_tech:
            warns.append("%d 行目（%s）: 「%s」には技術を書けないので、無視しました" % (no, n, k))
            tc = ""
        els[n] = {"id": "e%d" % (len(els) + 1), "fn": fn, "tech": tc, "has_tech": has_tech, "node": is_node, "desc": _one_line(_cell(row, desc)),
                  "parent": _one_line(_cell(row, parent))}
        for t in re.split(r"[、,，]", _cell(row, to)):
            if t.strip():
                links.append((n, t.strip(), _one_line(_cell(row, rlabel)), _one_line(_cell(row, rtech))))
    kids = {}
    for n, e in els.items():
        p = e["parent"]
        if p and (p not in els or not els[p]["node"]):
            warns.append("「%s」の入れ物「%s」が、%s（最上位にしました）" % (n, p, "表の中にありません" if p not in els else "ノードではありません"))
            p = ""
        e["parent"] = p
        kids.setdefault(p, []).append(n)
    loop = set()
    for n in els:
        path, cur = [], n
        while cur and cur not in path:
            path.append(cur)
            cur = els[cur]["parent"]
        if cur and cur in path:
            loop.update(path[path.index(cur):])
    for n in els:
        if n in loop:
            warns.append("「%s」は、入れ物をたどると輪になるので、読み飛ばしました" % n)
    out = ["C4Deployment"]
    t = _one_line(title)
    if t:
        out.append('  title "%s"' % label(t))

    def drawable(n):
        """中に、描ける要素を持つノード、または要素そのもの。中身の無いノードは、Mermaid が読めないので描かない"""
        if not els[n]["node"]:
            return True
        return any(drawable(c) for c in kids.get(n, []) if c not in loop)

    def emit(n, depth):
        e, pad = els[n], "  " * (depth + 1)
        ch = [c for c in kids.get(n, []) if c not in loop]
        if not drawable(n):
            warns.append("ノード「%s」は、中に要素が無いので、描けません（読み飛ばしました）" % n)
            return
        line = _c4_el(e["fn"], e["id"], n, e["tech"], e["desc"], e["has_tech"], pad)
        if e["node"]:
            out.append(line + " {")
            for c in ch:
                emit(c, depth + 1)
            out.append(pad + "}")
        else:
            out.append(line)
    for n in kids.get("", []):
        if n not in loop:
            emit(n, 0)
    for a, b, lb, rt in links:
        if b not in els or a in loop or b in loop:
            warns.append("つなぎ先「%s」が、%s（関係を読み飛ばしました）" % (b, "表の中にありません" if b not in els else "描けません"))
            continue
        if els[a]["node"] or els[b]["node"]:
            warns.append("「%s」と「%s」の関係は、ノードを線で結べないので読み飛ばしました（ノードの中の要素どうしを結んでください）" % (a, b))
            continue
        if a == b:
            warns.append("「%s」から自分自身への関係は、描けないので読み飛ばしました" % a)
            continue
        out.append('  Rel(%s, %s, "%s"%s)' % (els[a]["id"], els[b]["id"], label(lb), (', "%s"' % label(rt)) if rt else ""))
    if not els:
        warns.append("描ける要素がありません")
    return chr(10).join(out), warns


# ---------------------------------------------------------------- パケット図
def packet(rows, start, end=None, name=None, title=""):
    """各行が 1 つの欄（開始ビット・終了ビット・名前）。終了ビットが空なら 1 ビット。ビットは 0 から途切れずに並べる必要があるので、
    開始ビットの順に並べ替え、空いている範囲は「（空き）」で埋める（警告に出す）。重なる欄は、読み飛ばす。"""
    warns, fields = [], []
    for no, row in enumerate(rows, 1):
        s = _num(_cell(row, start))
        if s is None or s < 0 or s != int(s):
            warns.append("%d 行目: 開始ビット「%s」を読めないので、読み飛ばしました（0 以上の整数）" % (no, _cell(row, start)))
            continue
        raw = _cell(row, end)
        e = _num(raw) if raw else s
        if e is None or e < s or e != int(e):
            warns.append("%d 行目: 終了ビット「%s」を読めないので、読み飛ばしました（開始以上の整数）" % (no, raw))
            continue
        fields.append((int(s), int(e), _one_line(_cell(row, name)) or "（名前なし）", no))
    fields.sort()
    out = ["packet"]
    t = _one_line(title)
    if t:
        out.append("  title " + t)
    nxt, n = 0, 0
    for s, e, nm, no in fields:
        if s < nxt:
            warns.append("%d 行目（%s）: ビット %d〜%d が、前の欄と重なるので、読み飛ばしました" % (no, nm, s, e))
            continue
        if s > nxt:
            warns.append("ビット %d〜%d が空いているので、「（空き）」で埋めました" % (nxt, s - 1))
            out.append('  %s: "（空き）"' % (("%d-%d" % (nxt, s - 1)) if s - 1 > nxt else str(nxt)))
        out.append('  %s: "%s"' % (("%d-%d" % (s, e)) if e > s else str(s), nm.replace('"', "'")))
        nxt = e + 1
        n += 1
    if not n:
        warns.append("描ける欄がありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- サンキー図
def _sankey_name(raw):
    """名前を、CSV の 1 つの欄にする。Mermaid は、半角の英数字・記号（ASCII）しか読めない。読めない文字があれば None。"""
    n = _one_line(raw)
    if not n or any(not 0x20 <= ord(ch) <= 0x7E for ch in n):
        return None
    if any(ch in n for ch in ',"'):
        return '"%s"' % n.replace('"', '""')
    return n


def sankey(rows, src, dst, value):
    """各行が 1 本の流れ（元・先・量）。**名前は、半角の英数字・記号だけ**（Mermaid の制限。日本語の行は、読み飛ばして警告に出す）。量は 0 以上の数。"""
    warns, out = [], ["sankey", ""]
    n = 0
    for no, row in enumerate(rows, 1):
        a, b, raw = _cell(row, src), _cell(row, dst), _cell(row, value)
        if not (a or b or raw):
            continue
        sa, sb = _sankey_name(a), _sankey_name(b)
        if sa is None or sb is None:
            bad = a if sa is None else b
            warns.append("%d 行目: 名前「%s」を読めないので、読み飛ばしました（サンキー図の名前は、半角の英数字・記号だけです。日本語は使えません）" % (no, bad) if bad.strip() else "%d 行目: 元か先が空なので、読み飛ばしました" % no)
            continue
        v = _num(raw)
        if v is None or v < 0:
            warns.append("%d 行目: 量「%s」を読めないので、読み飛ばしました（0 以上の数）" % (no, raw))
            continue
        out.append("%s,%s,%s" % (sa, sb, ("%d" % v) if v == int(v) else ("%g" % v)))
        n += 1
    if not n:
        warns.append("描ける流れがありません")
    return "\n".join(out), warns


# ---------------------------------------------------------------- Git グラフ
GIT_OPS = {"コミット": "commit", "commit": "commit", "ブランチ": "branch", "ブランチを作る": "branch", "branch": "branch",
           "マージ": "merge", "merge": "merge", "チェリーピック": "cherry", "cherry-pick": "cherry", "cherrypick": "cherry", "cherry": "cherry"}
GIT_TYPES = {"通常": "NORMAL", "normal": "NORMAL", "強調": "HIGHLIGHT", "highlight": "HIGHLIGHT", "取り消し": "REVERSE", "取消": "REVERSE", "逆": "REVERSE", "reverse": "REVERSE"}


def _gq(text):
    """Git グラフの名前・ID・タグ。いつも引用符で囲む（日本語・記号・予約語を、そのまま書けるように）。"""
    return '"%s"' % _one_line(text).replace('"', "'")


def git_graph(rows, op, branch=None, cid=None, src=None, tag=None, ctype=None, order=None, x=None):
    """各行が 1 つの操作（操作・ブランチ・ID・元・タグ・種類・順序）。上から順に実行する。
    コミット: ブランチ（空なら、いまのブランチ）に、コミットを足す。ブランチ: ブランチ列の名前で、元（空なら、いまのブランチ）から枝を作る。
    マージ: ブランチ（空なら、いまのブランチ）へ、元のブランチを取り込む。チェリーピック: ID のコミットを、ブランチへ写す（マージのコミットなら、元に親のコミットの ID）。
    ブランチを切り替える行は書かない（別のブランチへの操作なら、自動で切り替える）。
    x: direction（LR・TB・BT）・main_branch（既定 main）・show_branches・show_labels・parallel。"""
    warns, out = [], []
    main = _one_line(_opt(x, "main_branch", "main")) or "main"
    head = {main: None}                # ブランチ → いちばん新しいコミットの印（まだコミットが無ければ None）
    commits = {}                       # ID → {"branch": どのブランチか, "merge": マージのコミットか}
    cur, serial = [main], [0]
    main_order = [None]                # 「ブランチ」の行で、最初のブランチに付けた順序

    def new():
        serial[0] += 1
        return serial[0]

    def goto(b):
        if b != cur[0]:
            out.append("  checkout %s" % _gq(b))
            cur[0] = b

    def attrs(cid_, tag_, type_):
        s = ""
        if cid_:
            s += " id: %s" % _gq(cid_)
        if tag_:
            s += " tag: %s" % _gq(tag_)
        if type_ and type_ != "NORMAL":
            s += " type: %s" % type_
        return s

    def fresh_id(no, cid_):
        """ID が重複すると、Mermaid は後のコミットを黙って 1 つにまとめる。重複したら、ID を付けない。"""
        if cid_ and cid_ in commits:
            warns.append("%d 行目: ID「%s」は、すでに使われています（このコミットには、IDを付けませんでした）" % (no, cid_))
            return ""
        return cid_

    n = 0
    for no, row in enumerate(rows, 1):
        raw = _cell(row, op)
        cells = [_cell(row, i) for i in (branch, cid, src, tag, ctype, order) if i is not None]
        if not raw:
            if any(cells):
                warns.append("%d 行目: 操作が空なので、読み飛ばしました（コミット・ブランチ・マージ・チェリーピック）" % no)
            continue
        kind = GIT_OPS.get(unicodedata.normalize("NFKC", raw).strip().lower())
        if not kind:
            warns.append("%d 行目: 操作「%s」を読めないので、読み飛ばしました（コミット・ブランチ・マージ・チェリーピック）" % (no, raw))
            continue
        b, i_d, s_, t_ = _one_line(_cell(row, branch)), _one_line(_cell(row, cid)), _one_line(_cell(row, src)), _one_line(_cell(row, tag))
        ty_raw = _cell(row, ctype)
        ty = ""
        if ty_raw:
            ty = GIT_TYPES.get(unicodedata.normalize("NFKC", ty_raw).strip().lower(), "")
            if not ty:
                warns.append("%d 行目: 種類「%s」を読めないので、通常にしました（通常・強調・取り消し）" % (no, ty_raw))
        target = b or cur[0]
        if kind == "branch":
            if not b:
                warns.append("%d 行目: ブランチの名前（ブランチの列）が空なので、読み飛ばしました" % no)
                continue
            if b == main and _cell(row, order):
                try:
                    main_order[0] = int(float(unicodedata.normalize("NFKC", _cell(row, order))))
                except ValueError:
                    warns.append("%d 行目: 順序「%s」を読めないので、付けませんでした（整数）" % (no, _cell(row, order)))
                continue
            if b in head:
                warns.append("%d 行目: ブランチ「%s」は、すでにあります（読み飛ばしました）" % (no, b))
                continue
            base = s_ or cur[0]
            if base not in head:
                warns.append("%d 行目: 元のブランチ「%s」は、まだ作られていません（読み飛ばしました）" % (no, base))
                continue
            goto(base)
            line = "  branch %s" % _gq(b)
            o_raw = _cell(row, order)
            if o_raw:
                try:
                    line += " order: %d" % int(float(unicodedata.normalize("NFKC", o_raw)))
                except ValueError:
                    warns.append("%d 行目: 順序「%s」を読めないので、付けませんでした（整数）" % (no, o_raw))
            out.append(line)
            head[b] = head[base]
            cur[0] = b
            n += 1
            continue
        if target not in head:
            warns.append("%d 行目: ブランチ「%s」は、まだ作られていません（先に「ブランチ」の行を書いてください。読み飛ばしました）" % (no, target))
            continue
        if kind == "commit":
            goto(target)
            i_d = fresh_id(no, i_d)
            out.append("  commit" + attrs(i_d, t_, ty))
            head[target] = new()
            if i_d:
                commits[i_d] = {"branch": target, "merge": False}
            n += 1
        elif kind == "merge":
            if not s_:
                warns.append("%d 行目: マージするブランチ（元の列）が空なので、読み飛ばしました" % no)
            elif s_ not in head:
                warns.append("%d 行目: マージするブランチ「%s」は、まだ作られていません（読み飛ばしました）" % (no, s_))
            elif s_ == target:
                warns.append("%d 行目: ブランチ「%s」を、自分自身へはマージできないので、読み飛ばしました" % (no, s_))
            elif head[s_] is None:
                warns.append("%d 行目: ブランチ「%s」には、コミットがないので、マージできません（読み飛ばしました）" % (no, s_))
            elif head[s_] == head[target]:
                warns.append("%d 行目: 「%s」と「%s」は、先頭のコミットが同じで、マージできません（どちらかにコミットを足してください。読み飛ばしました）" % (no, s_, target))
            else:
                goto(target)
                i_d = fresh_id(no, i_d)
                out.append("  merge %s%s" % (_gq(s_), attrs(i_d, t_, ty)))
                head[target] = new()
                if i_d:
                    commits[i_d] = {"branch": target, "merge": True}
                n += 1
        else:
            if not i_d:
                warns.append("%d 行目: 写すコミットのID（IDの列）が空なので、読み飛ばしました" % no)
            elif i_d not in commits:
                warns.append("%d 行目: コミット「%s」が見つかりません（IDを付けたコミットだけ指定できます。読み飛ばしました）" % (no, i_d))
            elif commits[i_d]["branch"] == target:
                warns.append("%d 行目: コミット「%s」は、すでにブランチ「%s」にあるので、チェリーピックできません（読み飛ばしました）" % (no, i_d, target))
            elif commits[i_d]["merge"] and not s_:
                warns.append("%d 行目: 「%s」はマージのコミットなので、元の列に、親のコミットのIDが要ります（読み飛ばしました）" % (no, i_d))
            else:
                if s_ and not commits[i_d]["merge"]:
                    warns.append("%d 行目: 「%s」はマージのコミットではないので、元の列（親）は使いませんでした" % (no, i_d))
                    s_ = ""
                goto(target)
                out.append("  cherry-pick id: %s%s%s" % (_gq(i_d), (" parent: %s" % _gq(s_)) if s_ else "", (" tag: %s" % _gq(t_)) if t_ else ""))
                head[target] = new()
                n += 1
    d = str(_opt(x, "direction", "LR")).upper()
    first = "gitGraph" + ({"TB": " TB:", "BT": " BT:"}.get(d, ""))
    cfg = []
    if _opt(x, "show_branches", True) in (False, "false", "0", 0):
        cfg.append("    showBranches: false")
    if _opt(x, "show_labels", True) in (False, "false", "0", 0):
        cfg.append("    showCommitLabel: false")
    if _opt(x, "parallel", False) in (True, "true", "1", 1):
        cfg.append("    parallelCommits: true")
    if main != "main":
        cfg.append('    mainBranchName: "%s"' % main.replace('"', "'"))
    if main_order[0] is not None:
        cfg.append("    mainBranchOrder: %d" % main_order[0])
    head_lines = (["---", "config:", "  gitGraph:"] + cfg + ["---"]) if cfg else []
    if not n:
        warns.append("描ける操作がありません")
    return "\n".join(head_lines + [first] + out), warns


THEMES = ("dark", "forest", "neutral", "base")     # default は Mermaid の既定なので、コードには書かない


def with_theme(code, theme):
    """テーマを、コード先頭の設定（front matter の config）へ足す。貼り付け先でも、同じ配色で描かれる。
    すでに front matter があれば、その config の中へ入れる（無ければ config ごと足す）。default と未知の名前は、何もしない。"""
    if theme not in THEMES or not code:
        return code
    lines = code.split("\n")
    if lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end is not None:
            cfg = next((i for i in range(1, end) if lines[i].rstrip() == "config:"), None)
            if cfg is not None:
                lines.insert(cfg + 1, "  theme: %s" % theme)
            else:
                lines[end:end] = ["config:", "  theme: %s" % theme]
            return "\n".join(lines)
    return "\n".join(["---", "config:", "  theme: %s" % theme, "---"] + lines)


# ---------------------------------------------------------------- ウォードリーマップ（wardley-beta）
WARDLEY_OPS = {
    "コンポーネント": "component", "部品": "component", "component": "component",
    "アンカー": "anchor", "利用者": "anchor", "anchor": "anchor",
    "つなぎ": "link", "つながり": "link", "リンク": "link", "link": "link",
    "進化": "evolve", "evolve": "evolve",
    "注記": "note", "ノート": "note", "note": "note",
    "加速": "accelerator", "accelerator": "accelerator",
    "減速": "deaccelerator", "deaccelerator": "deaccelerator",
    "注釈": "annotation", "annotation": "annotation",
    "パイプライン": "pipeline", "pipeline": "pipeline",
}
WARDLEY_HOW = {"自社開発": "build", "build": "build", "購入": "buy", "buy": "buy", "外注": "outsource", "outsource": "outsource", "市場": "market", "market": "market"}
WARDLEY_LINKS = {"依存": "->", "->": "->", "流れ": "+>", "+>": "+>", "流れ（逆）": "+<", "+<": "+<", "流れ（双方向）": "+<>", "+<>": "+<>", "点線": "-.->", "-.->": "-.->"}


def _wq(s):
    return '"%s"' % _one_line(s).replace('"', "'")


def _wardley_offset(text):
    """ラベルの位置（横, 縦）。「-30, 10」「-30 10」「-30、10」。2 つの整数に読めなければ None。"""
    parts = [p for p in re.split(r"[,、\s]+", unicodedata.normalize("NFKC", str(text)).strip()) if p]
    if len(parts) != 2:
        return None
    a, b = _num(parts[0]), _num(parts[1])
    return None if a is None or b is None else (int(round(a)), int(round(b)))


def _wardley_stages(text, warns):
    """段階の名前（「->」か「→」で区切る。「名前 / 別名」で 2 段書き、「名前@0.3」で境界の位置）を、引用符つきの書き方へ。日本語は、引用符が要る。"""
    parts = [p.strip() for p in re.split(r"->|→", unicodedata.normalize("NFKC", text).replace("－>", "->")) if p.strip()]
    if not parts:
        return ""
    if len(parts) != 4:
        warns.append("進化の段階は 4 つ書いてください（%d 個でした。Mermaid の既定を使いました）" % len(parts))
        return ""
    out = []
    for p in parts:
        m = re.match(r"^(.*?)\s*@\s*([0-9.]+)$", p)
        w = ""
        if m:
            p, w = m.group(1), "@" + (m.group(2) if "." in m.group(2) else m.group(2) + ".0")      # 整数だけの「1」は、Mermaid が読めない
        out.append(" / ".join(_wq(n) for n in p.split("/") if n.strip()) + w)
    return " -> ".join(out)


def wardley(rows, op, name=None, vis=None, evo=None, to=None, style=None, label=None, how=None, inertia=None, lpos=None, title="", x=None):
    """ウォードリーマップ。1 行が 1 つの要素（コンポーネント・アンカー・つなぎ・進化・注記・加速・減速・注釈・パイプライン）。
    位置は 0〜1（見える度は上ほど大きく、進化は右ほど大きい）。x: width・height・stages（段階の名前。「->」か「→」で区切る）。"""
    warns = []
    nodes, comps, anchors, pipes = {}, [], [], {}      # 名前 → 種類（component / anchor / child）
    links, evolves, forces, notes, annos = [], [], [], [], []

    def pos(no, s, what):
        v = _num(s) if str(s or "").strip() else None
        if v is None or not 0 <= v <= 1:
            warns.append("%d 行目: %sは 0〜1 の数で書いてください（%s）。読み飛ばしました" % (no, what, _one_line(s) or "空"))
            return None
        return _fmt(round(v, 4))

    for no, row in enumerate(rows, 1):
        raw = _cell(row, op)
        cells = [_cell(row, i) for i in (name, vis, evo, to, style, label, how, inertia, lpos) if i is not None]
        if not raw:
            if any(cells):
                warns.append("%d 行目: 種類が空なので、読み飛ばしました" % no)
            continue
        kind = WARDLEY_OPS.get(unicodedata.normalize("NFKC", raw).strip().lower())
        if not kind:
            warns.append("%d 行目: 種類「%s」を読めないので、読み飛ばしました（コンポーネント・アンカー・つなぎ・進化・注記・加速・減速・注釈・パイプライン）" % (no, raw))
            continue
        n = _one_line(_cell(row, name))
        if not n:
            warns.append("%d 行目: 名前が空なので、読み飛ばしました" % no)
            continue
        if kind in ("component", "anchor"):
            if n in nodes:
                warns.append("%d 行目: 名前「%s」は、すでにあります（読み飛ばしました）" % (no, n))
                continue
            v, e = pos(no, _cell(row, vis), "見える度"), pos(no, _cell(row, evo), "進化")
            if v is None or e is None:
                continue
            nodes[n] = kind
            if kind == "anchor":
                anchors.append("anchor %s [%s, %s]" % (_wq(n), v, e))
                continue
            line = "component %s [%s, %s]" % (_wq(n), v, e)
            lp_raw = _cell(row, lpos)
            if lp_raw:
                lp = _wardley_offset(lp_raw)
                if lp:
                    line += " label [%d, %d]" % lp
                else:
                    warns.append("%d 行目: ラベルの位置「%s」を読めないので、付けませんでした（「-30, 10」のように、横と縦の 2 つの数。右・下が正）" % (no, lp_raw))
            h_raw = _cell(row, how)
            if h_raw:
                h = WARDLEY_HOW.get(unicodedata.normalize("NFKC", h_raw).strip().lower())
                if h:
                    line += " (%s)" % h
                else:
                    warns.append("%d 行目: 調達「%s」を読めないので、付けませんでした（自社開発・購入・外注・市場）" % (no, h_raw))
            if _cell(row, inertia):
                line += " (inertia)"
            comps.append(line)
        elif kind == "link":
            links.append((no, n, _one_line(_cell(row, to)), _cell(row, style), _one_line(_cell(row, label))))
        elif kind == "evolve":
            e = pos(no, _cell(row, evo), "進化")
            if e is not None:
                evolves.append((no, n, e))
        elif kind == "pipeline":
            parent = _one_line(_cell(row, to))
            e = pos(no, _cell(row, evo), "進化")
            if not parent:
                warns.append("%d 行目: パイプラインの親（つなぎ先の列）が空なので、読み飛ばしました" % no)
            elif e is not None:
                pipes.setdefault(parent, []).append((no, n, e))
        else:                                        # 注記・加速・減速・注釈
            v, e = pos(no, _cell(row, vis), "見える度"), pos(no, _cell(row, evo), "進化")
            if v is None or e is None:
                continue
            if kind == "note":
                notes.append('note %s [%s, %s]' % (_wq(n), v, e))
            elif kind == "annotation":
                annos.append('annotation %d,[%s, %s] %s' % (len(annos) + 1, v, e, _wq(n)))
            else:
                forces.append('%s %s [%s, %s]' % (kind, _wq(n), v, e))

    pipe_lines = []
    for parent, kids in pipes.items():
        if nodes.get(parent) != "component":
            warns.append("パイプラインの親「%s」が、コンポーネントにありません（読み飛ばしました）" % parent)
            continue
        pipe_lines.append("pipeline %s {" % _wq(parent))
        for no, n, e in kids:
            if n in nodes:
                warns.append("%d 行目: 名前「%s」は、すでにあります（読み飛ばしました）" % (no, n))
                continue
            nodes[n] = "child"
            pipe_lines.append("  component %s [%s]" % (_wq(n), e))
        pipe_lines.append("}")

    link_lines = []
    for no, a, b, st, lb in links:
        if not b:
            warns.append("%d 行目: つなぎ先が空なので、読み飛ばしました" % no)
            continue
        bad = [t for t in (a, b) if t not in nodes]
        if bad:
            warns.append("%d 行目: 「%s」は、コンポーネントにもアンカーにもありません（読み飛ばしました）" % (no, bad[0]))
            continue
        tok = "->"
        if st:
            tok = WARDLEY_LINKS.get(unicodedata.normalize("NFKC", st).strip().lower())
            if not tok:
                warns.append("%d 行目: つなぎの種類「%s」を読めないので、依存にしました（依存・流れ・流れ（逆）・流れ（双方向）・点線）" % (no, st))
                tok = "->"
        if lb:
            lb = lb.replace("'", "’")
            link_lines.append("%s +'%s'> %s" % (_wq(a), lb, _wq(b)))
        else:
            link_lines.append("%s %s %s" % (_wq(a), tok, _wq(b)))
    evo_lines = []
    for no, n, e in evolves:
        if nodes.get(n) != "component":
            warns.append("%d 行目: 進化の対象「%s」が、コンポーネントにありません（読み飛ばしました）" % (no, n))
            continue
        evo_lines.append("evolve %s %s" % (_wq(n), e))

    head = ["wardley-beta"]
    t = _one_line(title)
    if t:
        head.append("title %s" % t)
    w, h = _int(_opt(x, "width", ""), 0, 0, 5000), _int(_opt(x, "height", ""), 0, 0, 5000)
    if w or h:
        head.append("size [%d, %d]" % (w or 1100, h or 600))
    stages = _wardley_stages(str(_opt(x, "stages", "")), warns)
    if stages:
        head.append("evolution %s" % stages)
    ap = str(_opt(x, "annos_pos", "")).strip()
    if annos and ap:
        parts = [p for p in re.split(r"[,、\s]+", unicodedata.normalize("NFKC", ap)) if p]
        vals = [_num(p) for p in parts]
        if len(vals) == 2 and all(v is not None and 0 <= v <= 1 for v in vals):
            annos.insert(0, "annotations [%s, %s]" % (_fmt(round(vals[0], 4)), _fmt(round(vals[1], 4))))
        else:
            warns.append("注釈の番号の位置「%s」は、「0.1, 0.9」のように、0〜1 の 2 つの数で書いてください（付けませんでした）" % ap)
    body = anchors + comps + pipe_lines + link_lines + evo_lines + forces + notes + annos
    if not (anchors or comps):
        warns.append("描けるコンポーネントがありません")
    return "\n".join(head + [""] + body if body else head), warns


# ---------------------------------------------------------------- Cynefin フレームワーク図（cynefin-beta）
CYNEFIN_DOMAINS = {                  # 画面の名前 → Mermaid の名前。表示の順は、図の位置（左上・右上・左下・右下・中央）どおり
    "複雑": "complex", "煩雑": "complicated", "混沌": "chaotic", "明確": "clear", "混乱": "confusion",
    "単純": "clear", "秩序": "clear", "無秩序": "confusion",
    "complex": "complex", "complicated": "complicated", "chaotic": "chaotic", "clear": "clear", "confusion": "confusion",
}
CYNEFIN_ORDER = ["complex", "complicated", "chaotic", "clear", "confusion"]


def cynefin(rows, domain, item=None, to=None, label=None, title="", x=None):
    """Cynefin フレームワーク図。1 行が 1 つの項目（領域に置く文言）、または領域から領域への遷移（遷移先・ラベル）、あるいはその両方。
    領域は、複雑・煩雑・混沌・明確・混乱。x: width・height・padding・descriptions（領域の説明を出す）・amplitude（境界の揺らぎ。0 で直線）・seed（揺らぎを固定する）。"""
    warns = []
    items = {d: [] for d in CYNEFIN_ORDER}
    used, trans = set(), []

    def dom(no, s, what):
        d = CYNEFIN_DOMAINS.get(unicodedata.normalize("NFKC", str(s or "")).strip().lower())
        if not d:
            warns.append("%d 行目: %s「%s」を読めません（複雑・煩雑・混沌・明確・混乱）。読み飛ばしました" % (no, what, _one_line(s) or "空"))
        return d

    for no, row in enumerate(rows, 1):
        raw, it, dst, lb = _cell(row, domain), _one_line(_cell(row, item)), _cell(row, to), _one_line(_cell(row, label))
        if not (raw or it or dst or lb):
            continue
        d = dom(no, raw, "領域")
        if not d:
            continue
        used.add(d)
        if it:
            items[d].append(it)
        if lb and not dst:
            warns.append("%d 行目: 遷移のラベルは、遷移先がないので、使いませんでした" % no)
        if dst:
            e = dom(no, dst, "遷移先")
            if not e:
                continue
            if e == d:
                warns.append("%d 行目: 同じ領域への遷移は、Mermaid が描かないので、読み飛ばしました" % no)
                continue
            used.add(e)
            trans.append((d, e, lb))
        if not it and not dst:
            warns.append("%d 行目: 項目も遷移先も空なので、領域だけを置きました" % no)
    if len(items["confusion"]) > 3:
        warns.append("混乱の領域には、3 つまでしか表示されません（残りは「+%d more」になります）" % (len(items["confusion"]) - 3))
    if not used:
        warns.append("描ける領域がありません")
    cfg = []
    for key, name, lo, hi in (("width", "width", 200, 3000), ("height", "height", 200, 3000), ("padding", "padding", 0, 200), ("seed", "seed", 0, 1000000)):
        v = _num(_opt(x, key, "")) if str(_opt(x, key, "")).strip() else None
        if v is not None:
            cfg.append("    %s: %d" % (name, min(hi, max(lo, int(v)))))
    if _opt(x, "descriptions", True) in (False, "false", "0", 0):
        cfg.append("    showDomainDescriptions: false")
    if str(_opt(x, "amplitude", "")).strip():
        v = _num(_opt(x, "amplitude", ""))
        if v is not None:
            cfg.append("    boundaryAmplitude: %d" % min(50, max(0, int(v))))
    head = (["---", "config:", "  cynefin:"] + cfg + ["---"]) if cfg else []
    out = ["cynefin-beta"]
    t = _one_line(title)
    if t:
        out.append("  title %s" % t)
    for d in CYNEFIN_ORDER:
        if d in used:
            out.append("  " + d)
            out += ['    "%s"' % s.replace('"', "'") for s in items[d]]
    for a, b, lb in trans:
        out.append("  %s --> %s%s" % (a, b, (' : "%s"' % lb.replace('"', "'")) if lb else ""))
    return "\n".join(head + out), warns
