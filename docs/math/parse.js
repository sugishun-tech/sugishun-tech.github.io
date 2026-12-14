'use strict';
const labels={C:'証明の続き',D:'定義',L:'補題',T:'定理',P:'証明',X:'反例',E:'演習',A:'解答',B:'考察',V:'図',M:'式',I:'問い'};
const units=[], chapters=[], byId=new Map(), anchors=new Map();
const words=s=>s.split(' ').filter(Boolean);
function check(t,msg){if(!t)throw Error(msg)}
function parse(){
 let c,u,counters,owner;
 for(let raw of source.split('\n')){
  if(!raw.trim())continue;
  let k=raw[0],s=raw.slice(1);
  if(k==='#'){
    c={title:s,n:chapters.length+1,units:[]};chapters.push(c);continue
  }
  if(k==='@'){
    let [id,title,deps,peer]=s.split('|');
    check(!byId.has(id)&&/^[a-z]+$/.test(id)&&title,id);
    let no=c.n+'.'+(c.units.length+1);
    u={id,no,title,deps:words(deps),peer,chapter:c,items:[],next:[],index:units.length};
    for(let d of u.deps){check(byId.has(d),'前提 '+id+' '+d);byId.get(d).next.push(id)}
    byId.set(id,u);c.units.push(u);units.push(u);counters={};owner=null;continue
  }
  if(!u.items.length){k='I';s=raw}
  check(labels[k],raw);
  let name='';
  if('DLT'.includes(k)){
    const j=s.indexOf('|');check(j>0,raw);name=s.slice(0,j);s=s.slice(j+1);
  }
  counters[k]=(counters[k]||0)+1;
  let a={k,name,s,id:u.id+'-'+k.toLowerCase()+counters[k],number:counters[k],u};
  if(k==='C'){
    check(owner?.follow?.k==='P',raw);
    owner.follow.more=true;a.k='B';a.endsProof=true
  }
  if('DLTE'.includes(k))owner=a;
  if(k==='P'||k==='A'){
    check(owner&&(k==='P'?'LT':'E').includes(owner.k)&&!owner.follow,raw);
    a.owner=owner;owner.follow=a
  }
  u.items.push(a);anchors.set(a.id,a)
 }
 for(const u of units){
  check(byId.has(u.peer)&&u.peer!==u.id,u.id+' peer');
  for(const k of 'IDTE')check(u.items.some(a=>a.k===k),u.id+' '+k);
  for(const a of u.items)if('LTE'.includes(a.k))check(a.follow,a.id);
  u.search=[u.no,u.title,u.chapter.title,...u.items.map(a=>a.name+' '+a.s)].join(' ');
 }
}
parse();
function route(target,done=new Set(),infer=false){
 const seen=new Set(),known=new Set();
 function visit(id,bag){
  if(bag.has(id))return;
  bag.add(id);byId.get(id).deps.forEach(d=>visit(d,bag))
 }
 for(const id of done)infer?visit(id,known):known.add(id);
 if(target==='all')units.forEach(u=>seen.add(u.id));else visit(target,seen);
 return units.filter(u=>seen.has(u.id)&&!known.has(u.id))
}
