"""Handy Diagram（Windows）: 表・箇条書き・フォルダーから、Mermaid の図を作る。

使い方:
    HandyDiagram.exe

画面は Edge の WebView2。図のコードを作る部分は generators.py（画面に依存しない）。
Mermaid は、画面が描くときに初めて読み込む。共通部品は handy_core（Handy Core）。
"""
import os
import sys
import threading

from handy_core import clipboard, dialogs, runtime

import applog
import generators as G
import sql_er
import generators2 as G2
import winplace

APP_NAME = "Handy Diagram"
APP_VERSION = "0.5.0"
APP_TITLE = "%s v%s" % (APP_NAME, APP_VERSION)
APP_DIR = "HandyDiagram"
REPO_URL = "https://github.com/prismpepe/handy-diagram"

settings = runtime.Settings(APP_DIR)
applog.configure(os.path.join(os.path.dirname(settings.path()), "HandyDiagram.log"), True)

TABLE_KINDS = ("gantt", "pie", "flowchart", "timeline")
# その 2: 設定の欄（opts["x"]）を持つ図。必須の列（roles）と、作る関数を、ここに並べる
def _t(fn, *req):
    return fn, req


TABLE2 = {
    "sequence": (["src", "dst"], lambda b, h, c, t, x: G2.sequence(b, c["src"], c["dst"], c.get("msg"), c.get("kind"), x.get("autonumber") is True, c.get("shape"), None, x.get("auto_activate") is True, c.get("special"))),
    "class": (["cls"], lambda b, h, c, t, x: G2.class_diagram(b, c["cls"], c.get("member"), c.get("rel"), c.get("target"), c.get("label"), str(x.get("direction") or "TB"), c.get("mtype"))),
    "er": (["ent"], lambda b, h, c, t, x: G2.er_diagram(b, c["ent"], c.get("atype"), c.get("aname"), c.get("key"), c.get("comment"), c.get("target"), c.get("rel"), c.get("rlabel"), str(x.get("direction") or "TB"), x)),
    "state": (["src", "dst"], lambda b, h, c, t, x: G2.state(b, c["src"], c["dst"], c.get("label"), str(x.get("direction") or "LR"), x.get("terminals") is not False)),
    "quadrant": (["name", "x", "y"], lambda b, h, c, t, x: G2.quadrant(b, c["name"], c["x"], c["y"], t, x)),
    "requirement": (["id"], lambda b, h, c, t, x: G2.requirement(b, c["id"], c.get("type"), c.get("text"), c.get("risk"), c.get("verify"), c.get("target"), c.get("relkind"))),
    "usecase": (["case"], lambda b, h, c, t, x: G2.usecase(b, c.get("actor"), c["case"], c.get("system"), c.get("rel"), c.get("target"), c.get("shape"), c.get("note"), c.get("ltype"), c.get("llabel"))),
    "agentflow": (["name"], lambda b, h, c, t, x: G2.agentflow(b, c.get("flow"), c["name"], c.get("shape"), c.get("next"), c.get("ref"), str(x.get("direction") or "TB"), c.get("fail"))),
    "journey": (["task"], lambda b, h, c, t, x: G2.journey(b, c.get("section"), c["task"], c.get("score"), c.get("actors"), t)),
    "treemap": (["name"], lambda b, h, c, t, x: G2.treemap(b, c["name"], c.get("parent"), c.get("value"), t)),
    "gitgraph": (["op"], lambda b, h, c, t, x: G2.git_graph(b, c["op"], c.get("branch"), c.get("id"), c.get("src"), c.get("tag"), c.get("type"), c.get("order"), x)),
    "cynefin": (["domain"], lambda b, h, c, t, x: G2.cynefin(b, c["domain"], c.get("item"), c.get("to"), c.get("label"), t, x)),
    "wardley": (["op"], lambda b, h, c, t, x: G2.wardley(b, c["op"], c.get("name"), c.get("vis"), c.get("evo"), c.get("to"), c.get("style"), c.get("label"), c.get("how"), c.get("inertia"), c.get("lpos"), t, x)),
    "c4": (["name"], lambda b, h, c, t, x: G2.c4(b, c["name"], c.get("kind"), c.get("tech"), c.get("desc"), c.get("boundary"), c.get("to"), c.get("rlabel"), c.get("rtech"), t)),
    "c4dynamic": (["src", "dst"], lambda b, h, c, t, x: G2.c4_dynamic(b, c["src"], c["dst"], c.get("rlabel"), c.get("rtech"), c.get("skind"), c.get("dkind"), t)),
    "c4deploy": (["name"], lambda b, h, c, t, x: G2.c4_deployment(b, c["name"], c.get("kind"), c.get("parent"), c.get("tech"), c.get("desc"), c.get("to"), c.get("rlabel"), c.get("rtech"), t)),
    "packet": (["start"], lambda b, h, c, t, x: G2.packet(b, c["start"], c.get("end"), c.get("name"), t)),
    "sankey": (["src", "dst"], lambda b, h, c, t, x: G2.sankey(b, c["src"], c["dst"], c.get("value"))),
    "xychart": (["label"], lambda b, h, c, t, x: G2.xychart(b, h, c["label"], t, x)),
    "kanban": (["column", "card"], lambda b, h, c, t, x: G2.kanban(b, c["column"], c["card"], c.get("assigned"), c.get("ticket"), c.get("priority"), x)),
    "architecture": (["name"], lambda b, h, c, t, x: G2.architecture(b, c["name"], c.get("icon"), c.get("group"), c.get("to"), x)),
    "radar": (["axis"], lambda b, h, c, t, x: G2.radar(b, h, c["axis"], t, x)),
    "venn": (["sets"], lambda b, h, c, t, x: G2.venn(b, c["sets"], c.get("label"), c.get("size"), t, c.get("fill"), c.get("stroke"), c.get("color"), x)),
}
OUTLINE2 = {
    "mindmap": lambda items, t, x: G2.mindmap(items, t, x),
    "ishikawa": lambda items, t, x: G2.ishikawa(items, t),
}
PROJECT_FORMAT = "HandyDiagram-input"      # 入力データのファイルの種別（ほかの JSON や、別の図のデータを読み込まないための印）
PROJECT_VERSION = 1


