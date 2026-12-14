'use strict';
const $=x=>document.getElementById(x), main=$('main'), rail=$('rail');
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pad=n=>('0'+n).slice(-2), A=(id,text,cl='')=>'<a class="'+cl+'" href="#'+id+'">'+text+'</a>';
const ref=(id,short=false)=>{let u=byId.get(id);return A(id,short?'§'+u.no:u.no+'　'+u.title,short?'ref':'')};
const storage='math.const.1:'+location.pathname;
let state={done:[],target:'all',infer:false,last:'logic'};
function warn(){ $('warn').innerText='保存領域が使えないため、進捗はこの画面を閉じるまで有効。' }
try{const s=JSON.parse(localStorage.getItem(storage));if(s&&Array.isArray(s.done))Object.assign(state,s)}catch(e){warn()}
if(!byId.has(state.last))state.last='logic';
if(!byId.has(state.target))state.target='all';
let done=new Set(state.done.filter(x=>byId.has(x))), current=null;
function save(){state.done=[...done];try{localStorage.setItem(storage,JSON.stringify(state))}catch(e){warn()}}
const remaining=()=>route(state.target,done,state.infer);
function box(u,label=false){return '<label><input type="checkbox" data-known="'+u.id+'" aria-label="'+u.title+' を習得済みにする" '+(done.has(u.id)?'checked':'')+'>'+(label?'習得済み':'')+'</label>'}
function buttons(u){return '<div class="tools">'+box(u,true)+'<a href="#path/'+u.id+'">ここまでの経路</a><a href="#map/'+u.id+'">依存図</a></div>'}
function sidebar(){
 rail.innerHTML='<div class="line">'+A('home','本書の使い方')+'<span class="note">'+done.size+' / '+units.length+' 節</span></div><progress value="'+done.size+'" max="'+units.length+'"></progress>'+chapters.map(c=>'<details '+(current?.chapter===c?'open':'')+'><summary data-count="'+pad(c.n)+'">'+c.title+'</summary>'+c.units.map(u=>'<a href="#'+u.id+'" '+(u===current?'aria-current="page"':'')+'>'+(done.has(u.id)?'✓ ':'')+u.no+'　'+u.title+'</a>').join('')+'</details>').join('');
 const sel=rail.querySelector('[aria-current]');if(sel)rail.scrollTop=Math.max(0,sel.offsetTop-rail.clientHeight*.36)
}
function listing(list,check=true){
 return '<ol class="list">'+list.map(u=>'<li>'+(check?box(u):'')+A(u.id,'<span class="num">'+u.no+'</span><span>'+u.title+'</span>')+A('path/'+u.id,'経路','note')+'</li>').join('')+'</ol>'
}
function toc(){return chapters.map(c=>'<section id="ch'+c.n+'"><h2><span class="num">'+pad(c.n)+'</span>'+c.title+'</h2>'+listing(c.units)+'</section>').join('')}
const renderMath=(s,display=false)=>katex.renderToString(s,{displayMode:display,throwOnError:true,strict:'error',trust:false,output:'htmlAndMathml'});
function rich(str){
 return str.split('$').map((s,i)=>i%2?'<span class="Math">'+renderMath(s)+'</span>':esc(s).replace(/\[([a-z]+)\]/g,(_,id)=>ref(id,true))).join('')
}
const described=u=>u.items.filter(a=>'DLTE'.includes(a.k));
function nameOf(a){return labels[a.k]+' '+a.u.no+'・'+a.number}
function indices(u){return described(u).map(a=>A(a.id,labels[a.k]+(a.name?'　'+a.name:' '+a.number))).join(' ')}
function related(u){
 let obj=[...new Set([u.peer,...units.filter(v=>v.peer===u.id).map(v=>v.id)])];
 return '<section class="noPrint"><h2>構造のつながり</h2><div class="contents">'+[['前提',u.deps],['この節を使う節',u.next]].map(([label,ids])=>'<div><b>'+label+'</b>　'+(ids.length?ids.map(x=>ref(x)).join(' '):'なし')+'</div>').join('')+
 '<div class="cross"><b>他分野との対応</b>'+obj.map(x=>'<p>'+ref(x)+'　'+compare(u.id,x)+'</p>').join('')+'</div><details><summary>前提の定義・定理を参照</summary>'+u.deps.map(x=>'<div>'+ref(x)+'<br>'+indices(byId.get(x))+'</div>').join('')+'</details></div></section>'
}
function block(a,print){
 const id=a.id,k=a.k,anchor=' id="'+id+'"',content=()=>rich(a.s);
 if(k==='V')return '<div'+anchor+'>'+figure(a.s,id)+'</div>';
 if(k==='M')return '<div class="M"'+anchor+'>'+renderMath(a.s,true)+(a.endsProof?' □':'')+'</div>';
 if(k==='B')return '<p class="B"'+anchor+'>'+content()+(a.endsProof?' □':'')+'</p>';
 if(k==='I')return '<p class="lead"'+anchor+'>'+content()+'</p>';
 if(k==='P'||k==='X'){
  const back=k==='P'?a.owner.id:id;
  return '<div class="block '+k+'"'+anchor+'><h3>'+A(back,labels[k],'label')+'</h3><p>'+content()+(k==='P'&&!a.more?' <span class="end">□</span>':'')+'</p></div>'
 }
 let text=A(id,nameOf(a),'label')+(a.name?A(id,a.name):'');
 if(a.follow&&k!=='E')text+=A(a.follow.id,'証明へ','back');
 if(k==='D'){
  let next=a.u.items.slice(a.u.items.indexOf(a)+1).find(b=>'LT'.includes(b.k));
  if(next)text+=A(next.id,labels[next.k]+' '+next.number+' へ','back')
 }
 return '<section class="block '+k+'"'+anchor+'><h3>'+text+'</h3><p>'+content()+'</p></section>'
}
function article(u,print=false,solutions=true){
 let html='<article class="sheet '+(u.chapter.units[0]===u?'start':'')+'" id="'+u.id+'"><div class="meta">第 '+pad(u.chapter.n)+' 章　'+u.chapter.title+'</div><h1><span class="num">'+u.no+'</span>'+u.title+'</h1>';
 let inAnswer=false,hide=false;
 for(let a of u.items){
  if(a.k==='E'&&inAnswer){if(!hide)html+='</details>';inAnswer=hide=false}
  if(a.k==='A'){
   inAnswer=true;hide=print&&!solutions;
   if(!hide)html+='<details class="answers" id="'+a.id+'" '+(print?'open':'')+'><summary>解答 '+a.number+(print?'':' を読む')+'</summary><p>'+rich(a.s)+'</p>';
   continue;
  }
  if(hide)continue;
  html+=block(a,print);
  if(a.k==='I'&&!print)html+='<div class="contents"><div>前提　'+(u.deps.map(d=>ref(d)).join(' ')||'なし')+'</div><details><summary>定義・定理・演習への索引</summary>'+indices(u)+'</details></div>'
 }
 if(inAnswer&&!hide)html+='</details>';
 if(print)html+='<p class="note printbridge">関連　§'+byId.get(u.peer).no+'　'+compare(u.id,u.peer)+'</p>';
 if(!print){
   html+=buttons(u)+related(u);
   const prev=units[u.index-1],next=units[u.index+1];
   html+='<div class="nav">'+(prev?A(prev.id,'← '+prev.no+'　'+prev.title):A('home','← 巻頭'))+(next?A(next.id,next.no+'　'+next.title+' →'):A('path','未習得の節を確認 →'))+'</div>'
 }
 return html+'</article>'
}
function heading(tag,title){return '<div class="meta">'+tag+'</div><h1>'+title+'</h1>'}
function home(){
 const count=k=>[...anchors.values()].filter(a=>k.includes(a.k)).length;
 return heading('算数から研究演習まで','数学の構成')+
 '<p class="lead">二つの分数が同じ値を表すとは、どういうことか。この問いが、方程式の根を作る方法にも、空間の穴を数える方法にもなる。</p>'+
 '<p class="note">全 '+chapters.length+' 章　'+units.length+' 節　定理・補題 '+count('TL')+' 件　演習 '+count('E')+' 題</p>'+
 '<div class="tools">'+A(state.last,state.last==='logic'?'第 1 節から読む':'§'+byId.get(state.last).no+' から再開','action')+A('path','既知の内容を指定')+A('find','全文検索')+A('guide','記法と読み方')+'</div>'+
 '<h2>三つの問いを追う</h2><ol class="list">'+[
 ['quot','module','homology','同じと見なす操作はいつ許されるか'],
 ['seq','banach','ode','近似を続けると解に届くか'],
 ['geo','det','forms','向きと体積は座標によってどう変わるか']].map(([x,y,z,title])=>'<li style="display:block">'+title+'<div class="related">'+[x,y,z].map(v=>ref(v)).join(' → ')+'</div></li>').join('')+'</ol>'+
 '<h2>全巻の目次</h2><div class="note">各節のチェック欄に習得状況を記録できる。経路は前提を再帰的にたどって生成する。</div>'+toc()
}
function guide(){return heading('巻頭','記法と読み方')+
 '<p>本文は左から順に式の意味を定める。各節の冒頭は問い、末尾はその問いの仮定を変える演習である。本文中の § は先行する節への参照。各見出しは直接リンクとして使える。解答は問題ごとに開く。</p>'+
 '<h2>前提の読み分け</h2><p>「前提」には、この節の証明と演習で再利用する節を載せた。演習の結論も解答で証明済みの命題として以後使う。「他分野との対応」は読み比べのための参照で、前提には入らない。定義と定理は節内の種類別に番号を振る。</p>'+
 '<h2>基礎と公理</h2><p>日本語の読解と、記号を区別して並べる操作から出発する。冒頭では古典論理と自然数の再帰、通常の集合構成を出発点とする。後の形式化で最初の公理自体の無矛盾性を証明したとは主張しない。選択原理は必要な箇所で使う。'+ref('model')+'</p>'+
 '<h2>記号を引く</h2><div class="list">'+[
 ['論理・量記号','logic'],['大小・総和・総積','nat'],['属する・含む・写像・逆像','set'],['類・整数・分数','quot'],['整除・合同','div'],['区間・絶対値・上限','real'],['極限・無限和','seq'],['誤差の次数・微分','diff'],['複素共役・対数','exp'],['群作用・剰余類','group'],['核・像・同型','kernel'],['次元・転置・直和','linear'],['双対・テンソル積','tensor'],['内積・ノルム','inner'],['偏導関数・勾配','inverse'],['積分と a.e.','lebesgue'],['射と関手','category']].map(([name,id])=>'<div>'+A(id,name+'　§'+byId.get(id).no)+'</div>').join('')+
 '</div><h2>読み方の例</h2><p>新しい定理で、仮定を一つだけ外す。証明中の最初に使えなくなる行を探す。結論まで壊れるかはその段階で未決定である。反例を組むか、別の証明で仮定を弱める。最後の三節ではこの手順を一つのモデルで繰り返す。</p><div class="tools">'+A('logic','本文へ','action')+A('toc','目次へ')+'</div>'
}
function selector(id,selected,all=true){
 return '<select id="'+id+'" aria-label="目標の節">'+(all?'<option value="all">全巻</option>':'')+chapters.map(c=>'<optgroup label="'+pad(c.n)+' '+c.title+'">'+c.units.map(u=>'<option value="'+u.id+'" '+(u.id===selected?'selected':'')+'>'+u.no+' '+u.title+'</option>').join('')+'</optgroup>').join('')+'</select>'
}
function updatePath(){
 const list=remaining(),target=state.target;
 $('routeList').innerHTML='<div class="line"><h2>未習得の経路　'+list.length+' 節</h2>'+(list.length?A(list[0].id,'先頭を読む','action'):'')+'</div>'+
 '<p class="note">指定した前提に沿う順。チェックを付けると経路から除外する。</p>'+listing(list)+
 (target!=='all'?'<div class="tools">'+A('map/'+target,'目標の依存図')+'</div>':'');
 $('doneCount').textContent=done.size+' / '+units.length+' 節を指定';
}
function pathPage(){
 main.innerHTML=heading('履修の設計','学習経路')+'<div class="tools"><label for="dest">目標</label>'+selector('dest',state.target)+'</div><div class="note"><label><input type="checkbox" id="infer" '+(state.infer?'checked':'')+'> 既知とした節の前提もすべて経路から除く</label><br>チェックを外すと、明示的に指定した節だけを除く。自動で除いた前提は進捗の数に含めない。</div>'+
 '<details id="known"><summary class="fold">既知の節を指定・変更　<span id="doneCount"></span></summary>'+chapters.map(c=>'<h3 style="margin-top:18px">'+c.title+'</h3>'+listing(c.units)).join('')+'</details><div id="routeList"></div>';
 $('dest').onchange=e=>{state.target=e.target.value;save();history.replaceState(null,'','#path/'+state.target);updatePath()};
 $('infer').onchange=e=>{state.infer=e.target.checked;save();updatePath()};
 updatePath()
}
function searchPage(q){
 main.innerHTML=heading('定義・証明・演習・解答','全文検索')+'<input type="search" id="query" aria-label="全文検索" placeholder="例　収束 一様　／　核　／　\\\\int"><div class="note">空白で節内の AND 検索。数式は TeX の原文も対象。解答内だけの一致は本文を伏せる。</div><div id="results" aria-live="polite"></div>';
 const field=$('query');field.value=q;
 const norm=s=>s.normalize('NFKC').toLowerCase();
 function results(){
  const keys=words(norm(field.value.trim()).replace(/\s+/g,' '));
  history.replaceState(null,'','#find'+(keys.length?'/'+encodeURIComponent(field.value):''));
  const list=units.filter(u=>keys.every(k=>norm(u.search+' '+compare(u.id,u.peer)).includes(k)));
  $('results').innerHTML='<div class="note">'+list.length+' 節</div>'+list.map(u=>{
   let a=keys.length?u.items.find(a=>keys.some(k=>norm(a.name+' '+a.s).includes(k))):null;
   const hidden=a&&u.items.slice(0,u.items.indexOf(a)+1).reverse().find(x=>'AE'.includes(x.k))?.k==='A';
   let msg=hidden?'解答内に一致':a?labels[a.k]+'　'+a.name+' '+a.s.replaceAll('$',''):(keys.length&&keys.some(k=>norm(compare(u.id,u.peer)).includes(k))?compare(u.id,u.peer):u.items[0].s);
   let pos=Math.max(0,norm(msg).indexOf(keys[0])-28);
   return '<div class="result">'+A(a?.id||u.id,u.no+'　'+u.title)+'<div class="note">'+(pos?'…':'')+esc(msg.slice(pos,pos+105))+(msg.length>pos+105?'…':'')+'</div></div>'
  }).join('')
 }
 field.oninput=results;results();field.focus({preventScroll:true})
}


