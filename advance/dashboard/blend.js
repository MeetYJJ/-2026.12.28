/* Change the mixture over fixed test cells. All operations are local. */
'use strict';
(()=>{
const el=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s));
const study=el('#study'),methods=el('#methods'),app=el('#app'),note=el('#notice');
const query=new URLSearchParams(location.search),catalog=window.mixes||[];
const uniform=()=>new Array(12).fill(1),sum=a=>a.reduce((x,y)=>x+y,0);
const num=(x,k=2,sign=false)=>{
 const f=Math.abs(x).toFixed(k);
 return (Number(f)===0?'':x<0?'−':sign?'+':'')+f;
};
const pp=(x,k=2)=>num(100*x,k,true),pct=(x,k=1)=>num(100*x,k)+'%';
const color=(x,i=0)=>Math.abs(x)<1e-9?'neutral':(i===1?-x:x)>0?'pos':'neg';
const modes={equal:()=>1,except:i=>i!==1,sparse:i=>i%2===0,dense:i=>i%2!==0,port:i=>i<6,coil:i=>i>=6};
const names=['抵达','风险','新增覆盖','关节运动','绝对绳量','终点纵深','接触'];
const units=['%','%','%','rad','mm','mm','%'];
const descriptions={
 R2:'全臂拟合与通行余量',Active:'全臂拟合与通行余量（R2）',TBSc:'三维触须',Contour:'局部轮廓居中',
 VisualWork:'视觉目标点云总功',Work:'公共目标点云总功',LPax:'公共目标线性规划',LPvis:'视觉目标线性规划',
 LPmix:'线性规划与跟随候选',Dual:'近远两段测点',Q8:'深度分位阈值与最大连通域',Mean:'三点平均跟随',Exact:'逐段直接跟随',R4:'主动补看',Masked:'屏蔽换视后的一帧'
};
let data,draw,weights=uniform(),w,plate,interval,rows=[],mode='equal',cache=new Map();
function fail(msg){note.textContent=msg;app.hidden=true;}
if(!catalog.length){fail('本地目录缺少配对索引，请先生成数据。');return;}
function selection(){
 const list=catalog.filter(x=>x.study===study.value);methods.replaceChildren();
 for(const x of list)methods.add(new Option(x.left+' − '+x.right,x.key));
 if(list.some(x=>x.key===query.get('pair')))methods.value=query.get('pair');
}
function start(){
 const x=catalog.find(r=>r.key===methods.value);
 if(!x)return;
 app.hidden=true;note.textContent='正在读取 '+x.left+' 与 '+x.right+' 的本地配对…';
 if(cache.has(x.key)){apply(cache.get(x.key));return;}
 const scr=document.createElement('script');
 scr.src='dashboard/mix/'+x.key+'.js';
 scr.onerror=()=>{if(methods.value===x.key)fail('缺少本地数据 '+x.key+'。请检查 dashboard/mix 目录。');};
 scr.onload=()=>scr.remove();document.head.appendChild(scr);
}
window.openMix=d=>{
 const x=catalog.find(r=>r.key===d.code);
 if(!x||x.token!==d.token||x.n!==d.n||d.cells.length!==12||d.reps!==20000){
  fail('输入与配对目录不一致，已停止显示。');return;
 }
 if(cache.size>=3)cache.delete(cache.keys().next().value);
 cache.set(d.code,d);
 if(methods.value===d.code)apply(d);
};
function describe(d){
 const x=d.a,y=d.b;
 if(d.batch==='curve_cross')return ({G:'公共目标库 G',V:'视觉目标库 V',U:'联合候选库 U'})[x[1]]+
  '　·　<b>'+x+'</b> 按通行余量打分，<b>'+y+'</b> 按'+(y[0]==='F'?'视觉目标点云总功':'三维触须')+'打分。首次分歧前，两者的候选顺序和端点检查相同。';
 const a=descriptions[x]||x,b=descriptions[y]||y;
 return '<b>'+x+'</b> '+a+'　 /　 <b>'+y+'</b> '+b+'　·　'+(d.batch==='pool'?'跨独立批次复核，每一对只纳入两法都运行的批次。':'同一帧数上限与隐藏场景，分别执行闭环。');
}
function apply(d){
 data=d;draw=Mix.boot(d);let out=d.batch==='pool'?'analysis/pool/':'analysis/results/'+d.batch+'/';
 el('#studyNote').innerHTML=describe(d);
 el('#A').textContent=d.a;el('#B').textContent=d.b;
 el('#results').href=out+'effects.csv';
 el('#pairfile').href=out+(d.batch==='pool'?'mothers.csv.gz':'paired.csv.gz');
 el('#pairfile').textContent=d.batch==='pool'?'母场景配对':'逐例配对';
 el('#cluster').textContent='两类场景各 '+d.n+' 个母场景，每个母场景有六个变体。每格 '+d.n+' 对回合，总计 '+(12*d.n).toLocaleString('zh-CN')+' 对。';
 const cells=el('#cells');cells.replaceChildren();rows=[];
 for(const [i,cell] of d.cells.entries()){
  if(i===0||i===6){
   const label=document.createElement('div');label.className='family';
   label.innerHTML=(i?'旋转弯管 <small>内宽 × 横杆数</small>':'倾斜孔 <small>孔径 × 隔板数</small>')+'<b></b>';
   cells.appendChild(label);
  }
  const row=document.createElement('div'),spec=cell[2]+' mm × '+cell[1],title=(i<6?'斜孔 ':'弯管 ')+spec;
  row.className='weightrow';
  row.innerHTML='<button class="cellpick" aria-label="只看'+title+'" title="只看'+title+'">'+cell[2]+' <span>mm</span> × '+cell[1]+'</button>'+
   '<input type="range" min="0" max="100" step="0.1" aria-label="'+title+'的相对权重"><span class="share"></span><span class="effect"></span>'+
   '<div class="contribution"><span class="axis"><i></i></span><span class="contrib"></span></div>';
  const input=row.querySelector('input');
  input.oninput=()=>{
   weights[i]=Number(input.value)/50;
   if(sum(weights)===0){weights[i]=1;input.value='50';note.textContent='至少要保留一种工况。';}
   else note.textContent='';
   mode='custom';render();
  };
  row.querySelector('button').onclick=()=>choose('single',weights.map((_,j)=>Number(j===i)));
  const di=d.left[i][0]-d.right[i][0],fx=row.querySelector('.effect');
  fx.textContent=pp(di,1);fx.className='effect '+color(di);
  fx.title=d.a+' '+Math.round(d.n*d.left[i][0])+' / '+d.n+'，'+d.b+' '+Math.round(d.n*d.right[i][0])+' / '+d.n;
  rows.push({row,input,share:row.querySelector('.share'),label:row.querySelector('.contrib'),bar:row.querySelector('i')});
  cells.appendChild(row);
 }
 note.textContent='';app.hidden=false;
 if(mode==='min'||mode==='max')applyLimit(mode);else choose(mode,weights);
 showEnvelope();
}
function choose(key,v){
 mode=key;const t=Math.max(...v);
 weights=t>0?v.map(x=>x/t):uniform();note.textContent='';
 rows.forEach((r,i)=>r.input.value=String(weights[i]*50));
 render();
}
function strip(i){
 const v=plate.delta[i],lo=interval[i],hi=interval[i+2],limit=Math.max(.002,Math.abs(lo),Math.abs(hi),Math.abs(v))*1.10;
 const left=u=>50+50*u/limit;
 return '<div class="range"><strong>'+names[i]+'率差 <b class="'+color(v,i)+'">'+pp(v,3)+'</b> <small>等权 '+pp(catalog.find(x=>x.key===data.code).bm[i],3)+'</small></strong>'+
  '<div class="bounds '+color(v,i)+'" aria-hidden="true"><i style="left:50%"></i><span style="left:'+left(lo)+'%;width:'+(left(hi)-left(lo))+'%"></span><b style="left:'+left(v)+'%"></b></div>'+
  '<div class="labels"><span>'+num(-100*limit,2)+'</span><em>95% 区间 ［'+pp(lo)+', '+pp(hi)+'］</em><span>'+pp(limit)+'</span></div></div>';
}
function render(){
 w=Mix.normalize(weights);if(!w)return;
 plate=Mix.predict(data,w);interval=Mix.bound(data,draw,w);
 for(const btn of all('#presets button'))btn.setAttribute('aria-pressed',String(btn.dataset.mode===mode));
 const shift=plate.shift,equal=shift<1e-10;
 el('#tv').textContent=pct(shift,2);
 el('#mode').textContent=(equal?'等权':mode==='min'||mode==='max'?'按实测值取极端配比':'自定配比')+'　·　百分点';
 const p=sum(w.slice(0,6));all('.family b').forEach((b,i)=>b.textContent=pct(i?1-p:p));
 const max=Math.max(1e-12,...plate.contributions.map(Math.abs));
 rows.forEach(({row,input,share,label,bar},i)=>{
  const c=plate.contributions[i],s=50*c/max;
  row.dataset.off=String(w[i]<1e-12);row.dataset.on=String(w[i]>.999999999);
  share.textContent=pct(w[i],1);input.setAttribute('aria-valuetext','相对权重 '+input.value+'，占比 '+pct(w[i],2));
  label.textContent=pp(c,3);bar.style.left=Math.min(50,50+s)+'%';bar.style.width=Math.abs(s)+'%';
  bar.className=color(c);label.className='contrib '+color(c);
 });
 const j=plate.contributions.findIndex(z=>Math.abs(z)===max);
 if(j<0)el('#leadcell').textContent='当前有权重的工况中，两法的抵达数相同。';
 else {
  const [f,n,t]=data.cells[j],c=plate.contributions[j],desc=t+' mm '+(f==='port'?n+' 板斜孔':n+' 杆弯管');
  const v=w[j]>1-1.e-10?'':'。移去该格、按原比例分配其余权重后，总差为 '+pp((plate.delta[0]-c)/(1-w[j]),3)+' 个百分点';
  el('#leadcell').innerHTML='绝对贡献最大的是 <b>'+desc+'</b>，贡献 '+pp(c,3)+' 个百分点'+v+'。';
 }
 el('.ranges').innerHTML=strip(0)+strip(1);
 el('#summary tbody').innerHTML=names.map((name,i)=>{
  const u=units[i],fmt=x=>u==='%'?pct(x,2):num(x,i===3?3:2),di=plate.delta[i],last=u==='%'?pp(di,3):num(di,i===3?3:2,true);
  return '<tr><td>'+name+' <small>'+u+'</small></td><td>'+fmt(plate.a[i])+'</td><td>'+fmt(plate.b[i])+'</td><td>'+last+'</td></tr>';
 }).join('');
 const q=new URLSearchParams({pair:data.code,w:w.join(','),tv:el('#amount').value});
 el('#keep').href='blend.html?'+q;
}
function range(){return Math.min(11/12,Number(el('#amount').value)/100);}
function showEnvelope(){
 const r=range();el('#budget').textContent=pct(r,2);
 for(const id of ['min','max'])el('#'+id+' strong').textContent=pp(Mix.limit(data,r,id==='min'?1:-1).rate,3);
}
function applyLimit(id){choose(id,Mix.limit(data,range(),id==='min'?1:-1).w);}
function saveCsv(){
 const header=['pair','family','width_mm','count','n','weight','success_A','success_B','success_diff','contribution','risk_A','risk_B','risk_diff'];
 const lines=[header,...data.cells.map(([f,c,s],i)=>{
  const a=data.left[i],b=data.right[i];
  return [data.code,f,s,c,data.n,w[i],a[0],b[0],a[0]-b[0],plate.contributions[i],a[1],b[1],a[1]-b[1]];
 }),[],['outcome','unit',data.a,data.b,'delta','lo95','hi95','tv','source_digest'],
 ...data.outcomes.map((v,i)=>[v,units[i]==='%'?'fraction':units[i],plate.a[i],plate.b[i],plate.delta[i],i<2?interval[i]:'',i<2?interval[i+2]:'',plate.shift,data.token])];
 const url=URL.createObjectURL(new Blob(['\ufeff',lines.map(t=>t.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download=data.code+'-mixture.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
for(const btn of all('#presets button'))btn.onclick=()=>{const k=btn.dataset.mode;choose(k,weights.map((_,i)=>Number(modes[k](i))));};
for(const id of ['min','max'])el('#'+id).onclick=()=>applyLimit(id);
el('#amount').oninput=()=>{showEnvelope();if(mode==='min'||mode==='max')applyLimit(mode);};
el('#save').onclick=saveCsv;
study.onchange=()=>{selection();start();};methods.onchange=start;
for(const f of new Set(catalog.map(x=>x.study)))study.add(new Option(catalog.find(x=>x.study===f).label,f));
const init=catalog.find(x=>x.key===query.get('pair'))||catalog[0];study.value=init.study;selection();
if(query.has('w')){
 const v=query.get('w').split(',').map(Number);
 if(v.length===12&&v.every(x=>Number.isFinite(x)&&x>=0&&x<=1)&&sum(v)>0){weights=v;mode='custom';}
}else if(Object.prototype.hasOwnProperty.call(modes,query.get('mode'))){mode=query.get('mode');weights=weights.map((_,i)=>Number(modes[mode](i)));}
if(query.has('tv')&&Number.isFinite(Number(query.get('tv'))))el('#amount').value=query.get('tv');
start();
})();
