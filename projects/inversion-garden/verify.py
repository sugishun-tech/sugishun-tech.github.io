"""Test the algorithms independently from the film, then replay every actual tape."""
from score import *
from itertools import product,permutations
from collections import Counter
import hashlib
def check(fn,k,a):
    if fn=='stalin':
        out=[]
        for j,v in enumerate(k):
            if not out or k[out[-1]]<=v:out.append(j)
        assert a==out
    else:
        assert sorted(a)==list(range(len(k))),('preservation',fn,k,a)
        assert [k[i] for i in a]==sorted(k),('order',fn,k,a)
        if fn in STABLE:
            assert a==sorted(a,key=lambda i:(k[i],i)),('stability',fn,k,a)

def cases(fn):
    rng=random.Random(702031)
    if fn=='shear':sizes=[0,1,4,16,64]
    elif fn in ('bitonic','batcher'):sizes=[0,1,2,4,8,16,32,64,128]
    elif fn in ('bogo','bozo'):sizes=range(6)
    elif fn in ('slow','stooge'):sizes=range(11)
    else:sizes=list(range(11))+[15,16,17,23,31,32,33,48,52,63,64,65,81,99,127]
    for n in sizes:
        if n<=5:
            yield from permutations(range(n))
            yield from product(range(3),repeat=n)
        a=list(range(n))
        yield a;yield a[::-1];yield [0]*n
        for m in (2,5,13,max(1,n)):
            for _ in range(3):
                yield rng.choices(range(m),k=n)
        rng.shuffle(a)
        yield a
def tests():
    result={}
    for e in SCENES:
        fn=e['fn'];cnt=0;ties=0
        for k in cases(fn):
            t=S.Tape(k,1803+cnt,False).run(getattr(S,fn))
            check(fn,k,t.a)
            if len(k)>len(set(k)):ties+=1
            cnt+=1
        result[fn]=[cnt,ties]
    return result
def replay(t):
    k=t['keys'];a=list(range(len(k)));lastC=lastS=0
    for op,i,j,d,c,s,z in t['events']:
        nc=ns=0
        if op in ('compare','seek'):
            assert 0<=i<len(a) and 0<=j<len(a)
            nc=1
        if op=='swap':ns=1
        if op=='layer':
            used=set()
            for p,q,b in z:
                assert p!=q and p not in used and q not in used
                used.update([p,q])
                assert b==int(k[a[p]]>k[a[q]])
                nc+=1;ns+=b
        assert c==lastC+nc and s==lastS+ns,(t['fn'],op)
        lastC,lastS=c,s
        if S.apply(a,[op,i,j,d,c,s,z]) and t['fn']!='stalin':
            assert sorted(a)==list(range(len(k)))
    assert a==t['out']
    check(t['fn'],k,a)
    assert S.inversions(k,a)==0
    if t['fn']=='stalin':assert len(a)<len(k)
def networks():
    # Bit-packed exhaustive binary tests of these *particular* comparator networks.
    results={}
    for fn in ('bitonic','batcher','odd','shear'):
        n=16
        mask=(1<<(1<<n))-1
        ones=[mask//((1<<(1<<j))+1) for j in range(n)]
        tape=trace(fn,[0]*16)
        for op,i,j,_,_,_,data in tape['events']:
            if op=='layer':
                for a,b,_ in data:ones[a],ones[b]=ones[a]&ones[b],ones[a]|ones[b]
            if op=='swap':ones[i],ones[j]=ones[j],ones[i]
        assert all(x&~y==0 for x,y in zip(ones,ones[1:]))
        results[fn]=2**16
    return results
def validate():
    doc=read()
    assert json.loads(json.dumps(build()))==doc
    stats=tests()
    for t in doc['scenes']+doc['end']:replay(t)
    assert len({tuple(d['keys'])for d in doc['end']})==1
    assert len({tuple(d['out'])for d in doc['end']})==1
    seen={e[0] for t in doc['scenes'] for e in t['events']}
    assert {'fallback','break','gallop','power','digit'}<=seen
    for sc,t in zip(SCENES,doc['scenes']):
        times=timing(t,sc['dur'])
        assert times==sorted(times) and times[-1]<sc['dur']
        if sc['fn'] in {'bubble','gnome','cocktail','odd'}:
            assert S.inversions(t['keys'],range(sc['n']))==t['events'][-1][5]
    counts=[len(t['events'])for t in doc['scenes']]
    res=dict(cases=stats,regular_tests=sum(x[0] for x in stats.values()),tie_tests=sum(stats[f][1]for f in STABLE),
             networks=networks(),scenes=len(counts),stable_implementations=len(STABLE),
             events=sum(counts),coda_events=sum(len(t['events'])for t in doc['end']),
             tests='PASS',tape_sha256=hashlib.sha256(Path('events.json.gz').read_bytes()).hexdigest())
    Path('tests.json').write_text(json.dumps(res,indent=2)+'\n')
    print(json.dumps({k:v for k,v in res.items() if k!='cases'},indent=2))
if __name__=='__main__':validate()
