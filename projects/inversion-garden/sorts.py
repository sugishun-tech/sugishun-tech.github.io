"""Sorting on immutable item IDs. Keys may tie. All ranges are half open."""
import math, random
from collections import deque

class Tape:
    def __init__(self, keys, seed=1729, record=True):
        self.k=list(keys)
        self.a=list(range(len(keys)))
        self.n=len(keys)
        self.rng=random.Random(seed)
        self.rec=record
        self.c=self.s=self.d=0
        self.events=[]
        self.e('in')
    def e(self, op, i=-1, j=-1, data=None):
        if self.rec:
            self.events.append([op,i,j,self.d,self.c,self.s,data])
    def cmp(self,i,j,op='compare'):
        self.c+=1
        self.e(op,i,j)
        a,b=self.v(i),self.v(j)
        return (a>b)-(a<b)
    def v(self,i):
        return self.k[self.a[i]]
    def swap(self,i,j):
        if i==j: return
        self.a[i],self.a[j]=self.a[j],self.a[i]
        self.s+=1
        self.e('swap',i,j)
    def test(self,i,j):
        if self.cmp(i,j)>0: self.swap(i,j)
    def commit(self,l,ids,op='write'):
        self.a[l:l+len(ids)]=ids
        self.e(op,l,l+len(ids)-1,list(ids))
    def move(self,i,j): # stable rotation
        if i!=j:
            self.a.insert(j,self.a.pop(i))
            self.e('slide',i,j)
    def rev(self,l,r):
        self.e('reverse',l,r-1)
        for i in range((r-l)//2): self.swap(l+i,r-1-i)
    def layer(self,pairs):
        changed=[]
        used=set()
        for i,j in pairs:
            assert i!=j and i not in used and j not in used
            used.update([i,j])
            self.c+=1
            if self.v(i)>self.v(j):
                changed.append([i,j,1])
                self.a[i],self.a[j]=self.a[j],self.a[i]
                self.s+=1
            else: changed.append([i,j,0])
        if changed:self.e('layer',pairs[0][0],pairs[0][1],changed)
    def run(self,fn):
        if self.n>1:fn(self)
        self.d=0
        self.e('end')
        return self

def bubble(t):
    for r in range(t.n-1,0,-1):
        prev=t.s
        for j in range(r):t.test(j,j+1)
        t.e('fix',r)
        if t.s==prev:break

def cocktail(t):
    l,r=0,t.n-1
    while l<r:
        p=t.s
        for i in range(l,r):t.test(i,i+1)
        t.e('fix',r)
        r-=1
        if p==t.s:break
        for i in range(r,l,-1):t.test(i-1,i)
        t.e('fix',l)
        l+=1

def gnome(t):
    i=1
    while i<t.n:
        if i==0 or t.cmp(i-1,i)<=0:i+=1
        else:
            t.swap(i-1,i)
            i-=1

def comb(t):
    gap=t.n
    more=True
    while more or gap>1:
        gap=max(1,gap*10//13)
        t.e('gap',0,gap)
        p=t.s
        for i in range(t.n-gap):t.test(i,i+gap)
        more=t.s!=p

def shell(t):
    gap=t.n//2
    while gap:
        t.e('gap',0,gap)
        for i in range(gap,t.n):
            while i>=gap and t.cmp(i-gap,i)>0:
                t.swap(i-gap,i)
                i-=gap
        gap//=2

def select(t):
    for i in range(t.n-1):
        m=i
        for j in range(i+1,t.n):
            if t.cmp(m,j,'seek')>0:m=j
        t.swap(m,i)
        t.e('fix',i)

def cycle(t):
    # The held record occupies the start slot in the projected permutation.
    for i in range(t.n-1):
        for _ in range(t.n+1):
            p=i+sum(t.cmp(j,i,'seek')<0 for j in range(i+1,t.n))
            if p==i:break
            while t.cmp(i,p)==0:p+=1
            t.a[i],t.a[p]=t.a[p],t.a[i]
            t.e('carry',i,p)
        else:raise AssertionError('cycle')
        t.e('close',i)

def pancake(t):
    for r in range(t.n,1,-1):
        m=0
        for i in range(1,r):
            if t.cmp(m,i,'seek')<0:m=i
        if m!=r-1:
            if m:t.rev(0,m+1)
            t.rev(0,r)
        t.e('fix',r-1)

def insert(t,l=0,r=None,binary=False,start=None,limit=None):
    count=0
    for i in range(start or l+1,t.n if r is None else r):
        a,b=l,i
        if binary:
            while a<b:
                m=(a+b)//2
                if t.cmp(m,i,'seek')<=0:a=m+1
                else:b=m
            b=a
        else:
            while b>l and t.cmp(b-1,i)>0:b-=1
        t.move(i,b)
        count+=i-b
        if limit is not None and count>limit:return False
    return True

def binary(t):insert(t,binary=True)

def library(t):
    # Gapped shelves, doubling rounds. Entries are indices into the input.
    slots=[0,None]
    for i in range(1,t.n):
        if i&(i-1)==0:
            B=[x for x in slots if x!=None]
            slots=[None]*(4*i)
            for z,x in enumerate(B):slots[4*z+1]=x
            t.e('shelf',0,i-1,slots.copy())
        l,r=0,len(slots)
        while l<r:
            m=j=(l+r)//2
            while j>=l and slots[j]==None:j-=1
            if j<l or t.cmp(slots[j],i,'seek')<=0:l=m+1
            else:r=j
        h=l
        while h<len(slots) and slots[h]!=None:h+=1
        if h==len(slots):
            h=l-1
            while slots[h]!=None:h-=1
            slots[h:l-1]=slots[h+1:l]
            l-=1
        else:slots[l+1:h+1]=slots[l:h]
        slots[l]=i
        t.e('shelf',i,-1,slots.copy())
    t.commit(0,[x for x in slots if x!=None])

def merge(t,l,m,r,gallop=False):
    if l>=m or m>=r:return
    t.e('merge',l,r-1,m)
    i,j=l,m
    a=[]
    last=-1
    win=0
    def put(p):
        t.e('put',p,l+len(a))
        a.append(t.a[p])
    while i<m and j<r:
        left=t.cmp(i,j)<=0
        win=win+1 if last==left else 1
        last=left
        if left:put(i);i+=1
        else:put(j);j+=1
        if gallop and win>=4 and i<m and j<r:
            q,stop,y=(i,m,j) if left else (j,r,i)
            t.e('gallop',q,y)
            h=1
            while q+h-1<stop and t.cmp(q+h-1,y,'seek')<int(left):h*=2
            low,hi=q+h//2,min(stop,q+h)
            while low<hi:
                z=(low+hi)//2
                if t.cmp(z,y,'seek')<int(left):low=z+1
                else:hi=z
            for p in range(q,low):put(p)
            if left:i=low
            else:j=low
            win=0
    for p in range(i,m):put(p)
    for p in range(j,r):put(p)
    t.commit(l,a)

def topdown(t):
    def f(l,r,d):
        if r-l<2:return
        t.d=d
        m=(l+r)//2
        t.e('split',l,r-1,m)
        f(l,m,d+1);f(m,r,d+1)
        t.d=d
        merge(t,l,m,r)
    f(0,t.n,0)

def bottom(t):
    w=1
    while w<t.n:
        for l in range(0,t.n-w,w*2):merge(t,l,l+w,min(l+2*w,t.n))
        w*=2

def runs(t,minrun=1):
    i=0
    while i<t.n:
        j=i+1
        if j<t.n:
            down=t.cmp(i,j)>0
            j+=1
            while j<t.n and (t.cmp(j-1,j)>0)==down:j+=1
            if down:t.rev(i,j)
        r=max(j,min(i+minrun,t.n))
        insert(t,i,r,True,j)
        t.e('run',i,r-1)
        yield i,r
        i=r

def natural(t):
    q=list(runs(t))
    while len(q)>1:
        qq=[]
        for i in range(0,len(q),2):
            l,m=q[i]
            if i+1<len(q):
                r=q[i+1][1];merge(t,l,m,r);m=r
            qq.append((l,m))
        q=qq

def tim(t):
    stack=[]
    def join(z):
        l,m=stack[z]
        r=stack[z+1][1]
        merge(t,l,m,r,True)
        stack[z:z+2]=[(l,r)]
    u=t.n
    carry=0
    while u>=12:carry|=u&1;u>>=1
    for run in runs(t,u+carry):
        stack.append(run)
        while len(stack)>1:
            s=[j-i for i,j in stack]
            z=len(s)-2
            if (z>0 and s[z-1]<=s[z]+s[z+1]) or (z>1 and s[z-2]<=s[z-1]+s[z]):
                if s[z-1]<s[z+1]:z-=1
            elif s[z]>s[z+1]:break
            join(z)
    while len(stack)>1:
        z=len(stack)-2
        if z and stack[z-1][1]-stack[z-1][0]<stack[-1][1]-stack[-1][0]:z-=1
        join(z)

def power(t):
    stack=[]
    it=runs(t)
    l,m=next(it)
    for a,r in it:
        h=1
        while ((l+m)<<h)//(2*t.n)==((m+r)<<h)//(2*t.n):h+=1
        t.e('power',m-1,m,h)
        while stack and stack[-1][0]>h:
            _,b=stack.pop()
            merge(t,b,l,m)
            l=b
        stack.append((h,l))
        l,m=a,r
    while stack:
        _,b=stack.pop()
        merge(t,b,l,m)
        l=b

def strand(t):
    # Extract a nondecreasing subsequence, merge into prefix, repeat.
    l=0
    while l<t.n:
        j=l+1
        for i in range(l+1,t.n):
            if t.cmp(j-1,i)<=0:
                t.move(i,j);j+=1
        t.e('run',l,j-1)
        merge(t,0,l,j)
        l=j

def heap(t,l=0,r=None,arity=2):
    if r==None:r=t.n
    def sift(i,b):
        while arity*i+1<b:
            k=i
            for j in range(arity*i+1,min(b,arity*i+arity+1)):
                if t.cmp(l+k,l+j)<0:k=j
            if k==i:break
            t.swap(l+i,l+k)
            i=k
    for i in range((r-l-2)//arity,-1,-1):sift(i,r-l)
    for j in range(r-l-1,0,-1):
        t.swap(l,l+j);t.e('fix',l+j)
        sift(0,j)
def ternary(t):heap(t,arity=3)

def weak(t):
    bits=[0]*t.n
    def join(i,j):
        if t.cmp(i,j)<0:
            t.swap(i,j);bits[j]^=1
            t.e('bit',i,j,bits[j])
    for j in range(t.n-1,0,-1):
        x=j
        while (x&1)==bits[x//2]:x//=2
        join(x//2,j)
    for b in range(t.n-1,0,-1):
        t.swap(0,b);t.e('fix',b)
        if b==1:break
        x=1
        while 2*x+bits[x]<b:x=2*x+bits[x]
        while x:
            join(0,x)
            x//=2

def smooth(t):
    # Explicit Leonardo forest. Maintain ordered roots even during construction.
    L=[1,1]
    while L[-1]<t.n:L.append(L[-2]+L[-1]+1)
    forest=[]
    def repair(h):
        x,k=forest[h]
        while h:
            p=forest[h-1][0]
            if t.cmp(p,x)<=0:break
            if k>=2 and (t.cmp(p,x-1)<0 or t.cmp(p,x-1-L[k-2])<0):break
            t.swap(p,x)
            h-=1
            x,k=forest[h]
        while k>=2:
            a,b=x-1-L[k-2],x-1
            y,m=(a,k-1) if t.cmp(a,b)>=0 else (b,k-2)
            if t.cmp(x,y)>=0:break
            t.swap(x,y)
            x,k=y,m
    for x in range(t.n):
        if len(forest)>=2 and forest[-2][1]==forest[-1][1]+1:
            forest.pop()
            k=forest.pop()[1]+1
        else:k=0 if forest and forest[-1][1]==1 else 1
        forest.append((x,k))
        t.e('forest',x-L[k]+1,x,forest.copy())
        repair(len(forest)-1)
    while forest:
        x,k=forest.pop()
        t.e('fix',x)
        if k>=2:
            forest.extend([(x-1-L[k-2],k-1),(x-1,k-2)])
            t.e('forest',x-L[k]+1,x-1,forest.copy())
            repair(len(forest)-2)
            repair(len(forest)-1)

def quick_impl(t,mode):
    def f(l,r,d,bad):
        if r-l<2:return
        t.d=d
        if mode in ('intro','pdq'):
            if r-l<=6:insert(t,l,r);return
            if bad<=0:
                t.e('fallback',l,r-1)
                heap(t,l,r);return
        if mode=='dual':
            t.test(l,r-1)
            t.e('pivot',l,r-1)
            u,v=l+1,r-2
            i=u
            while i<=v:
                if t.cmp(i,l)<0:t.swap(u,i);u+=1
                elif t.cmp(i,r-1)>0:t.swap(i,v);v-=1;continue
                i+=1
            u-=1;v+=1
            t.swap(l,u);t.swap(r-1,v)
            t.e('fix',u);t.e('fix',v)
            f(l,u,d+1,bad);f(u+1,v,d+1,bad);f(v+1,r,d+1,bad)
            return
        if mode=='pdq':
            mid=(l+r)//2
            t.test(l,mid);t.test(mid,r-1);t.test(l,mid);t.swap(l,mid)
        elif mode!='intro':t.swap(l,(l+r)//2)
        t.e('pivot',l,r-1)
        if mode=='three' or (mode=='pdq' and l>0 and t.cmp(l-1,l)==0):
            i=a=l+1;b=r
            while i<b:
                c=t.cmp(i,l)
                if c<0:t.swap(i,a);a+=1
                elif c>0:b-=1;t.swap(i,b);continue
                i+=1
            t.swap(l,a-1)
            t.e('equal',a-1,b-1)
            f(l,a-1,d+1,bad);f(b,r,d+1,bad)
            return
        i,j=l+1,r-1
        p=t.s
        while True:
            while i<=j and t.cmp(i,l)<0:i+=1
            while j>=i and t.cmp(j,l)>=0:j-=1
            if i>j:break
            t.swap(i,j);i+=1;j-=1
        clean=p==t.s
        t.swap(l,j)
        t.e('fix',j)
        if mode=='intro':bad-=1
        if mode=='pdq':
            if 8*min(j-l,r-j-1)<r-l:
                t.e('break',l,r-1)
                bad-=1
                for a,b in [(l,j),(j+1,r)]:
                    q=(b-a)//4
                    if q:
                        t.swap(a,a+q);t.swap(b-1,b-1-q)
            elif clean and insert(t,l,j,limit=5) and insert(t,j+1,r,limit=5):return
        f(l,j,d+1,bad)
        f(j+1,r,d+1,bad)
    f(0,t.n,0,(t.n.bit_length()-1)*(2 if mode=='intro' else 1))

def quick(t):quick_impl(t,'quick')
def dual(t):quick_impl(t,'dual')
def three(t):quick_impl(t,'three')
def intro(t):quick_impl(t,'intro')
def pdq(t):quick_impl(t,'pdq')

def rotate_merge(t,l,m,r,buf=None,B=1):
    # Skip ordered prefixes, then rotate a prefix of B into A.
    while l<m<r:
        if t.cmp(l,m)<=0:l+=1;continue
        end=m+1
        while end<min(r,m+B) and t.cmp(end,l)<0:end+=1
        n=end-m
        t.e('block',l,end-1,n)
        if buf is None:
            t.rev(l,m);t.rev(m,end);t.rev(l,end)
        else:
            for h in range(n):t.swap(buf+h,m+h)
            for j in range(m-1,l-1,-1):t.swap(j,j+n)
            for h in range(n):t.swap(buf+h,l+h)
        l+=n;m=end

def block(t):
    # External square-root block variant. Sort each block, then select
    # whole blocks by head and merge the unsettled suffix in block chunks.
    B=math.isqrt(t.n)
    for i in range(0,t.n,B):insert(t,i,min(i+B,t.n))
    block_heads(t,0,t.n,B,None)

def block_heads(t,l,r,B,buf):
    # A stable block ordering with explicit block labels as side data.
    end=l+(r-l)//B*B
    tags=list(range((end-l)//B))
    for i in range(len(tags)):
        j=i
        for z in range(i+1,len(tags)):
            c=t.cmp(l+j*B,l+z*B,'seek')
            if c>0 or (c==0 and tags[z]<tags[j]):j=z
        if i!=j:
            tags[i],tags[j]=tags[j],tags[i]
            t.e('block',l+i*B,l+j*B,tags.copy())
            for h in range(B):t.swap(l+i*B+h,l+j*B+h)
    # Stable in relation to the original left/right run, including equal tails.
    provenance={t.a[l+i*B+h]:tag for i,tag in enumerate(tags) for h in range(B)}
    for m in range(l+B,end+1,B):
        e=min(m+B,r)
        if m==e:break
        first=m
        def after(a,b):
            c=t.cmp(a,b)
            return c>0 or (c==0 and provenance.get(t.a[a],len(tags))>provenance.get(t.a[b],len(tags)))
        while first>l and after(first-1,m):first-=1
        if first==m:continue
        t.e('merge',first,e-1,m)
        if buf is None:
            arr=[]
            i,j=first,m
            while i<m or j<e:
                if j==e or (i<m and not after(i,j)):p=i;i+=1
                else:p=j;j+=1
                t.e('put',p,first+len(arr))
                arr.append(t.a[p])
            t.commit(first,arr)
        else:
            for h in range(e-m):t.swap(buf+h,m+h)
            a,b=m-1,buf+e-m-1
            for j in range(e-1,first-1,-1):
                if b<buf:break
                if a>=first and after(a,b):t.swap(j,a);a-=1
                else:t.swap(j,b);b-=1

def collect(t,l,r,need):
    count=0
    for i in range(l,r):
        a,b=l,l+count
        while a<b:
            mid=(a+b)//2
            if t.cmp(mid,i,'seek')<0:a=mid+1
            else:b=mid
        if a==l+count or t.cmp(a,i)!=0:
            t.move(i,a);count+=1
            t.e('key',a,l+count-1)
            if count==need:break
    return count

def grail(t):
    B=1
    while B*B<t.n:B*=2
    need=B+(t.n+B-1)//B
    k=collect(t,0,t.n,need)
    if k<need:
        rotate_merge_fallback(t,k)
        return
    for l in range(k,t.n,B):insert(t,l,min(t.n,l+B))
    w=B
    while w<t.n-k:
        for l in range(k,t.n-w,2*w):
            block_heads(t,l,min(l+2*w,t.n),B,k-B)
        w*=2
    insert(t,0,k)
    rotate_merge(t,0,k,t.n,None,B)

def rotate_merge_fallback(t,k):
    w=1
    while w<t.n:
        for i in range(k,t.n-w,2*w):
            rotate_merge(t,i,i+w,min(i+2*w,t.n),None,w)
        w*=2
    rotate_merge(t,0,k,t.n,None,max(1,k))

def wiki(t):
    # Even run lengths at each level. Pull distinct keys locally from A,
    # roll its blocks across B, then redistribute the borrowed keys.
    nr=1
    while nr*8<=t.n:nr*=2
    for i in range(nr):insert(t,i*t.n//nr,(i+1)*t.n//nr,binary=True)
    while nr>1:
        for i in range(0,nr,2):
            l,m,r=[(i+h)*t.n//nr for h in range(3)]
            if t.cmp(m-1,m)<=0:continue
            B=math.isqrt(m-l)
            k=collect(t,l,m,B)
            p=l+k
            while p<m and m<r:
                q=min(m,p+k)
                # Move all B strictly smaller than the last key of this block.
                z=m
                while z<r and t.cmp(z,q-1,'seek')<0:z+=1
                t.e('block',p,q-1,z-m)
                if z>m:
                    if q!=m:t.rev(q,m);t.rev(m,z);t.rev(q,z)
                    rotate_merge(t,p,q,q+z-m,l,k)
                    q+=z-m;m=z
                p=q
            insert(t,l,l+k)
            rotate_merge(t,l,l+k,r,None,B)
        nr//=2

def tree_impl(t,avl=False):
    children=[[-1,-1] for _ in t.a]
    ht=[1]*t.n
    def h(x):return 0 if x<0 else ht[x]
    def upd(x):ht[x]=max(map(h,children[x]))+1
    def rotate(x,s):
        y=children[x][s]
        children[x][s]=children[y][1-s];children[y][1-s]=x
        upd(x);upd(y)
        t.e('rotate',x,y)
        return y
    def add(x,i,d):
        t.d=d
        if x<0:return i
        b=int(t.cmp(i,x,'seek')>=0)
        children[x][b]=add(children[x][b],i,d+1)
        upd(x)
        y=children[x][b]
        if avl and h(y)-h(children[x][1-b])>1:
            if h(children[y][b])<h(children[y][1-b]):children[x][b]=rotate(y,1-b)
            x=rotate(x,b)
        return x
    root=-1
    for i in range(t.n):
        root=add(root,i,0)
        t.e('tree',root,i,[v.copy() for v in children[:i+1]])
    order=[]
    def read(i,d):
        if i<0:return
        read(children[i][0],d+1)
        t.d=d;t.e('put',i,len(order));order.append(i)
        read(children[i][1],d+1)
    read(root,0)
    t.commit(0,order)
def tree(t):tree_impl(t)
def avl(t):tree_impl(t,True)

def tournament(t):
    m=1<<(t.n-1).bit_length()
    a=[-1]*m+t.a+[-1]*(m-t.n)
    def battle(x):
        u,v=a[x*2:x*2+2]
        a[x]=v if u<0 else u if v<0 or t.cmp(u,v)<=0 else v
    for i in range(m-1,0,-1):battle(i)
    out=[]
    while a[1]>=0:
        i=a[1]
        t.e('winner',i,len(out),a[1:].copy())
        out.append(i);i+=m;a[i]=-1
        while i>1:i//=2;battle(i)
    t.commit(0,out)

def patience(t):
    piles=[]
    for i in range(t.n):
        a,b=0,len(piles)
        while a<b:
            m=(a+b)//2
            if t.cmp(piles[m][-1],i,'seek')<0:a=m+1
            else:b=m
        if a==len(piles):piles.append([])
        piles[a].append(i)
        t.e('pile',i,a,[p.copy() for p in piles])
    out=[]
    while piles:
        j=0
        for h in range(1,len(piles)):
            if t.cmp(piles[h][-1],piles[j][-1])<0:j=h
        x=piles[j].pop()
        if not piles[j]:piles.pop(j)
        t.e('put',x,len(out))
        out.append(x)
    t.commit(0,out)

def count(t):
    his=[0]*(max(t.k)+1)
    for i in range(t.n):
        his[t.v(i)]+=1;t.e('read',i,-1,t.v(i))
    for i in range(1,len(his)):his[i]+=his[i-1]
    out=[None]*t.n
    for i in reversed(range(t.n)):
        x=t.v(i);his[x]-=1
        out[his[x]]=i;t.e('put',i,his[x])
    t.commit(0,out)

def scatter(t,l,r,classes,fn):
    bins=[[] for i in range(classes)]
    for i in range(l,r):
        x=fn(i)
        t.e('bin',i,-1,x)
        bins[x].append(i)
    out=[];parts=[]
    for b in bins:
        a=l+len(out)
        for i in b:
            t.e('put',i,l+len(out))
            out.append(t.a[i])
        if b:parts.append((a,l+len(out)))
    t.commit(l,out)
    return parts

def pigeon(t):scatter(t,0,t.n,max(t.k)+1,t.v)
def bucket(t):
    m=math.isqrt(t.n);w=max(t.k)+1
    for l,r in scatter(t,0,t.n,m,lambda i:t.v(i)*m//w):
        insert(t,l,r)

def lsd(t):
    for shift in range(0,max(t.k).bit_length(),2):
        t.e('digit',0,t.n-1,shift)
        scatter(t,0,t.n,4,lambda i:(t.v(i)>>shift)&3)

def in_place(t,l,r,M,fn):
    hist=[0]*M
    for i in range(l,r):
        x=fn(i);hist[x]+=1
        t.e('bin',i,-1,x)
    parts=[]
    a=l
    for h in hist:parts.append((a,a+h));a+=h
    head=[a for a,b in parts]
    for x,(a,b) in enumerate(parts):
        while head[x]<b:
            j=head[x];y=fn(j)
            if x!=y:t.swap(j,head[y])
            head[y]+=1
    return parts
def msd_impl(t,inplace):
    def f(l,r,shift,d):
        if r-l<=1 or shift<0:return
        t.d=d;t.e('digit',l,r-1,shift)
        for a,b in (in_place if inplace else scatter)(t,l,r,4,lambda i:(t.v(i)>>shift)&3):
            f(a,b,shift-2,d+1)
    f(0,t.n,2*((max(t.k).bit_length()-1)//2),0)
def msd(t):msd_impl(t,False)
def flag(t):msd_impl(t,True)

def flash(t):
    a=b=0
    for j in range(1,t.n):
        if t.cmp(j,a)<0:a=j
        if t.cmp(j,b)>0:b=j
    u,v=t.v(a),t.v(b)
    if u==v:return
    m=max(2,int(t.n*.32))
    fn=lambda i:(t.v(i)-u)*(m-1)//(v-u)
    R=[0]*m
    for i in range(t.n):
        j=fn(i);R[j]+=1;t.e('bin',i,-1,j)
    for i in range(1,m):R[i]+=R[i-1]
    t.swap(0,b)
    j=0
    for _ in range(t.n):
        while j<t.n and j>=R[fn(j)]:j+=1
        if j==t.n:break
        while True:
            k=fn(j);R[k]-=1
            t.a[j],t.a[R[k]]=t.a[R[k]],t.a[j]
            t.e('carry',j,R[k])
            if j==R[k]:break
    insert(t)

def bead(t):
    # Nonnegative integers. Retain FIFO labels in a separate ledger.
    queues={}
    for i,x in enumerate(t.k):
        queues.setdefault(x,deque()).append(i)
        t.e('read',i,-1,x)
    rows=[0]*t.n
    for col in range(max(t.k)):
        s=sum(x>col for x in t.k)
        for i in range(t.n-s,t.n):rows[i]+=1
        t.e('fall',t.n-s,t.n-1,[col,s])
    out=[]
    for i,x in enumerate(rows):
        j=queues[x].popleft()
        out.append(j);t.e('put',j,i)
    t.commit(0,out)

def odd(t):
    for k in range(t.n):t.layer([(i,i+1) for i in range(k%2,t.n-1,2)])
def bitonic(t):
    assert not (t.n&(t.n-1))
    k=2
    while k<=t.n:
        j=k//2
        while j:
            t.layer([(i,i^j) if not i&k else (i^j,i) for i in range(t.n) if i<(i^j)])
            j//=2
        k*=2
def batcher(t):
    assert not (t.n&(t.n-1))
    p=1
    while p<t.n:
        k=p
        while k:
            t.layer([(i,i+k) for j in range(k%p,t.n-k,2*k)
                     for i in range(j,j+k) if i//(2*p)==(i+k)//(2*p)])
            k//=2
        p*=2

def shear(t):
    m=math.isqrt(t.n)
    assert m*m==t.n and not m&(m-1)
    for phase in range(m.bit_length()*2-1):
        for k in range(m):
            pairs=[]
            for j in range(m):
                for i in range(k%2,m-1,2):
                    if phase%2:pairs.append((i*m+j,(i+1)*m+j))
                    else:
                        a=j*m+i;pairs.append((a+1,a) if j&1 else (a,a+1))
            t.layer(pairs)
    for j in range(1,m,2):t.rev(j*m,(j+1)*m)

def stooge(t):
    def f(l,r,d):
        t.d=d;t.e('split',l,r)
        t.test(l,r)
        if r-l>=2:
            m=(r-l+1)//3
            f(l,r-m,d+1);f(l+m,r,d+1);f(l,r-m,d+1)
    f(0,t.n-1,0)
def slow(t):
    def f(l,r,d):
        if r<=l:return
        m=(l+r)//2
        t.d=d;t.e('split',l,r,m)
        f(l,m,d+1);f(m+1,r,d+1)
        t.d=d;t.test(m,r)
        f(l,r-1,d+1)
    f(0,t.n-1,0)
def random_walk(t,one):
    for _ in range(20000):
        if all(t.cmp(i,i+1)<=0 for i in range(t.n-1)):return
        if one:t.swap(*t.rng.sample(range(t.n),2))
        else:
            a=t.a.copy();t.rng.shuffle(a);t.commit(0,a,'shuffle')
    raise RuntimeError('walk cap reached')
def bozo(t):random_walk(t,True)
def bogo(t):random_walk(t,False)
def stalin(t):
    i=1
    while i<len(t.a):
        if t.cmp(i-1,i)>0:t.a.pop(i);t.e('drop',i)
        else:i+=1

def apply(a,e):
    op,i,j,_,_,_,z=e
    if op in ('swap','carry'):a[i],a[j]=a[j],a[i]
    elif op=='layer':
        for p,q,b in z:
            if b:a[p],a[q]=a[q],a[p]
    elif op in ('write','shuffle'):a[i:j+1]=z
    elif op=='slide':a.insert(j,a.pop(i))
    elif op=='drop':a.pop(i)
    else:return False
    return True

def inversions(k,a):
    return sum(k[i]>k[j] for p,i in enumerate(a) for j in a[p+1:])

def circle(t):
    def f(a,b,d):
        if a>=b:return
        t.d=d;t.e('split',a,b)
        i,j=a,b
        while i<j:t.test(i,j);i+=1;j-=1
        if i==j:t.test(i,j+1)
        m=(a+b)//2
        f(a,m,d+1);f(m+1,b,d+1)
    while True:
        p=t.s
        f(0,t.n-1,0)
        if p==t.s:break

def radix_exchange(t):
    def f(l,r,k,d):
        if r-l<2 or k<0:return
        t.d=d;t.e('digit',l,r-1,k)
        i,j=l,r-1
        while i<=j:
            b=(t.v(i)>>k)&1
            t.e('bin',i,-1,b)
            if b:t.swap(i,j);j-=1
            else:i+=1
        f(l,i,k-1,d+1);f(i,r,k-1,d+1)
    f(0,t.n,max(t.k).bit_length()-1,0)
