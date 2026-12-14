# 娘が作ったゲーム「小便ジャーズ」

一方向に進むRPG風の映像。実行するとMP4を書き出す。台本とイベントは `src/story.py` に、201カットの一覧は `cuts.tsv` に収録。表の時刻の小数点以下はフレーム番号で、00から29までを使う。

## 再生成

展開したディレクトリで実行する。Python 3.10以降と、libx264・AAC対応のFFmpeg、ffprobeが必要。通常の生成では同梱した完成音声を使用する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r src/requirements.txt
python3 src/build.py --check
```

同じ階層の `Shobenjars.mp4`、`audio.wav`、`chapter.txt`、`cuts.tsv` は再実行で上書きされる。映像は480×270の各画素を縦横4倍に拡大した1920×1080、30fps。音声は48kHzステレオ。映像の生成にはネット接続を使わない。

全画面を手早く確認するには `python3 src/build.py --preview` を使う。各カットから1コマずつ抜いた7枚の一覧画像を出力する。完成した映像だけを再検査する場合は `cd src` の後で `python3 check.py` を実行する。全編をデコードし、各カットから1コマを元の描画結果と比較する。

## 台本や音楽を変える場合

`src/story.py` の発言、待ち時間、音楽・効果音の開始位置を編集する。台詞内の縦線は強制改行。演出の長さや発話を変えた場合は、音声も合わせて作り直す。

```sh
# Debian で追加する共有ライブラリ
sudo apt-get install libfluidsynth3
python3 src/build.py --compose --check
```

`--compose` は音声を新しく合成してから映像を生成する。同梱の `mix.flac` は変更しない。以後も編集後の音声を使うときは毎回このオプションを付けるか、自分の音声で `src/assets/mix.flac` を更新する。会話の長さを大きく変えたときは、`stage.py` 内の経過秒数に応じた動きも確認する。

## 制作ファイル

| ファイル | 内容 |
| --- | --- |
| src/story.py | 章、台詞、動き、曲と効果音のタイミング |
| src/art.py、src/maps.py | ドット絵、顔素材の切り出し、歩行パターン、タイルと室内の小物 |
| src/stage.py、src/cosmos.py | 登場、移動、回想、タイトル、地球、エンドロール |
| src/ui.py、src/battle.py、src/effects.py | メッセージ、コマンド、戦闘、各種画面効果 |
| src/score.py、src/audio.py | 新規作曲した13曲の譜面、効果音の合成とミックス |
| src/movie.py、src/check.py | フレーム出力、FFmpegの設定、検査 |
| src/assets/mix.flac | 本編のBGMと効果音を合わせた可逆圧縮マスター |
| src/assets/faces.png、scenes.png、memory.png | 本作向けに画像生成で作った顔、背景、回想の原画シート |
| src/assets/turn/ | 金色の便器の回転素材96枚 |

金色の便器も作り直す場合は、`src` で `blender -b -t 5 -P gold.py` を実行する。Cyclesで形状・材質・照明から描画する。通常は再生成不要。

文字を追加して字形が不足した場合は、Debianの `fonts-noto-cjk` とPythonの `fonttools` を導入し、`src` で `python3 typebuild.py` を実行する。これはソース中の文字を集めてフォントをサブセット化する処理。

## 音源とフォント

- TimGM6mb.sf2 は Tim Brechbill と David Bolton によるGM音源。GPL v2 の音源本体を同梱。著作権表示と許諾文は `src/assets/TimGM6mb-copyright`、`src/assets/TimGM6mb-GPL2.txt` を参照。
- Noto Sans CJK JP と Noto Serif CJK JP のサブセットを同梱。著作権表示とSIL Open Font License 1.1は `src/assets/Noto-OFL.txt` を参照。
- 本編の音楽は譜面から合成。台詞の読み上げはない。田中の悲鳴には音源の母音サンプルと合成した声の響きを重ねた。水音、衝撃音、警告音は手続き的に生成した。

制作時の環境は Python 3.12、Pillow 13.0、NumPy 2.3、SciPy 1.17、FFmpeg 7.1、Blender 4.3。ライブラリの版により音色や圧縮結果に差が出る場合がある。

