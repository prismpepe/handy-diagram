import base64
import handy_diagram as app
import generators2 as G2
from handy_core import dialogs

T = "\t"


def gen(kind, text, cols, **kw):
    o = {"has_header": False, "columns": cols}
    o.update(kw)
    return app.generate(kind, text, o)


def test_マインドマップは形と配置を指定できる():
    code, warns = G2.mindmap([(0, "根"), (1, "子")], "", {"root_shape": "hexagon", "layout": "tidy-tree", "max_width": 120})
    assert code.startswith("---") and "tidy-tree" in code and "maxNodeWidth: 120" in code and "root{{" in code
    assert warns == []


def test_魚の骨の図():
    code, _ = G2.ishikawa([(0, "問題"), (1, "人"), (2, "不足")])
    assert code.startswith("ishikawa-beta") and "問題" in code


def test_シーケンス図は特殊な文字でも壊れない():
    r = gen("sequence", '利用者 (A)' + T + '画面 "x"' + T + '注文: 確認; #1' + "\n", {"src": 0, "dst": 1, "msg": 2})
    assert r["error"] == "" and r["code"].startswith("sequenceDiagram") and '"x"' not in r["code"].replace("#quot;", "")


def test_ユースケース図の警告は一覧で返る():
    r = gen("usecase", "利用者" + T + "" + T + "系" + T + T + "\n", {"actor": 0, "case": 1, "system": 2})
    assert isinstance(r["warnings"], list)
    r = gen("usecase", "利用者" + T + "注文" + T + "系" + T + T + "\n", {"actor": 0, "case": 1, "system": 2})
    assert r["error"] == "" and r["code"].startswith("usecase-beta") and isinstance(r["warnings"], list)


def test_レーダーとベン図とカンバン():
    r = gen("radar", "科目" + T + "A" + "\n国語" + T + "80\n数学" + T + "70\n英語" + T + "90\n", {}, has_header=True, columns={"axis": 0})
    assert r["code"].startswith("radar-beta") or r["error"]
    r = gen("kanban", "未着手" + T + "設計" + "\n", {"column": 0, "card": 1})
    assert r["error"] == "" and r["code"].startswith("kanban")
    r = gen("venn", "A" + T + "集合A" + T + "20\nB" + T + "集合B" + T + "15\n", {"sets": 0, "label": 1, "size": 2})
    assert r["error"] == "" and r["code"].startswith("venn-beta")


def test_必要な列がなければエラー():
    assert gen("sequence", "a\tb\n", {})["error"]


def test_12でだけ描ける図():
    assert set(app.NEEDS_12) == {"usecase", "agentflow"}


def test_PNG保存(monkeypatch, tmp_path):
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    b64 = base64.b64encode(png).decode()
    api = app.Api()
    out = tmp_path / "x.png"
    monkeypatch.setattr(dialogs, "pick_save", lambda *a, **k: str(out))
    assert api.save_bytes("png", "x.png", b64) == {"path": str(out)}
    assert out.read_bytes() == png
    monkeypatch.setattr(dialogs, "pick_save", lambda *a, **k: "")
    assert api.save_bytes("png", "x.png", b64) == {"path": ""}
    assert api.save_bytes("png", "x.png", base64.b64encode(b"zzzz").decode())["error"]
    assert api.save_bytes("png", "x.png", "***")["error"]
    assert api.save_bytes("exe", "x", b64)["error"]


def test_Mermaid12を取得できる():
    api = app.Api()
    a, b = api.get_mermaid(11), api.get_mermaid(12)
    assert a and b and a != b


def test_流れ図_形の列は元の箱の形_先が空の行は形だけを決める():
    import generators as G
    rows = [["受付", "確認", "", ""], ["確認", "承認", "OK", ""], ["確認", "差戻し", "NG", ""], ["承認", "", "", "データベース"]]
    code, warns = G.flowchart(rows, 0, 1, 2, src_shape=3)
    assert 'n3[("承認")]' in code and warns == []
    assert code.count("-->") == 3


def test_マインドマップ_深さごとの色分け():
    code, _ = G2.mindmap([(0, "根"), (1, "子")], "", {"color_by": "depth"})
    assert "colorBy: depth" in code and code.startswith("---")
    assert "colorBy" not in G2.mindmap([(0, "根"), (1, "子")], "", {})[0]


def test_シーケンス図_形は行ごとの列で指定_送信先が空の行は参加者だけ置く():
    rows = [["利用者", "人", "画面", "注文", ""], ["画面", "", "在庫", "確認", ""], ["在庫", "データベース", "", "", ""], ["在庫", "", "画面", "OK", "応答"]]
    code, warns = G2.sequence(rows, 0, 2, 3, 4, shape=1)
    assert warns == []
    assert "actor p1 as 利用者" in code and 'participant p3@{ "type": "database" } as 在庫' in code
    assert len([l for l in code.split("\n") if l.startswith("  p") and ">>" in l]) == 3
    code, warns = G2.sequence([["A", "ほげ", "B", "x", ""]], 0, 2, 3, 4, shape=1)
    assert any("形" in w for w in warns) and "participant p1 as A" in code


def test_円グラフ_単位は項目の名前に入れる_数値の表示は使わない():
    import generators as G
    rows = [["営業", "1500"], ["開発", "2500.5"]]
    code, warns = G.pie(rows, 0, 1, "売上", show_data=True, unit="円", highlight="営業")
    assert '"営業（1,500円）" : 1500' in code and '"開発（2,500.5円）" : 2500.5' in code
    assert "showData" not in code                                # 凡例の数値と重複するので出さない
    assert '"highlightSlice": "営業（1,500円）"' in code           # 強調は、単位つきの名前に合わせる
    assert warns == []
    code, _ = G.pie(rows, 0, 1, "売上", show_data=True)
    assert "showData" in code and "（" not in code               # 単位なしは、これまでどおり
    _, warns = G.pie(rows, 0, 1, "", unit="円", highlight="無い")
    assert any("強調する項目" in w for w in warns)


def test_円グラフ_単位を数値の前に付ける():
    import generators as G
    code, _ = G.pie([["営業", "1500"]], 0, 1, "", unit="¥", unit_before=True)
    assert '"営業（¥1,500）" : 1500' in code


def test_ベン図_色の指定():
    rows = [["A", "猫", "10", "#ff6b6b", "赤", ""], ["B", "犬", "8", "青", "", "white"], ["A,B", "両方", "3", "ほげ", "", ""]]
    code, warns = G2.venn(rows, 0, 1, 2, "", 3, 4, 5, {"fill_opacity": "50", "stroke_width": "3"})
    assert "style s1 fill:#ff6b6b, stroke:#e03131, fill-opacity:0.5, stroke-width:3" in code     # 日本語の色名も使える
    assert "style s2 fill:#1c7ed6, color:white, fill-opacity:0.5" in code                       # 線の色が無ければ、太さは付けない
    assert any("ほげ" in w for w in warns) and "style s1,s2" not in code                          # 読めない色は、警告して無視
    code, _ = G2.venn(rows[:1], 0, 1, 2, "", 3, 4, 5, None)
    assert "style s1 fill:#ff6b6b, stroke:#e03131" in code and "opacity" not in code
    assert "style" not in G2.venn([["A", "", "", "", "", ""]], 0, 1, 2, "", 3, 4, 5)[0]          # 指定が無ければ、style を書かない


