import os

import pytest

import generators as G


# ---------------------------------------------------------------- 表の読み取り
def test_Excelの貼り付け_タブ区切り_を読む():
    rows = G.parse_table("タスク\t開始\t終了\n設計\t2026/12/1\t2026/12/10\n\n実装\t2026/12/11\t5d\n")
    assert rows == [["タスク", "開始", "終了"], ["設計", "2026/12/1", "2026/12/10"], ["実装", "2026/12/11", "5d"]]


def test_カンマ区切りと引用符つきの値を読む():
    assert G.parse_table('a,b\n"x,y",z') == [["a", "b"], ["x,y", "z"]]


def test_空の入力は空():
    assert G.parse_table("  \n ") == [] and G.parse_table(None) == []


def test_見出し行かの推測():
    assert G.guess_header([["名前", "売上"], ["A", "10"]]) is True
    assert G.guess_header([["A", "10"], ["B", "20"]]) is False
    assert G.guess_header([["名前"]]) is False


def test_列の名前は見出しが無ければ_列n():
    assert G.column_names([["a", "b"], ["c", "d"]], False) == ["列 1", "列 2"]
    assert G.column_names([["名前", "", "z"], ["1", "2", "3"]], True) == ["名前", "列 2", "z"]


# ---------------------------------------------------------------- 文字の扱い
def test_ノードの文字は引用符を逃がし_改行を空白にする():
    assert G.label('a "b"\nc') == "a #quot;b#quot; c"


def test_ガントの文字は_コロン等を全角にする():
    assert G.plain("設計: 詳細; #1") == "設計： 詳細； ＃1"


# ---------------------------------------------------------------- ガント
def test_ガントチャート():
    rows = [["設計", "2026/12/1", "2026-12-10", "企画"], ["実装", "2026/12/11", "5d", "開発"], ["試験", "2026年12月20日", "2026/12/25", "開発"]]
    code, warns = G.gantt(rows, 0, 1, 2, section=3, title="計画")
    assert warns == []
    assert code.split("\n") == [
        "gantt", "    title 計画", "    dateFormat YYYY-MM-DD", "    axisFormat %m/%d",
        "    section 企画", "    設計 :t1, 2026-12-01, 2026-12-10",
        "    section 開発", "    実装 :t2, 2026-12-11, 5d", "    試験 :t3, 2026-12-20, 2026-12-25"]


def test_ガントの状態():
    code, _ = G.gantt([["A", "2026-12-01", "3d", "完了"], ["B", "2026-12-04", "3d", "進行中"], ["C", "2026-12-07", "3d", "重要"]], 0, 1, 2, status=3)
    assert "A :done, t1," in code and "B :active, t2," in code and "C :crit, t3," in code


def test_ガントで読めない行は_警告を出して飛ばす():
    rows = [["", "2026-12-01", "3d"], ["X", "あした", "3d"], ["Y", "2026-12-01", "いつか"], ["Z", "2026-12-05", "2026-12-01"], ["OK", "2026-12-01", "2d"]]
    code, warns = G.gantt(rows, 0, 1, 2)
    assert len(warns) == 4
    assert "1 行目" in warns[0] and "2 行目（X）" in warns[1] and "3 行目（Y）" in warns[2] and "終了日が開始日より前" in warns[3]
    assert "OK :t" in code and "X :" not in code and "Y :" not in code


def test_ガントで描けるものが無ければ警告():
    assert "描けるタスクがありません" in G.gantt([], 0, 1, 2)[1]


def test_ガントのタスク名のコロンは全角になる():
    code, _ = G.gantt([["設計: 基本", "2026-12-01", "2d"]], 0, 1, 2)
    assert "設計： 基本 :t1, 2026-12-01, 2d" in code


# ---------------------------------------------------------------- 円グラフ
def test_円グラフ():
    code, warns = G.pie([["A", "10"], ["B", "2,500"], ["C", "30%"]], 0, 1, title="割合")
    assert warns == []
    assert code.split("\n") == ['pie showData title 割合', '    "A" : 10', '    "B" : 2500', '    "C" : 30']


