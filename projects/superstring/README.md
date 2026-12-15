# SUPERSTRING　超弦の幾何

10分、1920×1080、24 fps、全14,400フレーム。日本語字幕と数式は映像に合成済み。48 kHz のオリジナル・ステレオ音楽を収録。ナレーションなし。

## 見るときの手引き

金色の細線や水色の細線が、瞬間の輪郭を示す。半透明の帯は時間をずらした曲線や補助線を重ねたもので、弦の太さや確率密度に物理的な値を与えていない。視点、ズーム、色、残光、カット、音楽的なテンポは演出。画面の秒数と世界面時間は別の変数。カットごとに模型や背景を切り替える。

| 再生位置 | 内容 | 何を計算したか |
|---|---|---|
| 00:00 | 序 | 点の世界線と弦の世界面。タイトルの帯は調和数 3, 5 の重ね描き |
| 00:40 | 開弦と閉弦 | 自由端の回転、円形弦の収縮、空間４方向の剛体回転 |
| 01:30 | 左右の波 | 左右のモードから制約を満たす閉弦を構成 |
| 02:30 | 世界面 | 時間を残す射影。上下方向はカメラとともに回転 |
| 03:20 | 三つの穴 | 三点を除いたリーマン球面の等位線。03:45 に鞍点を通る |
| 04:10 | Ｄブレーン | ２枚の平行な D2 の間で回転する開弦 |
| 05:00 | 円への巻き付き | 円筒上の配置、写像度とフーリエ基底 |
| 06:00 | Ｔ双対性 | 円の半径、運動量格子、特定の NS–NS 状態の質量 |
| 07:00 | フェルマー五次超曲面 | 実６次元の空間に含まれる実２次元の切り口 |
| 08:20 | 世界面のフェルミオン | R・NS の基底関数、Ramond 基底の重み、GSO 射影 |
| 09:10 | 重力子と閉弦 | 質量ゼロの偏極テンソルの分解、古典解への回帰 |

物理と表示の対応は [PHYSICS.md](PHYSICS.md)、分岐は [PANTS.md](PANTS.md)、五次超曲面は [QUINTIC.md](QUINTIC.md)、音の対応は [SOUND.md](SOUND.md) に記した。理論内部の数理モデルを題材にした映像であり、実在する弦の観測映像や、特定の宇宙の単一シミュレーションではない。

## Debian 系 Linux で再生成

制作環境は Python 3.12、G++ 14.2、FFmpeg 7.1.6（libx264 と AAC）、NumPy、SciPy、Pillow、Matplotlib。フォントは Noto CJK と Latin Modern。Python の版に合うライブラリを用意する。制作時の版は requirements.txt を参照。必要なディスク空き容量の目安は 2 GB。GPU は不要。

```sh
sudo apt-get install g++ ffmpeg fonts-noto-cjk fonts-lmodern python3-venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
bash check.sh
bash render.sh
python verify_movie.py
```

シェルは展開先の README と同じディレクトリで起動する。生成物は Superstring.mp4。初回の依存関係導入以降、ネットワークは使わない。字幕が見つからない場合は type.py の serif、sans、roman の各絶対パスと、TTC の日本語フォントのインデックスを確認。フルレンダーは CPU 時間を要する。短い確認は以下で可能。

```sh
bash render.sh build
python view.py 2 93 225 445 561
bash render.sh part 220 230
```

静止画一覧を build/view.jpg に、無音の抜粋を build/220.mp4 に出力。part は開始秒と終了秒を整数で与え、終了フレームを含まない。build/開始秒.mp4 を上書きするため、既存の章と同じ開始秒を選ぶときは注意。章ごとの再生成は例えば次の通り。

```sh
bash render.sh build
bash render.sh part 420 500
OPENBLAS_NUM_THREADS=1 python score.py score.wav
bash render.sh join
```

join は全11章の MP4 と score.wav がそろっている場合に使う。字幕の元データは captions.txt の「開始秒|日本語|数式」。式の途中にも縦棒が現れるため、分割は最初の２個で止める。章名と補助ラベルは type.py で管理。音を変えない場合は WAV を再利用できる。乱数シードは固定だが、CPU、フォント、コンパイラ、エンコーダによってビット列は変わり得る。

## 実装と検査

- film.cpp は時刻から関数を選び、文字レイヤーを合成し、RGB を FFmpeg に流す。light.h では線をサブピクセルで加算し、縮小した輝度画像を２段階でぼかして光の広がりを作る。
- optics.h は前半の解、second.h は境界条件、円、格子、スピン表現、偏極の計算を持つ。pants.h と quintic.h は独立した座標生成器。score.py が音源をすべて合成する。
- check.sh は独立にコンパイルした３検査を実行する。audit.txt は制作時の実測値。検査時には高速浮動小数点最適化を外した。数値試験と解析的導出は役割が異なる。
- verify_movie.py はコンテナの長さ・章・フレーム数・音声を確認し、全編をデコードして10秒おきにフレームを抽出する。build/sheet.png と一時ファイル build/audit.mkv を生成。movie-check.txt は納品用 MP4 の記録。
