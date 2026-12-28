'use strict';
// Slope cells are recorded by the solver. Only plotting uses rounded values.
window.obstructionView=function({$,n,pair,vec,draw,embedded}){
 const disk=$('angle-disk'),ctx=disk.getContext('2d'),ix=$('cell-index');
 const ox=340,oy=291,k=264/.94;
 let record=null,index=0,duets=[],tight=0;
 const classification=Object.freeze({
   line:'连续直线族',arc:'留有弦偏差的曲线族',solo:'横向单测点上界',joint:'双测点联合上界',
   dense:'四圈补充方向',cover:'截面覆盖',late:'剩余进给不足',ray:'全部采样方向余量低',
   missing_support:'入口测量不足',convexity_contradiction:'凸截面先验不成立',
   motion_budget:'关节总运动量不足',empty_roi:'目标区为空',deadline:'用时到限',round_cap:'到达回合上限'
 });
 const basis=x=>x.basis||x.stop;
 const stops={
   arc:'各方向格均已排除允许弯曲的局部中心线。绿色为平均方向，连线指向实测点。该模型不包括整体重构。',
   line:'盘中每个方向的直线段都过于接近实测点。局部弯曲或全臂重构仍可能有路。',
   joint:'同一候选曲线在不同深度的位移受共同限制。每条曲线至少靠近所选测点之一。',
   solo:'侧向余量只加在横截面内。各方向格都取得了能够排除局部曲线的上界。',
   dense:'先检查原 53 个方向槽，再补查 4 圈各 64 个方向。有限采样仍可能漏掉细小间隙。',
   missing_support:'当前观测还不能证明入口能容纳所需截面。按设定规则停止尝试，不能据此推断没有通路。',
   convexity_contradiction:'已有测点与凸截面假设矛盾，当前判据不能继续用于放行。',
   late:'剩余进给量不足以让臂头越过任务线。'
 };
 function name(x){return classification[x]||x;}
 function why(x){
   return stops[basis(x)]||'本帧因“'+name(x.stop)+'”提前停止。';
 }
 function reason(x){
   if(!x)return '';
   const phase=['joint','solo','arc','line'].find(key=>x[key]?.reason);
   if(!phase)return '';
   const t=x[phase],phrases={node_limit:'已用完格数，无法证明整盘阻挡',depth_limit:'已达细分深度，无法证明整盘阻挡',free_line:'找到未被当前测点排除的直线',covered:'全部格通过证明'};
   return name(phase)+'检查了 '+t.nodes+' 格，'+(phrases[t.reason]||t.reason)+'。';
 }
 const active=()=>record?.cells?.[index];
 function color(c){
   const slack=Math.max(0,28.5-c.U);
   const f=Math.min(1,Math.sqrt(slack/14));
   const left=[11,88,104],right=[181,230,218];
   return 'rgb('+left.map((v,i)=>Math.round(v+f*(right[i]-v))).join(',')+')';
 }
 function paint(){
   ctx.clearRect(0,0,disk.width,disk.height);
   ctx.save();ctx.beginPath();ctx.arc(ox,oy,k*.94,0,Math.PI*2);ctx.clip();
   for(const c of record.cells){
     const x=ox+k*(c.v[0]-c.a),y=oy-k*(c.v[1]+c.a),w=k*2*c.a;
     ctx.fillStyle=c===active()?'#f8a852':color(c);ctx.fillRect(x,y,w,w);
     ctx.strokeStyle='#ffffffba';ctx.lineWidth=1.7;ctx.strokeRect(x,y,w,w);
     if(c.second){ctx.fillStyle='#ffbf8c';ctx.beginPath();ctx.arc(x+w/2,y+w/2,Math.min(w*.22,5),0,Math.PI*2);ctx.fill();}
   }
   ctx.strokeStyle='#0d344c99';ctx.lineWidth=1.55;ctx.setLineDash([6,6]);
   ctx.beginPath();ctx.moveTo(ox-268,oy);ctx.lineTo(ox+268,oy);ctx.moveTo(ox,oy-268);ctx.lineTo(ox,oy+268);ctx.stroke();
   ctx.restore();
   ctx.lineWidth=2.8;ctx.strokeStyle='#173e50';ctx.beginPath();ctx.arc(ox,oy,264,0,2*Math.PI);ctx.stroke();
   // The center of a boundary square may be outside the closed disk.
   const d=active(),s=k*2*d.a;
   ctx.lineWidth=3.6;ctx.strokeStyle='#983613';
   ctx.strokeRect(ox+k*d.v[0]-s/2,oy-k*d.v[1]-s/2,s,s);
   ctx.fillStyle='#344c5d';ctx.font='25px "Noto Sans CJK SC", sans-serif';ctx.textAlign='center';
   ctx.fillText('−0.94',36,oy+7);ctx.fillText('0.94',641,oy+7);
   ctx.fillText('平均斜率盘  x · z',ox,596);
   ctx.fillText('x',641,oy-22);ctx.fillText('z',ox,22);
 }
 function refresh(i,repaint=true){
   if(!record)return;
   index=Math.max(0,Math.min(record.cells.length-1,i));ix.value=index;
   const c=active(),both=c.second,u=c.first||c,kind=both?'joint':c.kind==='solo'?'solo':record.C?'arc':'line';
   $('cell-name').textContent=name(kind);$('cell-n').textContent=(index+1)+' / '+record.cells.length+' 格';
   const q=[['格中心',vec(c.v,4)],['格半宽',n(c.a,5)],['测点 A / mm',vec(u.sample,2)],['取样深度 A',n(u.t,3)+' mm']];
   if(both)q.push(['测点 B / mm',vec(both.sample,2)],['取样深度 B',n(both.t,3)+' mm'],['A 与 B 权重',n(c.weight,3)+' / '+n(1-c.weight,3)]);
   else q.push(['弦偏差上界',n(record.C*u.t*(record.H-u.t)/2,4)+' mm']);
   pair('cell-table',q);
   $('cell-U').textContent=n(c.U,28.5-c.U<.001?7:4);
   $('upper-bar').style.width=100*Math.min(1,c.U/28.5)+'%';
   $('proof-fact').textContent=both?
     '各自单独计算为 '+n(Math.sqrt(u.one_squared),3)+' 和 '+n(Math.sqrt(both.one_squared),3)+' mm。假设两处弯曲量可以独立改变，组合界为 '+n(Math.sqrt(c.independent_squared),3)+' mm。':
     '所选方向格内的'+(record.C?'曲线':'直线')+'在此深度与测点 A 的距离不超过上界。深色表示上界更接近阈值。';
   $('proof-caveat').textContent='仅检验从当前球心出发的局部中心线。格中心可能在盘外，结论只取格内与闭盘相交的部分。';
   paint();if(repaint)draw();
 }
 function update(x){
   record=x?.stop&&Array.isArray(x.cells)&&Number(x.H)>0&&x.cells.length?x:null;
   $('proof').hidden=embedded||!record;
   if(!record)return;
   duets=record.cells.map((v,i)=>v.second?i:-1).filter(i=>i>=0);
   tight=record.cells.reduce((s,v,i)=>v.U>record.cells[s].U?i:s,0);
   $('proof-title').textContent=name(basis(x))+' · 方向格和已测点';
   $('proof-desc').textContent='前视 '+n(x.H,1)+' mm，'+x.cells.length+' 个叶格覆盖闭盘，最小余量 '+n(x.margin,x.margin>.001?4:7)+' mm。点按格子可在三维图中定位。';
   $('pair-cell').hidden=!duets.length;
   ix.max=record.cells.length-1;refresh(duets[0]??tight,false);
 }
 ix.addEventListener('input',()=>refresh(+ix.value));
 $('tight-cell').onclick=()=>refresh(tight);
 $('pair-cell').onclick=()=>{if(duets.length)refresh(duets[(duets.indexOf(index)+1)%duets.length]);};
 disk.onclick=e=>{
   if(!record)return;
   const box=disk.getBoundingClientRect();
   const x=((e.clientX-box.left)*disk.width/box.width-ox)/k,z=(oy-(e.clientY-box.top)*disk.height/box.height)/k;
   if(Math.hypot(x,z)>.94)return;
   const i=record.cells.findIndex(c=>Math.max(Math.abs(c.v[0]-x),Math.abs(c.v[1]-z))<=c.a+1e-8);
   if(i>=0)refresh(i);
 };
 return {name,why,reason,update,active};
};

