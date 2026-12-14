# 実行から作品への写像

## 何を整列と呼ぶか

入力の各出現に異なる識別番号を付ける。出現番号を $i$、そのキーを $k_i$、時刻 $t$ に位置 $j$ にある番号を $a_t(j)$ とする。通常の整列には、すべての番号をちょうど一度ずつ含むことと、出力のキーが非減少であることの両方が要る。安定性は、さらに等しいキーの入力時の前後関係を保つこと。

$$
I(a)=\sum_{p<q}\mathbf{1}\{k_{a(p)}>k_{a(q)}\}.
$$

隣接した逆順の対を交換した場合、その対だけが転倒から消える。両者の外側にある第三の要素との前後関係は変わらない。従ってこの交換を繰り返す手法では、実交換数は初期転倒数に等しい。一方、長距離の交換、ヒープの構築、降順部分列を使うネットワークでは途中の転倒数が増えてもよい。終曲の Heap Sort で最初の229を越える理由がここにある。

Stalin Sort の規則は、最後に残した値以上なら残し、それ以外なら落とすもの。入力の先頭からの最大値に等しい出現だけを残す。転倒数ゼロは残った列についての主張であり、入力を保存したことの証明にはならない。例えば 3, 1, 2 は 3 だけになり、より長い非減少部分列 1, 2 を失う。

## 実行譜

events.json.gz は UTF-8 の JSON。version=1、scenes が本編、end が六重奏。各記録には fn、keys、seed、events、out がある。out は並べ替えた**入力時の識別番号**。JSON では0起点。閲覧画面の # 表記と本編の点刻だけは見やすさのため1起点。

各イベントは次の7項目の配列。

```text
[op, i, j, depth, cumulative_comparisons, cumulative_swaps, data]
```

- 原則として i と j は主配列の位置。-1 は該当なし。区間端のイベントでは両端を含む。depth はイベントを生成した処理が持つ再帰段数の情報で、根を0とする。補助関数内で最後の段数を引き継ぐ場合がある。実際の言語スタックの消費量には換算しない。
- compare、seek はキー比較。swap は二位置の明示交換。slide は i を抜いて j へ挿入。carry は巡回中の手持ちと行き先の交換。手持ちを開始位置に仮置きした順列を描く。close は巡回の終了。
- put は i から補助出力 j への転記。write と shuffle は区間を data に入った番号列で置換する。drop は i を消す。read と bin の data は読んだ値または分類番号。fall は桁に対応する列の番号と粒数。
- layer の data は同時に実行可能な [小さい側の出力位置, 大きい側の出力位置, 交換フラグ] の列。イベントを一括適用する。CPU 上での実行は逐次シミュレーション。
- split、merge、run、digit、power、pivot、equal、fix、reverse、gap などは構造を伝える。forest は根とレオナルド次数、tree は子の添字、pile と shelf は位置の配置、winner は勝ち残り表。補助状態を扱う op ごとに data の意味が異なる。全フィールドの生成規則は sorts.py、復元は apply と film.py の Shot を参照。
- この記録が完全に復元するものは主配列、操作の順、表示に用いる補助状態、音響入力。Python 処理系内部のメモリ参照、キャッシュミス、比較命令の機械語単位の数は計測対象外。read は構造上の読み取り。キー比較にも読み取りの励振を伴わせた。

シーン入力は整数。整列済み、逆順、同値、偏った分布、長さの異なる単調区間、局所的な交換、山型を使い分けた。疑似乱数は入力が 13061+n、Bozo が3、Bogo が0、他の Tape が1729、音の残響と位相が235701。Bogo と Bozo は5要素、最大20,000判定。上限到達時は例外で停止し、未整列出力を完成として扱わない。Stooge と Slowsort は12要素。サイズ制約は本作用スコアとテストの呼び出し側で守っている。

## 映像

上端の粒はその時点での主配列の位置を、同じ場面内で固定した幅に投影する。削除後も入力時の幅を保つ。糸の正規化された二座標を

$$
s_i=\frac{2\,a_t^{-1}(i)}{n-1}-1,\quad
v_i=\frac{2L_i+E_i-1}{n-1}-1
$$

とした。$L_i$ はキーがより小さい入力の個数、$E_i$ は等しい入力の個数。$v_i$ は同値区間の中点順位。基本色の混合比を $0.5+0.46v_i$ とする。該当する粒が同値であれば、識別番号の下位7ビットを小さな刻印として添える。

糸に沿った変数 $u$ を0から1まで動かし、$a=s_i+(v_i-s_i)u^2(3-2u)$ を曲面に埋め込む。light.cpp の form が各章・各場面の写像。スロットから値までの対応を、折り返し、位相、枝分かれ、補助領域などにより変形する。木の場面では左端に相当する位置をノード座標に、棚や山の場面では片側をその時の格納先に置き換える。二つの色材の露光量を別々に加算し、指数型の飽和で交差点を光らせる。微粒子の位相や曲面の揺れは、イベントそのものに加え時間と固定ハッシュにも依存する。

