# Handy Diagram（試作 v0.1）

表・箇条書き・フォルダー構成から、Mermaid の図（ガント・円グラフ・流れ図・年表・マインドマップ）を作る Windows アプリ。
Excel などからコピーした表をそのまま貼り付けられる。読めない行は、黙って捨てずに警告に出す。

- 共通部品: `../HandyCore`（`pip install -e ../HandyCore`）
- 試験: `.venv\Scripts\python -m pytest`、画面の試験: `.venv\Scripts\python tests\gui_check_generate.py`
- 作る: `build.cmd`