'use strict';
(function(){
const $=id=>document.getElementById(id), canvas=$('scene'),cx=canvas.getContext('2d');
const list=window.trials||[], params=new URLSearchParams(location.search);
const embedded=window.parent!==window&&params.get('pair')==='1'&&
 (location.protocol==='file:'||document.referrer&&new URL(document.referrer).origin===location.origin);
if(embedded)document.documentElement.classList.add('embedded');
if(window.extraTrial)list.push(window.extraTrial);
const labels={
 Area:'面积扣分 · 末态整臂',Tip:'面积扣分 · 仅臂头',Light:'面积扣分 · 减半',Heavy:'面积扣分 · 加倍',Coarse:'面积扣分 · 弧段近似',Linear:'余量线性扣分',
 TBS:'触须法 · 同一转向起点',D1:'双尺度前视 · 1 mm 分层',U1:'短程前视 · 1 mm 分层',D5:'双尺度前视 · 5 mm 分层',U5:'短程前视 · 5 mm 分层',
 Local:'短程前视 · 等帧转向',UniformHand:'均匀换视 · 转向',UniformKeep:'均匀换视 · 保持',Hand:'主动换视 · 转向',Keep:'主动换视 · 保持',HandEarly:'主动换视 · 提前转向',
 First:'首次有正余量',Half:'下界达到上界一半',Cap6:'前六次扫描',Cap7:'前七次扫描',Equal7:'七次均匀换视',Late7:'换序七次',Third:'下界达到三分之一',TwoThird:'下界达到三分之二',
 Dense:'附加四圈检查',Line:'直线族分格证明',Solo:'横向单点上界',Joint:'双测点判停',
 Lift:'Lift · 四段缩短轴向投影',Flat:'Flat · 前四段直伸',Arc:'Arc · 固定圆心',Track:'Track · 更新圆心',Field:'Field · 补充视野',FlatMatch:'Flat · 与 Lift 同末段',
 RG:'余量 · 目标方向库',RV:'余量 · 视觉方向库',RU:'余量 · 并集',TG:'触须 · 目标方向库',TV:'触须 · 视觉方向库',TU:'触须 · 并集',FG:'总功 · 目标方向库',FV:'总功 · 视觉方向库',FU:'总功 · 并集',
 Cycle:'剩余帧约束 · 补足通行证据',CycleTry:'剩余帧约束 · 允许尝试',EvenOpt:'均匀探视 · 单独调参',RimOpt:'视野计数 · 单独调参',Veto:'凸性反查后插入',
 Hull:'补足通行证据',Even:'围绕估计偏移均匀探视',Rim:'未见圆周的视野计数',Fixed:'围绕原点均匀探视',DropTry:'屏蔽探视图 · 允许尝试',NoLook:'不探视直接尝试',
 HullTry:'补足通行证据 · 允许尝试',EvenTry:'均匀探视 · 允许尝试',FixedTry:'固定扫描 · 允许尝试',RimTry:'视野计数 · 允许尝试',
 ArcR2:'三点平均 · 原选向',ArcMaxRay:'三点平均 · 最大方向余量判停',ArcCover:'三点平均 · 截面覆盖判停',CoverFixed:'按最大侧移幅度检查截面',
 Plane:'截面排斥 · 位姿跟踪',Flow:'截面排斥 · 方向跟随',PlaneExp:'位姿跟踪 · 文献试验档',FlowExp:'方向跟随 · 文献试验档',PlaneSim:'位姿跟踪 · 文献仿真档',FlowSim:'方向跟随 · 文献仿真档',PlaneZero:'位姿跟踪 · 无排斥',FlowZero:'方向跟随 · 无排斥',
 Swap:'仅首拍交换前两名',TopLPax:'总功轴向 · 抵达优先',TopLPvis:'总功视觉 · 抵达优先',TopLPmix:'总功混合 · 抵达优先',TopWork:'总功候选 · 抵达优先',
 Active:'连续体已选控制器',Ray:'已选控制器 · 最大方向余量判停',RayForce:'总功法 · 最大方向余量判停',RayTBS:'触须法 · 最大方向余量判停',
 Space8:'Space8 · 一格余量切换',Space4:'Space4 · 半格阈值',Space16:'Space16 · 两格阈值',Inverse8:'Inverse8 · 反向切换',Early:'前半程双尺度',Late:'后半程双尺度',
 Near40:'40 mm 视距',Far140:'140 mm 视距',Unlimited:'不设间隙上限',Ray20:'20 mm 截断',Ray50:'50 mm 截断',Positive:'仅正向进给',Full:'仅全步前进',
 Servo:'居中与进给联合',QServo:'分位点居中',Blob:'深区连通域居中',P135:'开题采样 · 135 次',Feed:'开题采样 · 预补送进',FeedEnd:'预补送进与末级 F',
 OnlyF:'仅按推进收益选向',EndF:'开题采样 · 末级 F',BothF:'开题采样 · 两级 F',NoG:'开题采样 · 去掉增益',
 Exact:'R2 · 圆弧逐点跟随',Mean:'R2 · 三点平均跟随',FixedR2:'R2 · 共同拟合器与原参数',
 Dual:'Dual · 双尺度前视',Long:'Long · 单尺度调优',SameD:'单尺度 · 同远距',NoCap:'双尺度 · 去惩罚上限',Sight:'行进时的环带观测',
 Even8:'八次均匀探视',Trace8:'八次固定角序',Phase6:'六次换相探视',Active6:'六次自适应上限',Gate:'八次探视 · 条件转交',FixedGate:'八次均匀探视 · 条件转交',
 Cover:'已测点覆盖判停',MaxRay:'最大方向余量判停',RayFixed:'固定阈值判停',
 RampProbe:'四步侧移 · 先探右侧',RampOther:'四步侧移 · 先探左侧',RampMask:'四步侧移 · 探视丢帧',RampFixed:'四步侧移 · 无探视',Fast:'两步侧移 · 失败见证',Tilt:'首节偏转 · 先探右侧',BlindTilt:'首节偏转 · 探视丢帧',
 E0:'E0 · 未探视',E1:'E1 · 首次探视',E3:'E3 · 三次探视',E6:'E6 · 环形探视',E6M:'E6M · 环形探视丢帧',E6R:'E6R · 环形探视后由 R2 选向',E8:'E8 · 边缘覆盖选向',E8R:'E8R · 选向补看后交给 R2',RampP:'四步侧移 · 探右',RampN:'四步侧移 · 探左',
 Switch:'离线反事实 · 仅一次转向',
 PS:'补看 · 正解观测评分',PF:'补看 · 目标收益优先',Small:'补看 · 最小关节运动',Align:'补看 · 对齐推进目标',Draw1:'补看 · 随机方向 1',Draw2:'补看 · 随机方向 2',Draw3:'补看 · 随机方向 3',Drop:'屏蔽一帧前进图像',
 R2:'R2 · 通行余量与上界筛选',H0:'H0 · 全库穷举',R1:'R1 · 按序复核',R3:'R3 · 原始回波复评',R4:'R4 · 主动侧移补看',Masked:'屏蔽补看图像',Contour:'近端可靠轮廓',Q8:'分位轮廓',Deep:'深区质心',TBSc:'三维触须评分',P0:'P0 · 开题算法送进移植',P3:'P3 · 级联复评',P3F:'P3F · 跟随投影',Straight:'沿轴直进',Axial:'目标回中',Work:'势场功',VisualWork:'轮廓引导势场功',Push:'推进优先覆盖',Coverage:'几何覆盖',LPax:'势场连续优化',NoTrail:'十轴最小范数',NoGap:'去余量评分',Now:'仅当帧间隙'
};
const states={stuck:'规则停止',lp_failure:'求解器停止',timeout:'计算超时',success:'无接触抵达',budget:'用尽帧数',contact:'接触停止',uncertified:'未能认证',no_direction:'无可选方向',no_reference:'无参考位姿',no_endpoint:'无合规端点',feed_cap:'送进行程用尽',path_budget:'未找到已知安全路径',ok:'已有可执行动作'};
const origin={tilt:'定向偏转',entry_look:'入口探视',through_aperture:'偏移入孔',axis:'轴向',center:'中心修正',tangent:'当前切向',history:'历史方向',target:'视觉或任务目标',bank:'方向采样',peek:'主动补看',legacy:'构型采样',projected:'参考投影',lp:'连续优化'};
const rejected={bend:'合偏折或逆解',joint_step:'关节变化',spool:'累计绳程',spool_step:'单步绳程',guide:'局部绳程',cable_path:'沿途绳程',self:'自碰撞',feed:'送进方向',known_end:'已测点端点',duplicate:'重复候选',invalid:'求解或评分',known_path:'沿途未通过'};
const layers=[
 ['points','实测点','#86d9e8',true],['free','已知自由','#839fb8',false],['occ','已知占据','#42c4dc',false],
 ['front','前沿','#bc97fd',false],['ref','参考视点','#9cd1ff',true],['candidate','候选','#ffdc95',true],
 ['beam','选向与视锥','#ffc150',true],['path','轨迹','#26ddbf',true],['roi','目标区','#bdd4c4',true],
 ['gain','新增目标','#7effad',true],['truth','真值 · 仅评估','#f87d53',false]];
const enabled={},S=20,rad=Math.PI/180;
const n=(x,d=1)=>Number.isFinite(x)?x.toFixed(d):'—',dec=(x,d=1)=>Number.isFinite(x)?x.toLocaleString('zh-CN',{maximumFractionDigits:d}):'—';
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,k)=>a.map(x=>x*k);
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],length=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/(length(a)||1));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t),clip=(x,a,b)=>Math.min(b,Math.max(a,x));
const reduce=(m,v)=>add(add(mul(m[0],v[0]),mul(m[1],v[1])),mul(m[2],v[2]));
const I=[[1,0,0],[0,1,0],[0,0,1]],vec=(v,d=1)=>v?v.map(x=>n(x,d)).join('，'):'—';
const tr=(o,v)=>o[v]||v;
let rec,entry,token,waiting,caseInfo,tag,step=0,tick=0,highlight=null,playback=false,last=0,request=0;
let W=1,H=1,A=-.53,E=.35,zoom=1,dx=0,dy=0,anchor='total',right,up,eye,pivot,scale,ratio=1;
let current,geo,observed,layout,lastStep=-1,tab='eye',posePath=[];
const fileTag=(m,run='')=>{
 if(m.includes('__')){const [s,t]=m.split('__');return s+' · '+fileTag(t,run);}
 if(m==='Arc'&&/^curve_((corridor|direct)_|(plain_)?duet)/.test(run))return '有限曲率图线证明';
 if(/^G(VisualWork|Dual|TBSc|Contour)$/.test(m))return m.slice(1)+' · 附加四圈检查';
 if(run==='curve_retain'&&/^[UD][01][01]$/.test(m))return m+' · '+(m[0]==='D'?'双':'单')+'尺度 · '+['只用起点与转向后各帧','加恒形送进','加入口探视','全部历史'][parseInt(m.slice(1),2)];
 if(m.startsWith('Arc_'))return '弧 · '+fileTag(m.slice(4),run);
 if(m.startsWith('UJ_'))return '杆 · '+fileTag(m.slice(3),run);
 if(run==='pixel_loss')return (m.endsWith('Open')?'开敞 · ':'')+labels[m.replace(/Open$/,'')];
 if(run==='hidden_rod'){
  const stem=m.replace(/Open$/,'').replace(/Plus$/,'');
  return (m.endsWith('Open')?'无柱':'有柱')+' · '+stem+(m.includes('Plus')?' + 凸性反查':'');
 }
 if(m==='Drop'&&run.startsWith('curve_hull'))return '屏蔽八幅探视图';
 return m==='Switch'&&run!=='redirect'?'先居中再推进':m==='Late'&&run!=='shift'?'剩余行程不足即停':(labels[m.replace(/_avg$/,'')]||m)+(m.endsWith('_avg')?' · 平滑':'');
};
const groupName=f=>({hull:'入口自由区',shift:'变口径斜孔',port:'倾斜多边形孔',coil:'旋转弯管',lip:'旋转入口',twin:'镜像入口',matrix:'错孔板',duct:'折弯通道',weave:'交替横管',slim:'极窄孔',helix:'旋转套筒',lattice:'混合障碍',iris:'倾斜光阑',plain:'直通道',fork:'岔孔',diameter:'孔径检验',slot:'倾斜长缝',rail:'成对横杆',retreat:'偏心侧杆',elbow:'入口转向',blindslot:'盲口与长缝',blindrod:'盲口与杆对'}[f]||f);
const option=(k,t)=>{const a=document.createElement('option');a.value=k;a.textContent=t;return a;};
const pair=(id,rows)=>{
 const root=$(id);root.replaceChildren();
 for(const [k,v] of rows){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=k;dd.textContent=v;root.append(dt,dd);}
};
function gauge(id,name,pct,text){
 const box=document.createElement('div'),strip=document.createElement('div'),bar=document.createElement('i'),b=document.createElement('b');
 box.className='gauge';bar.style.width=(clip(pct,0,1)*100)+'%';if(pct>.87)bar.style.background='#ce741d';
 strip.append(bar);b.textContent=text;box.append(document.createTextNode(name),strip,b);$(id).append(box);
}
function ranges(z){
 const s=atob(z.range),v=new Float32Array(s.length>>1);
 for(let i=0;i<v.length;i++)v[i]=(s.charCodeAt(2*i)+256*s.charCodeAt(2*i+1))/50;
 return v;
}
function ids(s){
 const raw=atob(s||''),out=[];let a=0,k=0,b=0;
 for(let i=0;i<raw.length;i++){
  const v=raw.charCodeAt(i);b|=(v&127)<<k;
  if(v&128){k+=7;continue;}
  a+=b;out.push(a);b=k=0;
 }
 return out;
}
function grid(k){
 const g=rec.sensor,nx=Math.ceil((g.hi[0]-g.lo[0])/g.voxel),ny=Math.ceil((g.hi[1]-g.lo[1])/g.voxel);
 return [k%nx,Math.floor(k/nx)%ny,Math.floor(k/(nx*ny))].map((v,i)=>g.lo[i]+(v+.5)*g.voxel);
}
function take(a,num,conv=x=>x){
 let out=[];const stride=Math.max(1,Math.ceil(a.length/num));
 for(let i=0;i<a.length;i+=stride)out.push(conv(a[i]));
 return out;
}
function buildMap(k){
 // No later frame participates in these accumulators.
 const z=rec.frames[k],sensor=rec.sensor,w=sensor.width,h=sensor.height;
 const free=new Set(ids(rec.initial)),occ=new Set(),points=[];
 for(let j=0;j<=k;j++){
  const row=rec.frames[j];for(const id of ids(row.empty))if(!occ.has(id))free.add(id);
  for(const id of ids(row.mark)){occ.add(id);free.delete(id);}
  if(!observed[j]){
   const cam=row.state.cam,d=ranges(row),R=[cross(cam.f,cam.up),cam.f,cam.up],arr=[];
   for(let a=0;a<d.length;a++)if(d[a]>0){
    const r=[sensor.tan_x*((2*(a%w)+1)/w-1),1,sensor.tan_z*(1-(2*Math.floor(a/w)+1)/h)];
    arr.push(add(cam.p,mul(reduce(R,unit(r)),d[a])));
   }
   observed[j]=arr;
  }
  points.push(...observed[j]);
 }
 if(occ.size!==z.occ||free.size!==z.free)throw Error('地图累积与记录不一致');
 return {free:take([...free],7500,grid),occ:take([...occ],11000,grid),front:take(ids(z.front),3800,grid),
    gain:take(ids(z.newroi),4000,grid),points:take(points,12500)};
}
function fk(a,b,t){
 if(t<=0)return a;if(t>=1)return b;
 const q=mix(a.q,b.q,t),s=a.feed+(b.feed-a.feed)*t,arc=[],L=88;
 let R=I,p=[0,-470+s,0];const line=[p],pcc=rec.kind==='pcc',cable=new Array(20).fill(0);
 for(let j=0;j<5;j++){
  const x=q[2*j],y=q[2*j+1],r=Math.hypot(x,y),c=Math.cos(x),l=Math.sin(x),v=Math.cos(y),u=Math.sin(y);
  let local;
  if(pcc){
   const dir=r?[-x/r,0,y/r]:[1,0,0],b=I[1];
   local=I.map(o=>add(o,add(mul(dir,(Math.cos(r)-1)*dot(dir,o)+Math.sin(r)*o[1]),
                                      mul(b,(Math.cos(r)-1)*o[1]-Math.sin(r)*dot(dir,o)))));
   const pos=a=>r<1e-9?add(p,mul(R[1],a*L)):add(p,mul(reduce(R,add(mul(b,Math.sin(a*r)),mul(dir,1-Math.cos(a*r)))),L/r));
   for(let k=0;k<12;k++)arc.push(pos(k/12));
   p=pos(1);
  }else{
   local=[[c,l,0],[-l*v,c*v,u],[l*u,-c*u,v]];
  }
  for(let i=4*j;i<20;i++){
   const angle=(Math.floor(i/4)-2)*Math.PI/20+(i%4)*Math.PI/2;
   const gx=20*Math.cos(angle),gz=20*Math.sin(angle);
   cable[i]+=pcc?gx*x-gz*y:length(sub(reduce(local,[gx,16,gz]),[gx,-16,gz]))-32;
  }
  R=local.map(col=>reduce(R,col));
  if(!pcc)p=add(p,mul(R[1],L));line.push(p);
 }
 if(pcc)arc.push(p);
 return {feed:s,q,line,arc:pcc?arc:null,tip:p,cam:{p:add(p,mul(R[1],30)),f:R[1],up:R[2]},cable,
         peak_mm:Math.max(...cable.map(Math.abs))};
}
function moving(){
 const f=rec.frames[step],v=f.motion||[];
 if(!v.length||tick===step*S)return f.state;
 const t=(tick/S-step)*v.length,j=clip(Math.floor(t),0,v.length-1);
 return fk(j?v[j-1].end:f.state,v[j].end,t-j);
}
function timeline(){
 let seq=[];
 for(let k=0;k<rec.frames.length;k++){
  const z=rec.frames[k],m=z.motion||[],v=[z.state.tip];
  let prev=z.state;
  for(const edge of m){for(let j=1;j<=6;j++)v.push(fk(prev,edge.end,j/6).tip);prev=edge.end;}
  seq.push(v);
 }
 return seq;
}
function finalTick(){const v=rec.frames;return (v.length-(v[v.length-1].motion?0:1))*S;}
function terminal(){return tick===finalTick();}

