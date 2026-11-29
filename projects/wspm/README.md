# WSPM

Web Service Persistence Model。AIに公開サービスの情報を調べさせ、継続性・利用上の依存・移行可能性を評価し、後日の観測で評価手順を改善するためのリポジトリ。

[元のGist](https://gist.github.com/sugishun-tech/cb44ad0c770de59a4d237e5037462c05)を基に、方法論・AI分析手順・実データ・検証コードを分けて構成した。

事実、推論、未確認事項、主観的な確率を区別する。採点だけから寿命の確率を自動生成しない。

## 使い方

Python 3.10以上。展開した `wspm/` を作業ディレクトリにする。

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m wspm validate
python -m wspm summary
```

新しい対象を分析するときは、AIに [template.md](template.md) と対象URLを渡す。リポジトリを読めるAIには、評価用JSON Schemaと [方法論](docs/methodology.md) も参照させる。

```bash
python -m wspm init \
  --service-id example-service \
  --name "Example Service" \
  --url https://example.com/ \
  --output evaluations/example-service-draft.json
```

作成されるのは不明項目を持つ下書き。調査して根拠を記入し、検証後に `record_status` を `final` にする。既存ファイルは上書きされない。

## 初回の実分析

調査日: 2026-11-29（日本時間）。以下は架空データではなく、指定された対象の公開情報と読み取り検査による分析。

| 対象 | 評価する単位 | レポート | 構造化データ |
|---|---|---|---|
| はてな匿名ダイアリー | 匿名投稿・閲覧サービス | [分析](reports/hatena-anonymous-diary-2026-11-29.md) | [JSON](evaluations/hatena-anonymous-diary-2026-11-29.json) |
| relay-jp.nostr.wirednet.jp | 指定された単一Nostrリレー | [分析](reports/nostr-relay-jp-2026-11-29.md) | [JSON](evaluations/nostr-relay-jp-2026-11-29.json) |
| note.com/sugishun_tech | 特定のnoteアカウントと記事 | [分析](reports/note-sugishun-tech-2026-11-29.md) | [JSON](evaluations/note-sugishun-tech-2026-11-29.json) |
| WrongOverflow | 特定のBloggerブログと表示機能 | [分析](reports/wrongoverflow-blogger-2026-11-29.md) | [JSON](evaluations/wrongoverflow-blogger-2026-11-29.json) |

公開ページの応答から、未検査の投稿・管理・復旧まで正常とは判定しない。サービス・アカウント・単一リレーを、運営会社やプロトコル全体の存続と区別する。

4件には、同じ定義・期間の比較集団による終了率がないため、1・3・5・10年の継続確率を未推定として保存する。分析は終了経路、根拠付きの12軸評価、利用条件、優先確認事項まで行う。未推定の数値を後日の校正実績に混ぜない。

公開情報で軸全体の運用能力を確かめられない場合、個別の機能を確認できても評点は保留する。未採点の多さは公開根拠の不足を表し、サービスの品質順位や終了の近さを表さない。4件は評価単位と必須機能も異なるため、横並びの総合順位を作らない。

投資に使う場合、WSPMは継続性に関する一つの入力になる。対象の株式・債券・出資持分等の権利、価格、財務、資本構成は別に評価する。特定アカウントやリレーの継続評価から、運営会社への投資判断を直接出さない。

## 予測と実績を照合する

後日の観測を [outcomes/](outcomes/README.md) に記録する。

```bash
python -m wspm validate
python -m wspm backtest --as-of 2026-11-29T23:59:59+09:00
python -m wspm demo
python -m unittest discover -s tests -v
```

`backtest` は数値予測があり、予測期間が経過し、結果が揃った対象のBrier scoreを計算する。追跡不能や未判定が混ざる集団のスコアは出さない。初回の4件では `no_numeric_forecasts` が正しい結果になる。

`demo` は確率計算の確認用で、明示的に架空と表示したシナリオと架空の完全追跡データを使う。実分析の予測値ではない。

## テンプレートを改善する

[PDCA手順](docs/pdca.md) に従い、予測時点の情報を保存したまま変更案を作る。[変更記録テンプレート](templates/model-change.md) には、見つかった問題、変更仮説、比較対象、将来の検証条件、採否を記録する。

最初の4件はユーザーが選んだ便宜的な標本であり、Webサービス全体を代表しない。長い稼働歴も、未来の予測が当たった実績として数えない。

## ファイル構成

| パス | 役割 |
|---|---|
| `template.md` | AIに渡す分析手順と出力規約 |
| `docs/methodology.md` | WSPM v2の詳細な方法論と出典 |
| `docs/pdca.md` | 予測の保存、追跡、検証、変更の採否 |
| `docs/first-cycle.md` | 初回4対象で見つかった問題と手順の修正 |
| `docs/validation.md` | この版で実行した検証と実行していない検証 |
| `wspm/schemas/` | 評価と観測結果のJSON Schema |
| `wspm/` | 検証・要約・確率計算・事後評価のPythonコード |
| `evaluations/` | 予測時点で固定する根拠と判断 |
| `reports/` | 人間が読む分析 |
| `outcomes/` | 後日判明する結果 |
| `tools/` | 手動で起動する読み取り検査 |
| `tests/` | 確率計算、データ整合性、時間の漏れを検査 |

GitHub Actionsはローカルデータの検証とテストを行う。対象サービスへの定期アクセスや、AIによる自動改訂・自動採用は設定していない。
