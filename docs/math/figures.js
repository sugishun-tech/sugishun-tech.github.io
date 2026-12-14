'use strict';
function figure(kind,unit){
 const ink='#126554',rust='#9c4626',gray='#718481',id='arr-'+unit+'-'+kind;
 let p='',cap='',w=440,h=164;
 function line(x,y,X,Y,c=gray,arrow=false,dash=false){
  p+='<path d="M'+x+' '+y+'L'+X+' '+Y+'" fill="none" stroke="'+c+'" stroke-width="1.7"'+(arrow?' marker-end="url(#'+id+')"':'')+(dash?' stroke-dasharray="5 4"':'')+'/>'
 }
 function t(x,y,a,size=16){p+='<text x="'+x+'" y="'+y+'" font-size="'+size+'" text-anchor="middle">'+a+'</text>'}
 function circle(x,y,r=4,c=ink,fill=ink){p+='<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke="'+c+'" stroke-width="2" fill="'+fill+'"/>'}
 function poly(s,fill='#e5f1eb'){p+='<polygon points="'+s+'" fill="'+fill+'" stroke="'+ink+'" stroke-width="1.6"/>'}
 function square(a,b,c,d,e,f,g,j){
  t(80,34,a,19);t(354,34,b,19);t(80,136,c,19);t(354,136,d,19)
  line(122,27,308,27,ink,true);line(122,129,308,129,ink,true)
  line(80,45,80,110,ink,true);line(354,45,354,110,ink,true)
  t(216,19,e);t(216,119,f);t(44,83,g);t(393,83,j)
 }
 switch(kind){
 case 'quot':case 'tensor':
  const q=kind==='quot';w=380;h=152;
  t(65,30,q?'A':'V × W',19);t(308,30,q?'B':'U',19);t(65,132,q?'A / ∼':'V ⊗ W',19);
  line(104,23,279,23,ink,true);line(65,43,65,105,ink,true);line(108,117,285,36,ink,true,true);
  t(195,16,q?'f':'b');t(40,80,q?'q':'⊗');t(224,91,q?'∃! f̄':'∃! B')
  cap=q?'同じ類で一定の写像は商を経由する。':'双線形写像 b に対して線形写像 B が一意に決まる。';break;
 case 'natural':square('F(X)','G(X)','F(Y)','G(Y)','ηₓ','ηᵧ','F(u)','G(u)');cap='自然性。右回りと下回りの合成が一致する。';break;
 case 'circle':
  w=356;h=205;line(57,104,300,104,gray,true);line(155,192,155,10,gray,true);circle(155,104,78,ink,'none');line(155,104,217.4,57.2,rust);line(217.4,57.2,217.4,104,gray,false,true)
  p+='<path d="M186 104 A31 31 0 0 0 179.8 85.4" stroke="'+rust+'" fill="none" stroke-width="2"/>';circle(217.4,57.2,3,rust,rust);t(254,48,'exp(it)');t(253,84,'sin t');t(187,125,'cos t');t(193,95,'t',14);t(144,121,'0',14);t(245,121,'1',14);t(140,25,'i',14);cap='複素数の実部と虚部を直交する軸に射影する。';break;
 case 'area':
  poly('42,132 382,132 130,14');line(130,14,130,132,gray,false,true);line(86,73,256,73,rust);t(212,153,'b');t(111,66,'h');t(178,93,'b / 2');cap='高さが半分の切片は底辺の半分になる。';break;
 case 'chart':
  w=420;h=190;
  p+='<ellipse cx="202" cy="44" rx="106" ry="31" fill="#e5f1eb" stroke="'+ink+'"/><ellipse cx="235" cy="44" rx="65" ry="26" fill="#f5e2ce" stroke="'+rust+'"/>';
  circle(213,42,3);t(225,37,'p');t(138,49,'U');t(274,49,'V');
  line(205,49,92,132,ink,true);line(221,49,317,132,ink,true);t(126,96,'φ');t(298,96,'ψ')
  t(72,157,'φ(p)');t(339,157,'ψ(p)');line(107,151,299,151,ink,true);t(204,138,'ψ ∘ φ⁻¹');cap='同じ点を異なる座標で記録する。';break;
 case 'cover':
  w=400;h=188;line(22,36,376,36,gray,true);circle(48,36,3);circle(200,36,3);circle(352,36,3);
  t(48,23,'0');t(200,23,'1');t(352,23,'2');
  circle(171,127,39,ink,'none');circle(210,127,3,rust,rust);
  for(let x of [48,200,352])line(x,42,210,120,gray,true,true)
  t(228,139,'1');t(73,104,'q');t(359,154,'S¹');t(382,21,'ℝ');cap='整数だけ違う持ち上げは円周上で同じ点へ移る。';break;
 case 'cycle':
  w=430;h=173;
  for(let x of [22,249]){
   if(x>100)poly(x+',125 '+(x+150)+',125 '+(x+75)+',12')
   line(x,125,x+150,125,ink,true);line(x+150,125,x+75,12,ink,true);line(x+75,12,x,125,ink,true)
   t(x+75,156,x<100?'閉路':'面の境界')
  }
  t(323,91,'σ',22);cap='左では辺だけを許す。右では同じ閉路が面 σ の境界となる。';break;
 case 'network':
  w=440;h=165;
  let pts=[[24,78],[151,20],[280,78],[86,128],[208,128],[402,78]];
  for(let [i,j,a,x,y] of [[0,1,'9',80,32],[1,2,'6',223,33],[0,3,'1',42,121],[3,4,'1',147,151],[4,2,'1',261,121],[2,5,'1',341,68]]){
   line(...pts[i],...pts[j],i===2?rust:ink);t(x,y,a)
  }
  pts.forEach(a=>circle(...a));t(16,65,'s');t(288,65,'v');t(410,65,'t');cap='辺の数字は抵抗。右の一辺を除くと二点が切り離される。';break;
 default:throw Error(kind)
 }
 return '<figure><svg role="img" aria-label="'+cap+'" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'"><defs><marker id="'+id+'" refX="7" refY="3" markerWidth="8" markerHeight="6" orient="auto"><path d="M0 0L7 3L0 6" fill="'+ink+'"/></marker></defs>'+p+'</svg><figcaption>'+cap+'</figcaption></figure>'
}
