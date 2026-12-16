# オルビス・アエテルナ ― 仕様外の男 ―

10分の日本語モーションコミック。原画はAIによる描き下ろし。吹き出し、コマ割り、カメラ移動、粒子、文字、劇伴と効果音はコードで合成する。音声台詞なし。

## 再生成

Linux で作成。g++、FFmpeg（libx264 と AAC）、ffprobe、Noto CJK、Python 3 を使う。Debian 系なら次の手順で準備できる。

```sh
sudo apt install g++ ffmpeg fonts-noto-cjk python3-venv
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy scipy Pillow
python3 -c 'from PIL import features; assert features.check("raqm")'
bash build.sh
```

制作時は NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0。日本語縦組みに libraqm 対応の Pillow が必要。フォントの場所が異なる環境では film.py の font 関数を変更する。すべての原画を収録しているので、実行時に生成AIや外部サービスは使わない。音楽は固定シードで生成する。レンダリング結果はライブラリや CPU によって微差がある。

## 編集

- art ディレクトリには4コマずつの原画を収録。a1 が a.png の左上、a2 が右上、a3 が左下、a4 が右下。
- cuts.py は全カットの開始時刻、原画、演出、台詞を指定する。時刻は秒単位。次のカットの開始が現在のカットの終端。最後は600秒で終了。
- b は縦組み吹き出し。L は左、R は右で、小文字はしっぽの向きが上。感嘆符を添えると叫び声になる。スラッシュは改行。台詞に続く数値はカット内の開始秒、中心座標 x、y、任意の終了秒。
- lab は開始秒、種類、文面、中心座標、任意の終了秒の順。N は地の文、B は掲示板、S は端末、P は字幕風の文字、FX は描き文字。
- film.py はタイムラインと描画、draw.cpp は拡大縮小や合成。score.py は48kHzの音楽と効果音を生成する。音楽を修正したら python3 score.py で再生成する。
- 全編作成後に第3区間だけ差し替える場合は bash build.sh 300 を実行する。区間の指定は 0、150、300、450。既存の4区間と音を再結合するときは bash build.sh mux を使う。
- ビルド後は python3 film.py test 376 377 で376秒地点を one.png に出力できる。python3 film.py sheet 300 450 は区間内の確認用一覧を生成する。

出力は Orbis-Aeterna.mp4（1920×1080、30fps、H.264、AAC ステレオ）。動画と中間ファイルは再生成可能なため、このアーカイブには含めていない。
