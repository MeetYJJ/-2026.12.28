'use strict';
(() => {
const $=x=>document.getElementById(x),S=20;
const list=(window.trials||[]).filter(x=>x.options.length>1);
const byId=new Map(list.map(r=>[r.key,r]));
function plateStudy(key,left,right,method,title){
 const a=byId.get(left),b=byId.get(right);
 if(!a||!b||a.id!==b.id||a.set!==b.set||a.n>=b.n||a.width!==b.width)return;
 const options=[a,b].flatMap(t=>t.options.map(o=>({...o,actual:o.method,method:t.n+' 板 · '+o.method,from:t.key,index:t.index})));
 const group={key,title,group:'加板前后对照',id:a.id,set:a.set,options,start:a.n+' 板 · '+method,
   compare:b.n+' 板 · '+method,tick:0,plates:[a.n,b.n],width:a.width};
 list.splice(0,0,group);byId.set(key,group);
}
plateStudy('matrix_swap','flip1','flip5','R2','一板与两板 · 错孔隔板');
plateStudy('plate_swap','aperture1','aperture3','Hull','一板与三板 · 主动换视');
const param=new URLSearchParams(location.search);
let scene,at=0,end=0,divergence=-1,pending=null,mode='total',speed=0,lastTime=0;
const layers=Array.from(document.querySelectorAll('[data-layer]'));
if(param.get('test')==='layers')layers.find(l=>l.dataset.layer==='truth').checked=true;
function opt(v,t){const a=document.createElement('option');a.value=v;a.textContent=t;return a;}
function viewURL(p,embed){
 const query=new URLSearchParams({scene:p.selected.from||scene.key,method:p.selected.actual||p.selected.method,tick:at/S,view:mode});
 if(embed){
   query.set('pair','1');
   if(layers.find(l=>l.dataset.layer==='truth').checked)query.set('evaluate','1');
 }
 return 'index.html?'+query;
}
function viewer(pos){
 const el=$('panel').content.firstElementChild.cloneNode(true);
 $('panels').append(el);
 const sel=q=>el.querySelector(q),v=sel('iframe'),tag=sel('select');
 const out=Object.fromEntries([...el.querySelectorAll('[data-id]')].map(o=>[o.dataset.id,o]));
 const page=sel('a'),status=sel('.status'),image=sel('canvas'),ctx=image.getContext('2d');
 const self={el,pos,tag,v,out,ctx,status,page,selected:null,ready:null,frame:'',send(type,data){
    if(!self.selected)return;
    const dest=location.protocol==='file:'?'*':location.origin;
    v.contentWindow.postMessage({type,token:self.selected.token,...data},dest);
 }};
 sel('.side').textContent=['A','B'][pos];tag.setAttribute('aria-label','选向器 '+['A','B'][pos]);
 tag.onchange=()=>openPair(false);
 return self;
}
const panels=[viewer(0),viewer(1)];
const loaded=()=>panels.every(p=>p.ready);
const cmap=[[255,225,110],[229,130,77],[151,78,170],[56,90,161],[14,48,78]];
function preview(ctx,src,spec){
 const bytes=atob(src);
 const {width=64,height=48,far=600}=spec;
 if(bytes.length!==width*height*2||!(far>0))throw Error('成像尺寸或量程记录有误');
 if(ctx.canvas.width!==width||ctx.canvas.height!==height){ctx.canvas.width=width;ctx.canvas.height=height;}
 const frame=ctx.createImageData(width,height);
 for(let j=0;j<bytes.length/2;j++){
    const d=bytes.charCodeAt(j*2)+256*bytes.charCodeAt(j*2+1);
    const r=Math.min(3.99999,4*d/(50*far)),i=Math.floor(r),f=r-i;
    for(let t=0;t<3;t++)frame.data[4*j+t]=d?cmap[i][t]*(1-f)+cmap[i+1][t]*f:9;
    frame.data[4*j+3]=255;
 }
 ctx.putImageData(frame,0,0);
}
function stop(){
 cancelAnimationFrame(speed);speed=0;$('play').textContent='▶ 播放';
}
function move(t){
 if(!loaded())return;
 at=Math.max(0,Math.min(end,Math.round(t)));
 document.body.dataset.ready='aligning';
 $('cursor').value=at;
 $('clock').textContent='第 '+(1+Math.floor(at/S))+' 帧';
 for(const p of panels){p.send('tick',{tick:at});p.page.href=viewURL(p,false);}
 if(at===end)stop();
}
function start(){
 if(speed){stop();return;}
 if(!loaded())return;
 if(at===end)move(0);
 lastTime=performance.now();$('play').textContent='Ⅱ 暂停';
 const play=now=>{
   const dt=now-lastTime;
   if(dt>44){move(at+Math.max(1,Math.min(4,Math.round(dt/45))));lastTime=now;}
   if(at<end)speed=requestAnimationFrame(play);
 };
 speed=requestAnimationFrame(play);
}
function choose(pair){
 scene=byId.get($('scenes').value);if(!scene)return;
 const names=scene.options.map(o=>o.method);
 const main=names.includes(pair.left)?pair.left:scene.start;
 let preferred=main==='R2'?['Dual','Switch','TBSc','Contour']:['R2','E8','H0','TBSc'];
 if(scene.key==='information')preferred=['Masked'];
 if(scene.key==='short')preferred=['Dual','R2'];
 if(scene.key.startsWith('err_'))preferred=['Switch','R4','TBSc'];
 if(scene.key==='constricted'||scene.key==='ribs')preferred=['Contour','P0'];
 if(scene.key==='far_lip')preferred=['E8'];
 const pixel=scene.set==='pixel_loss',intervention=scene.set==='hidden_rod'||pixel;
 document.querySelector('[data-view="slice"]').textContent=pixel?'像素放大':'入口截面';
 document.querySelector('[data-view="slice"]').hidden=!intervention;
 if(!intervention&&mode==='slice')views[0].click();
 document.querySelector('.brand h1').textContent=intervention?'视觉盲区对照':'同场景选向对照';
 document.querySelector('.brand p').textContent=pixel?'轴向后移　·　像素命中与盲区':intervention?'同一起点　·　主动改变小柱有无':'共用几何与起点　·　独立执行和观测';
 if(scene.plates){
    document.querySelector('.brand h1').textContent='增设隔板前后';
    document.querySelector('.brand p').textContent='同一母场景　·　各用自己的真实运动记录';
    preferred=[scene.compare];
 }
 if(intervention)preferred=[main.endsWith('Open')?main.slice(0,-4):main+'Open'];
 if(pixel&&scene.key!=='pixel_identical')preferred=[main==='Lift'?'Flat':'Lift'];
 const other=names.includes(pair.right)?pair.right:[...preferred,...names].find(x=>x!==main&&names.includes(x));
 $('stamp').textContent=scene.id+' / '+scene.index+'  ·  '+(intervention?'两种几何 × '+scene.options.length/2+' 版':scene.options.length+' 种方法');
 if(scene.plates)$('stamp').textContent=scene.id+'  ·  '+scene.width+' mm  ·  '+scene.plates.join(' 或 ')+' 块板';
 for(const p of panels){
    const label=x=>x.endsWith('Open')?'开敞':(pixel?(scene.index===1?'球头':'接杆'):'有柱');
    p.tag.replaceChildren(...names.map(x=>opt(x,intervention?label(x)+' · '+x.replace(/Open$/,''):x)));p.tag.value=p.pos?other:main;
 }
 at=Number.isFinite(pair.tick)?Math.round(pair.tick*S):scene.tick*S;
 openPair(true);
}
function openPair(reset){
 stop();$('fork').disabled=true;$('pin').hidden=true;
 document.body.dataset.ready='loading';
 $('help').textContent='读取两份独立日志并核对场景…';
 $('cursor').disabled=true;
 for(const p of panels){
    const sel=scene.options.find(x=>x.method===p.tag.value);
    if(!reset&&p.selected?.token===sel.token&&p.ready)continue;
    p.selected=sel;p.ready=null;p.observedTick=null;p.el.classList.add('loading');
    p.status.className='status';p.status.textContent='读取中';p.el.querySelector('.algorithm').textContent='';
    p.v.src=viewURL(p,true);p.page.href=viewURL(p,false);
 }
 if(loaded())align();
}
function align(){
 const [a,b]=panels.map(p=>p.ready);
 const column=['hidden_rod','pixel_loss'].includes(scene.set)&&a.prefix&&b.prefix&&a.idx!==b.idx&&
     [a.idx,b.idx].includes(0)&&[a.idx,b.idx].includes(scene.index);
 const added=scene.plates&&a.idx!==b.idx&&a.shape&&b.shape&&panels.every(p=>p.ready.idx===p.selected.index)&&
     a.shape.length!==b.shape.length&&a.shape.slice(0,Math.min(a.shape.length,b.shape.length)).every((v,i)=>v===b.shape[i]);
 if(a.geom!==b.geom||(a.idx!==b.idx&&!column&&!added)){
   $('help').textContent='几何记录不同，已关闭同步。';return;
 }
 end=Math.max(a.last,b.last);
 $('cursor').max=end;$('cursor').disabled=false;
 divergence=-1;
 for(let t=0;t<Math.max(a.signature.length,b.signature.length);t++){
    if(a.signature[t]!==b.signature[t]){divergence=t;break;}
 }
 $('pin').hidden=divergence<0;$('fork').disabled=divergence<0;
 if(divergence>=0)$('pin').style.left=(100*divergence*S/Math.max(end,1))+'%';
 let comment='几何已配对';
 if(added)comment='已核对相同前板和已有障碍 · '+(panels[0].selected.actual===panels[1].selected.actual?'同方法加板':'方法与板数同时改变');
 if(column){
    let equal=0,actions=0;
    const stop=Math.min(a.prefix.length,b.prefix.length);
    while(equal<stop&&a.prefix[equal][0]===b.prefix[equal][0])equal++;
    while(actions<stop&&a.prefix[actions][1]===b.prefix[actions][1])actions++;
    comment=(panels[0].selected.method.replace(/Open$/,'')===panels[1].selected.method.replace(/Open$/,'')?'仅改变障碍':'同时改变方法与障碍')+
       ' · 原始深度前 '+equal+' 帧相同，观测与指令前 '+actions+' 帧相同';
 }
 $('help').textContent=(divergence>=0?'首处分歧在第 '+(divergence+1)+' 帧（tick '+divergence+'）':'回放精度下未见执行与屏蔽分歧')+
   '　·　'+comment+'　·　'+(a.stream===b.stream?'同一随机流编号':'不同策略随机流');
 for(const p of panels){
    p.send('view',{mode});
    for(const l of layers)p.send('layer',{key:l.dataset.layer,checked:l.checked});
 }
 if(pending==='fork'&&divergence>=0)at=divergence*S;
 if(pending==='end')at=end;
 pending=null;move(at);
}
window.addEventListener('message',e=>{
 const p=panels.find(k=>e.source===k.v.contentWindow);
 if(!p||!p.selected||e.data?.token!==p.selected.token)return;
 const data=e.data.values;if(!data)return;
 if(e.data.type==='ready'){
    p.ready=data;p.el.classList.remove('loading');
    p.status.textContent=data.status;
    p.status.className='status '+(p.selected.status==='success'?'good':['contact','uncertified'].includes(p.selected.status)?'risk':'');
    const actual=p.selected.actual||p.selected.method;
    const display=data.title.startsWith(actual+' · ')?data.title.slice(actual.length+3):data.title;
    p.el.querySelector('.algorithm').textContent=display===actual?'':display;
    p.el.querySelector('.depth small').textContent=data.width+' × '+data.height+' · 近处黄';
    p.tag.title=data.title;
    if(loaded())align();
 }else if(e.data.type==='camera'){
    panels[1-p.pos].send('camera',{values:data});
 }else if(e.data.type==='step'){
    const v=data;const put=(k,q)=>{p.out[k].textContent=q;};
    if(p.ready&&!speed&&v.tick!==Math.min(at,p.ready.last))return;
    p.observedTick=v.tick;
    put('now',v.stop?'第 '+v.n+' 帧 · 已到末态':'第 '+(v.step+1)+' / '+v.n+' 帧'+(v.masked?' · 屏蔽图像':'')+
       (v.slot>=0?' · 槽号 '+v.slot:'')+(v.look?' · '+v.look:''));
    put('move',v.stop?p.status.textContent:v.choice);
    put('y',v.y.toFixed(1));put('gain',((v.seen-v.init)*100/v.total).toFixed(2)+'%');
    put('feed',v.feed.toFixed(1));put('spool',v.spool.toFixed(2)+' mm');put('bend',v.q.toFixed(2)+'°');
    if(p.ready&&p.frame!==v.frame){p.frame=v.frame;preview(p.ctx,v.frame,p.ready);}
    if(loaded()&&panels.every(x=>x.observedTick===Math.min(at,x.ready.last)))document.body.dataset.ready='paired';
 }
});
$('play').onclick=start;
$('cursor').oninput=()=>{stop();move(Number($('cursor').value));};
$('prev').onclick=()=>{stop();move(S*(Math.ceil(at/S)-1));};
$('next').onclick=()=>{stop();move(S*(Math.floor(at/S)+1));};
$('fork').onclick=()=>{stop();if(divergence>=0)move(divergence*S);};
$('swap').onclick=()=>{
 const [a,b]=panels.map(p=>p.tag.value);panels[0].tag.value=b;panels[1].tag.value=a;openPair(true);
};
for(const l of layers)l.onchange=()=>{for(const p of panels)p.send('layer',{key:l.dataset.layer,checked:l.checked});};
const views=Array.from(document.querySelectorAll('[data-view]'));
for(const b of views)b.onclick=()=>{
 mode=b.dataset.view;
 for(const v of views)v.classList.toggle('on',v===b);
 for(const p of panels)p.send('view',{mode});
};
(views.find(v=>v.dataset.view===param.get('view'))||views[0]).click();
$('locate').onclick=()=>{
 const u='?'+new URLSearchParams({scene:scene.key,left:panels[0].tag.value,right:panels[1].tag.value,tick:at/S,view:mode});
 try{history.replaceState(null,'',u);$('locate').textContent='已更新地址';setTimeout(()=>$('locate').textContent='定位链接',1600);}
 catch{location.search=u;}
};
window.addEventListener('keydown',e=>{
 if(['BUTTON','SELECT','INPUT'].includes(e.target.tagName))return;
 if(e.key===' '){e.preventDefault();start();}
 if(e.key==='ArrowLeft')$('prev').click();
 if(e.key==='ArrowRight')$('next').click();
});
const groups=new Map();
for(const s of list){
 if(!groups.has(s.group)){const g=document.createElement('optgroup');g.label=s.group;$('scenes').append(g);groups.set(s.group,g);}
 groups.get(s.group).append(opt(s.key,s.title));
}
$('scenes').onchange=()=>choose({});
if(!list.length){$('help').textContent='未找到配对记录';return;}
const name=param.get('scene');$('scenes').value=byId.has(name)?name:byId.has('over')?'over':list[0].key;
pending=param.get('jump');
choose({left:param.get('left'),right:param.get('right'),tick:param.has('tick')?Number(param.get('tick')):NaN});
})();

