# 汀 4.1 ｜ 夜勤

架空の第七端末で起きた10分間を描く短編『存在しないOSの操作記録』の制作ソース。

Python が時刻に応じた画面を生成し、FFmpeg に直接渡す。OS の画面、コマンド、ファイル、機器、操作はすべて映像用のシミュレーション。実機のデスクトップやマイクを使わず、画面内のコマンドも実行しない。起動用の OS イメージや対話型アプリは含まれない。

## Debian で再生成

展開した Migiwa ディレクトリで次を実行する。既存の同名の出力ファイルは上書きされる。

```sh
sudo apt install python3 python3-pil python3-numpy python3-scipy fonts-noto-cjk fonts-dejavu-core ffmpeg
python3 render.py -o Migiwa.mp4
```

1920×1080、24 fps、全14,400フレーム、H.264 / AAC、ステレオ 48 kHz。合成前の音声と分割映像は一時ディレクトリに作成され、処理後に消える。メモリを節約する場合は `-j 1` で直列処理に切り替えられる。

制作環境は Debian 13、CPython 3.12.16、Pillow 13.0.0、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.6（libx264 有効）。仮想環境用の依存一覧は requirements.txt に収録。フォントの基準ディレクトリは /usr/share/fonts で、環境変数 MIGIWA_FONTS で変更可能。フォントの配置は gui.py の font 関数を参照。乱数の種は固定している。ライブラリやフォントの版によって細部や圧縮結果は変わりうる。

## 部分出力と検査

```sh
# 48秒の便箋をPNGで確認
python3 render.py --still 48 -o desk.png

# 2分から7秒間、音声付きで試写
python3 render.py --start 120 --end 127 -o test.mp4

# 音声の合成を省く
python3 render.py --start 10 --end 21 --silent -o boot.mp4

# 時刻表と代表場面を確認し、完成版の全ストリームをデコード
python3 check.py Migiwa.mp4
```

音声ありの部分出力も、環境音の位相を合わせるために全編の音声を先に合成する。繰り返し編集する場合、次のコマンドで全編の音声を保存し、render.py に `--wav room.wav` を渡せる。効果音や操作時刻を変更したら音声を再生成する。

```sh
python3 -c 'from score import events, DURATION; from audio import make_audio; make_audio("room.wav", DURATION, events)'
```

## 変更する場所

| ファイル | 内容 |
| --- | --- |
| score.py | 秒単位の台本、マウスの軌道とクリック、打鍵間隔、音の合図、手紙の本文 |
| film.py | 各ウインドウの内容と表示時間。scene が背景とアプリ、overlay がカーソルと開閉時の枠を描く |
| gui.py | 配色、書体、アイコン、枠、ボタン、時計 |
| scan.py | 頭部の断面補間、曲面の陰影と視線の動き |
| audio.py | 室内音、チャイム、打鍵、机をたたく音などの波形合成 |
| landscape.py | 月夜の海の描画。実行すると同梱の wallpaper.png を再生成 |
| render.py | 分割レンダリング、音量調整、MP4 出力 |
| check.py | 操作時刻と映像の検査 |

記録開始を0秒とする。表示時刻や場面を延ばすときは score.py の操作と film.py の表示条件を一緒に移動する。描画は画面内のアプリに応じて12または24回/秒、ポインタの更新は24回/秒。スピーカーを通した音と部屋で聞こえる音は、audio.py の ROOM_TAKE に定義した同じ出来事から合成している。
