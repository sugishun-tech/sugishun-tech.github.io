# tonegawa

俺の、俺による、俺のための情報を掲示する場。

指定したNostrユーザーの投稿本文と日時だけを表示する、GitHub Pages向けの閲覧専用サイト。

## 公開

1. GitHubで `tonegawa` リポジトリを作り、このフォルダの中身を `main` にpushする。`.github` も含める。
2. **Settings → Pages → Build and deployment → Source** を **GitHub Actions** にする。
3. **Actions → Publish tonegawa → Run workflow** を実行する。

公開URLはGitHub Pagesから自動取得する。投稿の静的ページはpush時・手動実行時・6時間ごとの実行で更新される。

## 操作

- **下**：画面下端にある投稿より古い投稿を追加する。
- **上**：画面上端に近い、新しい投稿を追加する。
- **最新**：最新の最大30件に読み替える。
- **日時**：その投稿の個別ページを開く。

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