function basis(){
 const s=Math.sin(A),c=Math.cos(A),u=Math.cos(E),v=Math.sin(E);
 eye=[c*u,s*u,v];right=[-s,c,0];up=[-v*c,-v*s,u];
 pivot=anchor==='tip'?add(current.tip,[0,55,0]):rec?.chamber?[0,170,-8]:[0,-4,-12];
 scale=zoom*(anchor==='tip'?Math.min(W/450,H/305):rec?.chamber?Math.min(W/1470,H/780):Math.min(W/990,H/530));
 if(anchor==='slice'){
  pivot=[0,6.75,0];scale=zoom*Math.min(W/134,H/135);
 }
}
function pr(p){
 const x=p[0]-pivot[0],y=p[1]-pivot[1],z=p[2]-pivot[2];
 const f=eye[0]*x+eye[1]*y+eye[2]*z,k=scale*2020/(2020-f);
 return [W*.5+dx+k*(right[0]*x+right[1]*y),H*.49+dy-k*(up[0]*x+up[1]*y+up[2]*z),k,f];
}
function stroke2(ps,col,width=1,dash=[],fill=null){
 if(ps.length<2)return;
 cx.beginPath();cx.moveTo(ps[0][0],ps[0][1]);for(let i=1;i<ps.length;i++)cx.lineTo(ps[i][0],ps[i][1]);
 if(fill){cx.closePath();cx.fillStyle=fill;cx.fill();}
 cx.lineWidth=width;cx.strokeStyle=col;cx.setLineDash(dash);cx.stroke();cx.setLineDash([]);
}
const stroke=(ps,c,w,d,h)=>stroke2(ps.map(pr),c,w,d,h);
function point2(p,r,c,outline='',width=1){
 cx.beginPath();cx.arc(p[0],p[1],Math.max(.35,r),0,2*Math.PI);cx.fillStyle=c;cx.fill();
 if(outline){cx.strokeStyle=outline;cx.lineWidth=width;cx.stroke();}
}
function text(p,msg,color='#ddebeb',box=false,size=11){
 cx.font='500 '+size+'px system-ui, "Noto Sans CJK SC", sans-serif';cx.textAlign='center';cx.textBaseline='middle';
 const x=p[0],y=p[1],width=cx.measureText(msg).width;
 if(box){cx.fillStyle='#0b222de3';cx.fillRect(x-width/2-6,y-10,width+12,20);}
 cx.fillStyle=color;cx.fillText(msg,x,y);
}
function note(p,label,color,x=24,y=-22){
 const v=pr(p);
 if(v[0]<-3||v[1]<-3||v[0]>W+3||v[1]>H+3)return;
 cx.font='500 11px system-ui, "Noto Sans CJK SC", sans-serif';
 const pad=cx.measureText(label).width/2+11;
 const m=[clip(v[0]+x,pad,W-pad),clip(v[1]+y,14,H-16)];
 stroke2([v,m],color,.9);
 text(m,label,color,true,11);
}
function cloud(arr,c,size){
 cx.fillStyle=c;const s=clip(size*Math.sqrt(scale),.95,4.75);
 for(const a of arr){const q=pr(a);cx.fillRect(q[0]-s/2,q[1]-s/2,s,s);}
}
function gridFloor(){
 const grid='#82bfc529',line='#88c6cd4e';
 const n=rec?.chamber?16:10;
 for(let i=-4;i<=4;i++)stroke([[50*i,-500,-142],[50*i,n*50,-142]],i===0?line:grid,.85);
 for(let i=-10;i<=n;i++){
  stroke([[-200,50*i,-142],[200,50*i,-142]],i%2?grid:line,.8);
  if(!(i%2)&&W>600&&scale>.55){
   const q=pr([195,i*50,-150]);
   if(q[0]>112&&q[0]<W-60&&q[1]>90&&q[1]<H-27)text(q,(i>0?'+':'')+i*50,'#7497a4',false,10);
  }
 }
 stroke([[0,-495,0],[0,455,0]],'#97c9d852',1.1,[5,7]);
}
function triad(){
 const o=[50,H-72];
 for(let i=0;i<3;i++){
  const p=[o[0]+30*right[i],o[1]-30*up[i]],color=['#fb9373','#87e8c3','#86c0ff'][i];
  stroke2([o,p],color,1.5);point2(p,2.2,color);text([p[0]+10*right[i],p[1]-10*up[i]],'XYZ'[i],color,false,11);
 }
 point2(o,3,'#bfd5dc');
}
function box(center,half,R=I){
 return Array.from({length:8},(_,k)=>add(center,reduce(R,half.map((v,j)=>(k>>j)&1?v:-v))));
}
function wire(a,col,width=1,dash=[]){
 for(let i=0;i<8;i++)for(let j=0;j<3;j++)if(!((i>>j)&1))stroke([a[i],a[i+(1<<j)]],col,width,dash);
}
function truth(){
 if(rec.chamber){
  wire(box([0,400,0],[200,400,150]),'#ffab7870',1);
  for(const {center,diameter,thickness} of rec.chamber.bores){
   const [x,y,z]=center, r=diameter/2;
   for(const side of [-1,1]){
    const u=y+side*thickness*.5;
    const border=[[-200,u,-150],[200,u,-150],[200,u,150],[-200,u,150]];
    const bore=Array.from({length:128},(_,i)=>[x+r*Math.cos(i*Math.PI/64),u,z+r*Math.sin(i*Math.PI/64)]);
    cx.beginPath();
    for(const loop of [border,bore]){
     loop.forEach((a,i)=>{const p=pr(a);if(i===0)cx.moveTo(p[0],p[1]);else cx.lineTo(p[0],p[1]);});
     cx.closePath();
    }
    cx.fillStyle='#ff98591c';cx.fill('evenodd');cx.strokeStyle='#fb9c7099';cx.lineWidth=1;cx.stroke();
    stroke([...bore,bore[0]],'#ff9966',1.45);
   }
   if(W>590)note(center,'Ø '+diameter+' mm','#ffbc98',20,-28);
  }
 }
 const v=rec.world.slice().sort((a,b)=>pr(a.c)[3]-pr(b.c)[3]);
 for(const o of v){
  const muted=['wall','end','duct','sleeve','flange'].includes(o.tag);
  if(o.radius>0){
   const pa=pr(o.c),pb=pr(o.h);
   if(length(sub(o.c,o.h))<1e-6){
    point2(pa,Math.max(1,o.radius*pa[2]),'#ff765b','#ffe9d1',1.2);
    note(o.c,'球头 · 仅评估','#ff9886',53,-40);continue;
   }
   stroke2([pa,pb],'#f1956d65',Math.max(2,o.radius*(pa[2]+pb[2])));
   stroke2([pa,pb],'#fbb490bf',1.4);continue;
  }
  const p=box(o.c,o.h,o.r);
  for(const face of [[0,1,3,2],[4,5,7,6],[0,2,6,4],[1,3,7,5],[0,1,5,4],[2,3,7,6]]){
   stroke(face.map(i=>p[i]),'#0000',0,[],muted?'#eea07906':'#ff945110');
  }
  wire(p,muted?'#ffb37542':'#ff936287',muted ? .85 : 1.);
 }
}
const dotp=(a,c,r=3)=>point2(pr(a),r,c);
function arrow(a,b,col,w=2,dashed=false){
 const p=pr(a),q=pr(b),u=Math.atan2(q[1]-p[1],q[0]-p[0]);
 stroke2([p,q],col,w,dashed?[3,3]:[]);
 stroke2([q,[q[0]-10*Math.cos(u-.42),q[1]-10*Math.sin(u-.42)],
        [q[0]-10*Math.cos(u+.42),q[1]-10*Math.sin(u+.42)]],col,1,[],col);
}
// Recreate only the bank geometry from the measured trajectory. The logged
// gap and the decision come from the full cloud queried by the C++ policy.
function rayBank(frames,i,goal){
 const {tip:o,cam:{f}}=frames[i].state;
 const cut=(u,k)=>mul(u,k/Math.max(k,Math.hypot(...u))),side=v=>[v[0],v[2]];
 let prior=[0,0];
 for(let j=i;j>0;j--){
  const d=sub(frames[j].state.tip,frames[j-1].state.tip);
  if(d[1]>1){prior=cut(mul(side(d),1/d[1]),.87);break;}
 }
 const center=(scale,k)=>cut(mul(side(o),-1/scale),k);
 const dirs=[[0,0],cut(mul(side(f),1/Math.max(.15,f[1])),.94),prior,
             center(Math.max(42,goal-o[1]),.8),center(Math.max(50,goal+20-o[1]),.86)];
 for(const r of [.16,.32,.51,.78])for(let k=0;k<12;k++){
  const a=k*Math.PI/6;dirs.push([r*Math.cos(a),r*Math.sin(a)]);
 }
 return dirs.map(([x,z])=>add(o,mul([x,1,z],Math.min(80,goal-o[1]))));
}
const proof=window.obstructionView({$,n,pair,vec,draw,embedded});
function gated(f,x){
 const o=f.state.tip;
 if(x.stop==='cover'){
  const ring=Array.from({length:97},(_,i)=>[o[0]+x.radius*Math.cos(i*Math.PI/48),x.y,o[2]+x.radius*Math.sin(i*Math.PI/48)]);
  stroke(ring,'#ff98a5',1.9,[],'#ec497339');
  const v=[o[0],x.y,o[2]];
  stroke([o,v,ring[0]],'#ffacb7',1.3,[4,3]);
  dotp(v,'#ffd1ca',2.8);
  note(ring[24],'局部截面  r = '+n(x.radius)+' mm','#ffbfca',51,-32);
 }else if(x.stop==='ray'||x.stop==='dense'){
  const ends=rayBank(rec.frames,step,rec.task.goal_y);
  if(x.stop==='dense')for(const r of [.235,.47,.705,.94])for(let i=0;i<64;i++){
   const a=i*Math.PI/32;ends.push(add(o,mul([r*Math.cos(a),1,r*Math.sin(a)],Math.min(80,rec.task.goal_y-o[1]))));
  }
  for(const [j,end] of ends.entries()){
   stroke([o,end],j<5?'#ffc6b8bf':j<53?'#ff8f9b60':'#ff8f9b24',j<5?1.4:.8);
   dotp(end,j<5?'#ffdac9':'#ffacb7',j<5?2.6:1.7);
  }
  note(ends[44],x.tests+' 个方向槽  最大余量 '+n(x.max_gap,2)+' mm','#ffc4cc',54,-31);
 }else if(x.cells&&x.stop&&proof.active()){
  const c=proof.active(),at=t=>add(o,mul([c.v[0],1,c.v[1]],t));
  for(const u of [-1,1])for(const v of [-1,1]){
   const end=add(o,mul([c.v[0]+u*c.a,1,c.v[1]+v*c.a],x.H));
   stroke([o,end],'#97e7e5a8',1.1,[4,3]);
  }
  stroke([o,at(x.H)],'#62f8cd',2.6);
  for(const [j,s] of (c.second?[c.first,c.second]:[c.first||c]).entries()){
   const p=at(s.t),col=j?'#ffde86':'#ff98a5';
   stroke([p,s.sample],col,2.2);dotp(p,'#f1fff9',3.1);dotp(s.sample,col,4.7);
   if(W>440)note(s.sample,'测点 '+(j?'B':'A')+'  '+n(s.t,1)+' mm',col,j?58:48,j?46:-52);
  }
 }
 if(x.section){
  const p=f.state.cam.p,b=add(p,mul(x.section.forward,86));
  arrow(p,b,'#c7afff',2.2,true);
  if(W>480)note(b,'期望光轴','#d7c7ff',39,-26);
 }
}
function showSupport(x){
 // A lower bound on support is not a radial distance. Show the required
 // disk edge instead, colored by the measured slack of each normal cone.
 const c=x.certified_d||x.predicted||[0,0],R=30.02+.11*Math.hypot(...c);
 let ok=0,real=x.current_bound.length;
 const at=(j,y)=>{
   const a=2*Math.PI*j/real;
   return [c[0]+R*Math.cos(a),y,c[1]+R*Math.sin(a)];
 };
 const h=j=>c[0]*Math.cos(2*Math.PI*j/real)+c[1]*Math.sin(2*Math.PI*j/real);
 for(let j=0;j<real;j++){
   const enough=x.current_bound[j]>Math.max(h(j),h(j+1))+R+1e-6;
   if(enough)ok++;
   const col=enough?'#46f3c5':'#ff8798';
   stroke([at(j,6),at(j+1,6)],col,2.8);
   stroke([at(j,36),at(j+1,36)],col+'a8',1.7);
   if(!(j%12))stroke([at(j,6),at(j,36)],col+'72',.9,[3,2]);
 }
 const p=[c[0],6,c[1]];
 dotp(p,'#fae3ff',3.5);stroke([p,[c[0],102,c[1]]],'#f4ccff',1.6,[5,3]);
 note(at(real/4,6),ok+' / '+real+' 个扇区 · 凸截面假设','#c0fcf3',22,-27);
}
function frustum(cam,d,col){
 const f=cam.f,r=cross(f,cam.up),a=rec.sensor,z=add(cam.p,mul(f,d));
 const p=[[1,1],[-1,1],[-1,-1],[1,-1]].map(([i,j])=>add(z,add(mul(r,i*a.tan_x*d),mul(cam.up,j*a.tan_z*d))));
 for(let i=0;i<4;i++)stroke([cam.p,p[i],p[(i+1)%4]],col+'a4',.9,[],col+'0a');
 stroke(p,col+'b8',1.1,[],col+'08');
}
function capsule(a,b,r,colors,strokeEdge=true){
 const p=pr(a),q=pr(b),d=(p[2]+q[2])*.5*r;
 const t=Math.atan2(q[1]-p[1],q[0]-p[0]);
 const x=-Math.sin(t)*d,y=Math.cos(t)*d;
 const grad=cx.createLinearGradient(p[0]-x,p[1]-y,p[0]+x,p[1]+y);
 colors.forEach((c,i)=>grad.addColorStop([0,.22,.54,.82,1][i],c));
 if(strokeEdge)stroke2([p,q],'#09232e',2*d+1.8);
 stroke2([p,q],grad,2*d);
}
function sphere(a,r,light,dark,rim='#d2ebed'){
 const p=pr(a),d=p[2]*r,g=cx.createRadialGradient(p[0]-d*.27,p[1]-d*.4,d*.06,p[0],p[1],d);
 g.addColorStop(0,light);g.addColorStop(1,dark);point2(p,d,g,rim,Math.min(1.7,1.25*scale));
}
function ring(a,b,t,col,r=30){
 const p=mix(a,b,t),f=unit(sub(b,a));
 const x=unit(cross(f,Math.abs(f[2])>.8?[1,0,0]:[0,0,1])),y=cross(f,x);
 const curve=[];const st=Math.atan2(dot(y,eye),dot(x,eye));
 for(let i=0;i<17;i++){const a=st+(i-8)*Math.PI/16;
  curve.push(add(p,add(mul(x,(r+.3)*Math.cos(a)),mul(y,(r+.3)*Math.sin(a)))));
 }
 stroke(curve,col,Math.max(.65,scale*1.65));
}
function body(x){
 const silver=['#6e929f','#dcebee','#a5c0ca','#648997','#426777'];
 const white=['#7597a1','#ecf4f1','#c5d9da','#7f9ba3','#496774'];
 const end=['#007b79','#62ebd0','#18b2a2','#10777e','#014e59'];
 const p=x.line,arc=x.arc;
 let seq=[0,1,2,3,4].sort((a,b)=>pr(mix(p[a],p[a+1],.5))[3]-pr(mix(p[b],p[b+1],.5))[3]);
 for(const i of seq){
  const a=p[i],b=p[i+1],c=i===4?end:i%2?silver:white;
  if(arc)for(let j=i*12;j<(i+1)*12;j++)capsule(arc[j],arc[j+1],30,c,false);
  else capsule(a,b,30,c);
 }
 // Rings are only visual guides, drawn within the capsule envelope.
 for(const i of seq){
  const a=p[i],b=p[i+1];
  if(arc){ring(arc[12*i+2],arc[12*i+3],0,'#2e6373dd');ring(arc[12*i+9],arc[12*i+10],.5,'#2e6373dd');}
  else{ring(a,b,.2,i===4?'#abf7e1':'#3a6576');ring(a,b,.79,i===4?'#094b5d':'#46717e');}
  if(i>0){
   sphere(a,16,'#93bec7','#214658','#91b3bf');sphere(a,7.3,'#90dfce','#107b77','#98e4dc');
  }
 }
 sphere(p[0],24,'#659aac','#153443','#8cb3bc');
 const z=add(x.cam.p,mul(x.cam.f,-10));
 sphere(z,10,'#94d2dc','#051e2e','#55cbb4');point2(pr(x.cam.p),4.2,'#f8a342','#ffebb4',1.2);
 if(W>595&&scale>.35)note(p[0],'支座 '+n(x.feed,0)+' mm','#c0dfe6',-8,-50);
}
function pixelSlice(){
 // Project the tangent circle of the true 0.75 mm spherical cap into
 // the detector plane. This overlay is available only after opting in.
 const f=rec.frames[step],c=f.state.cam,L=rec.sensor,x=cross(c.f,c.up);
 const d=ranges(f),target=enabled.truth&&rec.world.find(o=>o.tag==='point'||o.tag==='radial');
 const scaleX=L.width/(2*L.tan_x),scaleZ=L.height/(2*L.tan_z);
 const pixel=v=>[L.width/2+scaleX*dot(v,x)/dot(v,c.f),L.height/2-scaleZ*dot(v,c.up)/dot(v,c.f)];
 const p=target&&sub(target.c,c.p),m=p&&pixel(p);
 if(!p||dot(p,c.f)<=target.radius||m[0]<-2||m[0]>L.width+2||m[1]<-2||m[1]>L.height+2){
  const r=Math.min((W-32)/L.width,(H-82)/L.height);
  for(let j=0;j<L.height;j++)for(let i=0;i<L.width;i++){
   const ix=i+j*L.width,u=clip(d[ix]/400,0,1);
   cx.fillStyle=d[ix]>0?'rgb('+Math.round(240-197*u)+','+Math.round(201-95*u)+','+Math.round(100+46*u)+')':'#153646';
   cx.fillRect(W/2+(i-L.width/2)*r,H/2+(j-L.height/2)*r,r-.3,r-.3);
  }
  text([W/2,20],'原始深度　·　'+L.width+' × '+L.height+'　·　近处为暖色','#d7f5ff',true,13);
  const s=!enabled.truth?'开启「真值」检查球端与像素的相对位置':target?'球心投影在局部显示范围外':'开敞几何没有球头';
  text([W/2,H-18],s,'#afd8e5',true,12);return;
 }
 const t=unit(p),e1=unit(cross(t,c.up)),e2=cross(t,e1);
 const a=Math.asin(target.radius/length(p)),r=Math.min((W-28)/6,(H-105)/6);
 const screen=(i,j)=>[W/2+(i-m[0])*r,H/2-4+(j-m[1])*r];
 const seg=Array.from({length:181},(_,j)=>{
    const q=j*Math.PI/90;
    const dir=add(mul(t,Math.cos(a)),mul(add(mul(e1,Math.cos(q)),mul(e2,Math.sin(q))),Math.sin(a)));
    return screen(...pixel(dir));
 });
 cx.save();cx.beginPath();cx.rect(0,42,W,H-100);cx.clip();
 for(let j=0;j<=L.height;j++)stroke2([screen(0,j),screen(L.width,j)],'#8ac2d44d');
 for(let i=0;i<=L.width;i++)stroke2([screen(i,0),screen(i,L.height)],'#8ac2d44d');
 stroke2(seg,'#ff947e',2,[],'#ee744a30');
 let minimum=1e6,nhit=0;
 for(let j=0;j<L.height;j++)for(let i=0;i<L.width;i++){
  const dir=unit(add(c.f,add(mul(x,(i+.5-L.width/2)/scaleX),mul(c.up,(L.height/2-j-.5)/scaleZ))));
  const gap=length(sub(p,mul(dir,clip(dot(p,dir),0,L.far))))-target.radius;
  if(gap<=0)nhit++;
  minimum=Math.min(gap,minimum);
  const h=screen(i+.5,j+.5);
  if(h[0]>=-5&&h[0]<W+5&&h[1]>=37&&h[1]<H-50)
    point2(h,gap<=0?5.:2.8,gap<=0?'#ffdc7b':'#9cdcf2',gap<=0?'#fff6c8':'',1);
 }
 cx.restore();
 text([W/2,19],'球端投影　·　评估真值　·　格点为像素中心','#ffbbab',true,12);
 text([W/2,H-40],'球端命中 '+nhit+' 条　·　最小净距 '+n(minimum,5)+' mm','#ffdf94',true,13);
 text([W/2,H-18],rec.idx===2?'只算球端，杆身另有回波':'负值表示射线穿入球内　·　每格一像素','#add5de',true,11.5);
}
function entrySlice(){
 // At a fixed, public depth, intersect every viewing pyramid with the
 // slice. This is not a free-space map. A separate truth switch is required.
 const y=6.75,plane=(x,z)=>[x,y,z];
 for(let u=-60;u<=60;u+=10){
  const ink=u===0?'#9eb7c772':'#9eb7c72e';
  stroke([plane(u,-60),plane(u,60)],ink,.8);
  stroke([plane(-60,u),plane(60,u)],ink,.8);
 }
 const first=rec.frames.slice(0,Math.min(10,step+1)),lens=rec.sensor;
 let count=0;
 for(const [i,f] of first.entries()){
  const cam=f.state.cam;
  if(f.masked||cam.p[1]>=y)continue;
  const ex=cross(cam.f,cam.up);
  const poly=[[1,1],[-1,1],[-1,-1],[1,-1]].map(([dx,dz])=>{
    const dir=add(cam.f,add(mul(ex,dx*lens.tan_x),mul(cam.up,dz*lens.tan_z)));
    return dir[1]>0?add(cam.p,mul(dir,(y-cam.p[1])/dir[1])):null;
  });
  if(!poly.every(Boolean))continue;
  count++;
  stroke(poly,i===step?'#f6d071':'#4dc9cebd',i===step?2:1.2,[],i===step?'#f8d98848':'#54d9e531');
  if(i>0&&i<=8&&W>=360)text(pr(poly.reduce((s,r)=>add(s,mul(r,.25)),[0,0,0])),String(i),'#d9fcfc',false,12);
 }
 const p=rec.frames[step].plan;
 if(p?.chosen>=0&&p.ds>0){
   const v=p.candidates[p.chosen].end.tip,dist=y-v[1];
   if(Math.abs(dist)<30){
    const rad=Math.sqrt(900-dist*dist);
    const circle=Array.from({length:97},(_,j)=>plane(v[0]+rad*Math.cos(j*Math.PI/48),v[2]+rad*Math.sin(j*Math.PI/48)));
    stroke(circle,'#ffca68',2.3,[6,3]);
    note(circle[68],'指令末端球截面','#ffda87',-31,29);
   }
 }
 if(enabled.truth)for(const h of rec.world){
    if(h.tag!=='hidden')continue;
    const rr=h.radius**2-(h.c[1]-y)**2;
    if(rr<=0)continue;
    const a=plane(h.c[0],h.c[2]),b=plane(h.h[0],h.h[2]);
    stroke([a,b],'#ff7a74',2*Math.sqrt(rr)*pr(a)[2]);
    point2(pr(a),Math.sqrt(rr)*pr(a)[2],'#ff7a74');
    note(a,'小柱 · 评估真值','#ff9c91',42,-35);
 }
 text([W/2,17],'Y = 6.75 mm　·　'+count+' 个入口视锥','#d3f8fa',true,12);
 text([W/2,H-16],'视锥投影未扣除遮挡　·　网格 10 mm','#c2dddf',true,11);
 triad();
}
function draw(){
 if(!rec||!current)return;
 const f=rec.frames[step],p=f.plan||{},x=p.extra||{},l=enabled;
 cx.setTransform(ratio,0,0,ratio,0,0);cx.clearRect(0,0,W,H);cx.lineJoin='round';cx.lineCap='round';
 basis();if(anchor==='slice'&&rec.run==='hidden_rod'){entrySlice();return;}
 if(anchor==='slice'&&rec.run==='pixel_loss'){pixelSlice();return;}
 gridFloor();
 if(l.truth)truth();
 if(l.roi){wire(box([0,340,0],[100,80,100]),'#bad7cc99',1,[6,5]);note([0,400,104],'目标区','#c4e5d9',0,-18);}
 if(l.free)cloud(geo.free,'#acc1d01c',1.5);
 if(l.occ)cloud(geo.occ,'#42c1dc94',3.2);
 if(l.points)cloud(geo.points,'#8de4f172',1.65);
 if(l.front)cloud(geo.front,'#cdabffac',2.15);
 if(l.gain)cloud(geo.gain,'#6dffacbb',3.5);
 if(l.ref)for(const v of (x.pool||[]).slice(0,8)){
  stroke([v.p,add(v.p,mul(v.f,30))],'#96c9ffbb',1.6);
  point2(pr(v.p),3,'#0e3442','#acd3ff',1.2);
 }
 if(l.path){
  const q=[];
  for(let i=0;i<step;i++)q.push(...posePath[i]);
  const path=posePath[step],n=Math.floor((tick/S-step)*(path.length-1));
  if(path.length>1)stroke(path,'#fada948f',2,[4,3]);
  q.push(...path.slice(0,n+1),current.tip);stroke(q,'#0ceab9',2.9);
  for(let i=0;i<=step;i++)dotp(rec.frames[i].state.tip,'#84f7d9',2.3);
 }
 body(current);
 if(l.beam){
  frustum(current.cam,67,'#f6bc57');
  stroke([current.cam.p,add(current.cam.p,mul(current.cam.f,79))],'#fce1a3',1,[5,3]);
  if(p.u&&p.chosen>=0){
   const dir=[p.u[0],1,p.u[1]];
   const actual=['legacy','through_aperture','tilt','entry_look'].includes(p.origin)||p.ds===0;
   const end=actual?p.candidates[p.chosen].end.tip:add(f.state.tip,mul(dir,rec.settings.look||rec.settings.horizon||80));
   arrow(f.state.tip,end,'#ffbc4b',2.2);
   if(rec.settings.long_mm&&!actual&&x.far_mode!==false){
    const loc=add(f.state.tip,mul(dir,rec.settings.long_mm));
    stroke([end,loc],'#ffb779',2.5,[5,4]);dotp(loc,'#ffbc4b',3.5);
   }
  }
  if(x.shell)for(const k of x.shell)dotp(grid(k),'#ff9bea',2.6);
  if(x.rim)for(const k of x.rim)dotp(k,'#ff9bea',2.4);
  if(x.witnesses)for(const k of x.witnesses)point2(pr(k),3.1,'#f3ab77','#ffd486');
  if(x.stop||x.section)gated(f,x);
  if(Array.isArray(x.current_bound))showSupport(x);
 }
 if(l.candidate&&p.candidates){
  for(let i=0;i<p.candidates.length;i++){
   const line=p.candidates[i],pt=line.end.cam.p;
   if(p.chosen===i)continue;
   point2(pr(pt),2.35,line.why==='known_path'?'#ff8c8199':'#ffe5bd87','#0f354993',.6);
  }
  if(p.chosen>=0){
   const z=p.candidates[p.chosen].end.cam;
   stroke([f.state.cam.p,z.p],'#ffc25a',1.7,[3,2]);
   point2(pr(z.p),5,'#ffc259','#fff8cb',1.4);
   if(W>=540)note(z.p,x.peek&&p.ds===0?'补看位姿':'选中位姿','#ffda8f',33,-49);
  }
 }
 if(l.path&&f.motion?.length>1){
  for(const k of f.motion.slice(0,-1))point2(pr(k.end.tip),4,'#fff9d1','#eab153',1.2);
 }
 if(highlight){
  if(highlight.cam){frustum(highlight.cam,57,'#fc87c4');dotp(highlight.cam.p,'#ff90c7',5);}
  if(highlight.u)arrow(f.state.tip,add(f.state.tip,mul([highlight.u[0],1,highlight.u[1]],80)),'#ff8dcb',2.4,true);
 }
 if(terminal()&&f.motion){
   const m=f.motion[f.motion.length-1];
   if(m.touched){
    const k=m.link,a=current.line[k],b=current.line[k+1];
    stroke([a,b],'#ff715788',Math.max(2,pr(a)[2]*9));
    note(mix(a,b,.5),m.uncertified?'未认证 · 第 '+(k+1)+' 段':'接触 · 第 '+(k+1)+' 段','#ffa990',20,58);
   }
 }
 triad();
}

