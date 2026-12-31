# AI-タンク 作業フォルダ

砂利の上でサッカーボールを追いかけて押す**履帯（タンク）シャーシのロボット**の資料をまとめた場所です。
シャーシは LewanSoul DPC-XGL2（2 段）、計算機は Raspberry Pi 4（下の箱）と Arduino Uno R4 WiFi、
1 階に Intel RealSense D435、2 階（蓋の上）に LiDAR を載せます（GPS・HUSKYLENS 2 は不使用）。

**バージョン: 日記（コミット）1 件ごとに 0.01 ずつ上げる（現在は 2.07）。**
変更の履歴は CHANGELOG.md と git の記録、公開先は GitHub https://github.com/hirakawa-takashi/ai-tank を参照。

## いちばん新しい資料

| ファイル | 中味 | 更新 |
|---|---|---|
| `AI-タンク_仕様書_v1.5.pdf` | 仕様書。DROK② は Uno 電源・HUSKYLENS 2 と GPS は不使用を反映 | 2026-12-31 |
| `AI-タンク_各階機材構成_v1.0.pdf` | 各階の機材一覧（2 階＝蓋の上 として統合） | 2026-12-27 |
| [integrated_mount_v1.0.sc](08_3Dデータ/integrated_mount_v1.0.sc) ・ [.stl](08_3Dデータ/integrated_mount_v1.0.stl) ・ [.step](08_3Dデータ/integrated_mount_v1.0.step) | 1 階の一体マウント。1 階の配置の正 | 2026-12-27 |
| [backplate_v1.0.sc](08_3Dデータ/backplate_v1.0.sc) ・ [.stl](08_3Dデータ/backplate_v1.0.stl) ・ [.step](08_3Dデータ/backplate_v1.0.step) | バックプレート（横向き印刷向き）。ねじ穴 4mm。integrated の STL には含めない | 2026-12-27 |

| [AIタンク_詳細配線図_v1.3.svg](03_配線/AIタンク_詳細配線図_v1.3.svg) ・ [.png](03_配線/AIタンク_詳細配線図_v1.3.png) | 詳細配線図の 1 枚版（電源・USB・I2C・ピン割当）。階層ゾーン（2 階／1 階／車体の中）・端子名・配線手順 ①〜⑧ 付き。DROK② は Uno 電源・HUSKYLENS 2 と GPS なし | 2026-12-31 |
| [AIタンク_詳細配線図_v1.3.vectorcraft](03_配線/AIタンク_詳細配線図_v1.3.vectorcraft) ・ [VectorCraftで開く.lnk](03_配線/AIタンク_詳細配線図_v1.3（VectorCraftで開く）.lnk) | 同じ図の VectorCraft 版（編集可能）。.lnk は VectorCraft で開くショートカット | 2026-12-31 |
| `07_3Dビューア\aitank_3d.html` | 3D ビューア。「車体の中／1 階／2 階」の 3 段階で中身を表示 | 2026-12-27 |
| `09_車体調査\調査レポート_DPC-XGL2.md` | 車体の Web 調査レポート（寸法図・同梱物・接続図） | 2026-12-23 |

## フォルダ構成

| フォルダ | 入れるもの |
|---|---|
| `01_購入一覧` | 買い物表の PDF と、その元になった HTML |
| `02_提案書` | 設計提案の Markdown |
| `03_配線` | 配線図 |
| `04_ソフト` | Arduino スケッチ、Pi 側コード |
| `05_実測メモ` | `Phase0_チェックシート.md`（届いた物を測って埋める表） |
| `06_検査と生成スクリプト` | PDF 生成スクリプト（reportlab）と補助スクリプト |
| `07_3Dビューア` | 全体の形を 3D で見る HTML ビューア |
| `08_3Dデータ` | 3D プリント部品の STL・STEP・OpenSCAD（現行版だけ置く） |
| `09_車体調査` | 車体（DPC-XGL2）の調査レポート・寸法図 |
| `10_ダッシュボード` | Pi 側のダッシュボード（status と開発日記） |

## 言葉の定義（仕様書 5-3 節）

- **車体**＝シャーシその物。
- **車体の中**（下の箱）＝Raspberry Pi 4。
- **1 階**＝1 階の床より上・上板より下（integrated_mount の STL レイアウトを正とする）。
- **2 階（蓋の上）**＝上板より上（LiDAR・Uno R4 など）。

## ラズパイ

- SSH: `super@192.168.11.19`（公開鍵登録済み）。
- ダッシュボード: http://192.168.11.19:8080（~/AI-tank/dashboard、@reboot で自動起動）。開発日記つき。
- リポジトリのコピー: ~/AI-tank/repo（30 秒ごとに pull）。

## バージョン管理

- 日記（コミット）1 件ごとに 0.01 ずつ上げる（現在 2.07）。
- 変更のあとは自動でコミットして push。CHANGELOG.md の先頭に新しい節を書く。
- 詳細な約束は AGENTS.md・PROJECT_RULES.md。

## 更新記録

- 2026-12-31: 配線の実態に訂正（DROK② は Uno 電源・HUSKYLENS 2 と GPS は不使用）。詳細配線図 v1.1・仕様書 v1.5 を追加し、古い版を削除。
- 2026-12-27: バージョンを 1.0 に統一。古い仕様書 PDF と旧表記バックアップを削除。3D データを v72 → v1.0 にリネーム。
- 2026-12-27: ダッシュボードに開発日記を追加。GitHub ai-tank に登録。ルール md（AGENTS・PROJECT_RULES・CHANGELOG）を追加。

（改版の詳しい履歴は CHANGELOG.md を参照）