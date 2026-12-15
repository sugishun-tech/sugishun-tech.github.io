# 7分00秒～8分20秒　五次三次元多様体の平面切断

## どの次元を見ているか

同次座標で書いた Fermat 五次超曲面を

$$
 Q=\{[z_0:\dots:z_4]\in\mathbb{CP}^4\mid F(z)=\sum_{j=0}^4 z_j^5=0\}
$$

とする。各偏微分は $5z_j^4$ であり、射影空間で同時に消えない。従って $Q$ は滑らかで、複素次元は $4-1=3$、実次元は 6 である。随伴公式から $K_Q=\mathcal O_Q(5-5)\simeq\mathcal O_Q$ を得る。これは超弦理論の幾何学的コンパクト化で扱うカラビ・ヤウ三次元多様体の一例である。

映像では $Q$ を次の射影平面で切る。

$$
 z_3=\lambda z_1,\qquad z_4=\mu z_2,\qquad \lambda,\mu\in\mathbb R_{\ge0}.
$$

その切り口は複素 1 次元、実 2 次元の曲線である。射影曲線の方程式は

$$
 z_0^5+(1+\lambda^5)z_1^5+(1+\mu^5)z_2^5=0.
$$

係数はすべて非零で、座標の定数倍により全ての切り口が同じ平面五次曲線に同型になる。滑らかな射影平面曲線の種数公式から $g=(5-1)(5-2)/2=6$ を得る。種数はコンパクトな切り口についての主張である。スクリーン上で数えた穴にはこの解釈を適用できない。

## 25 通りの選択とその接合

$z_0\ne0$ の座標近傍で $z_0=-1$ と規格化する。$w=x+iy$ とおいて

$$
 0\le x\le\pi/2,\quad |y|\le1.68,\quad u=\cos^2 w,\quad \omega=e^{2\pi i/5}
$$

を使う。$a,b\in\{0,1,2,3,4\}$ の各組に対し

$$
 z_1=\frac{\omega^a(\cos w)^{2/5}}{(1+\lambda^5)^{1/5}},\qquad
 z_2=\frac{\omega^b(\sin w)^{2/5}}{(1+\mu^5)^{1/5}}
$$

とすれば、五乗と加法定理から $F=0$ が従う。複素べきは $\cos w,\sin w$ に主値を適用し、零のときは零とする。帯の内部で両者の実部は正である。$u$ と $1-u$ がともに零でない一般の点の上に $5\times5$ 通りの根がある。

$x=0$ では $\sin(iy)=i\sinh y$ なので、$y>0$ から $-y$ に移るとき $b$ を 1 増やせば同じ点に戻る。$x=\pi/2$ では $\cos(\pi/2+iy)=-i\sinh y$ から $a$ を 1 減らして接合する。添字は 5 を法として扱う。各境界の $y=0$ では一方の座標が零となり、五つの選択が一致する。

$|y|$ の上限で計算を打ち切るため、画面には曲線の有限部分が現れる。$z_0=0$ 上の 5 点とその近傍は省略した。発光する外縁の一部はこの打ち切りに由来する。

## 時刻と射影

- 7分00秒～7分12秒　$\lambda=\mu=0$ でひとつの枝を拡大する。
- 7分12秒～7分28秒　残る 24 通りの枝を順に加える。格子の密度を二段階で切り替え、重なる時間は輝度を配分する。
- 7分28秒～7分44秒　切り口を固定し、射影方向を動かす。
- 7分44秒～8分05秒　切断平面を動かす。`Deform` に実数 $\lambda,\mu$ の時間依存を記した。
- 8分05秒～8分20秒　初めの切断平面に戻り、射影方向をさらに変える。

`quintic.h` はまず $(z_1+i z_3,z_2-i z_4)$ を作り、成分ごとに位相を回して $(f,g)$ を得る。次の実線形写像でスクリーン平面と奥行き方向を決める。

$$
 U=f\cos A+g\sin A,\quad W=f\sin A-g\cos A,
$$

$$
 (X,Y,D)=\left(
 \operatorname{Re} U,\,
 \cos B\operatorname{Im} U+\sin B\operatorname{Re} W,\,
 \cos B\operatorname{Re} W-\sin B\operatorname{Im} U
 \right).
$$

`Camera::view` は $(X,Y)$ を回転し、縦横を独立に拡大する。$D$ は発光強度に用いる。動く光点は同じ曲線に沿う位置の目印で、色・輝度・映像時間は演出上の量である。交差の一部は射影によって生じる。ここでは代数多様体の点を計算しており、リッチ平坦計量、曲率、粒子の運動、弦の世界面の時間発展はいずれも計算していない。

## 検算

ソースのディレクトリで次を実行する。

```sh
g++ -std=c++17 -O3 check_quintic.cpp -o check_quintic
./check_quintic
```

検査対象は 24 fps で 80 秒間の全 1,920 時刻について 25 枝すべての $25\times49$ 個の格子点、及び最初の枝の固定高密度格子 $97\times193$ 点である。非表示の枝も含む。展開後の五つの同次座標を元の多項式に直接代入する。別に半角公式を使って $u$ と $1-u$ を再計算し、境界の接合も照合する。判定は浮動小数点での整合性試験で、格子間を補間した線分や映像のピクセルは含まない。

| 項目 | 制作時の最大値 |
|---|---:|
| 延べ検査点数 | 58,818,721 |
| $\lvert F\rvert$ | $2.81\times10^{-14}$ |
| $\lvert F\rvert/\sum_j\lvert z_j\rvert^5$ | $1.88\times10^{-15}$ |
| 半角公式による照合の差 | $9.28\times10^{-15}$ |
| 接合点の座標差 | $3.15\times10^{-16}$ |

値は上記コマンドで得た値を有効 3 桁で上方に丸めたもの。処理系や最適化によって末尾に差が出る。

## 参考資料

- Andrew J. Hanson, [Illustrating String Theory Using Fermat Surfaces](https://app.icerm.brown.edu/materials/Slides/sp-f19-w1/Illustrating_String_Theory_Using_Fermat_Surfaces_%5D_Andrew_Hanson%2C_Indiana_University%2C_Bloomington.pdf)（複素三角関数によるパラメータ表示）
- [Lectures on Riemannian Geometry, Part II](https://www.phys.uu.nl/~vandoren/MRIlectures.pdf)（五次超曲面とカラビ・ヤウ多様体）
- The Stacks Project, [Lemma 53.9.3](https://stacks.math.columbia.edu/tag/0BYD)（平面曲線の種数公式）
