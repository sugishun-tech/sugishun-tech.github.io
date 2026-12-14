"""Create programme notes and machine-readable cue sheet."""
from score import *
from collections import Counter
import csv
def tc(t):return f'{t//60:02}:{t%60:02}'
def index():
    doc=read()
    inputs=dict(random='無作為順列',ties='同値あり',ascending='昇順',almost='ほぼ昇順',reverse='逆順',skew='偏りあり',runs='長短の区間',organ='山型',small='5要素',beads='正整数',stairs='階段状')
    parts=[0,95,181,305,404]
    out=['# 転倒の庭　The Garden of Inversions','','全長 06:44　／　60 fps　／　48 kHz stereo','',
         '通し版は54チャプター。各行の時刻は場面の開始を表す。4K版の欄は巻番号と巻内の時刻。入力と実行記録は events.json.gz に収録した。','',
         '上の光点は左から右へ読んだ主配列。暖色が小さく寒色が大きい。等しい値には同じ基本色を与え、小さな点の並びで入力時の識別番号を刻んだ。比較の一瞬に現れる弧と、交換後もしばらく残る糸を追うと、探索と移動の違いが分かる。','',
         'CMP はキー比較の累積回数、INV は厳密な転倒数。ここでは比較の最終値と転倒数の初期値を併記した。安定欄の ○ は同値の入力順を保つ実装、– は保証なし。特定の入力で偶然順序が保たれた場合も – とした。','',
         '## 00:00　序曲','','Bubble Sort の同じ実行記録を、時間と空間を変えて提示する。']
    rows=[]
    for e,t in zip(SCENES,doc['scenes']):
        a=e['start'];k=t['keys'];n=len(k)
        vol=sum(x<=a for x in parts)
        if not rows or rows[-1]['chapter']!=e['ch']+1:
            roman,en,jp=CH[e['ch']]
            out+=['',f'## {tc(a)}　{roman}　{jp}　{en}','','|通し|4K 巻・時刻|方式|入力|N|CMP|初期 INV|安定|','|---|---|---|---|---:|---:|---:|:---:|']
        fn=e['fn'];type_=inputs[e['kind']]
        events=t['events'];cmp,sw=events[-1][4:6]
        inv=S.inversions(k,range(n))
        stable='○' if fn in STABLE else '対象外' if fn=='stalin' else '–'
        out.append(f'|{tc(a)}|{vol} · {tc(a-parts[vol-1])}|{e["name"]}|{type_}|{n}|{cmp}|{inv}|{stable}|')
        rows.append(dict(id=e['id'],chapter=e['ch']+1,start=tc(a),seconds=e['dur'],volume=vol,offset=tc(a-parts[vol-1]),name=e['name'],function=fn,input=e['kind'],N=n,out=len(t['out']),comparisons=cmp,swaps=sw,initial_inv=inv,final_inv=S.inversions(k,t['out']),events=len(events),layers=sum(x[0]=='layer' for x in events),stable=fn in STABLE,caption=e['jp']))
    out+=['','**06:04 の反例**　Stalin Sort は36個中24個を削除した。残る12個は入力の非減少部分列で、元の多重集合を保存しない。最長非減少部分列を求める保証もない。','','## 06:12　IX　同帰　UNISON','','第4巻の 01:07。32個の異なる値を同じ順に並べ、6方式を同じ上映時間に写した。各経路の進捗は独立に正規化している。','','|声部|初期 INV|終端 INV|CMP|明示交換|出力|','|---|---:|---:|---:|---:|---|']
    for t in doc['end']:
        e=t['events'][-1]
        out.append(f"|{NAMES[t['fn']]}|{S.inversions(t['keys'],range(32))}|{S.inversions(t['keys'],t['out'])}|{e[4]}|{e[5]}|0 … 31|")
    out+=['','## 対照して見る箇所','',
        '- 00:10 と 00:18。初期転倒数290。左右の走査順を変えても、隣接交換の回数はともに290。比較は585回と459回に分かれる。',
        '- 01:08 と 01:15。ほぼ整った同一入力で、通常挿入は84比較、二分挿入は160比較。正しい位置がすぐ隣なら、線形探索が短い。',
        '- 02:05。整列済みの列で先頭を基準に取り続ける IntroSort。小さい側の長さは毎回ゼロとなり、最終的にヒープへ切り替わる。',
        '- 03:29 前後。同じ64要素で、自然併合・TimSort・Powersort が既存の単調区間をどう利用するか。',
        '- 05:20 と 05:28。32本の線と15層を共有する二つのネットワーク。比較器の総数は191個と240個で異なる。','',
        '演奏時間で速度を比較することはできない。CMP は主配列・補助作業で行ったキー同士の比較を数える。添字の判定、桁の取り出し、度数計算、入力値域の取得、描画用の検査は含めない。明示交換は二点交換と並列交換の合計で、移動、書き込み、循環移送、再抽選を含まない。']
    Path('Programme.md').write_text('\n'.join(out)+'\n')
    with open('cues.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with open('chapters.txt','w')as f:
        f.write('00:00 転倒の庭\n')
        for r in rows:f.write(r['start']+' '+r['name']+'\n')
        f.write('06:12 六重奏 · Unison\n')
if __name__=='__main__':index()