function mapPage(id){
 main.innerHTML=heading('前提から結論へ','概念の依存図')+'<div class="maptools tools">'+selector('focusUnit',id)+'<button type="button" id="local">前後一段</button><button type="button" id="chain">前提を全て</button><button type="button" id="full">全巻</button></div><div class="note">矢印は前提から利用先へ。各節を選ぶと本文に移動する。緑地は注目する節、✓ は習得済み。広い図は縦横にスクロールできる。</div><div id="diagram"></div>';
 const sel=$('focusUnit');let mode=id==='all'?'full':'local';
 function draw(){
  const u=byId.get(sel.value),local=mode==='local'&&u;
  let list=!u||mode==='full'?units:local?[...u.deps.map(d=>byId.get(d)),u,...u.next.map(d=>byId.get(d))]:route(u.id);
  const cols=[], nodes=new Map(),W=226,H=74,gap=68;
  for(let v of list){
   const col=local?(v===u?1:u.deps.includes(v.id)?0:2):Math.max(0,...v.deps.map(d=>nodes.get(d).col+1));
   (cols[col]??=[]).push(v);nodes.set(v.id,{col});
  }
  let size=Math.max(...cols.map(c=>c.length)),height=size*H+24,width=cols.length*(W+gap)-gap+20;
  cols.forEach((c,j)=>c.forEach((v,i)=>Object.assign(nodes.get(v.id),{x:10+j*(W+gap),y:12+H*(i+Math.floor((size-c.length)/2))})));
  let links='',rects='',nedges=0;
  for(let v of list){
   const b=nodes.get(v.id);
   for(let d of v.deps){
    if(!nodes.has(d)||local&&v!==u&&d!==u.id)continue;
    const a=nodes.get(d),x=a.x+W,y=a.y+28,t=b.y+28;nedges++;
    const hot=u&&(v===u||d===u.id);
    const line=b.col-a.col===1?'M'+x+' '+y+'C'+(x+38)+' '+y+' '+(b.x-38)+' '+t+' '+(b.x-4)+' '+t:
      'M'+x+' '+y+'h16 V'+(a.y-7)+' H'+(b.x-18)+' V'+t+' H'+(b.x-4);
    links+='<path d="'+line+'" marker-end="url(#tip)" fill="none" stroke="'+(hot?'#176858':'#8c9e98')+'" stroke-width="'+(hot?2:1.2)+'"><title>'+byId.get(d).title+' → '+v.title+'</title></path>';
   }
   rects+='<a href="#'+v.id+'" aria-label="'+v.title+'"><g transform="translate('+b.x+' '+b.y+')"><rect width="'+W+'" height="56" rx="3" fill="'+(v===u?'#d5eee5':'#fff')+'" stroke="'+(v===u?'#126554':'#a4b4ad')+'"/><text x="10" y="19" font-size="12">'+v.no+(done.has(v.id)?'　✓':'')+'</text><text x="10" y="41" font-size="'+Math.min(14,201/v.title.length)+'">'+v.title+'</text></g></a>'
  }
  $('diagram').innerHTML='<div class="note">'+list.length+' 節　'+nedges+' 辺</div><div class="map" tabindex="0" aria-label="依存関係の有向非巡回グラフ"><svg width="'+width+'" height="'+height+'" role="group"><defs><marker id="tip" refX="6" refY="3" markerWidth="7" markerHeight="6" orient="auto"><path d="M0 0L6 3L0 6" fill="#47645a"/></marker></defs>'+links+rects+'</svg></div>'+(u?'<div class="tools">'+ref(u.id)+A('path/'+u.id,'未習得の経路')+'</div>'+related(u):'<details><summary>全節の前提を表で読む</summary>'+units.map(v=>'<div class="note">'+ref(v.id)+'　←　'+(v.deps.map(d=>ref(d,true)).join(' ')||'出発点')+'</div>').join('')+'</details>');
  if(u){const p=nodes.get(u.id),el=$('diagram').querySelector('.map');el.scrollLeft=p.x+W/2-el.clientWidth/2;el.scrollTop=p.y+28-el.clientHeight/2}
 }
 sel.onchange=()=>{mode=sel.value==='all'?'full':'local';history.replaceState(null,'','#map/'+sel.value);draw()};
 for(let k of ['local','chain','full'])$(k).onclick=()=>{if(k==='full')sel.value='all';else if(sel.value==='all')sel.value=state.last;mode=k;history.replaceState(null,'','#map/'+sel.value);draw()};
 draw()
}
function navigate(){
 const raw=location.hash.slice(1)||'home', [id,param]=raw.split('/');
 current=byId.get(id)||anchors.get(id)?.u||null;
 document.body.classList.toggle('wide',id==='map');
 document.querySelectorAll('header a').forEach(el=>{if(el.hash==='#'+id)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current')});
 if(id==='path'&&(byId.has(param)||param==='all')){state.target=param;save()}
 if(current){
  state.last=current.id;save();main.innerHTML=article(current);
 }else if(id==='map')mapPage(byId.has(param)?param:'all');
 else if(id==='path')pathPage();
 else if(id==='toc')main.innerHTML=heading('全 '+chapters.length+' 章','目次')+'<div class="note">習得した節にチェックを付ける。'+A('guide','記法と読み方')+'</div>'+toc();
 else if(id==='guide')main.innerHTML=guide();
 else if(id==='find'){let q='';try{q=decodeURIComponent(param||'')}catch(e){}searchPage(q)}
 else main.innerHTML=home();
 sidebar();document.title=id==='home'?'数学の構成':(current?current.no+' '+current.title:main.querySelector('h1').textContent)+' ｜ 数学の構成';
 window.scrollTo(0,0);
 if(anchors.has(id)){
  const node=$(id),fold=node.closest('details');if(fold)fold.open=true;
  node.classList.add('focus');node.scrollIntoView({block:'start'})
 }
}
document.addEventListener('change',e=>{
 const id=e.target.dataset.known;if(!id)return;
 e.target.checked?done.add(id):done.delete(id);save();sidebar();
 document.querySelectorAll('[data-known="'+id+'"]').forEach(x=>x.checked=done.has(id));
 if($('routeList'))updatePath();
});
window.addEventListener('hashchange',navigate);
document.addEventListener('keydown',e=>{
 if(e.key==='/'&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!$('printdlg').open&&!e.target.matches('input,select,textarea')){
  e.preventDefault();if($('query'))$('query').focus();else location.hash='find'
 }
});
document.addEventListener('click',e=>{
 let a=e.target.closest('a[href]');if(a&&a.getAttribute('href')===location.hash&&location.hash&&!e.metaKey&&!e.ctrlKey){e.preventDefault();navigate()}
});
$('printer').onclick=()=>{
 const opts=$('scope').options;
 opts[0].disabled=opts[1].disabled=!current;opts[2].disabled=remaining().length===0;
 $('scope').value=current?'single':$('routeList')&&remaining().length?'route':'all';
 $('printing').textContent='';$('printdlg').showModal()
};
function fitPrint(){
 const base=646;
 for(let el of $('paper').querySelectorAll('.Math,.katex-display')){
  let f=el.querySelector('.katex');if(!f)continue;
  let w=f.getBoundingClientRect().width;
  if(w>base-32)el.style.fontSize=(base-32)/w+'em'
 }
}
async function prepare(list,answers){
 const paper=$('paper');paper.replaceChildren();
 for(const [i,u] of list.entries()){
  paper.insertAdjacentHTML('beforeend',article(u,true,answers).replace(/ id="([^"]+)"/g,' id="print-$1"').replace(/url\(#/g,'url(#print-').replace(/href="#/g,'href="#print-'));
  if(i%5===0){$('printing').textContent=(i+1)+' / '+list.length+' 節';await new Promise(r=>setTimeout(r,0))}
 }
 paper.style.cssText='display:block;position:absolute;left:-10000px;top:0;width:646px;font-size:10.5pt';
 for(const a of paper.querySelectorAll('a[href]'))if(!$(a.getAttribute('href').slice(1)))a.removeAttribute('href');
 void paper.offsetHeight;await document.fonts.ready;fitPrint();paper.removeAttribute('style');
 document.body.classList.add('ready')
}
function cleanup(){document.body.classList.remove('ready');$('paper').replaceChildren();$('goPrint').disabled=false}
$('goPrint').onclick=async()=>{
 const scope=$('scope').value;
 const list=scope==='single'?[current]:scope==='chapter'?current.chapter.units:scope==='route'?remaining():units;
 $('goPrint').disabled=true;
 try{await prepare(list,$('sol').checked);$('printdlg').close();window.print()}catch(e){cleanup();$('printing').textContent='組版に失敗　'+e.message;throw e}
};
window.addEventListener('afterprint',cleanup);
navigate();

