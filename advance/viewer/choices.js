'use strict';
(()=>{
const $=x=>document.getElementById(x),nav=new URLSearchParams(location.search);
const meta=window.choiceIndex;
if(meta&&window.arcIndex)for(const key of ['examples','rows'])meta[key]=[...window.arcIndex[key],...meta[key]];
const name={P0:'开题引导采样',noFK:'去正解复评',A:'严格逆解',AR:'邻域逆解',ARflex:'邻域逆解与三档送进',B:'局部随机构型',C:'直接朝向目标',
noNoise:'去扰动',noGuide:'仅局部扰动',noF:'去目标收益',noQ:'去构型代价',randomDir:'等模长随机方向',
H0:'全库通行余量',R2:'上界筛选',R4:'主动侧移补看',TBSc:'三维触须',Q8:'分位轮廓',Contour:'近端可靠轮廓',
Bound2:'约束逆解 2 mm',Bound20:'约束逆解 20 mm',Bound20F:'约束逆解全步',Bound80:'宽容差逆解',Axis20:'视轴邻域逆解',Comp:'补偿支座的引导'};
const labels={entry:'入口',first:'前段',middle:'中段',limit:'近限位'};
Object.assign(name,{ARaxis:'逆解释放滚转',Row:'行空间扰动',Null:'零空间扰动',RowEq:'等模行空间扰动',NullEq:'等模零空间扰动',Feed:'补偿支座送进',EndF:'只用目标增量终评',FeedEnd:'送进补偿与目标终评'});
const kind={coil:'连续弧 · 旋转管道',port:'连续弧 · 倾斜孔板',duct:'万向节 · 折弯通道',matrix:'万向节 · 错位隔板'};
const reasons={ok:'通过端点',bend:'角度/正向分支',cable_path:'沿途绳程',duplicate:'去重',feed:'进给量',guide:'单跨绳长',invalid:'未解出',joint_step:'动作幅度',known_end:'已测障碍',known_path:'已知路径失败',self:'自碰撞',spool:'累计绳程',spool_step:'单次绳程'};
const status={contact:'接触',uncertified:'未认证',arrived:'已到达',known_path:'局部路径失败',no_endpoint:'无合规端点',path_budget:'无可用路径',no_reference:'空参考',no_direction:'无备选',reach_certificate:'参考几何超界'};
const mode={gain:'实得新增',gap:'间隙',score:'分数',order:'请求序号',error:'位置误差',full:'旋转误差'};
const S={};let raw,menu,m,control,items,index=-1,block;
const number=(x,d=1)=>Number.isFinite(x)?x.toFixed(d):'—',num=x=>x.toLocaleString('zh-CN');
const vec=(p,d=2)=>p?p.map(v=>number(v,d)).join('，'):'—';
const read=(method,j)=>method.data[j]?Object.fromEntries(raw.field.map((k,n)=>[k,method.data[j][n]])):null;
const label=k=>k+' · '+(name[k]||k);
const methodKey=()=>$('algorithm').value,opposite=()=>$('other').value;
function el(type,text,cl){
 const q=document.createElement(type);if(text!==undefined)q.textContent=text;if(cl)q.className=cl;return q;
}
function list(root,parts){
 const block=$(root);block.replaceChildren();
 for(const [k,v] of parts)block.append(el('dt',k),el('dd',v));
}
function option(node,key,label){
 const item=el('option',label);item.value=key;$(node).append(item);
}
function summary(tag,role){
 const v=raw.methods[tag],s=read(v,v.chosen);
 const result=(s?status[s.health]:status[v.status])||v.status;
 const card=el('div',undefined,'scorecard'),a=el('div');
 a.append(el('small',role),el('h2',label(tag)));
 card.append(a);
 for(const [head,value,cl] of [
 ['实得新增 ROI',num(s?s.gain:0),'gain'],['合规 / 端点请求',v.legal+' / '+v.attempts,''],[result,s?'请求 '+(s.order+1):'未执行',s?.health==='arrived'?'':'danger']]){
    const b=el('div',undefined,cl);b.append(el('small',head),el('b',value));card.append(b);
 }
 $('comparison').append(card);
}
const svg=$('chart');
function shape(kind,attrs,parent=svg,v){
 const z=document.createElementNS('http://www.w3.org/2000/svg',kind);
 for(const [k,a] of Object.entries(attrs))z.setAttribute(k,a);
 if(v!==undefined)z.textContent=v;
 parent.append(z);return z;
}
function plot(){
 const k=$('metric').value;
 const get=item=>k==='order'?item.order+1:item[k];
 const show=items.map((e,i)=>({i,x:get(e),y:e.gain,e})).filter(v=>Number.isFinite(v.x));
 svg.replaceChildren();
 $('plotTitle').textContent=methodKey()+' 的'+mode[k]+'与实得收益';
 const message=methodKey()==='R2'?'R2 只核验足以确定选择的请求。切换 H0 查看相同评分的全库候选。':
    ['R4','TBSc'].includes(methodKey())?'本方法会跳过部分请求。未核验的数值上界不参与评分散点。':'每点为一个端点合规的候选，横轴为在线信息，纵轴仅用于事后评价。';
 $('caption').textContent='本图显示 '+show.length+' / '+items.length+' 项。'+message;
 if(!show.length){
  shape('text',{x:390,y:155,'text-anchor':'middle',class:'emptyText'},svg,items.length?'此方法没有这项数据，请切换横轴。':'没有候选通过端点检查。');return;
 }
 const L=72,R=743,T=39,B=277;
 const maximum=Math.max(1,...show.map(v=>v.y));
 let lo=Math.min(...show.map(v=>v.x)),hi=Math.max(...show.map(v=>v.x));
 const pad=(hi-lo)*.035||Math.max(.2,Math.abs(lo)/5);
 lo-=pad;hi+=pad;
 const max=Math.ceil(maximum/4)*4;
 const h=x=>L+(R-L)*(x-lo)/(hi-lo),v=y=>B-(B-T)*y/max;
 shape('text',{x:L,y:18},svg,'实际新增 ROI 体素数');
 for(let i=0;i<5;i++){
  const y=i*max/4;
  shape('line',{x1:L,x2:R,y1:v(y),y2:v(y)});
  shape('text',{x:L-14,y:v(y)+4,'text-anchor':'end'},svg,num(y));
 }
 for(let i=0;i<6;i++){
  const x=lo+(hi-lo)*i/5;
  shape('line',{x1:h(x),x2:h(x),y1:T,y2:B});
  shape('text',{x:h(x),y:B+26,'text-anchor':'middle'},svg,number(x,hi-lo<1?3:hi-lo<10?2:1));
 }
 const tip=$('tip');
 const order=q=>q.i===index?3:q.i===m.chosen?2:q.y>0?1:0;
 for(const t of show.sort((a,b)=>order(a)-order(b))){
   const {i,e,x,y}=t,px=h(x),py=v(y),best=i===m.chosen;
   const col=e.health==='arrived'?(y?'good':'empty'):e.health==='known_path'?'block':'risk';
   const g=shape('g',{class:'point '+col+(best?' sel':''),transform:'translate('+px+' '+py+')'});
   if(best)shape('path',{d:'M0,-8L8,0 0,8 -8,0Z',class:'mark'},g);
   else shape('circle',{cx:0,cy:0,r:5.2,class:'mark'},g);
   if(i===index)shape('circle',{r:11,class:'now'},g);
   shape('circle',{r:8,fill:'transparent'},g);
   g.onclick=()=>select(i,true);
   g.onpointerenter=()=>{
     tip.textContent='#'+(e.order+1)+'  '+mode[k]+' '+number(x,k==='score'?4:1)+'  ·  新增 '+num(y);
     tip.hidden=false;tip.style.left=Math.max(0,Math.min(svg.clientWidth-tip.offsetWidth,px*svg.clientWidth/780-30))+'px';
     tip.style.top=Math.max(0,py*svg.clientHeight/320-45)+'px';
   };
   g.onpointerleave=()=>tip.hidden=true;
 }
}
function select(i,jump=false){
 index=i;$('tip').hidden=true;plot();
 window.inspectLight?.update(raw,methodKey(),i,opposite());
 const a=items[i],flag=$('highlight'),head=$('heading');
 $('best').disabled=m.chosen<0;
 for(const [key,v] of Object.entries(S))v.classList.toggle('active',+key===i);
 if(jump&&S[i]){
   const p=S[i].parentNode.parentNode.parentNode;
   p.scrollTop=Math.max(0,S[i].offsetTop-S[i].parentElement.offsetTop-p.clientHeight/2);
 }
 head.textContent=a?'请求 '+(a.order+1)+(i===m.chosen?' · 在线选中':' · 离线检验'):'本步未选择';
 if(!a){flag.textContent=status[m.status]||m.status;flag.className='fail';list('terms',[['尝试',m.attempts],['合规端点',m.legal],['路径尝试',m.n_path]]);list('poses',[]);return;}
 flag.className=a.health==='arrived'&&a.gain?'':'fail';
 flag.textContent=(status[a.health]||a.health)+'　实得新增 '+num(a.gain)+' 个体素';
 const ref=m.pool[a.ref],terms=[['参考序号',ref?a.ref+1:'—'],['在线分数',number(a.score,6)],['实际可见 ROI',num(a.visible)],['图上新增（全域）',num(a.new)],['端点已测间隙',number(a.gap,3)+' mm']];
 if(ref)terms.push(['光心位置误差',number(a.error,2)+' mm'],['视轴 / 完整姿态',number(a.axis,2)+'° / '+number(a.full,2)+'°']);
 if(a.G!==null)terms.push(['G / F',number(a.G,5)+' / '+number(a.F,5)],['P / Q',number(a.P,5)+' / '+number(a.Q,5)]);
 if(ref)terms.push(['名义参考分',number(ref.terms.S,6)]);
 if(methodKey()==='noFK')terms.push(['评分提示','用名义参考的 G、F、P']);
 if(Number.isFinite(a.eps_norm))terms.push(['扰动模 / 一阶量',number(a.eps_norm,4)+' rad / '+number(a.linear_delta,5)],['光心 / 段端位移',number(a.delta_mm,3)+' / '+number(a.delta_body,3)+' mm'],['扰动转角',number(a.delta_deg,3)+'°']);
 list('terms',terms);
 list('poses',[['当前位置',vec(raw.state.cam.p)],['参考位置',vec(ref?.p)],['实际位置',vec(a.camera)],['参考视轴',vec(ref?.f,4)],['实际视轴',vec(a.look,4)],['实际上方向',vec(a.up,4)],['当前 q / °',vec(raw.state.q.map(v=>v*180/Math.PI),2)],['候选 q / °',vec(a.q.map(v=>v*180/Math.PI),2)]]);
}
function rows(){
 const body=$('candidates'),k=$('order').value;
 body.replaceChildren();for(const a of Object.keys(S))delete S[a];
 const ids=items.map((v,i)=>i).sort((i,j)=>k==='order'?items[i].order-items[j].order:(items[j][k]??-Infinity)-(items[i][k]??-Infinity));
 for(const i of ids){
  const x=items[i],row=el('tr',undefined,m.chosen===i?'picked':'');
  row.tabIndex=0;
  const vals=[(m.chosen===i?'◆ ':'')+(x.order+1),x.ref<0?'—':x.ref+1,number(x.ds),number(x.gap,3),number(x.angle,2),number(x.spool,2),number(x.score,6),status[x.health],num(x.visible),num(x.gain)];
  vals.forEach((v,j)=>row.append(el('td',v,j===7&&x.health!=='arrived'?'alert':'')));
  row.onclick=()=>select(i);row.onkeydown=e=>{if(e.key==='Enter')row.click();};
  row.classList.toggle('active',i===index);body.append(row);S[i]=row;
 }
}
function update(i){
 if(!raw)return;
 m=raw.methods[methodKey()];control=raw.methods[opposite()];
 items=m.data.map((_,j)=>read(m,j));index=-1;
 $('comparison').replaceChildren();summary(methodKey(),'主方法');summary(opposite(),'同状态对照');
 $('bankTitle').textContent=methodKey()+' · 端点合规的 '+m.legal+' 个候选';
 const txt=Object.entries(m.reasons).filter(([k,v])=>v).map(([k,v])=>(reasons[k]||k)+' '+v);
 if(m.bypassed)txt.push('延后 '+m.bypassed);
 $('reasons').textContent=txt.join('　·　')+'　　路径核验 '+m.n_path+' 次，路径失败也计入端点通过数。';
 rows();
 let id=i!==undefined?items.findIndex(v=>v.order===i):-1;
 if(id<0)id=m.chosen>=0?m.chosen:items.length?0:-1;
 select(id,true);
 list('files',[['原始分片',raw.file],['SHA-256',raw.hash],...(raw.inverse?[['加强版分片',raw.inverse.file],['SHA-256',raw.inverse.hash]]:[]),['姿态序号',raw.tick],['历史方法',raw.slot==='limit'?'单独给定初态':raw.source],['策略随机流',raw.stream],['已知 ROI',num(raw.seen)+' / 12,500'],['雅可比奇异值',vec(raw.sigma,6)],['主方法计时',number(m.time,4)+' ms'],['对照计时',number(control.time,4)+' ms']]);
}
function load(id,a,b,i){
 if(!meta.rows.find(v=>v.key===id))id=meta.examples[0].scene;
 $('state').value=id;$('work').style.opacity=.45;
 block={id,a,b,i};const q=document.createElement('script');q.src='poses/'+id+'.js';
 q.onerror=()=>{$('metadata').textContent='无法读取 '+id+'，请检查本地分片。';};
 q.onload=()=>q.remove();document.head.append(q);
}
window.openChoices=function(id,obj){
 if(block.id!==id)return;
 raw=obj;menu=Object.keys(name).filter(k=>k in raw.methods);
 for(const key of ['algorithm','other']){
   $(key).replaceChildren();
   for(const k of menu)option(key,k,label(k));
 }
 $('algorithm').value=menu.includes(block.a)?block.a:'P0';$('other').value=menu.includes(block.b)?block.b:'noFK';
 $('metadata').textContent=kind[raw.type]+'　'+raw.id+'　·　'+raw.n+' 件 / '+raw.width+' mm　·　'+labels[raw.slot]+'，第 '+raw.tick+' 步　·　已知目标 '+num(raw.seen)+' / 12,500';
 $('work').style.opacity=1;update(block.i);document.body.dataset.ready=id;
};
function chosen(){
 const c=meta.examples.find(x=>x.case===$('example').value);
 if(c)load(c.scene,c.focus,c.other);
}
function reset(){ $('example').value=''; }
$('example').onchange=chosen;
$('state').onchange=()=>{reset();load($('state').value,methodKey(),opposite());};
$('algorithm').onchange=$('other').onchange=()=>{reset();update();};
$('swap').onclick=()=>{reset();const q=methodKey();$('algorithm').value=opposite();$('other').value=q;update();};
$('best').onclick=()=>select(m.chosen,true);$('metric').onchange=plot;$('order').onchange=rows;
$('locate').onclick=()=>{
 const p=new URLSearchParams({state:$('state').value,method:methodKey(),other:opposite(),metric:$('metric').value});
 if(!$('eyes').hidden)p.set('optics','1');
 if(items[index])p.set('trial',items[index].order);
 try{history.replaceState(null,'','?'+p.toString());$('locate').textContent='已写入地址栏';}
 catch(e){location.search=p.toString();}
};
if(!meta){$('metadata').textContent='候选记录尚未生成。';return;}
option('example','','自行选择');
for(const e of meta.examples)option('example',e.case,e.title);
for(const v of meta.rows)option('state',v.key,(v.pcc?'弧 · ':'节 · ')+v.id+'　'+labels[v.slot]+'　'+v.n+' / '+v.width);
if(nav.has('metric')&&Object.keys(mode).includes(nav.get('metric'))) $('metric').value=nav.get('metric');
if(nav.has('state'))load(nav.get('state'),nav.get('method'),nav.get('other'),nav.has('trial')?Number(nav.get('trial')):undefined);
else{$('example').value=meta.examples.find(x=>x.case===nav.get('case'))?.case||meta.examples[0].case;chosen();}
})();

