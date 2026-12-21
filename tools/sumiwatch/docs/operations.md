# 監視設定と運用

## 起動前

パッケージの推奨対象はローカルディスクを持つ Debian 12/13 の systemd ホスト。実際に試した範囲は verification.md を参照。まず通常ユーザーで、展開したフォルダから隔離した状態ディレクトリを使える。

```sh
d=$(mktemp -d)
cp packaging/config.json "$d/config.json"
chmod 600 "$d/config.json"
/usr/bin/python3 -B -m sumiwatch --config "$d/config.json" --state "$d/state" run --seconds 30
/usr/bin/python3 -B -m sumiwatch --state "$d/state" health
```

この方法では他ユーザー、カーネル通知、機密ファイル等に権限上の制限がある。root 起動時にはインストール済みの固定パスのみ許可する。本番前は隔離 VM で起動、停止、再起動、OS 再起動、実際のアップデート、必要な VPN、コンテナを含めて検証する。追加の実装依存パッケージはない。Python の仮想環境も不要。

## 設定値

JSON の一部のフィールドだけを指定しても動作する。省略時は同梱設定の値を補う。未知キー、重複キー、不正な型、相対パス、範囲外の値を拒否する。CLI の設定更新は JSON を整形して既定値も書き込むため、手動編集と同時に行わないこと。ルール変更後も reload が必要。無効なファイルを指定すると CLI は再起動前に拒否し、既に稼働しているプロセスには影響しない。壊れた設定での新規起動は安全のため失敗する。

| キー | 既定 | 意味 |
|---|---|---|
| version | 1 | 設定の形式 |
| proc_seconds / net_seconds | 4 / 4 | 再照合間隔。各 0.2〜300 秒 |
| rescan_seconds | 900 | ファイル台帳の再走査間隔。5〜86400 秒 |
| checkpoint_seconds | 300 | 変更した学習データの保存間隔。5〜3600 秒。初回台帳の完成時と正常停止時にも保存 |
| learn_hours | 48 | 統計判定の一部を保留する時間。0〜720 時間 |
| min_score | 40 | 警告にする最低点。20〜100。20 で LOW を含む |
| dedup_seconds | 600 | 同一ルール・対象・主理由の反復抑制。点数の上昇は通す |
| segment_kib / segments | 2048 / 8 | 各ログの1ファイル上限と現行を含む世代数。16〜65536 KiB、2〜64 世代 |
| retention_days | 14 | 各ファイルの最終更新からの保存日数。1〜365 日 |
| events_per_second | 40 | 通常ログの平均出力上限。1〜10000。4秒分まで瞬時に出力できる |
| max_pids / max_sockets | 4096 / 8192 | プロセスとソケットの最大追跡件数 |
| max_fds / max_files | 32768 / 16384 | 通信元検索1回の FD 走査上限とファイル台帳上限 |
| hash_kib | 2048 | 通常ファイルの内容を SHA-256 で読む上限。0 で内容ハッシュを無効化。最大32768 |
| tx_mib / rx_mib | 128 / 512 | 観測1区間あたりの送受信量の基準。各1〜65536 MiB |
| proc_connector / sock_diag | true / true | カーネルのプロセス通知とソケット診断を試す |
| watch_defaults / watch_extra | true / [] | 標準監視対象と追加するディレクトリの絶対パス一覧 |
| dnsmasq_log / audit_log | 空文字 | 既存のローカルログ。未設定なら読まない |
| vpn_interfaces / vpn_exempt | [] / [] | 期待するインターフェース名と除外先 CIDR |
| allow / disabled | [] / [] | 低・中危険度の一部を抑える実行パスと警告を無効にするルール名 |

追加パスは信頼できる小さなディレクトリに絞る。シンボリックリンクは辿らない。状態ディレクトリ、頻繁に更新されるログ、仮想 FS、ネットワークドライブを追加すると循環記録や待ち時間の原因になる。対象は sumiwatch/files.py の FIXED、TREES、SHELLS で確認できる。ホームは /root とローカルの /etc/passwd から得た /home 配下、計128件まで。存在しない監視先は既存の親ディレクトリの通知や再走査で拾う。/tmp・/var/tmp・/dev/shm は直下の実行可能ファイルの候補だけを記憶する。