def test_円グラフで数値でない行と0以下は_警告して飛ばす():
    code, warns = G.pie([["A", "x"], ["", "5"], ["B", "0"], ["C", "3"]], 0, 1)
    assert len(warns) == 3 and '"C" : 3' in code and '"A"' not in code


# ---------------------------------------------------------------- フローチャート
def test_フローチャートは同じ名前の箱を1つにまとめる():
    code, warns = G.flowchart([["受付", "確認", "届いたら"], ["確認", "承認", ""], ["確認", "差戻し", "不備"]], 0, 1, 2, "TD")
    assert warns == []
    assert code.split("\n") == [
        "flowchart TD", '    n1["受付"]', '    n2["確認"]', '    n3["承認"]', '    n4["差戻し"]',
        '    n1 -->|"届いたら"| n2', "    n2 --> n3", '    n2 -->|"不備"| n4']


def test_フローチャートの空の行は警告():
    code, warns = G.flowchart([["a", ""], ["", "b"]], 0, 1)
    assert len(warns) == 3 and "描ける矢印がありません" in warns


def test_フローチャートの向きが不正なら_LR():
    assert G.flowchart([["a", "b"]], 0, 1, direction="x")[0].startswith("flowchart LR")


# ---------------------------------------------------------------- タイムライン
def test_タイムライン_同じ日付は続けて書く():
    code, warns = G.timeline([["2026-12", "企画", "A期"], ["2026-12", "設計", "A期"], ["2027-01", "開発", "B期"]], 0, 1, section=2, title="年表")
    assert warns == []
    assert code.split("\n") == ["timeline", "    title 年表", "    section A期", "        2026-12 : 企画", "         : 設計",
                                "    section B期", "        2027-01 : 開発"]


# ---------------------------------------------------------------- 階層
def test_インデントした箇条書きを読む():
    items = G.parse_outline("会社\n  営業部\n    東京\n    大阪\n  開発部\n- 別\n")
    assert items == [(0, "会社"), (1, "営業部"), (2, "東京"), (2, "大阪"), (1, "開発部"), (0, "別")]


def test_タブと箇条書きの記号を読む():
    assert G.parse_outline("A\n\t- B\n\t\t1. C") == [(0, "A"), (1, "B"), (2, "C")]


def test_飛び越えた深さは1段だけ深いものとして扱う():
    assert G.parse_outline("A\n        B") == [(0, "A"), (1, "B")]


def test_マインドマップ_最上位が1つなら根にする():
    code, _ = G.mindmap([(0, "会社"), (1, "営業"), (2, "東京"), (1, "開発")])
    assert code.split("\n") == ["mindmap", '  root(("会社"))', '    n1["営業"]', '      n2["東京"]', '    n3["開発"]']


def test_マインドマップ_最上位が複数なら_表題を根にする():
    code, _ = G.mindmap([(0, "A"), (0, "B")], title="全社")
    assert code.split("\n") == ["mindmap", '  root(("全社"))', '  n1["A"]'.replace("  n1", "    n1"), '    n2["B"]']


def test_階層の流れ図():
    code, _ = G.tree_flowchart([(0, "会社"), (1, "営業"), (2, "東京"), (1, "開発")])
    assert code.split("\n") == ["flowchart TD", '    n1["会社"]', '    n2["営業"]', "    n1 --> n2", '    n3["東京"]', "    n2 --> n3",
                                '    n4["開発"]', "    n1 --> n4"]


def test_引用符を含む文字も壊れない():
    code, _ = G.mindmap([(0, 'a"b')])
    assert 'a#quot;b' in code


