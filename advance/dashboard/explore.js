'use strict';
window.tables={};
(function(){
const $=id=>document.getElementById(id);
const url=new URLSearchParams(location.search), fmt=(x,n=2)=>x.toFixed(n).replace(/^-0(\.0+)?$/,'$&').replace(/^-0(\.0+)?$/,'0$1'), signed=(x,n=2)=>(x>=.5*Math.pow(10,-n)?'+':'')+fmt(x,n).replace('-','−');
const num=x=>x.toLocaleString('en-US');
const fam={matrix:'错位孔板',duct:'曲折弯管',port:'多层斜孔',coil:'弯管与杆件',plain:'侧壁凸起',slim:'极窄孔板',weave:'交替绕行',shift:'内切直径改变',hull:'凸孔入口'};
Object.assign(fam,{slot:'倾斜长缝',rail:'成对横杆',retreat:'偏心侧杆',elbow_68:'近口 68 mm',elbow_80:'近口 80 mm'});
for(const width of [66,78])for(const [key,title] of [['blindslot','倾斜长缝'],['blindrod','成对横杆']])
 fam[key+'_'+width]=title+' · 近口 '+width+' mm';
const status={success:'抵达',contact:'接触',uncertified:'未认证',budget:'耗尽帧数',no_endpoint:'无端点',path_budget:'无可用路径',stuck:'提前停止',feed_cap:'送进行程',no_reference:'无参考',no_direction:'方向用尽',timeout:'超时',lp_failure:'求解失败'};
const metrics={success:['抵达率',100,'%',1],risk:['风险率',100,'%',1],gain:['目标区新增覆盖',100,'%',2],safe:['安全推进量',100,'%',1],y:['终止纵深',1,'mm',1],q_motion:['总角运动',1,'rad',2],sum_abs_spool:['总绝对绳程',1,'mm',1],time_mean_decision:['每决策选向时间',1,'ms',2],online_ms:['每回合在线时间',1,'ms',1]};
function make(t,s,c){let e=document.createElement(t);if(s!==undefined)e.textContent=s;if(c)e.className=c;return e;}
function reset(e){e.replaceChildren();}
function options(sel,pairs,pick){
 reset(sel);for(const [v,t] of pairs)sel.add(new Option(t,v));if(pairs.some(x=>x[0]===pick))sel.value=pick;
}
function links(id,v){const e=$(id);reset(e);for(const [title,path] of v){const link=make('a',title+' ↗');link.href=path;e.append(link);}}
const doc='docs/';
links('chapters',[['精简版 PDF',doc+'论文实验章节_精简.pdf'],['完整 PDF',doc+'仿真实验与结果分析.pdf'],['Word',doc+'仿真实验与结果分析.docx'],['工作簿','docs/实验数据与可编辑图表.xlsx']]);
links('methods',[['反例与改进',doc+'原算法漏洞与改进记录.md'],['结论边界',doc+'论文可用结论与尚缺证据.md'],['文献索引',doc+'文献查验索引.md'],['图表来源','figures/README.md']]);
let d,A,B,family,focus,shown=[],cases=[],item=-1,customURL='';
function toggle(){
 for(const e of [$('study'),$('swap'),$('ref'),$('alt')])e.disabled=!e.disabled;
}
function openStudy(name,fromUrl=false){
 const key=window.studies.find(s=>s.name===name);if(!key)return;
 function done(){
  d=window.tables[name];$('warning').hidden=true;
  const tags=Object.keys(d.total),choices=tags.map(t=>[t,t]);
  options($('ref'),choices,fromUrl&&d.total[url.get('a')]?url.get('a'):d.ref);
  options($('alt'),choices,fromUrl&&d.total[url.get('b')]?url.get('b'):d.other);
  let families=[...new Set(d.records.map(c=>c.family))];
  family=fromUrl&&families.includes(url.get('family'))?url.get('family'):['matrix','port','slim'].find(t=>families.includes(t))||families[0];
  focus=fromUrl?d.records.find(c=>c.family===family&&c.count===Number(url.get('n'))&&c.width===Number(url.get('w'))):null;
  $('question').textContent=d.desc+'　'+num(d.groups)+' 个母场景 · 每法 '+num(d.n)+' 回合 · '+d.tags+' 种方法';
  let dest='analysis/results/'+d.name+'/';
  links('rawlinks',[['总表',dest+'all.csv'],['分层',dest+'cells.csv'],['效应区间',dest+'effects.csv'],['逐对',dest+'paired.csv.gz'],['输入摘要','dashboard/studies/'+name+'.json']]);
  change('ref',fromUrl);
 }
 if(window.tables[name])return done();
 let el=make('script');el.src='dashboard/studies/'+name+'.js';toggle();
 el.onload=()=>{toggle();done();};
 el.onerror=()=>{toggle();$('warning').hidden=false;$('warning').textContent='未能打开 '+name+' 的分组记录。请保留 dashboard/studies 子目录。';};
 document.head.append(el);
}
function change(id,fromUrl=false){
 const same=$('ref').value===$('alt').value;
 if(same){
  const target=id==='ref'?'alt':'ref',old=id==='ref'?A:B,tags=Object.keys(d.total);
  $(target).value=(tags.includes(old)&&old!==$(id).value)?old:tags.find(t=>t!==$(id).value);
 }
 A=$('ref').value;B=$('alt').value;
 const a=d.total[A],b=d.total[B];let pair=d.effects[A+'|'+B],rev=false;
 if(!pair){pair=d.effects[B+'|'+A];rev=true;}
 let won=0,lost=0;
 for(let c of d.records)for(let i=0;i<c.ids.length;i++){
    let u=c.values[A].out[i]==='A',v=c.values[B].out[i]==='A';
    won+=+(u&&!v);lost+=+(v&&!u);
 }
 if(won-lost!==a.s-b.s)throw Error('paired counts disagree');
 reset($('totals'));
 function block(c,z,s,f){
  const card=make('div'),v=make('strong',z);v.append(make('em',s));card.append(make('small',c),v,make('small',f));$('totals').append(card);
 }
 function method(w,r){block(w,fmt(100*r.success)+'%','抵达',num(r.s)+' 次抵达 · '+num(r.r)+' 次风险');}
 function ci(k){
  if(!pair||pair[k+'_lo']==null)return '未提供该方向的配对区间';
  if(k==='success'&&!rev&&pair.loss_U95!=null)return '损失单侧 95% 上限 '+fmt(100*pair.loss_U95,3)+' 个百分点';
  let x=pair[k+'_lo'],y=pair[k+'_hi'];if(rev)[x,y]=[-y,-x];
  if(x===0&&y===0)return '整组重抽均为 0，不能据此断言等效';
  return '95% 区间 ['+signed(100*x)+', '+signed(100*y)+']';
 }
 method('A　'+A,a);method('B　'+B,b);
 block('抵达率差　A − B',signed(100*(a.success-b.success)),'百分点',ci('success'));
 block('风险率差　A − B',signed(100*(a.risk-b.risk)),'百分点',ci('risk'));
 const box=$('effect');reset(box);
 let text='在全部配对中，仅 A 抵达 '+num(won)+' 次，仅 B 抵达 '+num(lost)+' 次。';
 if(pair&&pair.confirmatory&&!rev){
    const test=d.name.startsWith('stop_')||pair.risk_main?'风险改善与抵达保留判据':'联合优势判据';
    text+='　预设比较 · '+(pair.passes?'满足':'未满足')+test;
 }else text+='　描述性比较';
 box.append(make('b',text),make('span','以上为全部难度，分格数据见下方。'));
 reset($('families'));
 for(const k of new Set(d.records.map(x=>x.family))){
  let t=make('button',fam[k]||k);t.dataset.key=k;t.onclick=()=>{family=k;focus=null;paint();};$('families').append(t);
 }
 if(fromUrl)options($('metric'),Object.keys(metrics).map(k=>[k,metrics[k][0]]),url.get('metric')||'success');
 paint(fromUrl);
}
function shade(z,delta){
 const v=Math.min(1,Math.max(0,Math.abs(z))),a=delta?(z<0?[174,79,20]:[9,105,100]):[24,87,114];
 const rgb=a.map(t=>Math.round(255-(255-t)*(.07+.93*v)));
 return {backgroundColor:'rgb('+rgb.join(',')+')',color:v>.64?'white':'#12313c'};
}
function paint(fromUrl=false){
 const key=$('metric').value||'success',[label,m,unit,n]=metrics[key];
 const rows=d.records.filter(r=>r.family===family);if(!rows.includes(focus))focus=rows.slice().sort((x,y)=>y.count-x.count||x.width-y.width)[0];
 const holder=$('plots');reset(holder);
 const axis=k=>[...new Set(rows.map(r=>r[k]))].sort((x,y)=>x-y);
 const ns=axis('count'),ws=axis('width');
 const diffunit=unit==='%'?'百分点':unit;
 for(let t of $('families').children)t.setAttribute('aria-pressed',String(t.dataset.key===family));
 const value=(r,i)=>m*(i<2?r.values[i===0?A:B][key]:r.values[A][key]-r.values[B][key]);
 const flat=rows.flatMap(r=>[value(r,0),value(r,1)]);
 const min=Math.min(...flat),max=Math.max(...flat),abs=Math.max(...rows.map(r=>Math.abs(value(r,2))));
 for(let i=0;i<3;i++){
  let p=make('div',undefined,'panel'),mat=make('div',undefined,'mat');holder.append(p);
  p.append(make('h3',i===0?'A　'+A:i===1?'B　'+B:'差值　A − B'),make('div',label+' / '+(i<2?unit:diffunit)+'　·　行是障碍数，列是净宽 mm','note'),mat);
  mat.style.gridTemplateColumns='32px repeat('+ws.length+',minmax(0,1fr))';
  mat.append(make('span','件','axis'));for(let w of ws)mat.append(make('span',w,'axis'));
  for(let cnt of ns){
   mat.append(make('span',cnt,'axis yaxis'));
   for(let w of ws){
    const obj=rows.find(x=>x.width===w&&x.count===cnt);
    if(!obj){mat.append(make('span','—','axis'));continue;}
    let z=value(obj,i),v=make('button',i===2?signed(z,n):fmt(z,n));
    const title=(fam[family]||family)+' '+cnt+' 件，'+w+' mm，'+label+' '+v.textContent+(i<2?unit:diffunit);
    v.title=title;v.setAttribute('aria-label',title);
    Object.assign(v.style,shade(i===2?z/(abs||1):(max>min?(z-min)/(max-min):.4),i===2));
    v.dataset.key=cnt+'-'+w;v.onclick=()=>{focus=obj;pick();};mat.append(v);
   }
  }
 }
 $('left-key').textContent='A 较低';$('right-key').textContent='A 较高';
 $('gridInfo').textContent='点击任一格查看回合。前两图共用色阶 '+fmt(min,n)+' 至 '+fmt(max,n)+' '+unit+'，右图以 0 为中心，范围 ±'+fmt(abs,n)+' '+diffunit+'。颜色只表示数值高低。所有回合计入。';
 pick(fromUrl);
}


function pick(fromUrl=false){
 for(let el of $('plots').querySelectorAll('button')){
  let on=el.dataset.key===focus.count+'-'+focus.width;el.classList.toggle('here',on);el.setAttribute('aria-pressed',String(on));
 }
 const c=focus,u=c.values[A],v=c.values[B],N=c.ids.length;
 $('cellName').textContent=(fam[c.family]||c.family)+'　·　'+c.count+' 件　·　净宽 '+c.width+' mm';
 $('cellSub').textContent='同一批 '+N+' 个变体。A '+A+' 抵达 '+u.s+'，风险 '+u.r+'。B '+B+' 抵达 '+v.s+'，风险 '+v.r+'。';
 cases=c.ids.map(([id,k],i)=>{
  let a=u.out.charCodeAt(i)-65,b=v.out.charCodeAt(i)-65;
  return {i,id,k,a:d.outcomes[a],b:d.outcomes[b],type:a===0?(b===0?0:1):(b===0?2:3),risk:[1,2].includes(a)||[1,2].includes(b)};
 });
 const names=['均抵达','仅 A 抵达','仅 B 抵达','均未抵达'],colors=['#4b6e82','#19846e','#d97b35','#bdc9ce'];
 let radio=[['all','全部回合 ('+N+')'],['dis','抵达结果不同 ('+cases.filter(x=>x.type===1||x.type===2).length+')'],['risk','出现风险 ('+cases.filter(x=>x.risk).length+')']];
 const bar=make('div',undefined,'strip');reset($('ribbon'));$('ribbon').append(bar);
 names.forEach((name,i)=>{
  const n=cases.filter(x=>x.type===i).length,part=make('span');part.style.width=100*n/N+'%';part.style.background=colors[i];bar.append(part);
  let t=make('b',name+' '+n);t.style.setProperty('--c',colors[i]);$('ribbon').append(t);
  radio.push([String(i),name+' ('+n+')']);
 });
 options($('filter'),radio,fromUrl?url.get('filter'):'all');
 filterList(fromUrl&&url.has('id')?url.get('id'):null);
}
function filterList(id=null){
 let k=$('filter').value,area=$('items');reset(area);shown=cases.filter(c=>k==='all'||(k==='risk'&&c.risk)||(k==='dis'&&(c.type===1||c.type===2))||String(c.type)===k);
 for(const c of shown){
  const btn=make('button',undefined,'case');btn.dataset.i=c.i;
  btn.append(make('span',c.id+' / '+c.k));
  for(const s of [c.a,c.b])btn.append(make('span',status[s],s==='success'?'pass':['uncertified','contact'].includes(s)?'danger':''));
  btn.onclick=()=>{choose(c);};area.append(btn);
 }
 if(!shown.length)area.append(make('p','本格没有符合这一条件的记录。'));
 let selected=shown.find(c=>c.id===id)||shown[0];choose(selected);
 let current=area.querySelector('[aria-pressed="true"]');area.scrollTop=current?current.offsetTop-area.firstChild.offsetTop:0;
 if(customURL)URL.revokeObjectURL(customURL);
 let rows=[['study','family','number','width_mm','id','variant','A','A_result','B','B_result','A_file','B_file']];
 for(let r of shown)rows.push([d.name,family,focus.count,focus.width,r.id,r.k,A,r.a,B,r.b,...[A,B].map(t=>details(t,r)[2])]);
 customURL=URL.createObjectURL(new Blob([rows.map(z=>z.join(',')).join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));
 $('download').href=customURL;$('download').download=[d.name,family,focus.count,focus.width,A,B,k].join('_')+'.csv';
}
function details(t,c){
 const [source,tag,ss]=d.paths[t],cmd='./research.sh trace '+[source,ss,c.id,c.k,tag].join(' ');
 return [source,cmd,['data',source,'parts',ss,c.id,tag+'.json.gz'].join('/'),ss,tag];
}
function choose(c){
 item=c?c.i:-1;
 for(let b of $('items').querySelectorAll('button'))b.setAttribute('aria-pressed',String(Number(b.dataset.i)===item));
 $('picked').textContent=c?c.id+' / '+c.k:'未选中记录';
 reset($('commands'));reset($('gallery'));$('reason').textContent='';
 if(!c)return;
 const [x,y]=[details(A,c),details(B,c)];
 const matches=window.trials.filter(s=>s.id===c.id&&s.index===c.k&&s.set===x[3]);
 for(let [i,row] of [x,y].entries()){
  let [source,cmd,path,ss,tag]=row,block=make('div',undefined,'command'),a=make('a',(i===0?'A　':'B　')+(i===0?A:B)+' · 原始数据 ↗');
  a.href=path;block.append(a);
  let wrap=make('div'),code=make('code',cmd),copy=make('button','复制');copy.onclick=async()=>{
   try{await navigator.clipboard.writeText(cmd);copy.textContent='已复制';setTimeout(()=>copy.textContent='复制',1750);}
   catch(e){const r=document.createRange(),s=window.getSelection();r.selectNodeContents(code);s.removeAllRanges();s.addRange(r);copy.textContent='已选中';}
  };
  wrap.append(code,copy);block.append(wrap);$('commands').append(block);
 }
 $('reason').textContent='命令会重建单例缓存。每运行一条，打开命令输出所示的本地链接。';
 const view=(s,row)=>s.options.some(o=>o.run===row[0]&&o.method===row[4]);
 let p=matches.find(s=>view(s,x)&&view(s,y));
 if(p)links('gallery',[['打开这对回放','viewer/pair.html?scene='+p.key+'&left='+x[4]+'&right='+y[4]+'&jump=fork']]);
 else{
  const paths=[];
  for(let [i,info] of [x,y].entries()){
   let u=matches.find(s=>view(s,info));
   if(u)paths.push(['查看 '+(i===0?'A':'B')+' 的回放','viewer/index.html?scene='+u.key+'&method='+info[4]]);
  }
  links('gallery',paths);
 }
}
$('ref').onchange=()=>change('ref');$('alt').onchange=()=>change('alt');
$('swap').onclick=()=>{$('ref').value=B;$('alt').value=A;change('ref');};
$('study').onchange=()=>openStudy($('study').value);
$('metric').onchange=()=>paint();
$('filter').onchange=()=>filterList();
$('locate').onclick=async()=>{
 const p=new URLSearchParams({study:d.name,a:A,b:B,family,n:focus.count,w:focus.width,metric:$('metric').value,filter:$('filter').value});
 if(item>=0)p.set('id',cases[item].id);
 const target=new URL(location.href);target.search=p.toString();target.hash='compare';
 try{history.replaceState({},'',target);}catch(e){location.href=target;return;}
 let msg='地址已更新';try{await navigator.clipboard.writeText(location.href);msg='已复制链接';}catch(e){}
 $('locate').textContent=msg;setTimeout(()=>$('locate').textContent='定位链接',1900);
};
options($('study'),window.studies.map(x=>[x.name,x.title]),url.get('study')||'main');
openStudy($('study').value,true);
const frame=$('example'),slide=$('scrub');
let token='',run=false,near=false,t0=0,at=7,limit=18;
function post(data){if(token)frame.contentWindow.postMessage({...data,token},location.protocol==='file:'?'*':location.origin);}
function update(x){at=Math.min(limit,Math.max(0,x));slide.value=at;post({type:'tick',tick:Math.round(at*20)});}
function stop(){run=false;$('play').textContent='▶';$('play').setAttribute('aria-label','播放示例');}
window.addEventListener('message',event=>{
 const s=event.data;
 if(event.source!==frame.contentWindow||!s||s.type!=='step')return;
 token=s.token;const u=s.values;limit=u.n-1;slide.max=limit;$('pos').textContent=(u.step+1)+' / '+u.n;
});
function next(t){
 if(!run)return;
 if(!t0)t0=t;
 if(t-t0>=45){update(at+Math.min(.3,(t-t0)/780));t0=t;}
 if(at>=limit){stop();return;}requestAnimationFrame(next);
}
$('play').onclick=()=>{
 if(run){stop();return;}
 if(at>=limit)update(0);
 run=true;t0=0;$('play').textContent='Ⅱ';$('play').setAttribute('aria-label','暂停示例');requestAnimationFrame(next);
};
slide.oninput=()=>{stop();update(Number(slide.value));};
$('near').onclick=()=>{near=!near;post({type:'view',mode:near?'tip':'total'});$('near').textContent=near?'全臂':'近看';};
frame.addEventListener('load',()=>{if(!token){let c=window.trials.find(x=>x.key==='constricted');token=c.options.find(t=>t.method==='R2').token;update(at);}});
stop();
})();