function depth(f){
 const c=$('image'),g=c.getContext('2d'),z=ranges(f);
 if(c.width!==rec.sensor.width||c.height!==rec.sensor.height){
   c.width=rec.sensor.width;c.height=rec.sensor.height;
 }
 if(z.length!==c.width*c.height)throw new Error('深度记录尺寸不匹配');
 const img=g.createImageData(c.width,c.height),colors=[[255,225,110],[229,130,77],[151,78,170],[56,90,161],[14,48,78]];
 for(let i=0;i<z.length;i++){
   const u=clip(z[i]/rec.sensor.far*4,0,3.999999),a=Math.floor(u);
   const v=z[i]>0?mix(colors[a],colors[a+1],u-a):[4,12,19];
   for(let j=0;j<3;j++)img.data[4*i+j]=v[j];img.data[4*i+3]=255;
 }
 g.putImageData(img,0,0);
 $('frame').textContent='第 '+(step+1)+' 帧 · '+c.width+' × '+c.height;
 $('depthnote').textContent=f.masked?'屏蔽对照。本帧回波被置为无效。':f.behind?
  '第一隔板后累计 '+dec(f.behind.cells)+' / '+dec(f.behind.total)+' 格，本帧 '+dec(f.behind.rays)+' 条射线终点在板后。':'黑色为无效回波，亮色较近，暗色较远。';
 const count=rec.summary.roi_total,start=rec.summary.roi_init;
 $('percent').textContent=n(100*f.seen/count,1)+'%';
 const delta=step?f.added:0;
 for(const [k,t] of [['initial',start],['more',f.seen-start-delta],['delta',delta]])$(k).style.width=(100*t/count)+'%';
 pair('observe',[['已知目标体素',dec(f.seen)+' / '+dec(count)],['首帧可见',dec(start)],['本帧新增',step?'+'+dec(delta):'起始帧'],
  ['有效像素',dec(f.observation.valid)],['历史点云',dec(f.points)+' 点'],['前沿体素',dec(f.nfront)],['本步选向',f.plan?n(f.decision,3)+' ms':'—']]);
}
function physical(){
 const s=current,group=$('joints');group.replaceChildren();
 for(let k=0;k<5;k++){
  const u=s.q[2*k],v=s.q[2*k+1];
  const angle=(rec.kind==='pcc'?Math.hypot(u,v):Math.acos(clip(Math.cos(u)*Math.cos(v),-1,1)))/rad;
  gauge('joints','第 '+(k+1)+' 节',angle/25,n(angle,2)+'°');
 }
 const g=$('cables').getContext('2d');
 g.clearRect(0,0,580,240);g.font='20px sans-serif';g.textBaseline='middle';g.textAlign='left';
 for(const z of [-16,0,16]){
  g.beginPath();g.strokeStyle=z?'#c6d6dc':'#879eab';g.setLineDash(z?[6,4]:[]);g.moveTo(54,104-z*5.35);g.lineTo(580,104-z*5.35);g.stroke();
  g.fillStyle='#728995';g.fillText(z>0?'+'+z:String(z),2,104-z*5.35);
 }
 g.setLineDash([]);
 for(let k=0;k<20;k++){
  const x=62+Math.floor(k/4)*105+(k%4)*22,h=s.cable[k]*5.35;
  g.fillStyle=h<0?'#c87533':'#168a84';g.fillRect(x,104,16,-h);
  if(k%4===0){g.fillStyle='#415d69';g.fillText('S'+(1+Math.floor(k/4)),x+27,220);}
 }
 pair('shape',[['本体模型',rec.kind==='pcc'?'相切圆弧':'双轴万向节'],['支座位置',n(s.feed)+' mm'],['球心纵深',n(s.tip[1])+' mm'],['球心坐标',vec(s.tip)],
  ['相机坐标',vec(s.cam.p)],['当前最大绳程',n(s.peak_mm,2)+' mm'],['全回合关节运动',n(rec.summary.q_motion,3)+' rad']]);
}
function decision(f){
 const p=f.plan;
 $('reject').replaceChildren();
 if(!p){pair('action',[['结束原因',tr(states,rec.summary.status)],['本帧纵深',n(current.tip[1])+' mm']]);$('why').textContent='回合已结束。本帧没有新的候选集。';return;}
 const x=p.extra||{},slots=x.slots||p.trials;
 const a=[['实际端点请求',p.trials+' / '+slots],['排序后试路',p.n_path],['路径回退',p.rank>0?'是':'否'],['已测间隙',n(p.map_gap,2)+' mm'],['硬约束余量',n(p.margin,2)+' mm']];
 if(x.rays!==undefined)a.push(['精确查询方向',x.rays+' / '+(x.beams||'—')]);
 if(x.cuts!==undefined)a.push(['限制点',x.cuts]);
 if(x.aim?.valid)a.push(['所选像素中心',vec(x.aim.pixel)]);
 if(x.refs!==undefined)a.push(['参考视点',x.refs]);
 if(p.chosen>=0)a.push([p.origin==='legacy'?'动作横移比':'选定速度比',vec(p.u,3)],['支座指令',n(p.ds)+' mm'],['排序分值',n(p.score,3)],['路径中间点',Math.max(0,f.motion.length-1)]);
 if(x.peek&&p.ds===0&&x.ordinary!==undefined)a.push(['补看机会',x.ordinary+' → '+(p.terms?.visible_rim??'—')]);
 if(Number.isInteger(x.near))a.push(['30 mm 内回波',dec(x.near)]);
 if(x.offset)a.push(['估计偏移',x.fit?vec(x.offset,2)+' mm':'无合规偏移']);
 if(x.unseen!==undefined)a.push(['未覆盖边缘点',x.unseen],['最大可见机会',x.best_coverage]);
 if(x.layer_points!==undefined)a.push(['薄层内测点',x.layer_points]);
 if(x.use_r2!==undefined)a.push(['后继动作',x.use_r2?'交回 R2':'按入口偏移']);
 if(x.shell)a.push(['待看环带格',x.shell.length],['预计可观测',p.terms?.presumed??'—']);
 if(x.long_rays!==undefined)a.push(['远距查询数',x.long_rays]);
 if(x.section)a.push(['截面点数',x.section.count],['排斥分量 / mm⁻²',vec(x.section.filtered,6)],['进给权重',n(x.section.eta,4)],['期望转角',n(x.section.theta/rad,3)+'°']);
 if(x.before && Array.isArray(x.before))a.push(['首帧原始顺序',x.before.map(v=>v.order).join(' → ')]);
 if(Number.isInteger(x.forced))a.push(['指定槽号',x.forced],['原始名次',rec.overrides.rank+1]);
 if(x.far_mode!==undefined)a.push(['初选槽号 · 从 0 起',x.anchor],['初选近距余量',n(x.space_mm,2)+' mm'],['本轮视距',x.far_mode?'80 + 128 mm':'80 mm']);
 if(x.slot!==undefined&&x.slot>=0)a.push(['执行槽号 · 从 0 起',x.slot]);
 if(x.angle!==undefined)a.push(['居中角误差',n(x.angle/rad,2)+'°']);
 if(x.pause!==undefined)a.push(['居中切换',x.pause?'先调姿':'继续推进']);
 if(x.required_rad!==undefined)a.push(['已承诺角运动',n(x.before_rad,3)+' rad'],['本步完整指令',n(x.required_rad,3)+' rad']);
 if(p.terms?.joint_cost!==undefined)a.push(['运动代价',n(p.terms.joint_cost,3)]);
 if(p.terms?.long_gap!==undefined)a.push(['前视尺度',rec.settings.look+' / '+rec.settings.long_mm+' mm'],['近距截断余量',n(p.terms.near_capped,2)+' mm'],['远距余量',n(p.terms.long_gap,2)+' mm'],['远距扣分',n(p.terms.long_cost,2)]);
 if(x.stop)a.push(['停止依据',proof.name(x.basis||x.stop)]);
 if(x.stop&&x.cells&&x.H)a.push(['纵深范围',n(x.H)+' mm'],['已覆盖叶格',x.cells.length],['格内最小余量',n(x.margin,5)+' mm']);
 if(!x.stop&&x.gate&&proof.reason(x.gate))a.push(['停止检查',proof.reason(x.gate)]);
 if(x.predicted)a.push(['候选中心',vec(x.predicted,2)+' mm'],['累计跨层回波',x.crossed]);
 if(x.gate_ok!==undefined)a.push(['凸入口条件',x.gate_ok?'满足测量判据':'证据不足'],['支持余量',x.surplus<-1e4?'缺少整层测线':n(x.surplus,3)+' mm'],['待检横移',vec(x.certified_d,2)+' mm']);
 if(Array.isArray(x.axis))a.push(['实际移轴目标',vec(x.axis,2)+' mm']);
 if(p.terms?.sector!==undefined)a.push(['光心扇区',p.terms.sector],['光心目标',vec(p.terms.target,2)+' mm']);
 if(x.max_gap!==undefined)a.push(['采样方向的最大余量',n(x.max_gap,2)+' mm']);
 if(x.stop==='ray'||x.stop==='dense')a.push(['判停门槛',n(rec.settings.tolerance,2)+' mm'],['检查的方向槽',x.tests]);
 if(x.stop==='cover')a.push(['截面纵深',n(x.y,2)+' mm'],['圆盘半径',n(x.radius,2)+' mm'],['覆盖格数',x.leaves],['最深层数',x.depth],['格内最小余量',n(x.margin,4)+' mm']);
 pair('action',a);
 if(x.deferred)gauge('reject','延后检查',x.deferred/slots,x.deferred);
 for(const [k,q] of Object.entries(p.reasons||{}))if(q)gauge('reject',rejected[k]||'端点合规',q/Math.max(1,slots),q);
 $('why').textContent=Number.isInteger(x.forced)?'此处离线改选槽位 '+x.forced+'，随后恢复 R2。反事实结果不计入正式成功数。':
  x.current_bound?(x.stop?proof.why(x)+' ':'')+'圆环为需要容纳的臂身包络。绿色表示有支持证据，红色表示仍有缺口。凸性是先验，环上颜色不能排除非凸障碍。':
  x.stop==='cover'?'粉红色圆盘内的每个球心位置都被测点排除。圆盘外是否还有绕行路线未知。':
  x.stop==='ray'?'按历史臂头位置重画 53 个方向槽。全部名义直线的余量都低于门槛。该判据可能放弃可行转弯。':
  x.stop?proof.why(x):
  x.section?'紫色箭头给出截面测点推算的期望光轴，黄色为选定动作。两者受不同约束。':
  x.insufficient?'若执行整条指令会超过累计角运动预算，本步不开始运动。':
  x.far_mode===false?'本步只按已测近距余量排序，远处的障碍留待后续转向处理。':
  x.long_rays!==undefined?'橙色实线为近处方向，虚线表示更远的直线查询。余量只来自已测点，用于排序。':
  x.shell?'粉色点为当前共同环带尚未观测的体素中心。计分依据是预测可见性。':
  x.intervention==='Drop'?'本步按原方向前进，仅屏蔽抵达后的这一次观测。':
  rec.version==='镜像见证'?'镜像入口的指定见证。近距离回波用于区分挡板方向，未计入主比较。':
  x.peek&&!x.rim?'入口换视动作消耗一次观测和一次运动。':
  x.no_offset?'实测点阻挡了所有近端偏移候选。':
  x.peek?'本步用一次动作换取侧向视点。粉色点是预测可补看的截面位置。':
  x.deferred?'上界不足的动作延后。它们还没有完成端点或路径检验，不能计为无解。':
  '沿途未通过的动作也计在已通过端点检查的数量中。运动学检查与真实执行结果分列。';
}
function table(){
 const f=rec.frames[step],p=f.plan||{},x=p.extra||{},kind=$('which').value;
 const rows=[],head=$('tablehead'),body=$('tablebody');
 head.replaceChildren();body.replaceChildren();
 const header=document.createElement('tr');
 let cols;
 if(kind==='ref'){
  cols=['参考','所属簇','相机位置 / mm','视轴方向','G','F','P','式（1）分数'];
  for(const [i,q] of (x.pool||[]).entries()){
   const t=q.terms;rows.push({cam:q,chosen:p.ref===i,cells:[i+1,q.patch+1,vec(q.p),vec(q.f,2),n(t.G,4),n(t.F,4),n(t.P,4),n(t.S,5)]});
  }
 }else if(kind==='skipped'){
  cols=['槽号（从 0 起）','横向速度比','送进 / mm','当前值','分数类型','后续状态'];
  for(const q of x.deferred_list||[]){
   rows.push({u:q.u,cells:[q.slot,vec(q.u,3),n(q.ds),n(q.score,4),q.bound_only?'仅上界':'已算方向分数','未做端点检验']});
  }
 }else{
  cols=['槽号（从 0 起）','分数次序','生成方式','横向速度比','送进 / mm','已测间隙 / mm','合偏折 / °','分数','检验结果'];
  const bank=(p.candidates||[]).map((q,i)=>({q,i}));
  bank.sort((a,b)=>Number(b.i===p.chosen)-Number(a.i===p.chosen)||(a.q.rank<0?999:a.q.rank)-(b.q.rank<0?999:b.q.rank));
  for(const {q,i} of bank){
   const elected=i===p.chosen,cap=q.terms?.bound_only;
   const state=elected?'选中执行':x.peek&&x.before===i?'原推进路径合规':q.why==='known_path'?'已知路径未通过':q.rank<0?'仅检端点':'未继续试路';
   const score=q.score<= -1e12?'—':(cap?'≤ ':'')+n(q.score,4);
   rows.push({cam:q.end.cam,chosen:elected,cells:[(elected?'选中 · ':'')+(q.order??i),q.rank<0?'—':q.rank+1,tr(origin,q.origin),vec(q.u,3),n(q.ds),n(q.gap,2),n(q.end.max_deg,2),score,x.rejected===i?'超预算停止':state]});
  }
 }
 for(const k of cols){const cell=document.createElement('th');cell.textContent=k;header.append(cell);}head.append(header);
 for(const row of rows){
  const tr=document.createElement('tr');if(row.chosen)tr.className='chosen';
  for(const val of row.cells){const td=document.createElement('td');td.textContent=val;tr.append(td);}
  tr.tabIndex=0;tr.onclick=()=>{pause();highlight=row;body.querySelectorAll('.marked').forEach(q=>q.classList.remove('marked'));tr.classList.add('marked');draw();};
  tr.onkeydown=e=>{if(e.key==='Enter')tr.click();};body.append(tr);
 }
 $('explanation').textContent=!f.plan?'结束帧没有下一步动作。':kind==='ref'?'前沿簇附近的名义相机位姿。纯通行余量法不构造此池。':
  kind==='skipped'?'延后项仍可保留分数上界，不纳入不可达计数。':x.peek&&x.rim?'补看与前进采用两次排序，分值和次序只在各自阶段内有效。':
  '只列出端点合规者。打开决策记录可查看按原因汇总的淘汰次数。';
 $('tablehint').textContent=rows.length?'共 '+rows.length+' 项。点击行可在场景中高亮。':'此步没有相应记录。';
}
function showPanel(){
 for(const el of document.querySelectorAll('.tabs button')){
  const t=el.dataset.tab;el.setAttribute('aria-selected',t===tab?'true':'false');$(t).hidden=t!==tab;
 }
 if(!rec)return;
 if(tab==='eye')depth(rec.frames[step]);else if(tab==='body')physical();else decision(rec.frames[step]);
}
function go(x,reset=false){
 if(!rec)return;
 tick=clip(Math.round(x),0,finalTick());step=Math.min(rec.frames.length-1,Math.floor(tick/S));
 current=moving();const f=rec.frames[step];
 if(lastStep!==step||reset){
  geo=buildMap(step);lastStep=step;highlight=null;proof.update(f.plan?.extra);showPanel();table();
 }else if(tab==='body')physical();
 $('position').textContent=(step+1)+' / '+rec.frames.length;
 $('seek').value=tick;
 $('live').className=terminal()&&rec.summary.status!=='success'?'danger':'';
 const phase=terminal()?states[rec.summary.status]:tick%S?'执行中':Number.isInteger(f.plan?.extra?.forced)?'离线替换':f.masked?'本帧已屏蔽':f.plan?.extra?.peek&&f.plan?.ds===0?'选中补看':'观测';
 $('activity').textContent=phase+'　Y '+n(current.tip[1])+' / 310 mm';
 if(embedded)publishStep();
 else $('duet').href='pair.html?'+new URLSearchParams({scene:caseInfo.key,left:tag,tick:tick/S});
 draw();
}
function pause(){
 playback=false;cancelAnimationFrame(request);$('play').textContent='▶ 播放';
}
function cycle(now){
 if(!playback)return;
 const dt=now-last,rate=Number($('speed').value);
 if(dt*rate>=40){
  go(tick+Math.max(1,Math.round(dt*rate/45)));last=now;
  if(terminal()){pause();return;}
 }
 request=requestAnimationFrame(cycle);
}
function play(){
 if(!rec)return;
 if(playback){pause();return;}
 if(terminal())go(0);playback=true;last=performance.now();$('play').textContent='Ⅱ 暂停';request=requestAnimationFrame(cycle);
}
function change(dir){
 pause();if(!rec)return;
 const k=dir>0?Math.floor(tick/S)+1:Math.ceil(tick/S)-1;go(k*S);
}
function resize(){
 const r=canvas.getBoundingClientRect();ratio=clip(devicePixelRatio||1,1,2);
 W=r.width;H=r.height;canvas.width=Math.round(W*ratio);canvas.height=Math.round(H*ratio);draw();
}
function reset(mode){
 A=-.53;E=.35;zoom=1;anchor='total';dx=dy=0;
 if(mode==='tip')anchor='tip';if(mode==='top'){A=0;E=Math.PI/2;}if(mode==='front'){A=Math.PI/2;E=0;}
 if(mode==='slice'&&!$('slice').hidden){A=-Math.PI/2;E=0;anchor='slice';}
 for(const k of ['total','tip','front','top','slice'])$(k).classList.toggle('active',mode===k);
 draw();
}