比較は弧、探索は青寄りの弧、移送は暖色の逆向きの弧、書き出しは補助点、ヒープと探索木は枝、比較器は一斉に立つ弧となる。合流章では run や merge の区間が曲面の位相を変える。分配章では桁別の行き先が糸の中継点になる。Bead Sort の別層は実際の単項表現の占有状態。左から右に読む要素順と、粒を落とす軸が一致するように重力方向を画面右へ取った。

重なる線を見やすくするため、糸の本体は時刻の前後およそ0.1秒を対称に補間する。上端の位置は最新の離散状態、計数値はその時刻までの確定値。短いイベントが1フレーム内に複数あれば弧が重なる。場面終端で同じ順位の糸は共通の水平線にたたまれ、次の場面の入力で再び開く。これは場面転換であり、配列への追加操作ではない。序曲は最初の Bubble の実行記録を別の曲面に投影したもの。

## 音響と時刻

score.py の timing で、操作に正の重みを与えた。例えば比較0.72、交換1.15、分割1.7、並列層5。上映時間 $T$ の場面に対して、累積重み $W_i$ の操作時刻を $T(0.075+0.79W_i/W_{\rm total})$ とする。冒頭 in は0、終端 end は直前と同時刻。音はその時刻に最も近い標本、映像上の離散カウンタはそこを過ぎる最初のフレームで更新する。60 fps では1フレームが800標本。全体の編集点は整数秒に置いた。

| 実行 | 聴こえる形 |
|---|---|
| 比較 | 短い二連の励振。二点間隔で強度が変わる |
| 交換と循環移送 | 逆方向に曲がる二つの周波数軌道 |
| 読み取り、書き出し | 帯域制限した擦過音、減衰を長くした共鳴 |
| 再帰 | 深さで変わる音域と左右の位置。持続音にも深度を反映 |
| 転倒と秩序 | 場面内最大転倒数で規格化した揺れを積分して位相へ加える。零になると、その揺れによる周波数差が消える |
| 並列層 | 各比較器が同時に励振。先頭3本の声部に 107、80.25、64.2 ms の間隔で残響を刻み、打点の速度比を 3:4:5 にする |
| 整列完了 | 1、2、3、4、6 倍音の同時発音。削除の反例には低音だけを残す |

根音は55 Hzを基準とする整数比。章ごとに純正五度、長三度、7を含む比などを異なる配置にした。音階の選択には比較位置間の距離、再帰深度、残存転倒数が入る。全イベントが個別の旋律音になるわけではない。短音の列は共鳴体への励振として畳み込み、独立した旋律は操作列から間隔をあけて抜き出す。発音位置は左右に展開し、帯域制限した2本の異なるインパルス応答を合成して残響を作る。最後に低域・高域を整え、平均振幅の緩やかな補正と滑らかな飽和を施す。原音は24 bit ステレオで書き出す。

## 系譜と、採用した変種

以下は操作原理にもとづく整理。似た原理を持つことだけから歴史上の直接の影響を推定しない。学習用に短くした実装の比較数は、本番ライブラリのベンチマークには使えない。

