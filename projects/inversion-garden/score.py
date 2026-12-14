"""Film order, seeds and timebase. Times in seconds."""
import gzip, json, random, math, os
from pathlib import Path
import sorts as S
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
CH=[
('I','CONTACT','接触'),('II','MEMORY','記憶'),('III','DIVISION','分岐'),
('IV','GRAVITY','重力'),('V','CONFLUENCE','合流'),('VI','RADIATION','放射'),
('VII','SYNCHRONY','同期'),('VIII','ERRANCY','漂流'),('IX','UNISON','同帰')]
# id, screen title, n, distribution, duration, line
data="""1 bubble|Bubble Sort|36|random|8|隣り合う二つを比べる。最大の粒が右端へ抜ける。
1 cocktail|Cocktail Shaker Sort|36|random|6|往復するたびに、両岸から順序が決まる。
1 gnome|Gnome Sort|30|almost|6|交換すれば一歩戻り、整っていれば進む。
1 comb|Comb Sort|48|reverse|6|離れた二点をつなぎ、少しずつ間隔を縮める。
1 shell|Shell Sort|48|reverse|7|間隔ごとに別々の列を作り、挿入を繰り返す。
1 circle|Circle Sort|32|random|6|鏡の位置を比べ、鏡を半分に割る。
1 pancake|Pancake Sort|28|random|7|先頭から一気に裏返し、最大の粒を末尾へ送る。
2 select|Selection Sort|36|random|6|残りの最小値を探し、空いた先頭へ置く。
2 cycle|Cycle Sort|28|random|6|自分より小さい粒を数える。追い出した粒を次に運ぶ。
2 insert|Insertion Sort|42|almost|7|整った列を開いて、一粒ずつ差し込む。
2 binary|Binary Insertion Sort|42|almost|6|同じ入口を、二分探索で見つける。
2 library|Library Sort|48|random|7|隙間を残して差し込み、棚を倍に広げる。
2 patience|Patience Sort|48|random|7|載せられる最も左の山へ。山の頂から小さい順に取り出す。
3 quick|Quick Sort|64|random|8|一つの基準が、左右の行き先を分ける。
3 dual|Dual-Pivot Quick Sort|64|random|7|二つの境界が、三つの領域を生む。
3 three|Three-Way Quick Sort|64|ties|7|基準と等しい粒を中央に集め、再帰から外す。
3 pdq|PDQsort|72|organ|8|極端に偏った分割を検出し、規則的な並びを崩す。
3 intro|IntroSort|52|ascending|8|再帰の深さが限界に達すると、ヒープへ移る。
4 heap|Heap Sort|63|random|7|親が子を支配する。頂点を取り出し、空所を沈める。
4 ternary|Ternary Heap Sort|64|random|6|三つの子から最大のものを選ぶ。木は浅くなる。
4 weak|Weak Heap Sort|48|random|7|反転ビットが、比較すべき祖先を変える。
4 smooth|Smoothsort|54|almost|8|レオナルド数の大きさを持つ木が、結合し、ほどける。
4 tree|Tree Sort|42|random|7|小さければ左へ。木を左、根、右の順で読む。
4 avl|AVL Tree Sort|42|ascending|6|高さの差が開けば、枝を回転させて釣り合いを取る。
4 tournament|Tournament Sort|32|ties|7|勝者を取り出し、その経路だけを再戦させる。
5 topdown|Merge Sort|48|random|8|分けられなくなるまで分け、小さい方から一つに戻す。
5 bottom|Bottom-Up Merge Sort|48|random|6|一粒を一列とみなし、下から順に束ねる。
5 strand|Strand Sort|42|ties|6|単調な部分列を抜き出し、織り込む。
5 natural|Natural Merge Sort|64|runs|7|すでに整った区間を見つけ、隣同士を併合する。
5 tim|TimSort|64|runs|8|短い区間を伸ばし、片側が勝ち続けると探索を加速する。
5 power|Powersort|64|runs|8|隣り合う区間の中点が、二進表現の何桁目で分かれるか。
5 block|Block Sort|64|random|6|整列した小ブロックを先頭の値で並べ、境界を併合する。
5 grail|GrailSort|81|random|7|異なる鍵を先に抜き出し、列の中に作業場所を作る。
5 wiki|WikiSort|80|random|7|併合する列から鍵を借り、ブロックを通した後で戻す。
6 count|Counting Sort|52|ties|6|個数を積み上げると、書き込む位置が決まる。
6 pigeon|Pigeonhole Sort|52|ties|6|同じ値の粒は、同じ穴に入る。
6 bucket|Bucket Sort|64|skew|6|値域を区切り、それぞれの器で整列する。
6 flash|Flashsort|64|skew|7|最小値と最大値の間を区切り、循環置換で運ぶ。
6 lsd|LSD Radix Sort|64|random|8|下の桁から。同じ桁の中で、前の順序を守る。
6 msd|MSD Radix Sort|64|random|7|上の桁から。同じ接頭辞を持つ粒だけが次へ進む。
6 flag|American Flag Sort|64|random|7|桁ごとの区間を決め、配列の中で直接交換する。
6 radix_exchange|Radix Exchange Sort|64|random|6|一ビットずつ、零と一を両側に分ける。
6 bead|Bead Sort|44|beads|8|値を粒の数に変える。列ごとに落ちた粒を数え直す。
7 odd|Odd-Even Sort|32|reverse|7|奇数番と偶数番が交互に、隣へ手を伸ばす。
7 shear|Shearsort|64|random|8|行を蛇行させ、列を縦に通す。最後に蛇行をほどく。
7 batcher|Batcher Odd-Even Merge Sort|32|random|8|奇数列と偶数列を別々に併合し、隣の対を比べる。
7 bitonic|Bitonic Sort|32|random|9|昇る列と降りる列を合わせ、比較の間隔を半分にする。
8 stooge|Stooge Sort|12|random|6|前の三分の二、後ろの三分の二、もう一度前へ。
8 slow|Slowsort|12|random|7|両半分の最大値を比べ、末尾を除いて解き直す。
8 bozo|Bozo Sort|5|small|7|無作為な二点を交換する。整列するまで。
8 bogo|Bogo Sort|5|small|7|順列を丸ごと引き直す。整列するまで。
8 stalin|Stalin Sort|36|stairs|8|順序に反する粒を捨てた。残ったのは単調な部分列。"""
STABLE=set('bubble cocktail gnome insert binary library tree avl tournament topdown bottom strand natural tim power block grail wiki count pigeon bucket lsd msd bead odd'.split())
NAMES={}
def entries():
    start=10
    for idx,row in enumerate(data.splitlines()):
        a,name,n,kind,sec,jp=row.split('|')
        ch,fn=a.split()
        NAMES[fn]=name
        yield dict(id=idx+1,ch=int(ch)-1,fn=fn,name=name,n=int(n),kind=kind,dur=int(sec),start=start,jp=jp)
        start+=int(sec)
