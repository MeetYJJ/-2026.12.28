'use strict';
(()=>{
const O=window.Optic,V=O;
const {add,sub,dot,mul,cross,unit}=V;
const $=k=>document.getElementById(k),val=x=>x.toLocaleString('zh-CN');
const canvas=$('ray-scene'),ctx=canvas.getContext('2d');
const C=['#bbccdc','#43e3b8','#ffad5e','#e2a1eb'];
const stateName={contact:'接触',known_path:'局部路径失败',uncertified:'未认证'};
const enabled=k=>$('r-'+k).checked;
let state,raw,focus,other,trial=-1,doc=null,prefix,images=[],activeRay=null,req=false,loading=null;
let orient,tilt,scale,anchor,drag,W,H;
let pts=[],novel=[],mark=null,projection,ratio;
const show=s=>{ $('optical-status').textContent=s; };
const presets={home:[-.22,.38,1],tip:[-.25,.38,1],roi:[-.43,.53,1],reset:[-.22,.38,1]};
function apply(k){
 anchor=k==='reset'?'home':k;
 [orient,tilt,scale]=presets[anchor];
 for(const v of ['home','tip','roi'])$('scan-'+v).classList.toggle('chosen',v===anchor);
 schedule();
}
function schedule(){
 if(req||$('eyes').hidden||!images.length)return;
 req=true;requestAnimationFrame(()=>{req=false;if(!$('eyes').hidden&&images.length)paint();});
}
function toggle(on){
 $('eyes').hidden=!on;$('toggle-eye').setAttribute('aria-pressed',String(on));
 $('toggle-eye').textContent=on?'收起三维复核':'三维与光线复核';
 if(on&&raw)prepare();
}
function clear(){
 images=[];activeRay=null;pts=[];novel=[];mark=null;
 $('images').replaceChildren();$('overlap').replaceChildren();
 $('ray-note').textContent='';$('ray-readout').textContent='';
 ctx.clearRect(0,0,canvas.width,canvas.height);
 $('optical-status').classList.remove('drift');
}
function stage(){
 clear();
 const b=raw.methods[other].chosen;
 const present=prefix.history[prefix.history.length-1];
 const left=O.after(raw,doc,prefix,focus,trial),right=O.after(raw,doc,prefix,other,b);
 images=[present,left,right];
 const ok=prefix.match&&images.slice(1).every(x=>!x||x.match);
 const row=trial>=0?raw.methods[focus].data[trial]:null;
 mark=row?raw.methods[focus].pool[row[1]]:null;
 $('optical-status').classList.toggle('drift',!ok);
 const text=ok?'✓　历史累计、可复算动作的单帧实见与新增格数一致':'核对有差异。下图为重算值，正式统计取原始分片。';
 show(text+'　·　历史 '+prefix.history.length+' 帧，已知 '+val(prefix.n)+' 格　·　'+(raw.methods[focus].chosen===trial&&trial>=0?'所查为在线首选':trial>=0?'所查为离线备选':'主方法无可选动作'));
 const list=$('ray-note');list.replaceChildren();
 for(const [i,title] of ['当前姿态',focus,other,...(mark?['分配参考']:[])].entries()){
  const x=document.createElement('span');x.textContent='● '+title;x.style.color=C[i];list.append(x);
 }
 let only=0,both=0,control=0;
 for(let i=0;i<prefix.known.length;i++)if(!prefix.known[i]){
  const a=left?.cells?.[i],b=right?.cells?.[i];
  if(!a&&!b)continue;
  const k=a&&b?3:a?1:2;if(k===1)only++;else if(k===2)control++;else both++;
  novel.push([O.center(i),k]);
 }
 for(const [s,k] of [['仅所查新增',only],['共同新增',both],['仅对照新增',control]]){
  const el=document.createElement('div'),b=document.createElement('b');
  el.textContent=s;b.textContent=val(k);el.append(b);$('overlap').append(el);
 }
 const cloud=[];
 for(const snap of prefix.history){
  const q=snap.frame.cam,axes=[cross(q.f,q.up),q.f,q.up];
  for(let i=0;i<snap.range.length;i++){
   if(!snap.range[i])continue;
   cloud.push(add(q.p,mul(O.rotate(axes,O.px[i]),snap.range[i])));
  }
 }
 const step=Math.max(1,Math.ceil(cloud.length/9000));
 pts=cloud.filter((_,i)=>i%step===0);
 $('ray-readout').textContent='点击量程图中的一个像素，在三维图中定位测线。';
 const imgCaptions=['当前帧 · 运动前',focus+(row?' · 请求 '+(row[0]+1):' · 无请求'),other+' · 对照首选'];
 for(let j=0;j<3;j++){
  const f=images[j],box=document.createElement('div'),pic=document.createElement('canvas'),numbers=document.createElement('div');
  box.className='depth-item';pic.width=64;pic.height=48;
  const state=document.createElement('b'),main=document.createElement('strong'),note=document.createElement('small');
  state.textContent=imgCaptions[j];
  if(f?.range){
   main.textContent=j?'新增 '+val(f.gain)+' 格':'实见 '+val(f.visible)+' 格';
   note.textContent='有效回波 '+val(f.valid)+' / 3,072'+(j?' · 实见 '+val(f.visible)+' 格':'');
   if(j&&!f.match)note.textContent+=' · 原记录新增 '+val(f.expected);
   pic.onclick=event=>probe(event,pic,j);
   pic.tabIndex=0;pic.setAttribute('role','button');pic.setAttribute('aria-label',imgCaptions[j]+'，点击像素检查射线，回车检查中央像素');
   pic.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();probe(null,pic,j);}};
  }else{
   main.className='failed';main.textContent=f?stateName[f.blocked]||f.blocked:'未选出动作';
   note.textContent='没有终点测量 · 新增 0 格';
  }
  numbers.append(state,main,note);box.append(pic,numbers);$('images').append(box);
 }
 document.body.dataset.optical=ok?'same':'different';paintDepth();paint();schedule();
}
function shade(t) {
 if(t<=0)return [10,22,38];
 const k=Math.min(1,t/600)*2,r=k<=1?k:k-1;
 const [a,b]=k<=1?[[247,216,141],[20,142,152]]:[[20,142,152],[37,59,96]];
 return a.map((u,i)=>Math.round(u+(b[i]-u)*r));
}
function paintDepth(){
 const mode=$('opt-mode').value;
 for(let i=0;i<images.length;i++){
  const v=images[i],pic=$('images').children[i].firstElementChild,x=pic.getContext('2d');
  pic.parentNode.classList.toggle('active',activeRay?.i===i);
  if(!v?.range){
   x.strokeStyle='#768d9a';x.lineWidth=.7;x.beginPath();
   x.moveTo(26,24);x.lineTo(38,24);x.stroke();continue;
  }
  const a=x.createImageData(64,48);
  for(let k=0;k<3072;k++){
   let c=shade(v.range[k]);
   if(mode!=='full'){
    if(v.image[k]===2)c=[255,114,59];
    else if(v.image[k]===1)c=[161,243,228];
    else if(mode==='cells')c=v.range[k]?[46,78,96]:[10,22,38];
    else if(v.range[k])c=c.map(t=>Math.round(.78*t));
   }
   a.data.set([...c,255],4*k);
  }
  x.putImageData(a,0,0);
  if(activeRay?.i===i){
   const {u,w}=activeRay;x.strokeStyle='white';x.lineWidth=.7;
   x.strokeRect(u-1.5,w-1.5,4,4);
  }
 }
 $('opt-legend').innerHTML=mode==='full'?'有效量程　0 <i></i> 600 mm　·　深底为无回波。':
  '橙色测线经过本帧新增的目标格，浅青只经过已知目标格。'+(mode==='cells'?'蓝色为其余回波。':'其余回波按量程着色。')+'深底为无回波。';
}
function probe(e,pic,i){
 const r=pic.getBoundingClientRect();
 const u=e?Math.min(63,Math.max(0,Math.floor(64*(e.clientX-r.left)/r.width))):32;
 const w=e?Math.min(47,Math.max(0,Math.floor(48*(e.clientY-r.top)/r.height))):24;
 const k=w*64+u,v=images[i],{p,f,up}=v.frame.cam;
 const d=O.rotate([cross(f,up),f,up],O.px[k]),l=v.range[k];
 const tip=add(p,mul(d,l||600));
 activeRay={i,u,w,p,tip,invalid:!l};
 const note=l?l.toFixed(3)+' mm　·　交点 ('+tip.map(x=>x.toFixed(1)).join(', ')+') mm　·　'+['目标外','仅已知目标格','有新目标格'][v.image[k]]:'无有效回波，虚线至 600 mm 仅示方向。';
 $('ray-readout').textContent='像素 ('+u+', '+w+')　'+note;
 paintDepth();schedule();
}
function prepare(){
 if($('eyes').hidden||!raw)return;
 if(doc?.state===state&&prefix){stage();return;}
 clear();show('正在读取同一冻结状态并独立重算相机测量…');
 if(loading===state)return;
 loading=state;const id=state;
 const s=document.createElement('script');s.src='exposures/'+id+'.js';
 s.onload=()=>s.remove();s.onerror=()=>{s.remove();if(state===id){loading=null;show('未找到当前离线光学分片。');}};
 document.body.append(s);
}
window.recastInput=(id,d)=>{
 if(state!==id)return;
 loading=null;doc=d;prefix=O.restore(d);if(!$('eyes').hidden)stage();
};
window.inspectLight={update:(r,k,i,b)=>{
 const id=r.id+'_'+r.slot;
 if(id!==state){state=id;doc=prefix=null;document.body.dataset.optical='loading';}
 raw=r;focus=k;trial=i;other=b;prepare();
}};