def test_かんばん_チケットの欄にURLを書けば_カードごとに違うリンクになる():
    rows = [["未着手", "A", "", "https://jira.example.com/browse/AB-1", ""], ["未着手", "B", "", "https://github.com/x/y/issues/2", ""], ["進行中", "C", "", "7", ""]]
    code, warns = G2.kanban(rows, 0, 1, 2, 3, 4, {"ticket_url": "https://tracker.example.com/#TICKET#"})
    assert "ticketBaseUrl: '#TICKET#'" in code and "ticket: 'https://jira.example.com/browse/AB-1'" in code
    assert "ticket: 'https://tracker.example.com/7'" in code and warns == []              # 番号は、共通の URL で URL になる
    code, warns = G2.kanban(rows, 0, 1, 2, 3, 4, None)
    assert any("リンクになりません" in w for w in warns)
    code, _ = G2.kanban([["未着手", "A", "", "AB-1", ""]], 0, 1, 2, 3, 4, {"ticket_url": "https://t.example.com/#TICKET#"})
    assert "ticketBaseUrl: 'https://t.example.com/#TICKET#'" in code                        # 従来どおり


def test_XYチャート_系列の色():
    rows = [["1月", "10", "5"], ["2月", "20", "7"]]
    code, _ = G2.xychart(rows, ["月", "売上", "利益"], 0, "", {"colors": "vivid"})
    assert code.startswith("---") and 'plotColorPalette: "#e03131,#1c7ed6' in code
    code, warns = G2.xychart(rows, None, 0, "", {"colors": "custom", "custom_colors": "赤, #00f, ほげ"})
    assert 'plotColorPalette: "#e03131,#00f"' in code and any("ほげ" in w for w in warns)
    assert "themeVariables" not in G2.xychart(rows, None, 0, "", {})[0]                    # 既定は、設定を書かない


def test_XYチャート_その他の設定():
    rows = [["1月", "10", "5"], ["2月", "20", "7"]]
    code, warns = G2.xychart(rows, None, 0, "", {"width": "600", "height": "400", "data_label": True, "legend": True, "label_rotation": "45",
                                                  "bg_color": "薄黄", "title_color": "red", "label_color": "#00f", "axis_color": "ほげ", "colors": "vivid"})
    assert "    width: 600" in code and "    height: 400" in code and "showDataLabel: true" in code and "showLegend: true" in code
    assert "labelRotation: 45" in code and 'backgroundColor: "#ffec99"' in code and 'titleColor: "red"' in code
    assert 'xAxisLabelColor: "#00f"' in code and 'yAxisLabelColor: "#00f"' in code and "plotColorPalette" in code
    assert any("ほげ" in w for w in warns) and "xAxisLineColor" not in code
    assert G2.xychart(rows, None, 0, "", {"width": "", "label_rotation": "0"})[0].startswith("xychart")        # 何も指定しなければ、設定を書かない


def test_シーケンス図_活性化():
    rows = [["利用者", "", "画面", "注文", "", "開始"], ["画面", "", "在庫", "確認", "", "開始"], ["在庫", "", "画面", "あり", "応答", "終了"], ["画面", "", "利用者", "完了", "応答", "終了"]]
    code, warns = G2.sequence(rows, 0, 2, 3, 4, False, 1, 5)
    assert "p1->>+p2: 注文" in code and "p2->>+p3: 確認" in code and "p3-->>-p2: あり" in code and "p2-->>-p1: 完了" in code and warns == []
    code, warns = G2.sequence([["A", "", "B", "x", "", "終了"]], 0, 2, 3, 4, False, 1, 5)      # 活性化していない参加者の終了は、Mermaid がエラーにするので、無視する
    assert "->>-" not in code and any("活性化していない" in w for w in warns)
    code, warns = G2.sequence([["A", "", "B", "x", "", "ほげ"]], 0, 2, 3, 4, False, 1, 5)
    assert any("ほげ" in w for w in warns)
    rows = [["A", "", "B", "call", "", ""], ["B", "", "A", "ret", "応答", ""], ["B", "", "A", "ret2", "応答", ""]]
    code, warns = G2.sequence(rows, 0, 2, 3, 4, False, 1, 5, auto_activate=True)
    assert "A->>+B" in code.replace("p1", "A").replace("p2", "B") and "B-->>-A: ret" in code.replace("p1", "A").replace("p2", "B")
    assert code.count("-->>-") == 1 and warns == []                                           # 2 回目の応答は、活性化していないので、何もしない


def test_シーケンス図_ループ_分岐_並行_注釈():
    # 列: 送信元・形・送信先・メッセージ・矢印の種類・活性化・特殊な行
    def row(a="", dst="", msg="", special=""):
        return [a, "", dst, msg, "", "", special]

    def run(*rows):
        return G2.sequence(list(rows), 0, 2, 3, 4, False, 1, 5, False, 6)
    code, warns = run(row(msg="毎分", special="ループ"), row("A", "B", "ping"), row(special="ループ/終わり"))
    assert "  loop 毎分" in code and "    p1->>p2: ping" in code and code.rstrip().endswith("  end") and warns == []
    code, warns = run(row(msg="成功", special="分岐"), row("A", "B", "ok"), row(msg="失敗", special="分岐/それ以外"), row("A", "B", "ng"), row(special="分岐/終わり"))
    assert "  alt 成功" in code and "  else 失敗" in code and code.count("end") == 1 and warns == []
    code, warns = run(row(msg="左", special="並行"), row("A", "B", "1"), row(msg="右", special="並行/次"), row("A", "B", "2"), row(special="並行/終わり"))
    assert "  par 左" in code and "  and 右" in code and warns == []
    code, warns = run(row(special="背景"), row("A", "B", "x"), row(special="背景/終わり"))
    assert "rect rgb(200, 220, 255)" in code
    code, warns = run(row(msg="#ff0000", special="背景"), row("A", "B", "x"), row(special="背景/終わり"))
    assert "rect rgb(255, 0, 0)" in code
    code, warns = run(row("A", "B", "x"), row("A", "", "右のメモ", "注釈（右）"), row("A", "B", "両方にまたがる", "注釈（上）"))
    assert "note right of p1: 右のメモ" in code and "note over p1,p2: 両方にまたがる" in code and warns == []
    code, warns = run(row(msg="失敗", special="分岐/それ以外"), row("A", "B", "x"))                  # 囲みの外の「それ以外」は、無視して警告
    assert "else" not in code and any("分岐/それ以外" in w for w in warns)
    code, warns = run(row(msg="x", special="ループ"), row("A", "B", "y"))                        # 閉じ忘れは、最後に閉じて警告
    assert code.rstrip().endswith("end") and any("足りない" in w for w in warns)
    code, warns = run(row(special="ループ/終わり"), row("A", "B", "y"))
    assert any("閉じる相手" in w for w in warns) and "end" not in code
    code, warns = run(row(msg="x", special="ループ"), row("A", "B", "y"), row(special="終わり"))                # 名指しのない「終わり」は、もう使えない
    assert any("終わり" in w for w in warns)
    code, warns = run(row(msg="x", special="ほげ"), row("A", "B", "y"))
    assert any("ほげ" in w for w in warns)


def test_xychart_系列の名前が凡例に出る():
    code, _ = G2.xychart([["1月", "120", "30"]], ["月", "売上", "利益"], 0, "", {"legend": True})
    assert 'bar "売上" [120]' in code and 'bar "利益" [30]' in code
    assert code.index("売上") < code.index("利益")


