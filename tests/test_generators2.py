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


def test_箱ごとの種類を指定できる_自動より優先():
    import generators as G
    rows = [["受付", "確認", ""], ["確認", "承認", "OK"], ["確認", "差戻し", "NG"]]
    code, _ = G.flowchart(rows, 0, 1, 2, node_shapes={"受付": "cylinder", "確認": "rect", "承認": "ほげ"})
    assert 'n1[("受付")]' in code and 'n2["確認"]' in code      # 確認は自動ならひし形だが、選んだ四角を使う
    assert 'n3["承認"]' in code                                   # 読めない種類は無視


def test_箱の一覧と自動の種類():
    api = app.Api()
    r = api.flowchart_boxes("元\t先\t条件\n開始\t確認\t\n確認\t承認\tOK\n確認\t差戻し\tNG\n", True, {"src": "0", "dst": "1", "edge": "2"})
    assert [n for n, _ in r["boxes"]] == ["開始", "確認", "承認", "差戻し"]
    assert dict(r["boxes"])["確認"] == "diamond" and dict(r["boxes"])["開始"] == "stadium"
    assert ["doc", "書類"] in r["choices"]
    assert api.flowchart_boxes("a\tb\n", True, {})["boxes"] == []
