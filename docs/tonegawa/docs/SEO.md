# 静的公開とSEO

`tonegawa` は指定された公開鍵のkind:1を固定リレーから取得し、署名・イベントID・取得条件を確認して静的HTMLにする。プロフィールの取得や表示は行わない。

## 検索エンジンが読む内容

| URL・ファイル | 内容 |
| --- | --- |
| `/` | 最新の投稿。標準30件、本文が極端に長い場合はページを小さく分割 |
| `/archive/2/` 以降 | 過去の投稿。前後のページへ通常のHTMLリンクで移動 |
| `/posts/<event-id>/` | 1投稿の本文、投稿日時、恒久URL |
| `sitemap.xml` | 一覧ページと全投稿の正規URL |
| `feed.xml` | 最新100件のRSS |
| `robots.txt` | クロール許可とサイトマップの場所 |
| `404.html` | `noindex`。未生成・削除済みのURLを検索対象にしない |

本文は最初のHTTP応答に含まれる。検索エンジンのJavaScript実行、WebSocket接続、ボタン操作に依存しない。サイトを読む人にも同じHTMLを返す。画像・YouTube・Xの埋め込みが失敗しても本文と元リンクは残る。

各投稿には本文に基づく固有の`title`と`description`、絶対URLの`canonical`、Open Graph、Twitter Card、公開日時を設定する。構造化データは`WebSite`、`Blog`、`CollectionPage`、`BlogPosting`。個人名、顔、プロフィール、架空の著者や組織は構造化データにも追加しない。このため、著者情報を必須とする検索機能の表示条件を満たすと主張するものではない。

静的レンダリングはGoogleも案内している方式。ただしインデックス登録や順位、リッチリザルトの表示は保証できない。