function point(p,color,size){
 let z=projection(p);ctx.fillStyle=color;ctx.beginPath();ctx.arc(z[0],z[1],size,0,Math.PI*2);ctx.fill();
}
function line(list,color,w=1,dash=[]){
 ctx.lineWidth=w;ctx.strokeStyle=color;ctx.setLineDash(dash);ctx.beginPath();
 list.forEach((p,i)=>{const [x,y]=projection(p);if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);});
 ctx.stroke();ctx.setLineDash([]);
}
function tag(p,msg,c,dx=5,dy=-4){
 const [x,y]=projection(p);ctx.fillStyle=c;ctx.font='12px "Noto Sans CJK SC",sans-serif';ctx.fillText(msg,x+dx,y+dy);
}
function box(){
 const p=[];
 for(let k=0;k<8;k++)p.push([k&1?96:-104,k&2?416:256,k&4?96:-104]);
 for(let i=0;i<8;i++)for(let j=1;j<=4;j*=2)if(i< (i^j))line([p[i],p[i^j]],'#86b6ce90',1,[3,4]);
 tag(p[6],'目标体素','#c8e3ee',-12,-8);
}
function arm(v,i){
 const {knots,path}=v.frame,c=C[i],w=60*ratio;
 if(!i){
  line(path,'#91a9c652',w+2);line(path,'#9db9c836',w*.88);
  line(path,'#e2edf4c4',1.6,[4,5]);
 }else{
  line(path,c+'29',w);line(path,c+'25',w*.82);
  line(path,c,i===2?2:2.7,i===2?[4,3]:[]);
 }
 for(const k of knots)point(k,c,i?3:2.2);
 line([knots[5],v.frame.cam.p],c,1.8);
}
function camera(cam,i){
 const {p,f,up}=cam,c=C[i],right=cross(f,up),d=anchor==='roi'?215:(anchor==='tip'?48:68);
 const front=add(p,mul(f,d)),q=[];
 for(const [x,z] of [[-1,1],[1,1],[1,-1],[-1,-1]])q.push(add(front,add(mul(up,z*d*.825),mul(right,x*d*1.1))));
 for(const a of q)line([p,a],c+(i===3?'a9':'83'),1,i===3?[2,3]:[]);
 line([...q,q[0]],c+'ce',1.4,i===3?[3,3]:[]);
 line([p,add(p,mul(f,d*1.54))],c,i?1.9:1.1,i===3?[4,3]:[]);
 line([q[0],q[1]],c,2.7);
 point(p,'#0d2333',6);point(p,c,i===1?4.8:3.5);
}
function drawAxes(X,Y){
 const x=49,y=H-42;
 ctx.lineWidth=1.4;ctx.font='11px sans-serif';
 for(const [i,color] of ['#e48b86','#66dab3','#8caeff'].entries()){
  ctx.strokeStyle=color;ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(x,y);
  ctx.lineTo(x+29*X[i],y-29*Y[i]);ctx.stroke();ctx.fillText('XYZ'[i],x+38*X[i]-3,y-37*Y[i]+4);
 }
}
function paint(){
 const r=canvas.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1);
 W=r.width;H=r.height;if(!W||!H)return;
 if(canvas.width!==Math.round(W*dpr)||canvas.height!==Math.round(H*dpr)){
  canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr);
 }
 ctx.setTransform(dpr,0,0,dpr,0,0);ctx.lineCap='round';ctx.lineJoin='round';
 const back=ctx.createLinearGradient(0,0,0,H);back.addColorStop(0,'#102638');back.addColorStop(1,'#182f41');
 ctx.fillStyle=back;ctx.fillRect(0,0,W,H);
 const a=orient,b=tilt;
 const X=[Math.sin(a),Math.cos(a),0],Y=[Math.sin(b)*Math.cos(a),-Math.sin(b)*Math.sin(a),Math.cos(b)];
 const cam=images[0].frame.cam;
 let center=[0,(doc.history[doc.history.length-1].feed-42)*.5,0];
 ratio=Math.min(W/1100,H/490);
 if(anchor==='tip'){center=add(cam.p,mul(cam.f,38));ratio=Math.min(W/440,H/300);}
 if(anchor==='roi'){center=[-4,336,-4];ratio=Math.min(W/425,H/340);}
 ratio*=scale;
 projection=p=>{const u=sub(p,center);return [W*.5+ratio*dot(u,X),H*.51-ratio*dot(u,Y)];};
 for(let k=-2;k<=2;k++)line([[k*100,-470,-130],[k*100,455,-130]],'#6a97ac29',.85);
 for(let k=-4;k<=4;k++)line([[-200,k*100,-130],[200,k*100,-130]],'#6a97ac29',.85);
 line([[0,-470,0],[0,460,0]],'#aec6d05e',1,[4,6]);box();
 if(enabled('cloud')){
  ctx.fillStyle='#81a4bb4d';const r=Math.max(1,Math.min(2.4,ratio*1.3));
  for(const p of pts){
   const [x,y]=projection(p);ctx.fillRect(x,y,r,r);
  }
 }
 if(enabled('new')){
  const size=Math.min(6,Math.max(1.7,ratio*4));
  for(const [p,k] of novel){
   const [x,y]=projection(p);ctx.fillStyle=k===3?'#c8d8fb75':C[k]+'bb';
   ctx.fillRect(x-size/2,y-size/2,size,size);
  }
 }
 for(const i of [0,2,1])if(images[i]&&enabled(['start','a','b'][i]))arm(images[i],i);
 for(const i of [0,2,1])if(images[i]&&enabled(['start','a','b'][i]))camera(images[i].frame.cam,i);
 if(mark&&enabled('ref')){
  if(images[1])line([mark.p,images[1].frame.cam.p],C[3],1.3,[4,4]);
  camera(mark,3);
 }
 if(activeRay){
  line([activeRay.p,activeRay.tip],'#fbff9d',2,activeRay.invalid?[4,4]:[]);
  if(!activeRay.invalid){point(activeRay.tip,'#fff',4.3);point(activeRay.tip,'#f87937',3);}
 }
 drawAxes(X,Y);
}
function move(x,y){orient+=x;tilt=Math.max(-1.52,Math.min(1.52,tilt+y));schedule();}
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};
canvas.onpointermove=e=>{
 if(!drag)return;
 move((e.clientX-drag[0])*.009,(e.clientY-drag[1])*.008);
 drag=[e.clientX,e.clientY];
};
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=()=>{drag=null;};
canvas.addEventListener('wheel',e=>{e.preventDefault();scale=Math.max(.38,Math.min(8,scale*Math.exp(-e.deltaY*.0016)));schedule();},{passive:false});
canvas.ondblclick=()=>apply('home');
canvas.onkeydown=e=>{
 const delta={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.12],ArrowDown:[0,-.12]}[e.key];
 if(delta){e.preventDefault();move(...delta);}
};
for(const id of ['home','tip','roi','reset'])$('scan-'+id).onclick=()=>apply(id);
for(const key of ['start','a','b','ref','cloud','new'])$('r-'+key).onchange=schedule;
$('toggle-eye').onclick=()=>toggle($('eyes').hidden);
$('opt-mode').onchange=paintDepth;
new ResizeObserver(schedule).observe(canvas);
const qs=new URLSearchParams(location.search);
apply(['tip','roi'].includes(qs.get('crop'))?qs.get('crop'):'home');
toggle(qs.get('optics')==='1');
})();