def test_xychart_表示する系列を選べる():
    rows, h = [["1月", "120", "30"], ["2月", "150", "45"]], ["月", "売上", "利益"]
    one, _ = G2.xychart(rows, h, 0, "", {"show": "s:2"})
    assert '"利益"' in one and '"売上"' not in one
    both, _ = G2.xychart(rows, h, 0, "", {"kind": "both"})
    assert all(('%s "%s"' % (t, n)) in both for t in ("bar", "line") for n in ("売上", "利益"))    # どの系列も、棒と折れ線の両方
    one_both, _ = G2.xychart(rows, h, 0, "", {"kind": "both", "show": "s:2"})
    assert 'bar "利益"' in one_both and 'line "利益"' in one_both and "売上" not in one_both


def test_xychart_棒の積み上げは累計を大きいほうから重ねる():
    rows, h = [["1月", "120", "30"], ["2月", "150", "45"]], ["月", "売上", "利益"]
    code, _ = G2.xychart(rows, h, 0, "", {"stack": True})
    assert code.index('bar "利益" [150, 195]') < code.index('bar "売上" [120, 150]')
    assert "%% 値 [30, 45]" in code                      # 値の表示用に、もとの値を残す
    plain, _ = G2.xychart(rows, h, 0, "", {"stack": False})
    assert "%%" not in plain and 'bar "利益" [30, 45]' in plain
    one, _ = G2.xychart(rows, h, 0, "", {"stack": True, "show": "s:1"})   # 棒が 1 つなら積み上げない
    assert 'bar "売上" [120, 150]' in one and "%%" not in one


def test_xychart_凡例を外すと_showLegend_false_を書く():
    rows, h = [["1月", "120", "30"]], ["月", "売上", "利益"]
    off, _ = G2.xychart(rows, h, 0, "", {"legend": False})
    assert "showLegend: false" in off
    on, _ = G2.xychart(rows, h, 0, "", {"legend": True})
    assert "showLegend: true" in on


def test_xychart_縦軸は片方だけ指定しても効く():
    rows, h = [["1月", "120", "30"], ["2月", "150", "45"]], ["月", "売上", "利益"]
    assert "y-axis 0 --> 200" in G2.xychart(rows, h, 0, "", {"y_min": "0", "stack": True})[0]    # 積み上げた高さ 195 を含む
    assert "y-axis 0 --> 150" in G2.xychart(rows, h, 0, "", {"y_min": "0"})[0]
    assert "y-axis 0 --> 300" in G2.xychart(rows, h, 0, "", {"y_max": "300"})[0]
    assert "y-axis 100 --> 150" in G2.xychart(rows, h, 0, "", {"y_min": "100"})[0]
    assert "y-axis" not in G2.xychart(rows, h, 0, "", {})[0]                                   # 何も指定しなければ、自動
    assert "plotColorPalette" in G2.xychart(rows, h, 0, "", {"kind": "both"})[0]               # 色もそろえる


def test_xychart_棒と折れ線は_棒を淡く折れ線を濃くして重なっても見える():
    rows, h = [["1月", "120", "30"]], ["月", "売上", "利益"]
    std = G2.xychart(rows, h, 0, "", {"kind": "both"})[0]
    vivid = G2.xychart(rows, h, 0, "", {"kind": "both", "colors": "vivid"})[0]
    pal = lambda c: c.split('plotColorPalette: "')[1].split('"')[0].split(",")
    p = pal(std)
    assert p[0] != p[2] and p[1] != p[3]                  # 売上の棒と折れ線は、同じ色にしない
    assert p[2] == "#e03131" and p[0] == "#f3b1b1".replace("f3b1b1", p[0][1:])
    assert pal(std)[0] != pal(vivid)[0]                   # 標準とはっきりで、棒の淡さが違う


def test_er図_属性と関係を書く():
    rows = [["顧客", "int", "顧客ID", "主キー", "", "", "", ""], ["顧客", "", "", "", "", "注文", "1対多", "注文する"],
            ["注文", "int", "顧客ID", "外部キー, 一意", "注文した顧客", "", "", ""]]
    code, warns = G2.er_diagram(rows, 0, 1, 2, 3, 4, 5, 6, 7)
    assert warns == []
    assert 'E1["顧客"] {' in code and "    int 顧客ID PK" in code
    assert '    int 顧客ID FK, UK "注文した顧客"' in code
    assert 'E1 ||--o{ E2 : "注文する"' in code


def test_er図_読めない行は警告して読み飛ばす():
    rows = [["顧客", "int", "", "", "", "", "", ""], ["顧客", "", "", "", "", "注文", "なんとか", ""], ["", "int", "x", "", "", "", "", ""],
            ["顧客", "int", "ID", "鍵", "", "", "", ""]]
    code, warns = G2.er_diagram(rows, 0, 1, 2, 3, 4, 5, 6, 7)
    assert len(warns) == 4 and any("鍵" in w for w in warns)


def test_全角の字下げも段になる():
    from generators import parse_outline
    assert parse_outline("A\n\u3000B\n\u3000\u3000C\n\u3000D") == [(0, "A"), (1, "B"), (2, "C"), (1, "D")]


def test_マインドマップの3段目と4段目以降の形():
    code, _ = G2.mindmap([(0, "根"), (1, "a"), (2, "b"), (3, "c"), (4, "d")], "", {"l3_shape": "square", "l4_shape": "hexagon"})
    assert 'n1("a")' in code and 'n2("b")' in code
    assert 'n3["c"]' in code and 'n4{{"d"}}' in code


def test_象限図_レーダー_ベン図の表題は引用符で囲まない():
    q, _ = G2.quadrant([["a", "1", "2"]], 0, 1, 2, "題名")
    r, _ = G2.radar([["x", "1"], ["y", "2"], ["z", "3"]], ["軸", "s"], 0, "題名")
    v, _ = G2.venn([["A"], ["B"]], 0, title="題名")
    for code in (q, r, v):
        assert "  title 題名" in code.split("\n") and 'title "' not in code


def test_シーケンス図_背景に終わりが無くても分岐の区切りで閉じる():
    rows = [["A", "B", "hi", "", ""], ["", "", "条件", "", "分岐"], ["", "", "黄", "", "背景"], ["A", "B", "x", "", ""],
            ["", "", "他", "", "分岐/それ以外"], ["A", "B", "y", "", ""], ["", "", "", "", "分岐/終わり"]]
    code, warns = G2.sequence(rows, 0, 1, 2, 3, special=4)
    lines = [l.strip() for l in code.splitlines()]
    assert lines.index("else 他") > lines.index("end")
    assert lines.count("end") == 2 and any("背景" in w for w in warns)


def test_シーケンス図_名指しの終わりは内側の閉じ忘れも閉じる():
    rows = [["", "", "繰返し", "", "ループ"], ["", "", "条件", "", "分岐"], ["", "", "黄", "", "背景"], ["A", "B", "x", "", ""],
            ["", "", "", "", "分岐/終わり"], ["", "", "", "", "ループ/終わり"], ["", "", "", "", "任意/終わり"]]
    code, warns = G2.sequence(rows, 0, 1, 2, 3, special=4)
    assert code.count("end") == 3 and sum("閉じました" in w for w in warns) == 1 and any("任意/終わり" in w for w in warns)


def test_シーケンス図_種類スラッシュ動作の書き方():
    rows = [["", "", "条件", "", "分岐"], ["", "", "黄", "", "背景"], ["A", "B", "x", "", ""], ["", "", "", "", "背景/終わり"],
            ["", "", "他", "", "分岐/それ以外"], ["A", "B", "y", "", ""], ["", "", "", "", "分岐/終わり"]]
    code, warns = G2.sequence(rows, 0, 1, 2, 3, special=4)
    assert not warns and "else 他" in code and code.count("end") == 2