def parse_project(text):
    """入力データのファイル（JSON）を読む。戻り値は (データ, エラーの文)。種別の印と版を確かめる。"""
    import json
    try:
        data = json.loads(text)
    except ValueError:
        return None, "JSON として読めません（壊れているか、別のファイルです）"
    if not isinstance(data, dict) or data.get("format") != PROJECT_FORMAT:
        return None, "Handy Diagram の入力データではありません（別の JSON ファイルです）"
    v = data.get("version")
    if not isinstance(v, int) or v < 1:
        return None, "入力データの版を読めません"
    if v > PROJECT_VERSION:
        return None, "新しい版の Handy Diagram で保存したデータです（このアプリを更新してください）"
    if not isinstance(data.get("kind"), str) or not isinstance(data.get("text", ""), str):
        return None, "入力データの中身を読めません"
    return data, ""


NEEDS_12 = ("usecase", "agentflow")          # Mermaid 12 でだけ描ける図
KINDS = TABLE_KINDS + ("outline", "folder", "block") + tuple(OUTLINE2) + tuple(TABLE2)
MAX_INPUT = 2 * 1024 * 1024          # 貼り付けの上限（これ以上は、図にしても読めない）


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def _int(v):
    """画面から来る列の番号（数値・数字の文字列・空）を、整数か None にする。"""
    if v is None or v == "" or isinstance(v, bool):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _with_root(items, title):
    """表題があれば、それを最上位（根）にして、もとの項目を 1 段下げる。表題が空なら、そのまま。"""
    t = " ".join(str(title).split())
    if not t:
        return items
    return [(0, t)] + [(d + 1, s) for d, s in items]


def generate(kind, text, opts):
    """画面から呼ぶ中心の関数。{"code", "warnings", "error"} を返す。
    opts の theme が dark・forest・neutral・base なら、コードの先頭に、そのテーマの設定を足す。"""
    r = _generate(kind, text, opts)
    if r.get("code"):
        r["code"] = G2.with_theme(r["code"], (opts or {}).get("theme"))
    return r


