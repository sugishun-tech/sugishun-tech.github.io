# vblock

Debian の Firefox ESR 140 以降向け。未署名、サポートなし。

1. `about:profiles` で専用プロファイルを作り、起動する。
2. そのプロファイルの `about:config` で `xpinstall.signatures.required` を `false` にする。すべての拡張で署名の強制が外れる。
3. `about:addons` → 歯車 →「ファイルからアドオンをインストール」で `vblock.xpi` を選ぶ。

移行時は uBlock Origin の「設定」でファイルにバックアップし、vBlock の「設定」→「バックアップから復元」で読み込む。vBlock の設定は上書きされる。同じプロファイルでは元の拡張を無効にする。

日本語環境の新規導入では AdGuard 日本語と Yuki2718 を有効化。復元時は元の選択を優先する。「フィルターリスト」→「地域・言語」で選び直せる。

外部取得は初期状態でオフ。未取得のリストが必要な場合は「フィルターリスト」で HTTPS 取得を許可して「今すぐ更新」を押す。

ソースから作る場合は `python3 tools/build.py` を実行し、`dist/vblock.xpi` をインストールする。同梱辞書も更新する場合だけ、ビルドの前に `python3 tools/update.py` を実行する。
