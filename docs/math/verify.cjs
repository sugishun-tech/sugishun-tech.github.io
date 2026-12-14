/* Run with Node.js, no dependencies. Only load trusted local sources. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),ok=require('node:assert/strict');
const tex=require('./vendor/katex.min.js');
const read=p=>fs.readFileSync(path.join(__dirname,p),'utf8');
const data={};
vm.runInNewContext(['text.js','parse.js','figures.js','links.js'].map(read).join('\n')+
 ';Object.assign(globalThis,{chapters,units,byId,anchors,route,figure,compare})',data);
const {units,chapters,route,byId,anchors,figure,compare}=data;
let counts={},expr=0,edges=0;
for(const u of units){
 const order=route(u.id),all=new Set(order.map(x=>x.id));
 ok.equal(order.at(-1),u);
 ok.equal(all.size,order.length);
 ok.equal(u.deps.length,new Set(u.deps).size);
 ok(compare(u.id,u.peer),u.id+' connection');
 edges+=u.deps.length;
 for(const v of order){
  ok(v.deps.every(x=>all.has(x)&&byId.get(x).index<v.index));
  ok(v.deps.every(x=>byId.get(x).next.includes(v.id)));
  let without=route(u.id,new Set([v.id]),false);
  ok(!without.includes(v)&&without.length===order.length-1)
 }
 ok.equal(route(u.id,new Set([u.id]),true).length,0);
 for(const a of u.items){
  counts[a.k]=(counts[a.k]||0)+1;
  ok.equal(anchors.get(a.id),a);
  if(a.k==='V')ok(figure(a.s,a.id).includes('<svg'));
  if('LTE'.includes(a.k))ok.equal(a.follow.owner,a);
  const bits=a.k==='M'?['',a.s,'']:a.s.split('$');
  ok(bits.length%2===1,a.id);
  for(const [i,t] of bits.entries()){
   if(i%2){ok(t.length>0);tex.renderToString(t,{strict:'error',throwOnError:true,displayMode:a.k==='M'});expr++}
   else for(const m of t.matchAll(/\[([a-z]+)\]/g))ok(all.has(m[1]),a.id+' → '+m[1])
  }
 }
}
ok.equal(counts.E,counts.A);
ok.equal(counts.T+counts.L,counts.P);
ok.equal(route('all').length,units.length);
for(const m of read('index.html').matchAll(/(?:src|href)="([^"]+)"/g))if(!m[1].startsWith('#'))ok(read(m[1]));
for(const m of read('vendor/katex.min.css').matchAll(/url\(([^)]+)\)/g))ok(fs.existsSync(path.join(__dirname,'vendor',m[1])));
console.log({chapters:chapters.length,sections:units.length,edges,expressions:expr,counts});
/* Independent enumeration and direct Dirichlet solves for the last problem. */
const links=[[0,1],[1,2],[0,3],[3,4],[4,2],[2,5]];
const w=[1/9,1/6,1,1,1,1];
const close=(x,y)=>ok(Math.abs(x-y)<1e-9, [x,y].join(' ≠ '));
const inc=Array(6).fill(0);
let trees=0,Z=0;
for(let mask=0;mask<64;mask++){
 const chosen=links.map((_,e)=>e).filter(e=>mask&(1<<e));
 if(chosen.length!==5)continue;
 const reached=new Set([0]);
 for(let j=0;j<5;j++)for(let e of chosen){
  const [a,b]=links[e];
  if(reached.has(a)||reached.has(b)){reached.add(a);reached.add(b)}
 }
 if(reached.size!==6)continue;
 const weight=chosen.reduce((z,e)=>z*w[e],1);
 Z+=weight;trees++;
 for(let e of chosen)inc[e]+=weight
}
ok.equal(trees,5);close(Z,1/3);
function resistance(source,sink,weights){
 const a=Array.from({length:6},()=>Array(7).fill(0));
 links.forEach(([i,j],e)=>{
  a[i][i]+=weights[e];a[j][j]+=weights[e];a[i][j]-=weights[e];a[j][i]-=weights[e]
 });
 a[source][6]=1;a[sink].fill(0);a[sink][sink]=1;
 for(let i=0;i<6;i++){
  const pivot=a[i][i];ok(Math.abs(pivot)>1e-12);
  for(let j=0;j<7;j++)a[i][j]/=pivot;
  for(let k=0;k<6;k++)if(k!==i){
   const r=a[k][i];for(let j=0;j<7;j++)a[k][j]-=r*a[i][j]
  }
 }
 return a[source][6]
}
const R=resistance(0,5,w);close(R,3.5);
for(let [e,[s,t]] of links.entries()){
 close(inc[e]/Z,w[e]*resistance(s,t,w));
 const v=w.slice();v[e]++;
 close(R-resistance(0,5,v),[9/22,1/5,5/14,5/14,5/14,1/2][e])
}
for(let n=3;n<=20;n++)for(let k=0;k<n;k++){
 const a=2*Math.PI*k/n;
 for(let x=0;x<n;x++){
  const y=j=>Math.cos(a*j);
  close(2*y(x)-y(x-1)-y(x+1),4*Math.sin(a/2)**2*y(x))
 }
}
console.log('OK — references, formulas, learning paths, files, spanning trees, effective resistances, cycle eigenmodes.');