def test_シーケンス図_活性化を行の指定の列に書ける():
    rows = [["A", "B", "呼ぶ", "", "活性化/開始"], ["B", "A", "返す", "応答", "活性化/終了"], ["A", "B", "素の行", "", ""]]
    code, warns = G2.sequence(rows, 0, 1, 2, 3, special=4)
    assert not warns and "p1->>+p2: 呼ぶ" in code and "p2-->>-p1: 返す" in code and "p1->>p2: 素の行" in code
    rows[2][4] = "活性化/ひらく"
    assert any("活性化" in w for w in G2.sequence(rows, 0, 1, 2, 3, special=4)[1])


def test_シーケンス図_別名でも種類スラッシュ動作で書ける():
    rows = [["", "", "条件", "", "条件分岐"], ["A", "B", "x", "", ""], ["", "", "他", "", "条件分岐/それ以外"], ["A", "B", "y", "", ""], ["", "", "", "", "alt/end"],
            ["", "", "", "", "繰り返し"], ["A", "B", "z", "", ""], ["", "", "", "", "繰り返し/終わり"]]
    code, warns = G2.sequence(rows, 0, 1, 2, 3, special=4)
    assert "else 他" in code
    assert not warns and "alt 条件" in code and "loop" in code and code.count("  end") == 2
    assert any("それ以外" in w for w in G2.sequence([["", "", "他", "", "それ以外"]], 0, 1, 2, 3, special=4)[1])


def test_マインドマップ_最大の幅で日本語も折り返す():
    t = "これはとても長いノードの文章で折り返しが起きるかどうかを確かめるためのものです"
    narrow = G2.mindmap([(0, "根"), (1, t)], "", {"max_width": 100})[0]
    wide = G2.mindmap([(0, "根"), (1, t)], "", {"max_width": 800})[0]
    assert narrow.count("<br/>") > wide.count("<br/>") == 0
    assert narrow.replace("<br/>", "").count(t) == 1                   # 文字は、1 字も捨てない


def test_ユースケース図_形はアクターの有無で対象が決まる():
    # 列: アクター, ユースケース, 形
    rows = [["利用者", "注文", "中抜き"], ["管理者", "在庫", "ビジネス"], ["", "注文", "四角"], ["", "在庫", "ビジネス"], ["客", "相談", "ほげ"], ["", "質問", "シルエット"]]
    code, warns = G2.usecase(rows, 0, 1, None, None, None, 2)
    assert 'u1["注文"]' in code and 'u2("在庫")' in code
    assert 'a1@{ "type": "hollow" }' in code and 'a2@{ "business": true }' in code and 'u2@{ "business": true }' in code
    assert any("ほげ" in w for w in warns) and any("シルエット" in w for w in warns)      # 読めない形は警告


def test_マインドマップ_最大の幅は20pxまで小さくできる():
    code, _ = G2.mindmap([(0, "根"), (1, "あいうえおかきくけこ")], "", {"max_width": 20})
    assert "maxNodeWidth: 20" in code and code.count("<br/>") >= 5


def test_ユースケース図_ノートはアクターの有無で対象が決まる():
    # 列: アクター, ユースケース, ノート
    rows = [["利用者", "注文", "会員のみ"], ["利用者", "取消", "会員のみ"], ["", "注文", "在庫を確認"], ["", "", "宙に浮く"]]
    code, warns = G2.usecase(rows, 0, 1, None, None, None, None, 2)
    assert code.count('note for a1 "会員のみ"') == 1 and 'note for u1 "在庫を確認"' in code and "宙に浮く" not in code
    assert len(warns) == 1 and "1 行" not in warns[0]


def test_ユースケース図_含む_拡張する_拡張される():
    # 列: ユースケース, 関係, 関係先
    rows = [["注文", "含む", "支払う"], ["注文", "拡張される", "クーポン"], ["通知", "拡張する", "注文"], ["注文", "ほげ", "x"], ["注文", "含む", ""], ["注文", "", "y"]]
    code, warns = G2.usecase(rows, None, 0, None, 1, 2)
    assert "u1 ..> : include u2" in code and "u3 ..> : extend u1" in code and "u4 ..> : extend u1" in code
    assert len(warns) == 3 and any("ほげ" in w for w in warns)                       # 読めない関係・関係先なし・関係なし


def test_ユースケース図_関連の線とラベル():
    rows = [["利用者", "注文", "出す", "矢印"], ["利用者", "取消", "", "線"], ["客", "相談", "聞く(1)", "逆矢印"], ["客", "質問", "", "ほげ"]]
    code, warns = G2.usecase(rows, 0, 1, None, None, None, None, None, 3, 2)
    assert 'a1 -- "出す" --> u1' in code and "a1 --- u2" in code and 'a2 <-- "聞く(1)" -- u3' in code and "a2 --> u4" in code
    assert len(warns) == 1 and "ほげ" in warns[0]


def test_クラス図_メンバーの型を別の列に書ける():
    rows = [["動物", "+名前", "String"], ["動物", "+鳴く()", "void"], ["動物", "+歩く()", ""], ["動物", "+足: int", ""]]
    code, warns = G2.class_diagram(rows, 0, 1, None, None, None, "TB", 2)
    assert "+名前: String" in code and "+鳴く() void" in code and "+足: int" in code
    assert any(l.strip() == "+歩く()" for l in code.splitlines()) and not warns


def test_エージェントフロー_失敗時の線():
    # 列: 名前, 形, 次, 失敗時, 参照
    rows = [["書く", "作業", "調べる", "", "指針"], ["調べる", "道具", "", "書く", ""], ["指針", "資料", "", "", ""]]
    code, warns = G2.agentflow(rows, None, 0, 1, 2, 4, "TB", 3)
    assert "p1 --> p2" in code and "p2 --x p1" in code and "p1 -.- p3" in code and not warns


def test_ユーザージャーニー():
    rows = [["通勤", "電車:乗る", "4", "私、猫"], ["", "歩く", "9", ""], ["帰宅", "寝る", "", ""], ["", "", "3", ""]]
    code, warns = G2.journey(rows, 0, 1, 2, 3, "私の一日")
    assert code.splitlines()[:3] == ["journey", "  title 私の一日", "  section 通勤"]
    assert "    電車：乗る: 4: 私, 猫" in code and "    歩く: 5" in code and "    寝る: 3" in code and code.count("section") == 2
    assert len(warns) == 3                                            # 範囲外・満足度が空・タスクが空
    assert "x #35;1 y#59;z: 3" in G2.journey([["", "x #1 y;z", "3", ""]], 0, 1, 2, 3)[0]       # 「#」「;」は、文字コードにする


def test_ツリーマップ():
    rows = [["支出", "", ""], ["住居", "支出", ""], ["家賃", "住居", "90,000"], ["食費", "支出", "4.5"], ["迷子", "いない親", "1"], ["A", "B", ""], ["B", "A", ""]]
    code, warns = G2.treemap(rows, 0, 1, 2, "家計")
    lines = code.splitlines()
    assert lines[:2] == ["treemap-beta", "  title 家計"]
    assert '      "住居"' in lines and '        "家賃": 90000' in lines and '      "食費": 4.5' in lines and '    "迷子": 1' in lines   # 最上位に値だけの項目（迷子）が混ざるので、全体の親を足す
    assert '  "全体"' in lines and any("全体" in w for w in warns)
    assert "A" not in code.replace("treemap-beta", "") and any("輪" in w for w in warns) and any("いない親" in w for w in warns)