# ---------------------------------------------------------------- フォルダー
def test_フォルダーの一覧(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x")
    (tmp_path / "src" / "deep").mkdir()
    (tmp_path / "src" / "deep" / "z.txt").write_text("x")
    (tmp_path / "docs").mkdir()
    (tmp_path / "README.md").write_text("x")
    (tmp_path / ".git").mkdir()
    (tmp_path / "node_modules").mkdir()
    items, warns = G.scan_folder(str(tmp_path), depth=2)
    names = [n for _, n in items]
    assert warns == []
    assert items[0] == (0, tmp_path.name)
    assert names[1:] == ["docs", "src", "deep", "a.py", "README.md"]       # フォルダーが先、深さ 2 まで
    assert ".git" not in names and "node_modules" not in names


def test_フォルダーのフォルダーだけ(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "f.txt").write_text("x")
    assert [n for _, n in G.scan_folder(str(tmp_path), dirs_only=True)[0]][1:] == ["a"]


def test_フォルダーの件数の上限で打ち切って警告する(tmp_path):
    for i in range(30):
        (tmp_path / ("f%02d.txt" % i)).write_text("x")
    items, warns = G.scan_folder(str(tmp_path), max_nodes=10)
    assert len(items) == 10 and any("打ち切り" in w for w in warns)


# ---------------------------------------------------------------- 列の自動選び
def test_列の名前から役割を当てる():
    names = ["タスク", "開始日", "終了日", "担当", "状態"]
    assert G.default_columns("gantt", names) == {"task": 0, "start": 1, "end": 2, "section": 3, "status": 4}


def test_見出しが無ければ先頭から順に当てる_任意の役割は_None():
    assert G.default_columns("gantt", ["列 1", "列 2", "列 3"]) == {"task": 0, "start": 1, "end": 2, "section": None, "status": None}
    assert G.default_columns("pie", ["列 1", "列 2"]) == {"name": 0, "value": 1}
    assert G.default_columns("flowchart", ["列 1", "列 2", "列 3"]) == {"src": 0, "dst": 1, "edge": None, "src_shape": None, "dst_shape": None}


def test_英語の見出しも当てる():
    assert G.default_columns("timeline", ["Date", "Event"]) == {"when": 0, "what": 1, "section": None}


def test_ツリー表示_子のある項目はフォルダー(): 
    code, warns = G.tree_view([(0, "会社"), (1, 'a"b'), (2, "東京"), (0, "別")])
    assert warns == []
    assert code.split("\n") == ["treeView-beta", '    "会社/"', "        \"a'b/\"", '            "東京"', '    "別"']


def test_ツリー表示_末尾のスラッシュは空のフォルダーを表す():
    code, _ = G.tree_view([(0, "root/"), (1, "empty/"), (1, "f.txt")])
    assert code.split("\n")[1:] == ['    "root/"', '        "empty/"', '        "f.txt"']


def test_ツリー表示_アイコンの設定は_コードの先頭に書く():
    code, _ = G.tree_view([(0, "a")], icons=True)
    assert code.split("\n")[:2] == ['%%{init: {"treeView": {"showIcons": true}}}%%', "treeView-beta"]
    assert "init" not in G.tree_view([(0, "a")])[0]


def test_フォルダーの一覧_mark_dirs_でフォルダーに_スラッシュ(tmp_path):
    (tmp_path / "d").mkdir()
    (tmp_path / "f.txt").write_text("x")
    names = [n for _, n in G.scan_folder(str(tmp_path), mark_dirs=True)[0]]
    assert names == [tmp_path.name + "/", "d/", "f.txt"]


def test_流れ図_ラベル付きで2本以上に分かれる箱は_ひし形():
    code, _ = G.flowchart([["受付", "確認", ""], ["確認", "承認", "OK"], ["確認", "差戻し", "NG"]], 0, 1, 2, "TD")
    assert 'n2{"確認"}' in code and 'n1["受付"]' in code and 'n3["承認"]' in code


def test_流れ図_名前が疑問符で終わる箱は_ひし形():
    code, _ = G.flowchart([["在庫あり？", "出荷", ""], ["在庫あり？", "発注", ""]], 0, 1, 2)
    assert 'n1{"在庫あり？"}' in code


def test_流れ図_ラベルの無い複数の矢印は_並行なので_四角のまま():
    code, _ = G.flowchart([["開始", "A", ""], ["開始", "B", ""]], 0, 1, 2)
    assert "{" not in code


def test_流れ図_ひし形をやめられる():
    code, _ = G.flowchart([["確認", "承認", "OK"], ["確認", "差戻し", "NG"]], 0, 1, 2, decisions=False)
    assert "{" not in code


def test_文字だけの表でも_見出しの語があれば_見出し行とみなす():
    rows = [["元", "先", "条件"], ["受付", "内容確認", ""], ["内容確認", "承認", "問題なし"]]
    assert G.guess_header(rows) is True


def test_文字だけの表で_1行目の語が下にも出てくれば_データ行():
    assert G.guess_header([["受付", "確認"], ["確認", "承認"]]) is False
    assert G.guess_header([["前処理", "確認"], ["確認", "承認"]]) is False


def test_列の型を数える():
    rows = [["タスク", "開始", "終了", "担当"], ["A", "2026-12-01", "5d", "田中"], ["B", "2026/12/03", "2026-12-09", "鈴木"], ["C", "", "", ""]]
    t = G.column_types(rows, True)
    assert [c["filled"] for c in t] == [3, 2, 2, 2]
    assert (t[1]["date"], t[2]["date"], t[2]["duration"], t[3]["date"], t[3]["duration"]) == (2, 1, 1, 0, 0)


def test_日本語の日付():
    for s in ["2026年12月1日（火）", "２０２６／１２／１", "令和8年12月1日", "R8.12.1"]:
        assert G.norm_date(s) == "2026-12-01", s
    assert G.norm_date("令和元年5月1日") == "2019-05-01" and G.norm_date("平成31年4月30日") == "2019-04-30"
    assert G.norm_date("来週") is None and G.norm_date("令和8年13月1日") is None


def test_日本語の期間():
    expect = {"5d": "5d", "3日": "3d", "3日間": "3d", "2週間": "2w", "2週": "2w", "3ヶ月": "3M", "3か月間": "3M", "4カ月": "4M",
              "8時間": "8h", "1年": "1y", "30分": "30m", "５日": "5d"}
    for s, want in expect.items():
        assert G.norm_duration(s) == want, s
    assert G.norm_duration("来週") is None and G.norm_duration("日") is None


def test_ガント_日本語の日付と期間を読む():
    code, warns = G.gantt([["設計", "令和8年12月1日", "2週間"], ["実装", "2026年12月15日（火）", "3ヶ月"]], 0, 1, 2)
    assert warns == [] and "設計 :t1, 2026-12-01, 2w" in code and "実装 :t2, 2026-12-15, 3M" in code


def test_ガントの大きさ_既定なら設定の行を出さない():
    code, _ = G.gantt([["A", "2026-12-01", "3d"]], 0, 1, 2)
    assert "init" not in code
    code, _ = G.gantt([["A", "2026-12-01", "3d"]], 0, 1, 2, font=11, bar=20, gap=4)
    assert "init" not in code


def test_ガントの大きさ_指定すると_コードの先頭に設定が入る():
    code, _ = G.gantt([["A", "2026-12-01", "3d"]], 0, 1, 2, font=16, bar=30, gap=8)
    first = code.split("\n")[0]
    assert first == '%%{init: {"gantt": {"fontSize": 16, "sectionFontSize": 16, "barHeight": 30, "barGap": 8, "leftPadding": 109}}}%%'
    assert code.split("\n")[1] == "gantt"


def test_ガントの大きさ_範囲外や数でない値は収める():
    assert G.gantt_style(1000, -5, "x") == {"font": 40, "bar": 10, "gap": 4}


def test_ガント_状態にマイルストーンと書いた行は_長さの無い節目になる():
    rows = [["設計", "2026-12-01", "5d", "完了"], ["リリース", "2026-12-20", "", "マイルストーン"], ["承認", "2026-12-10", "x", "milestone"]]
    code, warns = G.gantt(rows, 0, 1, 2, status=3)
    assert warns == []
    assert "リリース :milestone, t2, 2026-12-20, 0d" in code
    assert "承認 :milestone, t3, 2026-12-10, 0d" in code          # 終了の欄が何であっても、使わない
    assert "設計 :done, t1, 2026-12-01, 5d" in code


def test_ガント_終了の欄にマイルストーンと書いてもよい_状態との併記もできる():
    code, warns = G.gantt([["A", "2026-12-01", "◆", ""], ["B", "2026-12-02", "", "完了 マイルストーン"], ["C", "2026-12-03", "", "重要、節目"]], 0, 1, 2, status=3)
    assert warns == []
    assert "A :milestone, t1, 2026-12-01, 0d" in code
    assert "B :done, milestone, t2, 2026-12-02, 0d" in code
    assert "C :crit, milestone, t3, 2026-12-03, 0d" in code


def test_ガント_マイルストーンでなければ_終了が空の行は従来どおり警告():
    code, warns = G.gantt([["A", "2026-12-01", "", ""]], 0, 1, 2, status=3)
    assert len(warns) == 2 and "終了日（期間）を読めない" in warns[0]


def test_円グラフ_既定なら設定の行を出さない():
    code, _ = G.pie([["A", "10"], ["B", "20"]], 0, 1)
    assert "init" not in code and code.startswith("pie showData")


def test_円グラフ_ドーナツと文字の位置と凡例と強調():
    code, warns = G.pie([["A", "10"], ["B", "20"]], 0, 1, hole=50, text_pos=60, legend="bottom", highlight="B")
    assert warns == []
    assert code.split("\n")[0] == '%%{init: {"pie": {"donutHole": 0.5, "textPosition": 0.6, "legendPosition": "bottom", "highlightSlice": "B"}}}%%'
    assert code.split("\n")[1] == "pie showData"


def test_円グラフ_数値を凡例に出さない():
    code, _ = G.pie([["A", "10"]], 0, 1, show_data=False, title="T")
    assert code.split("\n")[0] == "pie title T"


def test_円グラフ_範囲外は収め_強調する項目が無ければ警告():
    code, warns = G.pie([["A", "10"]], 0, 1, hole=500, text_pos=-3, highlight="Z")
    assert '"donutHole": 0.9' in code and '"textPosition": 0' in code
    assert any("「Z」" in w for w in warns)


def test_流れ図_箱の種類を列で指定できる():
    rows = [["開始", "受付", "", "", ""], ["受付", "台帳", "", "", "データベース"], ["台帳", "見積書", "", "", "書類"], ["見積書", "終了", "", "", ""]]
    code, warns = G.flowchart(rows, 0, 1, 2, "TD", src_shape=3, dst_shape=4)
    assert warns == []
    lines = code.split("\n")
    assert 'n1(["開始"])' in code                                   # 開始は、指定が無くても端子
    assert 'n3[("台帳")]' in code
    assert 'n4@{ shape: doc, label: "見積書" }' in code
    assert 'n5(["終了"])' in code and lines[0] == "flowchart TD"


def test_流れ図_指定は自動の判定より優先し_最初の指定を使う():
    rows = [["確認", "A", "OK", "四角", ""], ["確認", "B", "NG", "ひし形", ""], ["C", "確認", "", "", "円"]]
    code, warns = G.flowchart(rows, 0, 1, 2, "LR", src_shape=3, dst_shape=4)
    assert 'n1["確認"]' in code                                    # ラベル付きで分かれるが、四角と指定した
    assert any("前の指定と違う" in w for w in warns)


def test_流れ図_読めない箱の種類は警告して無視する():
    code, warns = G.flowchart([["A", "B", "", "ほげ", ""]], 0, 1, 2, src_shape=3, dst_shape=4)
    assert 'n1["A"]' in code and any("「ほげ」" in w for w in warns)


def test_流れ図_箱の種類の名前は_全角半角_別名_英語でも読める():
    for s, want in [("ＤＢ", "cylinder"), ("データベース", "cylinder"), ("Document", "doc"), ("ひし形", "diamond"), ("平行四辺形（逆向き）", "parallel_alt"),
                    ("入出力", "parallel"), ("端子", "stadium"), ("二重丸", "doublecircle"), ("手作業", "trapezoid_alt"), ("決まってない", None)]:
        assert G.shape_of(s) == want, s


def test_流れ図_端子の自動判定はやめられる():
    code, _ = G.flowchart([["開始", "A", ""]], 0, 1, 2, terminals=False)
    assert 'n1["開始"]' in code


def test_流れ図_箱の種類の列を名前から選ぶ():
    cols = G.default_columns("flowchart", ["元", "先", "条件", "元の形", "先の形"])
    assert cols == {"src": 0, "dst": 1, "edge": 2, "src_shape": 3, "dst_shape": 4}