## 任意の情報源

- 既存の dnsmasq の query[A]、query[AAAA] 等を含む行を扱う。DNS ログの設定例は `"dnsmasq_log": "/var/log/dnsmasq.log"`。生の名前は保存しない。ローカルリゾルバを経由しない問い合わせや暗号化 DNS には対応しない。プロセスは帰属させない。
- `"audit_log": "/var/log/audit/audit.log"` で既存ログの新規行を読む。SYSCALL、PATH、SOCKADDR、EOE の一部を認識する。x86-64 と AArch64 の一部の syscall 番号に対応。ログに記録されていない処理は追跡できない。auditd の設定を作成・変更しない。監視開始前の行は無視し、ローテーション時は読み落としの可能性を記録する。
- 両方とも通常ファイル、所有者は収集プロセスと同一、グループ・その他が書き込めず、ハードリンク数1を要求する。条件不一致なら health に記録する。既存サービスの権限を緩めないこと。
- VPN 用の例は `"vpn_interfaces": ["wg0", "tun0"], "vpn_exempt": ["192.0.2.50/32"]`。例示用アドレスを実際の VPN サーバー等に置き換える。ローカル送信元 IP とインターフェースの照合による候補判定。送信経路、パケット、ルールベースルーティングは検証しない。アドレス未取得時は断定せず、VPN の遮断機能も持たない。
- allow は実行パスの完全一致。70点未満の network、resource、volume、lineage、periodic にのみ効く。disabled は個別ルールの警告出力を止める。関連する別ルールの判定と通常ログは続く。

## ログを読む

時刻 t と written は Unix 秒。前者は収集時、後者は書き込み直前。utc は UTC 表示。CLI の日時指定は ISO 8601、タイムゾーンを省略するとローカル時間。since は下限を含み until は上限を含まない。history は通常イベント、次に警告を各々古い順に出力する。横断して時刻順に読みたい場合は JSON の t で整列する。-f は既存分も表示する。INFO 相当の観測記録には severity を省略する。PID 再利用を避ける検索には proc を使う。incident は同じ事象の警告更新を束ね、related は最大8件の抜粋。リアルタイム表示はファイル追尾なので、高頻度に世代交代する場合は古いファイルも確認する。

3系列あわせたログの既定上限は48 MiB。サイズ超過または UTC 日付が変わった後の最初の書き込みで世代交代し、5分ごとに期限を確認する。世代数や容量が先に効く。現在のファイルと同じディレクトリに .1 以降を保存。警告は平均24件/秒、健全性ログは12件/秒で各4秒分の余裕がある。通常イベントが間引かれても、解析まで届いた分のルール評価は続く。停止直前や容量枯渇時の書き込みを保証しない。学習ファイルは最大24 MiB、更新中は新旧2個が並存しうる。

health で connector、inotify、sock_diag、feeds の有効状態、sent、dropped を確認する。counts の ipc_drop は解析前欠落、events_rate_limited は履歴の抑制、journal は出力異常、suppressed は重複等。proc_exe_denied、proc_io_denied、file_unreadable、inventory_partial、fd_limit、ipv4_interfaces_partial 等は観測不全。connector_sequence_gap は連番不連続の通知で、正確な欠落件数は示さない。見えない短命プロセス等は欠落数にも含められない。ディスクに書けなければ標準エラーにも通知する。

## 更新と障害対応

dpkg の conffile として設定を保護する。更新時は設定と状態ディレクトリを保護された場所にバックアップし、新版の導入後に check、health を確認する。状態形式1を読む。未知の状態バージョンには書き込まず、破損した既知形式では再学習を開始する。監視範囲の変更時にはファイル台帳を作り直す。設定変更・更新自体も警告候補となる。

systemd は異常終了時に5秒後に再起動し、120秒内8回の開始制限を設ける。停止が繰り返される場合は journalctl、設定権限、ディスクとメモリ、/proc の制限を確認し、原因を除去してから `systemctl reset-failed sumiwatch` と `sumiwatch start` を行う。systemd の停止操作そのものを自己防衛で妨げる機能はない。
