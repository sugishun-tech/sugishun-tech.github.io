# 転倒の庭　The Garden of Inversions

6分44秒のプログラム生成映像。序曲、8章52場面、終曲の六重奏から成る。主配列の順列、キーの同値関係、操作の依存関係を、同じイベント列から光の曲面とステレオ音響に変換した。声、写真、外部音源は使っていない。

## 再生

- Inversion-Garden.mp4 は 1920×1080、60 fps の通し版。54チャプター入り。
- Inversion-Garden-UHD-1.mp4 から -4.mp4 までは、同じ時刻を 3840×2160、60 fps で直接描画した4巻。各巻にチャプターを付けた。全版とも H.264、BT.709、AAC ステレオ 48 kHz。
- Programme.md に一覧、実測値、対照して見る箇所をまとめた。chapters.txt は通し版の開始時刻、cues.csv は機械可読の記録。
- Trace-Atlas.html をローカルで開くと、全52場面と終曲の6声部を1操作ずつ確認できる。クリックで糸を選択、左右キーで移動、Home / End で先頭・末尾へ。動画と違い、上を現在の位置、下を安定整列時の位置に固定した。オフライン用の無音の検証画面。

| 巻 | 通し版での範囲 | 内容 |
|---|---|---|
| 1 | 00:00–01:35 | 序曲、接触、記憶 |
| 2 | 01:35–03:01 | 分岐、重力 |
| 3 | 03:01–05:05 | 合流、放射 |
| 4 | 05:05–06:44 | 同期、漂流、同帰 |

4K の4巻を元の名前のまま同じディレクトリに置き、次のコマンドを実行すると、4K 全編を再エンコードせずに連結できる。同梱の score.m4a から連続した音声と54チャプターをコピーし、巻の境界で AAC の遅延が蓄積するのを防ぐ。Python 標準ライブラリ、FFmpeg、ffprobe を使用する。フルHD版のダウンロードは不要。出力先は4巻と同じフォルダで、空き容量は2 GB以上が目安。

```sh
python3 join_uhd.py /path/to/movies
```

## 再生成

制作環境は Linux x86-64、Python 3.12.16、GCC 14.2、FFmpeg 7.1.6。GPU は使用しない。Python パッケージは requirements.txt に固定した。フォントとライセンスは type/ に同梱。Debian 系で Python 3.12 と venv、g++、FFmpeg（libx264 と AAC を含む）、ffprobe を用意し、展開したディレクトリで実行する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python score.py
python verify.py
python index_score.py
python atlas.py
python music.py
python film.py --width 1920 --fps 60 --rate 8400 --dir full --jobs 3
python assemble.py full Inversion-Garden.mp4
python inspect_media.py Inversion-Garden.mp4 0 54 1920
```

4K 通し版を実行記録から直接作る場合は、上の music.py までを実行して次へ進む。すでにある sound.wav を流用できる。

```sh
python film.py --width 3840 --fps 60 --rate 30000 --dir uhd --jobs 3
python assemble.py uhd Inversion-Garden-4K.mp4
python inspect_media.py Inversion-Garden-4K.mp4 0 54 3840
```

同じ4巻を作るには 4K の各ショットを生成した後に python volume.py を実行する。出力先はプロジェクトの親ディレクトリ。volume.py は描画中にも使えるため、必要なショットが揃うまで待つ。assemble.py は出力先に同名ファイルがある場合は上書きする。

- 短い試写は `python film.py --scenes 1 --dir preview --jobs 1`。無音の preview/01.mp4 ができる。music.py で生成した音声も付けるなら `python assemble.py preview bubble.mp4 --lo 1 --hi 2`。範囲は終端を含まない。
- 途中再開時は同じ --dir を使う。完成したショットは再利用し、.temp.mp4 は作り直す。解像度、ソース、入力、fps、画質を変えるときは別の --dir を指定する。
- --rate は kbit/s 単位の VBV 最大レート。品質基準は CRF 18。より高い配信用ビットレートには --rate 65000 --preset slow を試せる。CPU とメモリに合わせて --jobs 1 まで下げられる。1ジョブにエンコーダ用の2スレッドを使う。ディスクは作業用に約10 GB、メモリは8 GB以上が目安。
- events.json.gz は同梱済み。実行記録の再生だけなら score.py の再実行は不要。verify.py は独立に再実行して全記録の一致も確かめる。シードとイベントを固定した。異なる CPU の浮動小数点命令やフォント描画、エンコーダの版で圧縮後のバイト列は変わり得る。
- 任意の追加テストとして Node.js と @napi-rs/canvas 0.1.100 があれば `node check_reader.cjs` で閲覧用 JavaScript と Canvas の前進・後退・終端を検証できる。通常の閲覧にはどちらも不要。

## 実装の案内

| ファイル | 内容 |
|---|---|
| sorts.py | キーと要素IDを分離したソート実装。Tape にイベントを送る |
| score.py | 配列、固定シード、時間、章、圧縮JSONの作成 |
| film.py / light.cpp | 状態復元、時間補間、字幕、加算露光、色変換、各曲面と六重奏 |
| music.py | 励振、共鳴、持続音、残響、音量処理。48 kHz・24 bit の sound.wav を生成 |
| assemble.py / volume.py / join_uhd.py | チャプター付与、分巻、無劣化結合 |
| verify.py / tests.json | ソートと記録の検査、ケース別集計 |
| inspect_media.py / *-probe.json | 映像と音声の実測。--quick 時はパケットとメタデータのみ |
| index_score.py / atlas.py / reader.in | 一覧とオフラインの実行譜を生成 |
| METHODS.md / Verification.md | 数理的写像、系譜と実装差、検証の範囲と結果 |

## 注意点

各場面の秒数は音楽に合わせた。比較回数とイベント順は実行結果に従う。上映時間から実行速度を推定できない。GrailSort、WikiSort、PDQsort、TimSort などは構造を観察するための独自の縮小実装で、既存ライブラリの閾値、メモリ使用量、全分岐の一致は保証しない。Stalin Sort は意図的に要素を失う反例としてのみ収録した。

## 符号化前の再現性と結合後の復号検査

```sh
python check_frames.py
ffmpeg -v error -xerror -threads 8 -i Inversion-Garden-4K.mp4 -an -fps_mode passthrough -progress decode.log -f null -
```

同梱の score.m4a は通し版の AAC とチャプターを無劣化で抜き出したもの。作り直す場合は次を実行する。

```sh
ffmpeg -i Inversion-Garden.mp4 -map 0:a:0 -map_metadata 0 -map_chapters 0 -c:a copy -movflags +faststart score.m4a
```