1. **隣接比較と間隔**　Cocktail は往復、Gnome は局所的な後退、Odd-Even は互いに素な対への分解。Comb は間隔ごとに走査し、Shell は同じ剰余類の列に挿入する。Circle は対称位置の比較を再帰し、Pancake は先頭区間反転を繰り返す。[NIST Gnome](https://xlinux.nist.gov/dads/HTML/gnomeSort.html)・[Shell](https://xlinux.nist.gov/dads/HTML/shellsort.html)
2. **選択と記憶**　Selection は最小値、Cycle はある値より小さい値の数から定位置を求める。二分挿入は探索法を変えた挿入。Library は倍増ラウンドと隙間付きの棚を明示し、入力を事前に再シャッフルしない。Patience は同じ値も重ねられる山を作り、取り出しに山頂の線形探索を使う。[Bender ほか](https://www3.cs.stonybrook.edu/~bender/newpub/BenderFaMo06-librarysort.pdf)・[Aldous と Diaconis](https://www.stat.berkeley.edu/~aldous/Research/OP/patience.pdf)
3. **分割**　Dual-Pivot は二つの値で区切り、Three-Way は一つの値との大小と等号で区切る。Intro は先頭基準、深さ上限 $2\lfloor\log_2 n\rfloor$ とヒープ退避。PDQ は三点中央値、1/8 未満の偏りの検知、決定的な撹拌、既分割時の部分挿入、重複処理、ヒープ退避を実装した。小区間閾値は6で、本家の分岐抑制用ブロック分割や大配列向けの基準選択は省いた。[Princeton 講義](https://www.cs.princeton.edu/courses/archive/spr14/cos226/lectures/23Quicksort-2x2.pdf)・[Musser](https://webpages.charlotte.edu/rbunescu/courses/ou/cs4040/introsort.pdf)・[Peters](https://github.com/orlp/pdqsort)
4. **木**　二分と三分のヒープは子の数が変わる。Weak Heap は反転ビットと識別祖先を使う。Smoothsort は $L_0=L_1=1, L_k=L_{k-1}+L_{k-2}+1$ の木を明示的な森林で持ち、構築中も根の順序を修復する。原典のビット圧縮と修復の遅延を省いた。探索木と平衡木の違いは回転、トーナメントは勝者の経路だけを再計算する点にある。[Dijkstra EWD796a](https://www.cs.utexas.edu/~EWD/transcriptions/EWD07xx/EWD796a.html)・[Edelkamp の weak heap 解説](https://www.nms.kcl.ac.uk/stefan.edelkamp/search.pdf)
5. **合流**　上から再帰する方式と下から幅を倍増する方式、非連続な単調部分列を抜く Strand、連続区間を使う Natural を区別した。TimSort は短い区間の二分挿入、長さ条件によるスタック併合、4連勝での指数探索を採用。小規模向けに minrun の縮約閾値を12にし、片側バッファと可変の連勝閾値を省いた。Powersort は連続する区間の正規化中点が初めて違う二進桁を整数演算で求め、併合の順を決める。現行の Python のソートを二通りに数えたものではない。[CPython 設計ノート](https://github.com/python/cpython/blob/main/Objects/listsort.txt)・[Munro と Wild の実装](https://github.com/sebawild/nearly-optimal-mergesort-code/blob/master/src/wildinter/net/mergesort/PowerSort.java)
6. **ブロック併合の三場面**　Block Sort は総称。本作では小ブロックを先頭で選択し、不確定な末尾を外部領域で併合する基準形を置いた。GrailSort の場面は異なるキーの先取り、内部作業領域での交換併合、キー不足時の回転併合を使う。ブロックのタグと同値の出自は外部メタデータに残す。WikiSort の場面は均等な段階幅、各対の左列からの作業キー抽出、ブロックを越える回転、局所併合、鍵の戻しを使う。原版の二つの内部バッファの最適化を簡略化した。両者とも安定な教材用変種で、原版の定数補助空間や最悪時間の保証は引き継がない。[GrailSort 解説](https://github.com/MusicTheorist/Grail-Sort-Refactored)・[WikiSort 原実装と系譜](https://github.com/BonzaiThePenguin/WikiSort)
7. **分配**　Counting は累積度数と後方走査、Pigeonhole は値別の待ち行列。Bucket は値域別の挿入、Flashsort は線形写像と循環移送の後に挿入を行う。4進 LSD、4進 MSD、4進の領域内交換型 American Flag と、2進の Radix Exchange を分けた。Bead は非負整数の単項表現に重力をかけ、同じ値の識別番号は別の FIFO で復元する。この安定性は本実装固有。[Neubert](https://pages.cs.wisc.edu/~deppeler/cs400/readings/Sorting/flashpap.pdf)・[McIlroy ほか](https://www.usenix.org/legacy/publications/compsystems/1993/win_mcilroy.pdf)・[Arulanandham ほか](https://www.cs.auckland.ac.nz/~mjd/misc/BeadSort5.pdf)
8. **比較ネットワーク**　Odd-Even Transposition と Batcher の Odd-Even Merge は異なる。後者と Bitonic は $2^m$ 本の配線に対して $m(m+1)/2$ 層の構成。Shearsort は行を蛇行させ、列を揃え、末尾で奇数行を反転する。LAYER は同時比較の層だけを数え、最後の固定配線変更を含まない。[Bitonic](https://xlinux.nist.gov/dads/HTML/bitonicSort.html)・[Odd-even merge](https://www.hwlang.de/algorithmen/sortieren/networks/oemen.htm)・[Shearsort](https://pages.cs.wisc.edu/~tvrdik/15/html/Section15.html)
9. **漂流**　Stooge は重なる部分問題、Slowsort は最大値を除いた再帰。Bozo は異なる二点を無作為に交換、Bogo は一様な全体シャッフル。Stalin は定義の境界を見せる削除フィルター。[NIST Bozo](https://xlinux.nist.gov/dads/HTML/bozoSort.html)・[Bogo](https://xlinux.nist.gov/dads/HTML/bogosort.html)・[削除型の例](https://github.com/malhwiu/stalin-sort)
