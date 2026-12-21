# sumiwatch 1.0.0

Debian 12/13 向けのローカル監視ツール。Python 3.11 以上と標準ライブラリ、systemd、adduser を使用。外部送信や自動遮断は行わない。実測範囲と本番導入前の確認事項は [検証結果](docs/verification.md) に記載。

## 導入

ZIP を展開し、同梱のパッケージとスクリプトがあるディレクトリで実行する。最初は検証用の Debian VM を推奨。設定済みの同名ユーザー、同名パッケージがないことを確認する。

```sh
sha256sum -c SHA256SUMS
sudo sh install.sh
sudo /usr/sbin/sumiwatch doctor
sudo /usr/sbin/sumiwatch health
sudo /usr/sbin/sumiwatch test
```

インストーラは dpkg で導入し、自動起動を有効にする。依存パッケージは事前に用意する。ソースから作り直す場合は一般ユーザーで `sh build.sh`。単体・結合試験は一般ユーザーで `/usr/bin/python3 -m unittest discover -s tests -v`。

## 日常の操作

以下は root シェルで実行する。一般ユーザーからは各行に sudo を付ける。

```sh
sumiwatch status
sumiwatch alerts -f --min HIGH
sumiwatch alerts --json --since 2026-12-01 --until 2027-01-01
sumiwatch history --pid 1234 --json
sumiwatch history --proc 'BOOT_ID:1234:START_TICKS'
sumiwatch history --ip 2001:db8::1
sumiwatch alerts --incident ID --json
sumiwatch events -f
sumiwatch health
sumiwatch baseline
sumiwatch rules list
sumiwatch allow list
```

`health` の counts と status で取得失敗、欠落、利用中の機能を確認する。サービス起動に失敗した場合は `journalctl -u sumiwatch -b`。テストはメモリ内の模擬入力だけを使う。

## 設定

`/etc/sumiwatch/config.json` は root 所有、0600。変更後は `sumiwatch check && sumiwatch reload`。反映時に短い再起動が入る。既定の学習期間は48時間で、初日から強い兆候を警告する。

```sh
sumiwatch allow add /usr/bin/example
sumiwatch allow remove /usr/bin/example
sumiwatch rules disable periodic
sumiwatch rules enable periodic
sumiwatch check && sumiwatch reload
sumiwatch stop
sumiwatch reset --yes
sumiwatch start
sumiwatch restart
```

`reset` は停止中に学習データを初期化する。ログと同一監視範囲のファイル台帳は保持する。ログと台帳は `/var/lib/sumiwatch/` 内の `alerts.jsonl`、`events.jsonl`、`health.jsonl`、`model.json`。人間用の表示は CLI で生成する。

既定では DNS クエリ解析と audit ログ取り込み、VPN 判定は無効。[設定と運用](docs/operations.md)・[検知の数理](docs/model.md)・[脅威モデルと制約](docs/security.md) を参照。

## 削除

`sudo sh uninstall.sh` で停止・無効化してパッケージを削除する。設定、データ、専用ユーザーを残す。これらも削除する場合だけ `sudo sh uninstall.sh --purge`。他サービスの設定、audit ルール、ネットワーク設定を変更しない。
