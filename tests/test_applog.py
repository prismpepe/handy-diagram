import os

import applog


def test_書き込みとオン_オフ(tmp_path):
    p = str(tmp_path / "x" / "HandyDiagram.log")
    applog.configure(p, True)
    applog.log("一行目")
    applog.set_enabled(False)
    applog.log("書かれない")
    applog.set_enabled(True)
    applog.log("二行目")
    s = open(p, encoding="utf-8").read()
    assert "一行目" in s and "二行目" in s and "書かれない" not in s


def test_大きくなったら古いログへ移す(tmp_path, monkeypatch):
    p = str(tmp_path / "HandyDiagram.log")
    applog.configure(p, True)
    monkeypatch.setattr(applog, "MAX_BYTES", 50)
    applog.log("x" * 100)
    applog.log("新しい")
    assert os.path.exists(str(tmp_path / "HandyDiagram.old.log"))
    assert "新しい" in open(p, encoding="utf-8").read()


def test_書けなくてもアプリは止まらない(tmp_path):
    f = tmp_path / "file"
    f.write_text("x")
    applog.configure(str(f / "sub" / "a.log"), True)      # 親がファイルなので、作れない
    applog.log("落ちない")
