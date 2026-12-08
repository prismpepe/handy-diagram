"""説明書に書いた版番号が、実際の版（APP_VERSION）と食い違っていないか"""
import re
from pathlib import Path

import handy_diagram as app

DOCS = Path(__file__).resolve().parent.parent / "docs"


def test_取扱説明書は版番号を直に書かない():
    # 版を上げるたびに書き換え忘れる（v0.2.0 のまま残っていた）ので、書かない
    s = (DOCS / "取扱説明書.md").read_text(encoding="utf-8")
    assert not re.search(r"v\d+\.\d+\.\d+", s)


def test_簡易仕様書の版は現在の版と同じ():
    s = (DOCS / "簡易仕様書.md").read_text(encoding="utf-8")
    m = re.search(r"\|\s*版\s*\|\s*([0-9.]+)\s*\|", s)
    assert m and m.group(1) == app.APP_VERSION