SCENES=list(entries())
FINAL=['bubble','shell','quick','heap','lsd','bitonic']
END=SCENES[-1]['start']+SCENES[-1]['dur']
DURATION=END+32
def makekeys(n,kind):
    r=random.Random(13061+n)
    a=list(range(n))
    if kind=='reverse':a.reverse()
    elif kind=='ties':a=[i%8 for i in a];r.shuffle(a)
    elif kind=='skew':a=[int(96*r.random()**2) for i in a]
    elif kind=='beads':a=[r.randrange(1,30) for i in a]
    elif kind=='almost':
        for _ in range(n//6):
            i=r.randrange(n-5);a[i],a[i+4]=a[i+4],a[i]
    elif kind=='runs':
        a=[i//2 for i in a]
        a=a[36:46]+a[:8]+a[50:64]+a[8:26][::-1]+a[46:50]+a[26:36]
    elif kind=='organ':a=[min(i,n-1-i) for i in a]
    elif kind=='small':a=[3,0,4,2,1]
    elif kind=='stairs':a=[i//2+r.randrange(10) for i in a]
    elif kind!='ascending':r.shuffle(a)
    return a
def trace(fn,k):
    seed={'bozo':3,'bogo':0}.get(fn,1729)
    t=S.Tape(k,seed).run(getattr(S,fn))
    return dict(fn=fn,keys=k,seed=seed,events=t.events,out=t.a)
def build():
    scenes=[trace(e['fn'],makekeys(e['n'],e['kind'])) for e in SCENES]
    end=[trace(f,makekeys(32,'random')) for f in FINAL]
    return dict(version=1,scenes=scenes,end=end)
def read():
    return json.loads(gzip.decompress(Path('events.json.gz').read_bytes()))
def timing(tr,dur):
    # density compression into a fixed shot. Each simultaneous layer = one tick.
    weight={'in':0,'end':0,'compare':.72,'put':.72,'read':.78,'swap':1.15,'seek':.85,
            'split':1.7,'write':3.5,'merge':2,'run':2,'break':3,'fallback':5,
            'digit':3,'shuffle':2.5,'layer':5,'slide':1.9,'drop':1.4,'fall':2.2}
    w=[weight.get(e[0],1.) for e in tr['events']]
    a=0;s=sum(w) or 1
    times=[0]
    for x in w[1:]:
        a+=x
        times.append(dur*(.075+.79*a/s))
    return times
if __name__=='__main__':
    doc=build()
    Path('events.json.gz').write_bytes(gzip.compress(json.dumps(doc,separators=(',',':')).encode(),mtime=0))
    for i,(e,t) in enumerate(zip(SCENES,doc['scenes'])):
        k=t['keys'];a=t['out']
        assert [k[j] for j in a]==sorted(k) or e['fn']=='stalin',e
        print(e['id'],e['fn'],len(t['events']),t['events'][-1][4:6],S.inversions(k,range(len(k))),[o[0] for o in t['events'] if o[0] in ['gallop','break','fallback']])
    print(END,DURATION)