def _generate(kind, text, opts):
    opts = opts or {}
    text = text or ""
    if kind not in KINDS:
        return {"code": "", "warnings": [], "error": "知らない種類です: %s" % kind}
    if len(text) > MAX_INPUT:
        return {"code": "", "warnings": [], "error": "入力が大きすぎます（2MB まで）"}
    title = str(opts.get("title") or "")
    x = opts.get("x") if isinstance(opts.get("x"), dict) else {}
    try:
        if kind in OUTLINE2:
            items = G.parse_outline(text)
            if not items:
                return {"code": "", "warnings": [], "error": "内容がありません"}
            if kind != "ishikawa":                  # 石川図の表題は、最上位が複数のときの頭（結果）の名前
                items, title = _with_root(items, title), ""
            code, warns = OUTLINE2[kind](items, title, x)
            return {"code": code, "warnings": warns, "error": ""}
        if kind == "block":                         # 2 つの表（配置・内容）を 1 つの文字にしたもの。見出し・列の選びは使わない
            if not text.strip():
                return {"code": "", "warnings": [], "error": "表を入力してください"}
            code, warns = G2.block(text, x)
            return {"code": code, "warnings": warns, "error": ""}
        if kind in TABLE2:
            req, fn = TABLE2[kind]
            rows = G.parse_table(text)
            if not rows:
                return {"code": "", "warnings": [], "error": "表を貼り付けてください"}
            header, body = G.split_header(rows, bool(opts.get("has_header")))
            c = {k: _int(v) for k, v in (opts.get("columns") or {}).items()}
            if any(c.get(r) is None for r in req):
                return {"code": "", "warnings": [], "error": "必要な列を選んでください"}
            code, warns = fn(body, header, c, title, x)
            if header is not None and header and any("表の中にありません" in w for w in warns):
                warns = warns + ["「1 行目は見出し」がオンなので、表の 1 行目（%s）は、図に使っていません。1 行目も図に使うなら、チェックを外してください" % "・".join(str(v) for v in header if v)]
            return {"code": code, "warnings": warns, "error": ""}
        if kind in TABLE_KINDS:
            rows = G.parse_table(text)
            if not rows:
                return {"code": "", "warnings": [], "error": "表を貼り付けてください"}
            has_header = bool(opts.get("has_header"))
            _, body = G.split_header(rows, has_header)
            c = {k: _int(v) for k, v in (opts.get("columns") or {}).items()}
            if kind == "gantt":
                if c.get("task") is None or c.get("start") is None or c.get("end") is None:
                    return {"code": "", "warnings": [], "error": "タスク・開始・終了の列を選んでください"}
                code, warns = G.gantt(body, c["task"], c["start"], c["end"], c.get("section"), c.get("status"), title,
                                      opts.get("gantt_font"), opts.get("gantt_bar"), opts.get("gantt_gap"))
            elif kind == "pie":
                if c.get("name") is None or c.get("value") is None:
                    return {"code": "", "warnings": [], "error": "名前と数値の列を選んでください"}
                code, warns = G.pie(body, c["name"], c["value"], title, show_data=opts.get("pie_show_data", True) is not False,
                                    hole=opts.get("pie_hole"), text_pos=opts.get("pie_text", 75), legend=str(opts.get("pie_legend") or "right"),
                                    highlight=opts.get("pie_highlight"), unit=opts.get("pie_unit"), unit_before=opts.get("pie_unit_pos") == "before")
            elif kind == "flowchart":
                if c.get("src") is None or c.get("dst") is None:
                    return {"code": "", "warnings": [], "error": "元と先の列を選んでください"}
                code, warns = G.flowchart(body, c["src"], c["dst"], c.get("edge"), str(opts.get("direction") or "LR"),
                                          decisions=opts.get("decisions", True) is not False,
                                          src_shape=c.get("src_shape"), dst_shape=c.get("dst_shape"),
                                          terminals=opts.get("terminals", True) is not False)
            else:
                if c.get("when") is None or c.get("what") is None:
                    return {"code": "", "warnings": [], "error": "日付と内容の列を選んでください"}
                code, warns = G.timeline(body, c["when"], c["what"], c.get("section"), title)
        else:
            if kind == "outline":
                items = G.parse_outline(text)
                warns0 = []
            else:
                folder = str(opts.get("folder") or "")
                if not os.path.isdir(folder):
                    return {"code": "", "warnings": [], "error": "フォルダーを選んでください"}
                items, warns0 = G.scan_folder(folder, depth=max(1, min(_int(opts.get("depth")) or 3, 8)),
                                              dirs_only=bool(opts.get("dirs_only")),
                                              mark_dirs=opts.get("shape") == "tree")
            if not items:
                return {"code": "", "warnings": [], "error": "内容がありません"}
            items, title = _with_root(items, title), ""      # 表題があれば、それを根にする
            if opts.get("shape") == "tree":
                code, warns = G.tree_view(items, title, icons=bool(opts.get("icons")))
            elif opts.get("shape") == "flow":
                code, warns = G.tree_flowchart(items, title, str(opts.get("direction") or "TD"))
            else:
                code, warns = G.mindmap(items, title)
            warns = warns0 + warns
        return {"code": code, "warnings": warns, "error": ""}
    except Exception as e:                         # 想定外の入力でも、画面を止めない
        return {"code": "", "warnings": [], "error": "図を作れませんでした: %s" % e}