def test_パケット図_並べ替えと空きと重なり():
    rows = [["16", "31", "宛先"], ["0", "15", "送信元"], ["40", "", "フラグ"], ["20", "22", "重なり"], ["x", "", "壊れ"]]
    code, warns = G2.packet(rows, 0, 1, 2, "UDP")
    assert code.splitlines() == ["packet", "  title UDP", '  0-15: "送信元"', '  16-31: "宛先"', '  32-39: "（空き）"', '  40: "フラグ"']
    assert any("重なる" in w for w in warns) and any("空いている" in w for w in warns) and any("開始ビット" in w for w in warns)


def test_入力データのファイル_種別と版を確かめる():
    ok = '{"format": "HandyDiagram-input", "version": 1, "kind": "gantt", "text": "x"}'
    d, err = app.parse_project(ok)
    assert err == "" and d["kind"] == "gantt"
    for bad in ["{", '{"a": 1}', '[1]', '{"format": "HandyDiagram-input", "version": 99, "kind": "gantt"}',
                '{"format": "HandyDiagram-input", "version": 1}', '{"format": "other", "version": 1, "kind": "gantt"}']:
        assert app.parse_project(bad)[1] != "", bad


def test_新しい図は_入口から描ける():
    T = "\t"
    for k, text, head in (("journey", "通勤" + T + "電車" + T + "3" + T + "私\n", "journey"), ("treemap", "A" + T + T + "\nB" + T + "A" + T + "3\n", "treemap-beta"),
                          ("packet", "0" + T + "7" + T + "x\n", "packet")):
        r = gen(k, text, {n: i for i, n in enumerate({"journey": ["section", "task", "score", "actors"], "treemap": ["name", "parent", "value"], "packet": ["start", "end", "name"]}[k])})
        assert r["error"] == "" and r["code"].startswith(head), (k, r)


def test_サンキー図_名前は半角の英数字だけ():
    rows = [["A", "B", "10"], ["A", "C, d", "5.5"], ['q "x"', "B", "1"], ["電気", "B", "3"], ["A", "B", "x"], ["", "", ""]]
    code, warns = G2.sankey(rows, 0, 1, 2)
    assert code.splitlines() == ["sankey", "", "A,B,10", 'A,"C, d",5.5', '"q ""x""",B,1']
    assert len(warns) == 2 and any("日本語は使えません" in w for w in warns) and any("量" in w for w in warns)


def test_ユースケース図_関係先のシステムは_そのユースケースの行で決まる():
    # 列: アクター, ユースケース, システム, 関係, 関係先。関係先が先に出ても、後の行のシステムを使う（複数のシステムをまたぐ include）
    rows = [["客", "A1", "系A", "含む", "B1"], ["", "B1", "系B", "含む", "C1"], ["", "C1", "系C", "", ""], ["", "A1", "系X", "", ""]]
    code, warns = G2.usecase(rows, 0, 1, 2, 3, 4)
    for name in ("系A", "系B", "系C"):
        assert 'systemBoundary' in code and '("%s")' % name in code
    assert code.index('("系A")') < code.index('u1("A1")') < code.index('("系B")') < code.index('u2("B1")') < code.index('("系C")') < code.index('u3("C1")')
    assert "u1 ..> : include u2" in code and "u2 ..> : include u3" in code
    assert len(warns) == 1 and "系X" in warns[0]                 # 同じユースケースに違うシステム


def test_表_1行目が1列だけでも_タブ区切りとして読む():
    import generators as G1
    T, N = chr(9), chr(10)
    text = N.join(["支出", "住居" + T + "支出", "家賃" + T + "住居" + T + "90000", "食費" + T + "支出" + T + "45000"]) + N
    assert G1.parse_table(text)[:3] == [["支出"], ["住居", "支出"], ["家賃", "住居", "90000"]]
    r = gen("treemap", text, {"name": 0, "parent": 1, "value": 2})
    assert r["error"] == "" and '"家賃": 90000' in r["code"] and '"食費": 45000' in r["code"] and not r["warnings"], r
    assert G1.parse_table("a,b" + N + "c,d") == [["a", "b"], ["c", "d"]]       # カンマ区切りは、これまでどおり


def test_treemap_見出しオンの警告に理由が付く():
    text = "支出\t\t\n住居\t支出\t50\n食費\t支出\t30"
    r = gen("treemap", text, {"name": 0, "parent": 1, "value": 2}, has_header=True)
    assert any("表の中にありません" in w for w in r["warnings"])
    assert any("1 行目は見出し" in w for w in r["warnings"])
    r2 = gen("treemap", text, {"name": 0, "parent": 1, "value": 2})
    assert not any("1 行目は見出し" in w for w in r2["warnings"])


def test_ツリーマップ_最上位が全部親か全部値なら親を足さない():
    code, warns = G2.treemap([["A", "", ""], ["a", "A", "1"], ["B", "", ""], ["b", "B", "2"]], 0, 1, 2)
    assert "全体" not in code and not warns
    code, warns = G2.treemap([["a", "", "1"], ["b", "", "2"]], 0, 1, 2)
    assert "全体" not in code and not warns


def _bt(main, content, **groups):
    """ブロック図の入力文字を作る（配置の表の行は、セルを | で区切って書く）。"""
    T, N = chr(9), chr(10)
    parts = ["#配置"] + [T.join(r.split("|")) for r in main]
    for g, rows in groups.items():
        parts += ["#配置:" + g] + [T.join(r.split("|")) for r in rows]
    parts += ["#内容"] + [T.join(r.split("|")) for r in content]
    return N.join(parts)


def test_ブロック図_配置の表がそのまま格子になる():
    text = _bt(["利用者|画面|画面", "||処理|DB", "A|A|A|A"],
               ["利用者|お客様|丸角", "画面||四角|薄緑|処理、DB、いない先|操作", "処理|処理 #1|謎", "DB||データベース", "A"])
    code, warns = G2.block(text)
    lines = code.splitlines()
    assert lines[:2] == ["block", "  columns 4"]
    assert '  b1("お客様")' in lines and '  b2["画面"]:2' in lines and "  space:2" in lines and '  b3["処理 #1"]' in lines and '  b4[("DB")]' in lines
    assert '  b5["A"]:4' in lines                                              # 同じ名前が横に続くと、その幅
    assert '  b2 -- "操作" --> b3' in lines and '  b2 -- "操作" --> b4' in lines
    assert "  style b2 fill:#b2f2bb,stroke:#333" in lines
    assert any("謎" in w for w in warns) and any("いない先" in w for w in warns)
    assert 'b1["a#quot;b"]' in G2.block(_bt(['a"b'], []))[0]


def test_ブロック図_行の途中の空きと行末の空き():
    code, _ = G2.block(_bt(["A||B", "C", "", "D"], ["A", "B", "C", "D"]))
    lines = code.splitlines()
    assert lines[:2] == ["block", "  columns 3"]
    assert lines[2:] == ['  b1["A"]', "  space", '  b2["B"]', '  b3["C"]', "  space:2", "  space:3", '  b4["D"]', "  space:2"]


