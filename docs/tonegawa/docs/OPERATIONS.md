# 公開と更新

## 固定した対象

| 項目 | 値 |
| --- | --- |
| リポジトリ名・サイト名 | `tonegawa` |
| Nostr公開鍵 | `125d1270811ffb7d9a4ac82a8689780bde22ab9f79e608df23a11683eee5d960` |
| 接続先 | `wss://relay-jp.nostr.wirednet.jp/` |
| 表示対象 | この公開鍵が署名したkind:1の投稿。返信・引用を含む |
| 表示しないもの | 名前、アイコン、プロフィール本文、NIP-05、フォロー、リアクション、他人の投稿、リポスト |

対象は `js/core/config.js` の定数で固定した。URLパラメータやブラウザ内の設定から変更する機能はない。秘密鍵、APIキー、Nostrログイン、VPSのSSH接続は不要。

## GitHub Pagesでの初回公開

1. GitHubで `tonegawa` リポジトリを作成する。
2. ZIPの `tonegawa` フォルダ内のファイルをリポジトリ直下に置く。`tonegawa/tonegawa/...` のように二重に入れない。`.github/workflows/pages.yml` を含める。
3. `main` ブランチにpushする。
4. リポジトリの **Settings → Pages** で、**Source** に **GitHub Actions** を選択する。
5. **Actions → Publish tonegawa → Run workflow** から `main` を実行する。
6. 成功した実行の `github-pages` 環境、または **Settings → Pages** に表示されたURLを開く。

ワークフローは公開URLをGitHubの `configure-pages` から受け取り、そのURLをcanonical、OGP、サイトマップ、RSSに設定する。通常は `site.config.json` の `siteUrl` を空欄のまま使う。ユーザー名や独自ドメインをソースに決め打ちしていない。

この環境ではリポジトリ作成・push・Pagesの公開操作は実行していない。手元にあるのは公開可能なソース一式。

## 投稿の更新

画面上の **上・下・最新** は、利用時に固定リレーへ接続して取得する。既に表示した本文と読み込み境界だけをメモリに保持し、LocalStorage、IndexedDB、Service Workerには投稿を保存しない。

日付欄に `20260102` を入力して **表示** を押すと、`?date=20260102` をGETクエリに持つ一覧へ移動する。日付範囲は日本時間の00:00:00〜23:59:59。その日の最新30件を自動取得し、以後は **下** だけで当日の古い投稿を追加する。日付を空欄にして **表示** を押すと通常の操作に戻る。直接URLを開く場合も同じ動作で、クエリ省略と `?date=` は通常表示になる。

日付指定中は表示位置にかかわらず取得済みの最古の投稿から続ける。最後の投稿まで取得できたら **下** を無効にする。当日に後から追加された投稿を含めて読み直す場合は、同じ日付を再び **表示** する。日付フィルターは投稿本文の表示時刻と同じJSTで固定され、端末のタイムゾーンを変えても対象範囲は変わらない。

検索エンジン向けのHTMLは次のタイミングで再生成する。

- `main` へのpush。
- Actionsの **Run workflow**。
- 6時間ごとのスケジュール。UTCの `00:17 / 06:17 / 12:17 / 18:17`、日本時間の `03:17 / 09:17 / 15:17 / 21:17` に実行予定。

新しい投稿をすぐ静的ページにも反映させる場合は **Run workflow** を実行する。GitHubのスケジュールは遅延することがあり、公開リポジトリでは長期間活動がないと停止する場合がある。正確な時刻の更新は保証されない。

公開後の投稿でも、一覧の **最新** から読むことはできる。その個別URLを静的ページ生成前に開いた場合は、404ページ内で該当する投稿だけをリレーから取得する。この時点ではHTTP 404とnoindexを保持し、次の成功した静的ビルドから通常の個別ページになる。

## 更新時の失敗と削除

ビルドは、固定リレーから取得可能な投稿を毎回取得し直す。完了した応答と署名検証を確認できない場合、デプロイを実行しない。前回成功したサイトはそのまま残る。

リレーから取り除かれた投稿は、次に成功したビルドの静的ページ・RSS・サイトマップから外れる。公開済みのHTML、GitHubの成果物、検索エンジン、他者が保存したコピーまで撤回するものではない。ビルドが失敗している間は前回の公開内容が残る。

すべて0件になった場合も通常の自動公開を停止する。意図的に全投稿を消した場合は、Pagesの公開停止、または明示的な空のイベント配列からのビルドで公開内容を整理する。

このサイトはkind:5の削除イベントを取得しない。削除イベントの適用はリレー側の仕事として扱い、サイトはリレーに現在存在するkind:1を反映する。

## ローカルビルド

Node.js 24以上を使う。外部npmパッケージのインストールは不要。

```bash
npm run check
npm test
npm run build
npm run serve
```

公開URLを指定せずに生成した `dist/` はnoindexの確認用出力になる。公開URLを指定する場合は次の形式を使う。例のホスト名は実際の公開URLに置き換える。

```bash
node scripts/build.mjs --site-url https://YOUR-ACCOUNT.github.io/tonegawa/
```

リレーに接続せずに空の画面を作る場合：

```bash
npm run build:offline
npm run serve
```

保存した署名付きイベント配列から生成する場合：

```bash
node scripts/build.mjs --events /absolute/path/events.json --site-url https://YOUR-ACCOUNT.github.io/tonegawa/
```

インポートでも公開鍵・kind・イベントID・署名を検証する。署名検証を飛ばす公開用オプションはない。

## リレーの取得上限

取得件数が多い場合は1回で全部を要求せず、日時の境界を確認しながら取得する。読み込み要求は原則1.2秒以上空け、同時接続と購読を増やさない。

従来のクライアント設定を維持し、`LIMITS.relayMaxLimit` は100、`LIMITS.requestBytes` は1024に設定している。接続先の実際のNIP-11上限は未確認であり、100件を下回る場合は取得境界の設定を見直す必要がある。同じ秒の件数上限で取得範囲が確定しない場合、表示や静的生成を安全に続けるための根拠がないので、未取得を飛ばさず停止する。リレー側の上限を変更した場合は、この定数とテストを確認する。

`site.config.json` の `maxPosts` は静的生成する投稿数の安全上限で、初期値は20,000。上限に達したら古い投稿を黙って落とす処理は行わず、ビルドを失敗させる。上限を引き上げるときはGitHub Pagesのサイト容量・Actions実行時間も確認する。

## 参照

- GitHub Pagesの公開元設定: https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
- GitHub Pagesのカスタムワークフロー: https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- GitHub Actionsのスケジュール: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