_PREFS_LOCK = threading.Lock()


class Api:
    def __init__(self):
        self._window = None
        self._mermaid = {}

    # ---- 画面に渡すもの
    def get_info(self):
        return {"name": APP_NAME, "version": APP_VERSION, "repo": REPO_URL}

    def get_notices(self):
        """第三者ライブラリのライセンス表示（THIRD_PARTY_NOTICES.md）。About で読む。"""
        try:
            with open(resource_path("THIRD_PARTY_NOTICES.md"), encoding="utf-8") as f:
                return f.read()
        except OSError:
            return "THIRD_PARTY_NOTICES.md を読めませんでした。"

    def get_mermaid(self, version=11):
        """Mermaid 本体（11 が 3.5MB、12 が 5.5MB）。図を描くときに、画面が版ごとに 1 度だけ取りに来る。"""
        name = "mermaid12.min.js" if version == 12 else "mermaid.min.js"
        if name not in self._mermaid:
            with open(resource_path("vendor/" + name), encoding="utf-8") as f:
                self._mermaid[name] = f.read()
        return self._mermaid[name]

    def get_prefs(self):
        return settings.load().get("prefs", {})

    def set_prefs(self, prefs):
        if isinstance(prefs, dict):
            with _PREFS_LOCK:                                         # 画面から続けて呼ばれても、片方の保存が消えないように（読んで・書き換えて・書く間を、1 つずつにする）
                data = settings.load()
                merged = dict(data.get("prefs", {}))                  # 送られた項目だけ上書きし、ほかの設定は残す
                merged.update({k: v for k, v in prefs.items() if isinstance(k, str) and isinstance(v, (str, int, bool))})
                data["prefs"] = merged
                settings.save(data)
            if "log" in prefs:
                applog.set_enabled(prefs["log"])
                if prefs["log"]:
                    applog.log("ログを、オンにしました")
        return True

    def log(self, msg):
        """画面（JavaScript）の記録を、ログへ書く。"""
        applog.log("画面: %s" % (msg,))
        return True

    def log_info(self):
        """ログの置き場所と、オンかどうか。"""
        return {"path": applog.path(), "on": applog.enabled()}

    def open_log_folder(self):
        p = applog.path()
        if p and os.path.isdir(os.path.dirname(p)):
            os.startfile(os.path.dirname(p))
            return True
        return False

    # ---- 表の読み取り・図のコード
    def analyze(self, kind, text):
        """貼り付けた表の、列の名前・見出しの有無の推測・各役割に当てる列を返す。"""
        rows = G.parse_table(text or "")
        has_header = G.guess_header(rows)
        names = G.column_names(rows, has_header)
        return {"rows": len(rows), "has_header": has_header, "names": names,
                "columns": G.default_columns(kind, names), "sample": rows[:4]}

    def column_types(self, text, has_header):
        return G.column_types(G.parse_table(text or ""), bool(has_header))

    def er_from_sql(self, sql):
        """SQL の CREATE TABLE を、ER 図の表（タブ区切りの文字）にする。"""
        text, warns, n = sql_er.ddl_to_table(sql or "")
        return {"text": text, "warnings": warns, "tables": n}

    def flowchart_shapes(self):
        """流れ図で選べる箱の種類（表示名と別名）。画面の一覧に使う。"""
        return [list(x) for x in G.flow_shape_list()]

    def column_names(self, text, has_header):
        return G.column_names(G.parse_table(text or ""), bool(has_header))

    def generate(self, kind, text, opts):
        return generate(kind, text, opts)

    # ---- ファイル・クリップボード
    def pick_folder(self):
        return dialogs.pick_folder(None)

    def copy_text(self, text):
        try:
            clipboard.set_text(str(text))
            return True
        except Exception:
            return False

    def read_text(self):
        """クリップボードの文字（表への貼り付け用）。無ければ空。"""
        try:
            return clipboard.get_text() or ""
        except Exception:
            return ""

    def save_text(self, kind, name, text):
        """名前を付けて保存。kind は mmd・md・svg。戻り値は、保存したパス（取り消しなら空）。"""
        if kind not in ("mmd", "md", "svg", "json"):
            return {"error": "知らない形式です"}
        path = dialogs.pick_save(None, name or ("diagram." + kind), kind)
        if not path:
            return {"path": ""}
        try:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(str(text))
        except OSError as e:
            return {"error": "保存できませんでした: %s" % e}
        return {"path": path}

    def open_input(self):
        """入力データ（JSON）を、ファイルから読み込む。戻り値は {path, data}（取り消しなら path が空）か {error}。"""
        path = dialogs.pick_data(None)
        if not path:
            return {"path": ""}
        try:
            if os.path.getsize(path) > 20_000_000:
                return {"error": "大きすぎるファイルです（20MB まで）"}
            with open(path, "r", encoding="utf-8-sig") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            return {"error": "読み込めませんでした: %s" % e}
        data, err = parse_project(text)
        if err:
            return {"error": err}
        return {"path": path, "data": data}

    def save_bytes(self, kind, name, data_b64):
        """バイナリ（PNG 画像）を、名前を付けて保存。data_b64 は base64 の文字。PNG の印（先頭の 8 バイト）を確かめてから書く。"""
        import base64
        if kind != "png":
            return {"error": "知らない形式です"}
        try:
            data = base64.b64decode(str(data_b64), validate=True)
        except (ValueError, TypeError):
            return {"error": "画像のデータを読めませんでした"}
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return {"error": "PNG の画像ではありません"}
        path = dialogs.pick_save(None, name or "diagram.png", "png")
        if not path:
            return {"path": ""}
        try:
            with open(path, "wb") as f:
                f.write(data)
        except OSError as e:
            return {"error": "保存できませんでした: %s" % e}
        return {"path": path}

    def open_external(self, url):
        return runtime.open_external(url)


