'use strict';
(()=>{
const $=id=>document.getElementById(id), T=window.timeline, S=T.rows, video=$('clip');
const pad=i=>String(i).padStart(2,'0'),clock=sec=>pad(Math.floor(sec/60))+':'+pad(Math.floor(sec%60));
const names={Active:'R2',R2:'R2'},title=k=>names[k]||k;
const param=new URLSearchParams(location.search);
const bucket={upper:'仅上方抵达',lower:'仅下方抵达',both:'共同抵达',none:'均未抵达'};
const col=['#55e4cd','#87beff'], labels=['upper','lower'];
let idx=0,tick=0,still=false,ready=false,first=true,recording=0;
const clipIndex=(v,hi)=>Math.max(0,Math.min(hi,Number.isFinite(v)?Math.round(v):0));
const path=(s,j)=>'measurements/'+pad(s.number)+'_'+pad(j)+'.jpg';
function play(){
 if(!still)video.play().catch(()=>{});
 else if(!recording)recording=setInterval(()=>{
   const s=S[idx];
   if(tick>=s.countdown&&idx<S.length-1)select(idx+1,0);
   else if(tick>=s.countdown)pause();else select(idx,tick+1);
 },1000*T.stride/(T.fps*Number($('speed').value)));
}
function pause(){video.pause();clearInterval(recording);recording=0;}
function toggle(){if(still?recording:!video.paused)pause();else play();}
function go(i,t){
 pause();i=clipIndex(i,S.length-1);const s=S[i];
 t=clipIndex(t,s.countdown);
 select(i,t,true);
 if(!still&&ready)video.currentTime=(s.begin+T.hold+T.stride*t+.25)/T.fps;
}
function choose(i){
 const links=$('episodes').children,s=S[i],k=pad(s.number),b=links[i];
 for(let j=0;j<links.length;j++)links[j].setAttribute('aria-current',j===i?'true':'false');
 const rect=b.getBoundingClientRect(),box=$('episodes').getBoundingClientRect();
 if(rect.top<box.top||rect.bottom>box.bottom)$('episodes').scrollTop+=rect.top-box.top-(box.height-rect.height)/2;
 $('whole').textContent='n = '+s.whole;
 $('key').textContent=k+'　/　'+s.id+'　变体 '+s.index+'　·　'+(s.run==='curve_transit_val'?'验证组':'独立组');
 $('label').textContent=s.desc+'　·　'+title(s.first)+' 与 '+title(s.second);
 $('record').href='../'+s.source;$('download').href='clips/'+k+'.mp4';
 $('parts').innerHTML=Object.keys(bucket).map(z=>'<span class="'+z+'">'+bucket[z]+'<b>'+s[z]+'</b></span>').join('');
 $('bar').innerHTML=Object.keys(bucket).map(z=>'<span class="'+z+' mark" title="'+bucket[z]+' '+s[z]+'" style="width:'+100*s[z]/s.whole+'%"></span>').join('');
 $('segment').textContent=(s.run==='curve_transit_val'?s.index==='9'?'撤去近门的远孔诊断。':'两档近口合计，含同母场景的成对变体。':'独立母场景各取同一变体。')+
    '本例为「'+bucket[s.bucket]+'」，共 '+s[s.bucket]+' 组同类结局。';
 $('step').max=s.countdown;
 let p='',x=j=>36+j*428/s.countdown,y=v=>135-(v+30)*112/340;
 for(const v of [-30,140,310]){
   p+='<path d="M36 '+y(v)+'H464" stroke="#364d64"/><text fill="#a5bbce" x="0" y="'+(y(v)+4)+'" font-size="12">'+v+'</text>';
 }
 for(let j=0;j<2;j++){
   const pts=s.data[j].map((e,u)=>x(u)+','+y(e[0])).join(' ');
   p+='<polyline points="'+pts+'" fill="none" stroke="'+col[j]+'" stroke-width="2"/>';
   for(const [u,e] of s.data[j].entries())p+='<circle cx="'+x(u)+'" cy="'+y(e[0])+'" r="3" fill="'+col[j]+'"/>';
 }
 p+='<path id="cursor" d="M0 10V141" stroke="#fff" stroke-width="1.2" stroke-dasharray="5 3"/>';
 for(let j=0;j<=s.countdown;j+=4)p+='<text x="'+(x(j)-4)+'" y="158" fill="#a5bbce" font-size="12">'+(j+1)+'</text>';
 $('path').innerHTML=p;
}
function select(i,t,scroll=false){
 const changed=first||i!==idx,s=S[i],k=pad(s.number);
 if(!changed&&t===tick&&!scroll)return;
 first=false;idx=i;tick=t;if(changed)choose(i);
 if(!ready&&!still)video.poster=path(s,t);
 if(still){$('still').src=path(s,t);$('still').alt=s.desc+' · '+k+' / '+(tick+1);}
 const finish=tick===s.countdown&&tick>=Math.max(s.data[0].length,s.data[1].length);
 $('frame').textContent=finish?'执行结束':'观测 '+pad(tick+1);
 $('timing').textContent=(finish?'终态前最后一帧':'第 '+(tick+1)+' 次观测')+'　·　已停方法保留末帧';
 $('step').value=tick;
 $('before').disabled=tick===0;$('after').disabled=tick===s.countdown;
 $('cursor').setAttribute('transform','translate('+(36+tick*428/s.countdown)+',0)');
 const query='scene=film'+k;
 $('pair').href='../viewer/pair.html?'+query+'&left='+s.first+'&right='+s.second+'&tick='+tick;
 $('info').innerHTML=[s.first,s.second].map((m,j)=>{
  const d=s.data[j],f=Math.min(d.length-1,tick),r=d[f];
  return '<tr><td class="'+labels[j]+'"><a href="../viewer/index.html?'+query+'&method='+m+'&tick='+f+'">'+title(m)+' ↗</a></td><td>'+r[0].toFixed(1)+'</td><td>'+r[1].toFixed(2)+'°</td><td>'+r[2].toFixed(2)+' mm</td><td>'+r[3].toLocaleString()+'</td></tr>';
 }).join('');
 document.body.dataset.ready='film'+k;
}
function sync(mediaTime){
 if(still||!ready||video.seeking)return;
 const q=Math.floor(mediaTime*T.fps+.0001),i=S.findIndex(s=>q<s.last);
 const p=i<0?S.length-1:i;
 select(p,clipIndex(Math.floor((q-S[p].begin-T.hold)/T.stride),S[p].countdown));
}
function fallback(){
 if(still)return;
 video.hidden=true;still=true;$('fallback').hidden=$('still').hidden=false;
 $('restart').textContent='从首例播放';
 select(idx,tick,true);
}
for(const [i,s] of S.entries()){
 const el=document.createElement('button'),k=pad(s.number);
 el.className='item';
 el.innerHTML='<i>'+k+'</i><img src="clips/'+k+'.png" alt="" width="80" height="48"><span><strong>'+s.label+'</strong><small>'+title(s.first)+' / '+title(s.second)+'　·　<span class="'+s.bucket+'">'+bucket[s.bucket]+'</span></small></span>';
 el.title=s.id+' / '+s.index+' · '+clock(s.begin/T.fps);el.onclick=()=>go(i,0);
 $('episodes').append(el);
}
$('duration').textContent=clock(T.frames/T.fps);
$('movie').href=T.file;
$('speed').onchange=()=>{video.playbackRate=Number($('speed').value);if(recording){pause();play();}};
$('step').oninput=()=>go(idx,Number($('step').value));
$('before').onclick=()=>go(idx,tick-1);$('after').onclick=()=>go(idx,tick+1);
$('restart').onclick=()=>{go(0,0);if(!still)video.currentTime=0;play();};
$('still').onclick=toggle;
document.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||/INPUT|SELECT/.test(e.target.tagName))return;
 if(e.code==='Space'&&!/BUTTON|VIDEO/.test(e.target.tagName)){e.preventDefault();toggle();}
 else if(['ArrowLeft','ArrowRight'].includes(e.key)){
  e.preventDefault();go(idx,tick+(e.key==='ArrowLeft'?-1:1));
 }
},true);
const init=clipIndex(Number(param.get('case'))-1,S.length-1);
select(init,clipIndex(Number(param.get('step')),S[init].countdown));
if(!video.canPlayType('video/mp4; codecs="avc1.640028"')||param.get('stills')==='1')fallback();
else{
 video.addEventListener('error',fallback);
 video.addEventListener('loadedmetadata',()=>{ready=true;if(param.has('case')||tick||idx)go(idx,tick);});
 video.addEventListener('seeked',()=>sync(video.currentTime));
 if(video.requestVideoFrameCallback){
  const update=(now,frame)=>{
    if(!video.paused)sync(frame.mediaTime);
    if(!still)video.requestVideoFrameCallback(update);
  };
  video.requestVideoFrameCallback(update);
 }else video.addEventListener('timeupdate',()=>sync(video.currentTime));
 video.src=T.file;
}
})();