function load(preserve=false){
 pause();highlight=null;rec=null;current=null;$('loading').hidden=false;
 $('loading').textContent='正在读取本地记录…';
 tag=$('law').value;entry=caseInfo.options.find(x=>x.method===tag);
 token=entry.token;waiting=preserve?step:Number(params.get('tick')??caseInfo.tick);
 if(!preserve&&caseInfo.key!==params.get('scene'))waiting=caseInfo.tick;
 const el=document.createElement('script');el.src='records/'+token+'.js';
 el.onerror=()=>{$('loading').hidden=false;$('loading').textContent='未找到回放记录 '+token;};
 el.onload=()=>el.remove();document.head.append(el);
}
window.openTrial=function(id,data){
 if(id!==token)return;
 rec=data;observed=[];lastStep=-1;posePath=timeline();
 $('slice').hidden=!['hidden_rod','pixel_loss'].includes(rec.run);
 $('slice').textContent=rec.run==='pixel_loss'?'像素放大':'入口截面';
 if($('slice').hidden&&anchor==='slice')reset('total');
 if(embedded&&params.get('evaluate')==='1'){
  enabled.truth=$('layer-truth').checked=true;$('notice').hidden=false;
 }
 $('loading').hidden=true;
 $('version').textContent=rec.version+'　'+(rec.kind==='pcc'?'相切圆弧':'万向节')+' · '+groupName(rec.id.split('_')[0]);
 $('geometry').textContent=rec.chamber?'入口与隔板 Ø '+rec.chamber.bores.map(b=>b.diameter).join(' / ')+' mm':
    (rec.n<0?'几何对照':(rec.n+' 件 / '+rec.width+' mm'))+' · '+rec.set;
 if(rec.run==='redirect')$('geometry').textContent='仅改第 '+(rec.overrides.step+1)+' 帧 · 事后诊断';
 if(rec.run==='shift')$('geometry').textContent=rec.n+' 层 · '+(rec.reverse?'宽→窄':'窄→宽')+' · '+rec.width+' / 94 mm';
 if(rec.kind0)$('geometry').textContent=({distant:'远移孔口',unilateral:'单侧挡板',closed:'封闭入口',open:'开敞对照',slot:'近端窄口',outside:'盲区小柱 Ø '+rec.diameter+' mm',convex:rec.n+' 层凸孔',pin:'小柱 · 凸性失效'}[rec.kind0]||rec.kind0)+(rec.width>0?' · '+rec.width+' mm':'');
 $('result').textContent=tr(states,rec.summary.status);
 if(rec.run==='pixel_loss')$('geometry').textContent=['开敞对照','Ø 1.5 mm 孤立球头','Ø 1.5 mm 接杆'][rec.idx]+'　·　按帧显示投影';
 $('result').className=rec.summary.success?'':['contact','uncertified'].includes(rec.summary.status)?'risk':'fail';
 $('seek').max=finalTick();const edge=$('ticks');edge.replaceChildren();
 for(let k=0;k<rec.frames.length;k++){
  const o=document.createElement('i');if(rec.frames[k].plan?.ds===0)o.className='look';
  o.style.left=(100*k*S/Math.max(finalTick(),1))+'%';edge.append(o);
 }
 $('provenance').textContent=rec.id+'　变体 '+rec.idx+'　·　'+rec.method+'　·　原始分片 '+rec.hash.slice(0,12);
 pair('audit',[['仿真版本',rec.version],['几何文件 SHA-256',rec.geometry],['原始分片',rec.source],['记录 SHA-256',rec.hash],
    ['策略随机流',rec.stream],['方法设置',JSON.stringify(rec.settings)],['附加参数',JSON.stringify(rec.overrides)],
    ['累计融图时间',n(rec.summary.fusion_ms,3)+' ms'],['累计选向时间',n(rec.summary.decision_ms,3)+' ms']]);
 go(Number.isFinite(waiting)?waiting*S:0,true);
 if(params.get('view')&&['total','tip','top','front','slice'].includes(params.get('view')))reset(params.get('view'));
 document.body.dataset.ready=token;
 if(embedded){
  const signature=rec.frames.map(f=>JSON.stringify([f.motion?.map(e=>[e.end.q,e.end.feed,!!e.touched])||[],!!f.masked]));
  sendParent('ready',{last:finalTick(),signature,bodies:rec.kind,geom:rec.geometry,idx:rec.idx,title:fileTag(tag,rec.run),status:states[rec.summary.status],tick,stream:rec.stream,prefix:rec.prefix,
    width:rec.sensor.width,height:rec.sensor.height,far:rec.sensor.far,
    shape:caseInfo&&['aperture1','aperture3','flip1','flip5'].includes(caseInfo.key)?rec.world.map(z=>JSON.stringify(z)):null});
  publishStep();
 }
 // Local regression test mode only. It explicitly enables the evaluation layer.
 if(params.get('test')==='layers'){
   $('layer-truth').click();$('layer-front').click();$('layer-occ').click();$('layer-free').click();
   $('choices-btn').click();$('next').click();$('prev').click();$('tip').click();
   $('tablebody').querySelector('tr')?.click();
 }
};
function group(start=false){
 const k=$('case').value;caseInfo=list.find(x=>x.key===k);
 $('law').replaceChildren();
 for(const v of caseInfo.options)$('law').append(option(v.method,fileTag(v.method,v.run)));
 const law=start?params.get('method'):tag;
 $('law').value=(start&&caseInfo.options.some(x=>x.method===law))?law:caseInfo.start;
 if(!start){params.delete('tick');params.delete('view');}
 load();
}
for(const [k,title,color,on] of layers){
 const lab=document.createElement('label'),sw=document.createElement('i'),x=document.createElement('input');
 x.type='checkbox';enabled[k]=x.checked=on;x.id='layer-'+k;sw.style.background=color;
 x.onchange=()=>{enabled[k]=x.checked;$('notice').hidden=!enabled.truth;draw();};
 lab.className=k;lab.append(x,sw,document.createTextNode(title));$('layers').append(lab);
}
for(const b of document.querySelectorAll('.tabs button')){
 b.id=b.dataset.tab+'-btn';b.onclick=()=>{tab=b.dataset.tab;showPanel();};
}
if(['eye','body','choices'].includes(params.get('tab')))tab=params.get('tab');
$('case').onchange=()=>group();$('law').onchange=()=>load(true);
$('seek').oninput=()=>{pause();go(Number($('seek').value));};
$('prev').onclick=()=>change(-1);$('next').onclick=()=>change(1);$('play').onclick=play;
for(const k of ['total','top','front','tip','slice','home'])$(k).onclick=()=>reset(k==='home'?'total':k);
$('expand').onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else document.querySelector('.viewport').requestFullscreen();};
$('which').onchange=()=>{if(rec){highlight=null;table();draw();}};
$('unmark').onclick=()=>{highlight=null;if(rec){table();draw();}};
$('link').onclick=()=>{
 if(!rec)return;
 const q=new URLSearchParams({scene:caseInfo.key,method:tag,tick:tick/S,tab,view:anchor});
 try{history.replaceState(null,'','?'+q.toString());$('link').textContent='已写入地址栏';setTimeout(()=>$('link').textContent='定位此帧',2100);}
 catch(e){location.search=q.toString();}
};
$('save').onclick=()=>{
 if(!rec)return;
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify(rec)],{type:'application/json'}));
 link.download=token+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),800);
};
function sendParent(type,values){
 if(embedded)window.parent.postMessage({type,token,values},location.protocol==='file:'?'*':location.origin);
}
function publishStep(){
 const t=rec.frames[step],plan=t.plan||{},extra=plan.extra||{};
 sendParent('step',{tick,step,y:current.tip[1],q:current.max_deg,feed:current.feed,spool:current.peak_mm,
  added:t.added,seen:t.seen,init:rec.frames[0].seen,total:rec.summary.roi_total,masked:t.masked,
  choice:plan.chosen>=0?(plan.ds===0?'换视':('进给 '+n(plan.ds,0)+' mm')):tr(states,plan.status||rec.summary.status),
  slot:extra.slot??plan.candidates?.[plan.chosen]?.order,look:extra.far_mode===undefined?'':extra.far_mode?'双尺度':'近距',
  frame:t.range,stop:terminal(),n:rec.frames.length});
}
function publishView(){sendParent('camera',{A,E,dx,dy,zoom,anchor});}
if(embedded)window.addEventListener('message',e=>{
 if(e.source!==window.parent||!e.data||e.data.token!==token||!rec)return;
 const d=e.data;
 if(d.type==='tick'&&Number.isFinite(d.tick)){go(d.tick);return;}
 if(d.type==='view'&&['total','tip','top','front','slice'].includes(d.mode)){reset(d.mode);return;}
 if(d.type==='layer'&&Object.hasOwnProperty.call(enabled,d.key)){
  if(enabled[d.key]===(d.checked===true))return;
  enabled[d.key]=$('layer-'+d.key).checked=d.checked===true;$('notice').hidden=!enabled.truth;draw();return;
 }
 if(d.type==='camera'){
  const v=d.values;
  if(v&&[v.A,v.E,v.dx,v.dy,v.zoom].every(Number.isFinite)&&['tip','total','slice'].includes(v.anchor)){
   A=v.A;E=v.E;dx=v.dx;dy=v.dy;zoom=v.zoom;anchor=v.anchor;draw();
  }
 }
});
let pointer;
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);pointer=[e.clientX,e.clientY];};
canvas.onpointerup=canvas.onpointercancel=()=>{pointer=null;};
canvas.onpointermove=e=>{
 if(!pointer)return;
 const x=e.clientX-pointer[0],y=e.clientY-pointer[1];
 if(e.shiftKey||e.buttons===2){dx+=x;dy+=y;}
 else{A-=x*.008;E=clip(E+y*.007,-1.57,1.57);}
 pointer=[e.clientX,e.clientY];draw();if(embedded)publishView();
};
canvas.oncontextmenu=e=>e.preventDefault();
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=clip(zoom*Math.exp(-.001*e.deltaY),.26,8);draw();if(embedded)publishView();},{passive:false});
window.addEventListener('keydown',e=>{
 if(embedded)return;
 if(['INPUT','SELECT','BUTTON'].includes(e.target.tagName)||!rec)return;
 if(e.key===' '){play();e.preventDefault();}
 if(e.key==='ArrowLeft')change(-1);if(e.key==='ArrowRight')change(1);
 if(e.key.toLowerCase()==='r')reset('total');
});
window.addEventListener('error',e=>{if(e.message){$('loading').hidden=false;$('loading').textContent='回放异常　'+e.message+'　'+e.lineno;}});
new ResizeObserver(resize).observe($('stage'));resize();showPanel();reset('total');
if(!list.length){$('loading').textContent='找不到 catalog.js，请按交付说明生成记录。';return;}
const groups=new Map();
for(const s of list){
 const group=s.group||'对照';
 if(!groups.has(group)){
  const g=document.createElement('optgroup');g.label=group;groups.set(group,g);$('case').append(g);
 }
 groups.get(group).append(option(s.key,s.title));
}
if(list.some(v=>v.key===params.get('scene')))$('case').value=params.get('scene');
group(true);
})();