def build_html():
    with open(resource_path("ui.html"), encoding="utf-8") as f:
        return f.read().replace("__APP_VERSION__", APP_VERSION).replace("__APP_NAME__", APP_NAME)


def main():
    runtime.set_dpi_mode()
    import webview
    geo = settings.load().get("window") or {}
    place = winplace.initial_placement(geo)          # 保存した位置があれば、最初からそこへ作る（表示してから動かさない）
    applog.configure(applog.path(), settings.load().get("prefs", {}).get("log", True) is not False)
    applog.log("起動: %s / Python %s / %s / %s" % (APP_TITLE, sys.version.split()[0], sys.platform, sys.executable))
    sys.excepthook = lambda t, v, tb: applog.log("未処理の例外: %s: %s" % (t.__name__, v))
    api = Api()
    window = webview.create_window(APP_TITLE, html=build_html(), js_api=api, min_size=(900, 560), **place)
    api._window = window
    window.events.loaded += lambda: (applog.log("画面を読み込みました"), winplace.restore(window, geo))          # 前回の位置・大きさへ戻す（モニターごとの拡大率を換算し、画面からはみ出さないように）
    window.events.closing += lambda: (applog.log("終了します"), winplace.save(window, settings))
    try:
        webview.start()
    except Exception as e:
        applog.log("webview.start が失敗: %s: %s" % (type(e).__name__, e))
        raise


if __name__ == "__main__":
    main()
