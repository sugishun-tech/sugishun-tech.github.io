# tonegawa

俺の、俺による、俺のための情報を掲示する場。

指定したNostrユーザーの投稿本文と日時だけを表示する、GitHub Pages向けの閲覧専用サイト。

接続先は `wss://relay-jp.nostr.wirednet.jp/` に固定。自前リレーは不要。

本文とX・YouTube・画像の枠は最大550px。狭い画面では左右の余白を残して縮む。

## 公開

1. GitHubで `tonegawa` リポジトリを作り、このフォルダの中身を `main` にpushする。`.github` も含める。
2. **Settings → Pages → Build and deployment → Source** を **GitHub Actions** にする。
3. **Actions → Publish tonegawa → Run workflow** を実行する。

公開URLはGitHub Pagesから自動取得する。投稿の静的ページはpush時・手動実行時・6時間ごとの実行で更新される。

## 操作

- **日付（JST）**：`20260102` のように年月日8桁を入力して **表示** を押す。その日の最新30件から表示し、読み込みボタンは **下** だけになる。以後は取得済みの最も古い投稿から、その日だけを新しい順に遡る。
- **日付を解除**：日付欄を空にして **表示** を押す。通常の **下・上・最新** に戻る。
- **下**：日付未指定では、画面下端にある投稿より古い投稿を追加する。
- **上**：日付未指定で、画面上端に近い新しい投稿を追加する。
- **最新**：日付未指定で、最新の最大30件に読み替える。
- **日時**：その投稿の個別ページを開く。

URLでも `?date=20260102` と指定できる。省略または `?date=` は日付未指定。日本時間の00:00:00〜23:59:59が対象で、存在しない日付はエラーにする。日付指定中の「下」はスクロール位置に左右されず、最後まで取得したら停止する。日付の適用にはJavaScriptが必要。

スクロールだけでは投稿を取得しない。プロフィール、ログイン、設定、通知、投稿機能はない。

## ローカル確認

Node.js 24以上、Python 3を使う。`npm install` は不要。

```bash
npm test
npm run check
npm run build
npm run serve
```

[http://localhost:8080](http://localhost:8080) を開く。接続せず空の画面を作る場合は `npm run build:offline`。

公開手順と更新の仕組みは [docs/OPERATIONS.md](docs/OPERATIONS.md)、SEOは [docs/SEO.md](docs/SEO.md) を参照。

1.1.1の修正内容と検証は [docs/CHANGES-1.1.1.md](docs/CHANGES-1.1.1.md)、[docs/TESTING-1.1.1.md](docs/TESTING-1.1.1.md) に記載。
