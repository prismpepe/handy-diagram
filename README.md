# Handy Diagram（試作 v0.1）

表・箇条書き・フォルダー構成から、Mermaid の図を作る Windows アプリ。

- 種類: ガント・円グラフ・流れ図・年表・階層／フォルダー構成・マインドマップ・特性要因図・シーケンス図・クラス図・状態遷移図・四象限・要求図・ユースケース図・エージェントフロー・XY チャート・カンバン・アーキテクチャ図・レーダー・ベン図
- Mermaid は 11 と 12 を同梱。「自動」は 11 で描き、11 が知らない図（ユースケース図など）だけ 12 で描く。選んで固定もできる
- 保存: Mermaid のコード（.mmd）・SVG・PNG（1〜4 倍、白背景）

Excel などからコピーした表をそのまま貼り付けられる。読めない行は、黙って捨てずに警告に出す。

- 共通部品: `../HandyCore`（`pip install -e ../HandyCore`）
- 試験: `.venv\Scripts\python -m pytest`、画面の試験: `.venv\Scripts\python tests\gui_check_generate.py`
- 作る: `build.cmd`