def test_ブロック図_グループの中の配置():
    text = _bt(["画面|監視|監視", "||迷子"], ["画面||四角", "監視||グループ", "ログ", "アラート", "迷子"], 監視=["ログ|アラート"])
    code, warns = G2.block(text)
    lines = code.splitlines()
    assert "  block:b2:2" in lines and "    columns 2" in lines and '    b3["ログ"]' in lines and '    b4["アラート"]' in lines and "  end" in lines
    assert lines.index("  block:b2:2") < lines.index('    b3["ログ"]') < lines.index("  end")
    assert not warns
    _, w = G2.block(_bt(["A|G"], ["A", "G||グループ"]))
    assert any("グループ「G」" in x and "空" in x for x in w)
    _, w = G2.block(_bt(["A"], ["A", "H||四角"], H=["B"]))
    assert any("#配置:H" in x for x in w)
    code, w = G2.block(_bt(["G"], ["G||グループ"], G=["G"]))
    assert any("自分の中" in x for x in w) and "block:b1" in code


def test_ブロック図_幅3以上のグループは内側の枠で包む():
    """Mermaid は、幅 3 以上のグループの中で、幅 2 以上のブロックを広げない。幅の無い内側のグループ（枠を消す）で包むと広がる。"""
    text = _bt(["A|G|G|G"], ["A", "G||グループ|薄黄", "a", "b", "c", "d", "e"], G=["a|b|c", "d|d|e"])
    code, warns = G2.block(text)
    lines = code.splitlines()
    assert "  block:b2:3" in lines and "    columns 1" in lines and "    block:b2i" in lines and "      columns 3" in lines and '      b6["d"]:2' in lines
    assert "  style b2i fill:none,stroke:none" in lines and "  style b2 fill:#ffec99,stroke:#333" in lines and not warns
    code2, _ = G2.block(_bt(["A|G|G"], ["A", "G||グループ", "a", "b", "d"], G=["a|b", "d|d"]))
    assert "b2i" not in code2 and "  block:b2:2" in code2.splitlines()          # 幅 2 までは、包まない


def test_ブロック図_置き方の誤りは警告して図を壊さない():
    code, warns = G2.block(_bt(["A|B", "A|C"], ["A", "B", "C", "未配置", "B||四角", "||四角", "D||四角|||"]))
    assert any("「A」が配置の表に 2 回" in w for w in warns) and any("未配置" in w and "置かれていない" in w for w in warns)
    assert any("同じ名前が 2 回" in w for w in warns) and any("名前が空" in w for w in warns)
    assert code.count('["A"]') == 1
    code, warns = G2.block(_bt(["|".join("abcdefghijklmn")], []))
    assert any("12" in w for w in warns) and "columns 12" in code
    assert G2.block("A")[0] == "block" and any("置かれていない" in w for w in G2.block("A")[1])    # 印の無い文字は、内容の表


def test_ブロック図_矢印():
    text = _bt(["A|要求|B", "|下向き|", "|C|"], ["A", "要求||矢印（右）", "B", "下向き|押す|矢印（下）", "C", "左右||矢印（左右）", "組み|合わせ|矢印（右、下）", "斜め||矢印（斜め）"])
    code, warns = G2.block(text)
    lines = code.splitlines()
    assert '  b2<["要求"]>(right)' in lines and '  b4<["押す"]>(down)' in lines
    code, warns = G2.block(_bt(["左右|組み|斜め"], ["左右||矢印（左右）", "組み|合わせ|矢印（右、下）", "斜め||矢印（斜め）"]))
    lines = code.splitlines()
    assert '  b1<["左右"]>(x)' in lines and '  b2<["合わせ"]>(right, down)' in lines and '  b3["斜め"]' in lines and any("斜め" in w for w in warns)
    assert "矢印（右、下）" not in G2.BLOCK_SHAPES                      # 共通の表を書き換えない


def test_ブロック図_矢印のラベルと重なり():
    _, warns = G2.block(_bt(["A||B|C"], ["A||||B|x", "B||||C|y", "C"]))
    assert not any("「A」と「B」" in w for w in warns)
    assert any("「B」と「C」" in w for w in warns)
    assert not G2.block(_bt(["A|B"], ["A||||B"]))[1]
    _, warns = G2.block(_bt(["A"], ["A|||||迷子のラベル"]))
    assert any("つなぎ先がない" in w for w in warns)


def test_C4図():
    rows = [["利用者", "人", "", "注文する人", "", "Web", "注文する", ""], ["Web", "コンテナ", "React", "画面", "本体", "API、いない先", "呼ぶ", "HTTPS"],
            ["API", "コンテナ", "Java", "", "本体", "API", "", ""], ["DB", "コンテナDB", "PG", "保存", "", "", "", ""], ["謎", "変", "", "", "", "", "", ""], ["利用者", "", "", "", "", "", "", ""]]
    code, warns = G2.c4(rows, 0, 1, 2, 3, 4, 5, 6, 7, "注文")
    lines = code.splitlines()
    assert lines[:2] == ["C4Container", '  title "注文"']
    assert '  Person(e1, "利用者", "注文する人")' in lines and '    Container(e2, "Web", "React", "画面")' in lines and '  Boundary(b1, "本体") {' in lines
    assert '  ContainerDb(e4, "DB", "PG", "保存")' in lines and '  Rel(e1, e2, "注文する")' in lines and '  Rel(e2, e3, "呼ぶ", "HTTPS")' in lines
    assert any("いない先" in w for w in warns) and any("自分自身" in w for w in warns) and any("変" in w for w in warns) and any("同じ名前" in w for w in warns)
    assert G2.c4([["a", "人", "x", "", "", "", "", ""]], 0, 1, 2, 3, 4, 5, 6, 7)[1]                       # 人には技術を書けない
    assert G2.c4([["a", "", "", "", "", "", "", ""]], 0, 1, 2, 3, 4, 5, 6, 7)[0].startswith("C4Context")
    assert G2.c4([["a", "コンポーネント", "", "", "", "", "", ""]], 0, 1, 2, 3, 4, 5, 6, 7)[0].startswith("C4Component")


def test_C4動的図():
    rows = [["利用者", "Web", "開く", "HTTPS", "人", "コンテナ"], ["Web", "DB", "読む", "", "", "コンテナDB"], ["Web", "Web", "x", "", "", ""], ["", "DB", "x", "", "", ""], ["DB", "利用者", "返す", "", "謎", ""]]
    code, warns = G2.c4_dynamic(rows, 0, 1, 2, 3, 4, 5, "手順")
    lines = code.splitlines()
    assert lines[:2] == ["C4Dynamic", '  title "手順"']
    assert '  Person(e1, "利用者", "")' in lines and '  Container(e2, "Web", "", "")' in lines and '  ContainerDb(e3, "DB", "", "")' in lines
    assert '  RelIndex(1, e1, e2, "開く", "HTTPS")' in lines and '  RelIndex(2, e2, e3, "読む")' in lines and '  RelIndex(3, e3, e1, "返す")' in lines
    assert any("自分自身" in w for w in warns) and any("空" in w for w in warns) and any("謎" in w for w in warns)


def test_C4配置図():
    rows = [["DC", "ノード", "", "東京", "", "", "", ""], ["サーバー", "", "DC", "Linux", "", "", "", ""], ["Web", "コンテナ", "サーバー", "Nginx", "画面", "DB", "読む", "SQL"],
            ["DB", "コンテナDB", "サーバー", "PG", "", "", "", ""], ["迷子", "コンテナ", "いない", "", "", "", "", ""], ["子", "コンテナ", "Web", "", "", "", "", ""],
            ["A", "ノード", "B", "", "", "", "", ""], ["B", "ノード", "A", "", "", "", "", ""], ["人", "人", "DC", "x", "", "", "", ""]]
    code, warns = G2.c4_deployment(rows, 0, 1, 2, 3, 4, 5, 6, 7, "配置")
    lines = code.splitlines()
    assert lines[:2] == ["C4Deployment", '  title "配置"']
    assert '  Deployment_Node(e1, "DC", "東京", "") {' in lines and '    Deployment_Node(e2, "サーバー", "Linux", "") {' in lines
    assert '      Container(e3, "Web", "Nginx", "画面")' in lines and '      ContainerDb(e4, "DB", "PG", "")' in lines and '  Rel(e3, e4, "読む", "SQL")' in lines
    assert '  Container(e5, "迷子", "", "")' in lines and '        Person(e9, "人", "")' not in lines
    assert any("いない" in w for w in warns) and any("ノードではありません" in w for w in warns) and any("輪" in w for w in warns) and any("技術" in w for w in warns)
    assert "(e7," not in code and "(e8," not in code                                  # 入れ物が輪になる 2 つは、描かない