- [Google: JavaScript SEOの基本](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics)
- [Google: 技術要件とインデックス登録の条件](https://developers.google.com/search/docs/essentials/technical)
- [Google: 動的レンダリングより静的レンダリング等を推奨](https://developers.google.com/search/docs/crawling-indexing/javascript/dynamic-rendering)

## 公開URL

`site.config.json` の `siteUrl` は空欄で配布する。実在しない公開先を正規URLとして埋め込まないための初期値。

GitHub Actionsでは`actions/configure-pages`の`base_url`を`SITE_URL`に渡す。ユーザーサイト、`/tonegawa/`のようなプロジェクトサイト、GitHub Pagesに設定済みの独自ドメインを同じコードで扱える。

手元で公開用ビルドを作る場合は実際の公開URLを指定する。

```sh
SITE_URL=https://YOUR-ACCOUNT.github.io/tonegawa/ npm run build
```

URLはHTTPSの絶対URLとし、ユーザー名・パスワード・クエリ・フラグメントを含めない。末尾の`/`は自動で補う。環境変数、`--site-url`、設定ファイルの優先順は `--site-url` → `SITE_URL` → `site.config.json`。

公開URL未設定のビルドと`npm run build:offline`は`noindex`になる。`--offline`は投稿なしの開発用プレビュー。GitHub Actions上では公開URLなしのビルドや`--offline`を拒否する。

## 更新されるタイミング

ブラウザーの「上・下・最新」は、その操作時点でリレーを読む。取得した投稿をローカルストレージやIndexedDBへ保存しない。静的HTMLは次のビルドで更新する。

付属のGitHub Actionsは`main`へのpush、Actions画面からの手動実行、6時間ごとの定期実行を用意する。定期実行の時刻はUTCの`00:17 / 06:17 / 12:17 / 18:17`、日本時間では`09:17 / 15:17 / 21:17 / 03:17`。GitHub側の待ち時間や遅延があるため、正確な更新時刻や「必ず6時間以内」を保証するものではない。新しい投稿をすぐ静的公開したいときはActionsの`Run workflow`を使う。

公開済みのHTMLだけを検索エンジンが取得するため、検索への反映は静的ビルドと再クロールの後になる。リレーで新しく取得できたが静的ページがまだない投稿は、次回公開までそのURLが404になることがある。404ページでの補助的な投稿表示に成功してもHTTPの404と`noindex`は変えない。

公開リポジトリの定期ワークフローは、一定期間アクティビティがないとGitHubにより無効化されることがある。失敗・停止を確認し、必要ならActions画面で再有効化する。

- [GitHub: Pages用のカスタムワークフロー](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [GitHub: scheduleイベントの制約](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

## 取得失敗と欠落防止

毎回、リレーが返す現在の投稿を全件取り直す。前回のスナップショットを長期間継ぎ足す方式ではない。EOSE前の切断、タイムアウト、拒否、不正な応答、同秒境界の未確認、取得上限超過ではビルドを失敗させる。通常の自動ビルドで0件になった場合も停止する。失敗時はデプロイしないため、公開中のサイトを空のページで上書きしない。

Nostrの`until`は同じ秒を含む。境界秒をもう一度取得してIDを比較し、確認できた範囲だけを進む。指定リレーの`max_limit=100`に合わせて `LIMITS.relayMaxLimit=100` を使う。同じ秒に100件以上あり、要求を広げても同じ100件しか返らない場合は、100件が全件か101件目があるか判定できない。その場合は欠落を隠して公開せず停止する。リレー側の最大件数を変更した場合は、この定数も合わせて確認する。

投稿数の標準上限は20,000件、最大設定値は45,000件。`site.config.json`の`maxPosts`で変更できる。サイトマップには投稿ページだけでなく一覧ページも含めるため、投稿数が45,000件以下でも、小さいページ件数や長文の分割によって合計URL数が50,000件を超えることがある。生成する実際のURL数を確認し、単一サイトマップの50,000件を超えるビルドは失敗させる。未掲載URLを黙って切り捨てたり、不完全なサイトマップを公開したりしない。

静的ビルド時の取得件数は `snapshotPageSize` の標準値100を使う。ブラウザーの表示件数と静的一覧の通常のページ件数は30件のまま。既知のリレー上限に達した応答では、取得完了を証明できない古い秒への補助クエリを省き、同じ境界秒を含めて次の取得へ進む。署名検証と同秒境界の確認は省略しない。大量の投稿でビルド時間が延びる場合は、リレーへの負荷とGitHub Actionsの利用枠も確認する。

## 削除と保管

リレーから削除・期限切れ等で返らなくなった投稿は、次の成功したフルビルドから外れる。kind:5の削除要求を別取得して独自に削除判定する機能はない。削除要求を実際の非表示へ反映するかはリレー側の処理による。すべての投稿を意図的に消した場合は、0件保護が働くため、公開停止または空の署名済みスナップショット配列を明示して公開内容を整理する。

投稿をGitHubのソース履歴へ自動コミットする処理はない。ビルド出力はPages用artifactへ渡し、artifactの保持期間は1日とする。それでもPages/CDN、検索エンジンのキャッシュ、ダウンロード済みのデータ、過去に別途コミットした履歴まで消えるわけではない。

## 公開後の確認

1. GitHubのSettings → PagesでSourceをGitHub Actionsにし、ワークフローの成功と公開URLを確認する。
2. 公開URLでページのソースを表示し、投稿本文・`canonical`・`og:url`が入っていることを確認する。
3. `/posts/<event-id>/`を直接開き、404にならず本文が表示されることを確認する。
4. Google Search Consoleに実際のサイトを登録し、`https://実際の公開先/sitemap.xml`を送信する。
5. URL検査で取得・インデックス状況を確認する。

プロジェクトPagesの `/tonegawa/robots.txt` は、ホスト直下の `/robots.txt` を管理しない。robots.txtはオリジン直下で解釈されるため、プロジェクト配下のrobots.txtだけに依存せず、Search Consoleへサイトマップの完全URLを送信する。ユーザーサイトのリポジトリを別に持つ場合は、ホスト直下のrobots.txtへサイトマップを追加できる。

- [Google: robots.txtの場所と適用範囲](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)
- [Google: サイトマップの作成と送信](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)

## 署名済みファイルからの再ビルド

障害調査や同じデータでの再現確認では、実際に署名済みのイベント配列を明示してビルドできる。別の公開鍵、別kind、偽のイベントID、偽の署名は拒否する。

```sh
SITE_URL=https://YOUR-ACCOUNT.github.io/tonegawa/ \
  node scripts/build.mjs --events /path/to/signed-events.json
```

テスト用の合成投稿は自動公開に使わない。通常のActionsワークフローは常に固定リレーの現在の実投稿からビルドする。
