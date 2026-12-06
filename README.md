# Handy Diagram

![Handy Diagram の画面（ガントチャート）](docs/images/HandyDiagram-gantt.png)

**表・箇条書き・フォルダー構成から、Mermaid の図を作る** Windows アプリです。Excel などからコピーした表をそのまま貼り付けると、図ができます。Mermaid の書き方を覚える必要はありません。

Python と pywebview で作り、描画は Microsoft Edge の WebView2 と、同梱の Mermaid（11 と 12）を使います。ネットワークには接続しません。

## 主な機能

- **32 種類の図**: ガントチャート・円グラフ・流れ図・タイムライン・階層・フォルダー構成・マインドマップ・石川図・シーケンス図・クラス図・**ER 図**・状態遷移図・象限図・要求図・**XY チャート**・かんばん・アーキテクチャ図・Git グラフ・ウォードリーマップ・Cynefin フレームワーク・レーダー・ベン図・ユーザージャーニー・ツリーマップ・パケット図・サンキー図・ブロック図・C4 図・C4 動的図・C4 配置図（英数字の名前のみ）・ユースケース図・エージェントフロー
- **表で入力。列の選択は不要**: 列の役割は並びで決まり、見出しに役割の名前が出ます。Excel・CSV・Markdown の表を貼り付けられ、表を Excel へコピーして戻すこともできます
- **箇条書きで入力する図**（階層・マインドマップ・石川図）は、タブ・空白・全角空白のインデントを読みます
- **SQL（`CREATE TABLE`）から ER 図を作れます**（主キー・外部キー・一意・`NOT NULL`・`COMMENT`。外部キーから、関係の向きと数を決めます）
- **XY チャート・レーダーは、列が増えると系列が増えます**（棒・折れ線・棒と折れ線・積み上げ・色・軸の範囲）
- **読めない行は、黙って捨てません**。何行目をなぜ読み飛ばしたかを、警告に出します
- **Mermaid 11 と 12 を同梱**: 「自動」は 11 で描き、11 が知らない図（ユースケース図など）だけ 12 で描きます。選んで固定もできます
- 生成した**コードは、その場で直せます**（左の入力を変えると、作り直されます）
- 保存: Mermaid のコード（`.mmd`）・Markdown（`.md`）・SVG・PNG（1〜4 倍・白背景）。コードのコピーも

| | |
| --- | --- |
| ![ER 図と SQL の取り込み](docs/images/HandyDiagram-er-sql.png) | ![XY チャート](docs/images/HandyDiagram-xychart.png) |
| ![流れ図](docs/images/HandyDiagram-flowchart.png) | ![レーダー](docs/images/HandyDiagram-radar.png) |
| ![ユースケース図](docs/images/HandyDiagram-usecase.png) | ![エージェントフロー](docs/images/HandyDiagram-agentflow.png) |
| ![Git グラフ](docs/images/HandyDiagram-gitgraph.png) | ![ウォードリーマップ](docs/images/HandyDiagram-wardley.png) |
| ![Cynefin フレームワーク](docs/images/HandyDiagram-cynefin.png) | ![ブロック図](docs/images/HandyDiagram-block.png) |
| ![C4 配置図](docs/images/HandyDiagram-c4deploy.png) | ![サンキー図](docs/images/HandyDiagram-sankey.png) |

## 使う

インストールは不要です。[リリース](https://github.com/prismpepe/handy-diagram/releases/latest)から `HandyDiagram.exe`（または zip）をダウンロードして、起動します。

動作環境は、Windows 11 と Microsoft Edge WebView2 ランタイム（Windows 11 には標準で入っています）です。使い方は、[取扱説明書](docs/取扱説明書.md)を見てください。仕様は、[簡易仕様書](docs/簡易仕様書.md)に、変更点は、[更新履歴](docs/更新履歴.md)にあります。

## 作る（開発者向け）

共通部品 [Handy Core](https://github.com/prismpepe/handy-core)（ダイアログ・クリップボード・設定の保存）を、隣のフォルダー（`..\HandyCore`）に置いて使います。

```
git clone https://github.com/prismpepe/handy-core.git ../HandyCore
pip install -e ../HandyCore
pip install -r requirements.txt
.venv\Scripts\python -m pytest
build.cmd
```

画面の検査は `.venv\Scripts\python tests\gui_check_generate.py`、画面写真の撮り直しは `node tools\make_screenshots.mjs` です。

## ライセンス

MIT License。同梱の Mermaid（MIT License）などの第三者ライブラリのライセンスは、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) と、アプリの「ⓘ」から読めます。