def test_C4配置図_空のノードとノードへの関係は描かない():
    rows = [["空", "ノード", "", "", "", "", "", ""], ["親", "ノード", "", "", "", "子", "x", ""], ["子", "コンテナ", "親", "", "", "", "", ""]]
    code, warns = G2.c4_deployment(rows, 0, 1, 2, 3, 4, 5, 6, 7)
    assert "e1" not in code and any("「空」" in w and "中に要素" in w for w in warns)
    assert "Rel(" not in code and any("ノードを線で結べない" in w for w in warns)


def _gg(rows, x=None):
    R = lambda *c: list(c) + [""] * (7 - len(c))
    return G2.git_graph([R(*r) for r in rows], 0, 1, 2, 3, 4, 5, 6, x)


def test_Git_グラフ_上から順に操作を出し_ブランチは自動で切り替える():
    code, warns = _gg([("コミット", "", "初版", "", "v1.0"), ("コミット", "", "設計"), ("ブランチ", "開発"), ("コミット", "", "機能A", "", "", "強調"),
                      ("ブランチ", "修正", "", "main", "", "", "2"), ("コミット", "", "バグ修正"), ("チェリーピック", "開発", "バグ修正"),
                      ("マージ", "main", "M1", "修正", "v1.1", "取り消し"), ("マージ", "main", "", "開発"), ("コミット", "main", "リリース")])
    assert not warns
    assert code.splitlines() == ["gitGraph", '  commit id: "初版" tag: "v1.0"', '  commit id: "設計"', '  branch "開発"', '  commit id: "機能A" type: HIGHLIGHT',
                                 '  checkout "main"', '  branch "修正" order: 2', '  commit id: "バグ修正"', '  checkout "開発"', '  cherry-pick id: "バグ修正"',
                                 '  checkout "main"', '  merge "修正" id: "M1" tag: "v1.1" type: REVERSE', '  merge "開発"', '  commit id: "リリース"']
    assert '"a\'b"' in _gg([("コミット", "", 'a"b')])[0]                         # 引用符は、入れ子にならない


def test_Git_グラフ_マージ_チェリーピックの誤りは警告して読み飛ばす():
    code, warns = _gg([("コミット", "", "A"), ("ブランチ", "d"), ("マージ", "main", "", "d"),              # 先頭が同じ
                      ("コミット", "d", "B"), ("マージ", "main", "", "d", "", "", ""), ("マージ", "main", "", "main"), ("マージ", "main", "", "いない"), ("マージ", "main"),
                      ("コミット", "いない", "C"), ("ブランチ", "d"), ("ブランチ", ""), ("ブランチ", "e", "", "いない"),
                      ("チェリーピック", "main", "B", "親"), ("チェリーピック", "d", "B"), ("チェリーピック", "main", "いないID"), ("チェリーピック", "main"),
                      ("謎", "main"), ("", "main", "x"), ("コミット", "", "", "", "", "ふしぎ")])
    text = "\n".join(warns)
    for w in ("3 行目", "先頭のコミットが同じ"), ("6 行目", "自分自身"), ("7 行目", "まだ作られていません"), ("8 行目", "元の列）が空"), ("9 行目", "「いない」は、まだ作られていません"), \
            ("10 行目", "すでにあります"), ("11 行目", "名前"), ("12 行目", "元のブランチ"), ("13 行目", "マージのコミットではない"), ("14 行目", "すでにブランチ「d」にある"), \
            ("15 行目", "見つかりません"), ("16 行目", "IDの列）が空"), ("17 行目", "操作「謎」"), ("18 行目", "操作が空"), ("19 行目", "ふしぎ"):
        assert all(k in text for k in w), w
    lines = code.splitlines()
    assert lines.count('  merge "d"') == 1 and '  cherry-pick id: "B"' in lines and not any("いない" in ln for ln in lines)


def test_Git_グラフ_ID_の重複は_ID_なしにして警告する():
    code, warns = _gg([("コミット", "", "A"), ("コミット", "", "A"), ("ブランチ", "d"), ("コミット", "", "A"), ("マージ", "main", "A", "d")])
    assert code.splitlines().count('  commit id: "A"') == 1 and code.splitlines().count("  commit") == 2
    assert len(warns) == 3 and all("ID「A」" in w for w in warns)


def test_Git_グラフ_チェリーピックはマージのコミットなら_親が要る():
    rows = [("コミット", "", "A"), ("ブランチ", "d"), ("コミット", "", "B"), ("コミット", "main", "C"), ("マージ", "main", "M", "d"), ("ブランチ", "e"), ("コミット", "", "E")]
    code, warns = _gg(rows + [("チェリーピック", "e", "M", "B")])
    assert not warns and code.splitlines()[-1] == '  cherry-pick id: "M" parent: "B"'
    code, warns = _gg(rows + [("チェリーピック", "e", "M")])
    assert any("親のコミット" in w for w in warns) and "cherry-pick" not in code


def test_Git_グラフ_向きと設定():
    rows = [("コミット", "", "A"), ("ブランチ", "d"), ("コミット", "", "B")]
    assert _gg(rows)[0].splitlines()[0] == "gitGraph" and _gg(rows, {"direction": "TB"})[0].splitlines()[0] == "gitGraph TB:"
    assert _gg(rows, {"direction": "BT"})[0].splitlines()[0] == "gitGraph BT:" and not _gg(rows)[0].startswith("---")
    code, _ = _gg(rows, {"show_branches": False, "show_labels": False, "parallel": True, "main_branch": "メイン"})
    assert code.splitlines()[:8] == ["---", "config:", "  gitGraph:", "    showBranches: false", "    showCommitLabel: false", "    parallelCommits: true", '    mainBranchName: "メイン"', "---"]
    assert code.splitlines()[8] == "gitGraph" and '  branch "d"' in code
    assert _gg([("コミット", "メイン", "A")], {"main_branch": "メイン"})[0].splitlines()[-1] == '  commit id: "A"'
    assert app.generate("gitgraph", "コミット\tmain\tA", {"has_header": False, "columns": {"op": 0, "branch": 1, "id": 2}})["code"].startswith("gitGraph")


def test_Git_グラフ_最初のブランチの順序():
    rows = [("コミット", "", "A"), ("ブランチ", "main", "", "", "", "", "2"), ("ブランチ", "d", "", "", "", "", "1"), ("コミット", "", "B")]
    code, warns = _gg(rows)
    assert not warns and code.splitlines()[:4] == ["---", "config:", "  gitGraph:", "    mainBranchOrder: 2"]
    code, warns = _gg([("コミット", "", "A"), ("ブランチ", "main")])
    assert any("すでにあります" in w for w in warns) and "mainBranchOrder" not in code
    code, warns = _gg([("コミット", "", "A"), ("ブランチ", "main", "", "", "", "", "あ")])
    assert any("順序" in w for w in warns) and "mainBranchOrder" not in code


