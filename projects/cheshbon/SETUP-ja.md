# Cheshbon の更新

sugishun-tech.github.io の main で管理する。公開先は https://sugishun-tech.github.io/cheshbon/ 。

- 公開ファイルはリポジトリ直下の `docs/cheshbon/` に置く。JS と CSS はその中の assets を直接編集する。
- HTML は `projects/cheshbon/src/` で変更し、リポジトリ直下から以下を実行する。

```sh
cd projects/cheshbon
python3 src/pages.py
node tests/check.js
python3 tests/seo.py
```

生成物と開発用ファイルを一緒にコミットする。辞書更新とブラウザテストは README.md を参照。

## 初回の切り替え

移行先の Pages が docs を配信し、新しいデプロイが成功したことを確認する。
旧 cheshbon の Pages が有効なら旧リポジトリの Settings → Pages で公開を停止し、自動再公開も無効にする。
同じ URL でトップ、guide.html、sitemap.xml が開くことを確認する。旧リポジトリの削除は不要。
