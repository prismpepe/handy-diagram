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

## ギャラリー

画像をクリックすると大きく見られます。図の種類は、目的別のタブの順に並べています。

<table>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-flowchart.png"><img src="docs/images/HandyDiagram-flowchart.png" width="230" alt="流れ図"></a><br>流れ図</td>
<td align="center"><a href="docs/images/HandyDiagram-sequence.png"><img src="docs/images/HandyDiagram-sequence.png" width="230" alt="シーケンス図"></a><br>シーケンス図</td>
<td align="center"><a href="docs/images/HandyDiagram-state.png"><img src="docs/images/HandyDiagram-state.png" width="230" alt="状態遷移図"></a><br>状態遷移図</td>
<td align="center"><a href="docs/images/HandyDiagram-journey.png"><img src="docs/images/HandyDiagram-journey.png" width="230" alt="ユーザージャーニー"></a><br>ユーザージャーニー</td>
</tr>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-agentflow.png"><img src="docs/images/HandyDiagram-agentflow.png" width="230" alt="エージェントフロー"></a><br>エージェントフロー</td>
<td align="center"><a href="docs/images/HandyDiagram-gantt.png"><img src="docs/images/HandyDiagram-gantt.png" width="230" alt="ガントチャート"></a><br>ガントチャート</td>
<td align="center"><a href="docs/images/HandyDiagram-timeline.png"><img src="docs/images/HandyDiagram-timeline.png" width="230" alt="タイムライン"></a><br>タイムライン</td>
<td align="center"><a href="docs/images/HandyDiagram-gitgraph.png"><img src="docs/images/HandyDiagram-gitgraph.png" width="230" alt="Git グラフ"></a><br>Git グラフ</td>
</tr>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-kanban.png"><img src="docs/images/HandyDiagram-kanban.png" width="230" alt="かんばん"></a><br>かんばん</td>
<td align="center"><a href="docs/images/HandyDiagram-sankey.png"><img src="docs/images/HandyDiagram-sankey.png" width="230" alt="サンキー図"></a><br>サンキー図</td>
<td align="center"><a href="docs/images/HandyDiagram-outline.png"><img src="docs/images/HandyDiagram-outline.png" width="230" alt="階層"></a><br>階層</td>
<td align="center"><a href="docs/images/HandyDiagram-folder.png"><img src="docs/images/HandyDiagram-folder.png" width="230" alt="フォルダー構成"></a><br>フォルダー構成</td>
</tr>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-mindmap.png"><img src="docs/images/HandyDiagram-mindmap.png" width="230" alt="マインドマップ"></a><br>マインドマップ</td>
<td align="center"><a href="docs/images/HandyDiagram-treemap.png"><img src="docs/images/HandyDiagram-treemap.png" width="230" alt="ツリーマップ"></a><br>ツリーマップ</td>
<td align="center"><a href="docs/images/HandyDiagram-ishikawa.png"><img src="docs/images/HandyDiagram-ishikawa.png" width="230" alt="石川図"></a><br>石川図</td>
<td align="center"><a href="docs/images/HandyDiagram-block.png"><img src="docs/images/HandyDiagram-block.png" width="230" alt="ブロック図"></a><br>ブロック図</td>
</tr>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-class.png"><img src="docs/images/HandyDiagram-class.png" width="230" alt="クラス図"></a><br>クラス図</td>
<td align="center"><a href="docs/images/HandyDiagram-usecase.png"><img src="docs/images/HandyDiagram-usecase.png" width="230" alt="ユースケース図"></a><br>ユースケース図</td>
<td align="center"><a href="docs/images/HandyDiagram-er.png"><img src="docs/images/HandyDiagram-er.png" width="230" alt="ER 図"></a><br>ER 図</td>
<td align="center"><a href="docs/images/HandyDiagram-c4.png"><img src="docs/images/HandyDiagram-c4.png" width="230" alt="C4 図"></a><br>C4 図</td>
</tr>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-c4dynamic.png"><img src="docs/images/HandyDiagram-c4dynamic.png" width="230" alt="C4 動的図"></a><br>C4 動的図</td>
<td align="center"><a href="docs/images/HandyDiagram-c4deploy.png"><img src="docs/images/HandyDiagram-c4deploy.png" width="230" alt="C4 配置図"></a><br>C4 配置図</td>
<td align="center"><a href="docs/images/HandyDiagram-architecture.png"><img src="docs/images/HandyDiagram-architecture.png" width="230" alt="アーキテクチャ図"></a><br>アーキテクチャ図</td>
<td align="center"><a href="docs/images/HandyDiagram-packet.png"><img src="docs/images/HandyDiagram-packet.png" width="230" alt="パケット図"></a><br>パケット図</td>
</tr>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-requirement.png"><img src="docs/images/HandyDiagram-requirement.png" width="230" alt="要求図"></a><br>要求図</td>
<td align="center"><a href="docs/images/HandyDiagram-pie.png"><img src="docs/images/HandyDiagram-pie.png" width="230" alt="円グラフ"></a><br>円グラフ</td>
<td align="center"><a href="docs/images/HandyDiagram-xychart.png"><img src="docs/images/HandyDiagram-xychart.png" width="230" alt="XY チャート"></a><br>XY チャート</td>
<td align="center"><a href="docs/images/HandyDiagram-radar.png"><img src="docs/images/HandyDiagram-radar.png" width="230" alt="レーダー"></a><br>レーダー</td>
</tr>
<tr>
<td align="center"><a href="docs/images/HandyDiagram-quadrant.png"><img src="docs/images/HandyDiagram-quadrant.png" width="230" alt="象限図"></a><br>象限図</td>
<td align="center"><a href="docs/images/HandyDiagram-venn.png"><img src="docs/images/HandyDiagram-venn.png" width="230" alt="ベン図"></a><br>ベン図</td>
<td align="center"><a href="docs/images/HandyDiagram-wardley.png"><img src="docs/images/HandyDiagram-wardley.png" width="230" alt="ウォードリーマップ"></a><br>ウォードリーマップ</td>
<td align="center"><a href="docs/images/HandyDiagram-cynefin.png"><img src="docs/images/HandyDiagram-cynefin.png" width="230" alt="Cynefin"></a><br>Cynefin</td>
</tr>
</table>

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