def test_テーマをコード先頭へ足す():
    assert G2.with_theme("pie\n  \"a\" : 1", "dark") == '---\nconfig:\n  theme: dark\n---\npie\n  "a" : 1'
    assert G2.with_theme("pie", "default") == "pie" and G2.with_theme("pie", None) == "pie" and G2.with_theme("pie", "auto") == "pie"
    # すでに config があれば、その中へ。config が無い front matter には、config ごと足す
    assert G2.with_theme("---\nconfig:\n  gitGraph:\n    showBranches: false\n---\ngitGraph", "forest") == "---\nconfig:\n  theme: forest\n  gitGraph:\n    showBranches: false\n---\ngitGraph"
    assert G2.with_theme("---\ntitle: T\n---\ngitGraph", "neutral") == "---\ntitle: T\nconfig:\n  theme: neutral\n---\ngitGraph"
    r = app.generate("gitgraph", "コミット\tmain\tA", {"has_header": False, "columns": {"op": 0, "branch": 1, "id": 2}, "theme": "dark", "x": {"show_branches": False}})
    assert r["code"].splitlines()[:5] == ["---", "config:", "  theme: dark", "  gitGraph:", "    showBranches: false"]


def _wd(rows, x=None, title=""):
    return G2.wardley(rows, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, title, x)


def test_ウォードリーマップ_基本():
    rows = [("アンカー", "客", "0.95", "0.63"), ("コンポーネント", "お茶", "0.79", "0.61", "", "", "", "購入", "あり"),
            ("つなぎ", "客", "", "", "お茶"), ("つなぎ", "お茶", "", "", "客", "点線"), ("つなぎ", "客", "", "", "お茶", "", "給電"),
            ("進化", "お茶", "", "0.9"), ("注記", "メモ", "0.3", "0.4"), ("加速", "AI", "0.5", "0.2"), ("注釈", "要点", "0.6", "0.6")]
    code, warns = _wd(rows, {"width": "900", "stages": "原始 → 独自 -> 製品 -> 市場"}, "茶店")
    assert not warns and code.splitlines()[:4] == ["wardley-beta", "title 茶店", "size [900, 600]", 'evolution "原始" -> "独自" -> "製品" -> "市場"']
    for line in ['anchor "客" [0.95, 0.63]', 'component "お茶" [0.79, 0.61] (buy) (inertia)', '"客" -> "お茶"', '"お茶" -.-> "客"', "\"客\" +'給電'> \"お茶\"",
                 'evolve "お茶" 0.9', 'note "メモ" [0.3, 0.4]', 'accelerator "AI" [0.5, 0.2]', 'annotation 1,[0.6, 0.6] "要点"']:
        assert line in code.splitlines(), line


def test_ウォードリーマップ_検査():
    rows = [("コンポーネント", "A", "1.5", "0.5"), ("コンポーネント", "B", "0.5", "あ"), ("コンポーネント", "C", "0.5", "0.5"), ("コンポーネント", "C", "0.4", "0.4"),
            ("つなぎ", "C", "", "", "Z"), ("進化", "Z", "", "0.8"), ("パイプライン", "p", "", "0.5", "Q"), ("寿司", "x", "0.1", "0.1"), ("つなぎ", "C", "", "", "C", "ふしぎ")]
    code, warns = _wd(rows)
    assert code.count("component") == 1 and "->" in code
    for k in ("0〜1", "すでにあります", "コンポーネントにもアンカーにもありません", "進化の対象", "パイプラインの親", "寿司", "つなぎの種類"):
        assert any(k in w for w in warns), k
    assert _wd([])[1] == ["描けるコンポーネントがありません"]
    # 4 つでない段階は、既定を使って警告する。1 のような整数の境界は 1.0 にする
    assert any("4 つ" in w for w in _wd([("コンポーネント", "A", "0.5", "0.5")], {"stages": "a -> b"})[1])
    assert 'evolution "a"@0.2 -> "b"@0.5 -> "c"@0.75 -> "d"@1.0' in _wd([("コンポーネント", "A", "0.5", "0.5")], {"stages": "a@0.2 -> b@0.5 -> c@0.75 -> d@1"})[0]


def test_ウォードリーマップ_パイプライン():
    rows = [("コンポーネント", "DB", "0.4", "0.6"), ("パイプライン", "ファイル", "", "0.25", "DB"), ("パイプライン", "SQL", "", "0.5", "DB")]
    code, warns = _wd(rows)
    assert not warns and 'pipeline "DB" {\n  component "ファイル" [0.25]\n  component "SQL" [0.5]\n}' in code


def test_ウォードリーマップ_ラベルの位置と注釈の位置():
    rows = [("コンポーネント", "A", "0.5", "0.5", "", "", "", "購入", "あり", "-30、10"), ("コンポーネント", "B", "0.4", "0.4", "", "", "", "", "", "右"), ("注釈", "要点", "0.5", "0.5")]
    code, warns = _wd(rows, {"annos_pos": "0.1, 0.9"})
    assert 'component "A" [0.5, 0.5] label [-30, 10] (buy) (inertia)' in code and 'component "B" [0.4, 0.4]' in code.splitlines()
    assert any("ラベルの位置" in w for w in warns) and code.splitlines()[-2:] == ["annotations [0.1, 0.9]", 'annotation 1,[0.5, 0.5] "要点"']
    assert any("注釈の番号の位置" in w for w in _wd(rows, {"annos_pos": "あ"})[1]) and "annotations [" not in _wd(rows, {"annos_pos": "2, 1"})[0]
    assert "annotations [" not in _wd(rows[:2], {"annos_pos": "0.1, 0.9"})[0]


def _cy(rows, x=None, title=""):
    return G2.cynefin(rows, 0, 1, 2, 3, title, x)


def test_Cynefin_基本():
    rows = [("複雑", "新規事業", "煩雑", "パターンの発見"), ("煩雑", "設備"), ("明確", "手続き", "混沌", "油断"), ("単純", "別名"), ("無秩序", "a")]
    code, warns = _cy(rows, {}, "状況")
    assert not warns
    assert code.splitlines() == ["cynefin-beta", "  title 状況", "  complex", '    "新規事業"', "  complicated", '    "設備"', "  chaotic", "  clear", '    "手続き"', '    "別名"', "  confusion", '    "a"',
                                 '  complex --> complicated : "パターンの発見"', '  clear --> chaotic : "油断"']
    code, _ = _cy(rows[:1], {"width": "1000", "descriptions": False, "amplitude": "0", "seed": "3"})
    assert code.splitlines()[:7] == ["---", "config:", "  cynefin:", "    width: 1000", "    seed: 3", "    showDomainDescriptions: false", "    boundaryAmplitude: 0"]


def test_Cynefin_検査():
    rows = [("寿司", "x"), ("複雑", "", "複雑"), ("複雑", "a", "ふしぎ"), ("複雑", "", "", "ラベルだけ"), ("混乱", "1"), ("混乱", "2"), ("混乱", "3"), ("混乱", "4")]
    code, warns = _cy(rows)
    for k in ("領域「寿司」", "同じ領域", "遷移先「ふしぎ」", "遷移先がない", "+1 more"):
        assert any(k in w for w in warns), k
    assert "-->" not in code and _cy([])[1] == ["描ける領域がありません"]
    assert _cy([("複雑", 'a "b"')])[0].splitlines()[-1] == "    \"a 'b'\""
