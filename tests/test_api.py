import handy_diagram as app


def test_ガントを作る():
    r = app.generate("gantt", "タスク\t開始\t終了\n設計\t2026-12-01\t3d\n", {"has_header": True, "columns": {"task": 0, "start": 1, "end": 2}})
    assert r["error"] == "" and r["code"].startswith("gantt") and "設計" in r["code"]


def test_列の選びが足りなければエラー():
    r = app.generate("gantt", "a\tb\n", {"columns": {"task": 0}})
    assert "列を選んで" in r["error"]


def test_知らない種類と空の入力():
    assert "知らない" in app.generate("x", "a", {})["error"]
    assert app.generate("pie", "", {})["error"]


def test_大きすぎる入力は断る():
    assert "大きすぎ" in app.generate("outline", "a" * (app.MAX_INPUT + 1), {})["error"]


def test_階層の形を切り替える():
    assert app.generate("outline", "A\n  B", {"shape": "flow"})["code"].startswith("flowchart")
    assert app.generate("outline", "A\n  B", {})["code"].startswith("mindmap")


def test_フォルダーが無ければエラー(tmp_path):
    assert app.generate("folder", "", {"folder": str(tmp_path / "none")})["error"]
    assert app.generate("folder", "", {"folder": str(tmp_path)})["error"] == ""


def test_保存は取り消しなら空_書けば内容が入る(tmp_path, monkeypatch):
    api = app.Api()
    monkeypatch.setattr(app.dialogs, "pick_save", lambda *a, **k: None)
    assert api.save_text("mmd", "a.mmd", "x") == {"path": ""}
    p = tmp_path / "a.mmd"
    monkeypatch.setattr(app.dialogs, "pick_save", lambda *a, **k: str(p))
    assert api.save_text("mmd", "a.mmd", "flowchart LR\n")["path"] == str(p)
    assert p.read_text(encoding="utf-8") == "flowchart LR\n"
    assert "error" in api.save_text("exe", "a", "x")


def test_ライセンス表示を読める():
    s = app.Api().get_notices()
    assert "Mermaid" in s and "MIT" in s and "TODO" not in s


def test_ui_のidが重複していない():
    import re
    html = app.build_html().split("<script>")[0]
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids))


def test_設定の保存は_送った項目だけ更新し_ほかを消さない(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "settings", app.runtime.Settings.__new__(app.runtime.Settings))
    app.settings.path = lambda: str(tmp_path / "s.json")
    import json
    s = app.settings
    store = {}
    s.load = lambda: store
    s.save = lambda d: store.update(d)
    api = app.Api()
    api.set_prefs({"gFont": 16, "kind": "gantt"})
    api.set_prefs({"kind": "pie"})
    assert api.get_prefs() == {"gFont": 16, "kind": "pie"}


def test_表題は階層とマインドマップの最上位になる():
    code = app.generate("outline", "会社\n  営業", {"title": "組織図", "shape": "flow"})["code"]
    assert "組織図" in code and "会社" in code and "営業" in code
    mm = app.generate("mindmap", "会社\n  営業", {"title": "組織図"})["code"]
    assert 'root(("組織図"))' in mm and '"会社"' in mm
    assert 'root(("会社"))' in app.generate("mindmap", "会社\n  営業", {"title": ""})["code"]


def test_設定の保存は同時に呼んでも両方残る(monkeypatch):
    """画面から set_prefs が続けて呼ばれても、片方の保存が消えない（読んで・書き換えて・書く間を、1 つずつにする）"""
    import threading
    import time
    store = {}
    monkeypatch.setattr(app.settings, "load", lambda: dict(store))

    def save(d):
        time.sleep(0.001)
        store.clear()
        store.update(d)
    monkeypatch.setattr(app.settings, "save", save)
    api = app.Api()
    ts = [threading.Thread(target=api.set_prefs, args=({"k%d" % i: i},)) for i in range(20)]
    [x.start() for x in ts]
    [x.join() for x in ts]
    assert sorted(store["prefs"]) == sorted("k%d" % i for i in range(20))

