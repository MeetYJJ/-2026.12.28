'use strict';
(()=>{
 const $=id=>document.getElementById(id), pack=window.RECOVERY;
 const q=new URLSearchParams(location.search);
 const labels={success:'抵达',budget:'帧耗尽',no_endpoint:'无端点',path_budget:'局部失败',contact:'接触',uncertified:'未证',feed_cap:'支座到限'};
 const mood=r=>r.success||r.s?'pass':r.risk||['contact','uncertified'].includes(r.outcome)?'danger':'ended';
 const human=k=>labels[k]||k;
 const num=(v,n=2)=>Number(v).toFixed(n).replace(/^-0\.00$/,'0.00');
 const opt=(v,t)=>new Option(t,v),obj=(keys,arr)=>Object.fromEntries(keys.map((k,i)=>[k,arr[i]]));
 const node=(type,text,cls)=>{let a=document.createElement(type);if(text!==undefined)a.textContent=text;if(cls)a.className=cls;return a;};
 const svg=(type,attrs,txt=null)=>{
   const e=document.createElementNS('http://www.w3.org/2000/svg',type);
   for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
   if(txt!==null)e.textContent=txt;
   return e;
 };
 const svgPair=(r,t)=>'viewer/branches/pair.html?scene='+r+'&left=R2&right=Alt&tick='+t+'&view=tip';
 const rawPair=(c,t)=>'viewer/pair.html?scene=err_'+c.key+'&left=R2&right=TBSc&tick='+t+'&view=tip';
 const fill=(dest,pairs)=>dest.replaceChildren(...pairs.map(([title,val])=>{
   const d=node('div');d.append(node('dt',title),node('dd',val));return d;
 }));
 let state,frame,rows,selected,matchKey,mask=0,physical=0;
 const unpack=(d)=>d.rows.map(v=>obj(pack.fields,v));
 const records=pack.cases;
 const meetMap=new Map();
 const meetings=[];
 records.forEach((c,i)=>{
    $('trial').add(opt(i,c.key+' · '+human(c.original)+' · '+c.fixed+'/'+c.decisions.length+' 拍可恢复'));
    for(const d of c.decisions){
     const links=d.rows.filter(r=>r[r.length-1]>=0);
     for(const row of links){
       const r=obj(pack.fields,row);
       meetMap.set(r.link,{i,t:d.t,slot:r.slot});
       meetings.push([r.link,c.key+' · 第 '+d.t+' 拍改为 '+r.slot+' · 第 '+r.join+' 拍再会'+(r.success?' · 抵达':'')]);
     }
    }
 });
 const memory=Object.keys(pack.memory).length>0;
 if(memory)meetings.forEach(([k,t])=>$('meet').add(opt(k,t)));
 else $('memory').hidden=true;
 const statusLink=()=>{
   const p=new URLSearchParams({case:state.key,tick:frame.t});
   if(selected)p.set('slot',selected.slot);
   if(matchKey){p.set('mix',mask);p.set('physical',physical);p.set('meet',matchKey);}
   const path='?'+p;
   try{history.replaceState(null,'',path);}catch{location.assign(path);}
   $('bookmark').textContent='已定位到本拍';
 };
 function resetLink(){$('bookmark').textContent='定位链接';}
 function init(i,t,slot){
   state=records[i];$('trial').value=String(i);
   $('time').replaceChildren(...state.decisions.map(d=>opt(d.t,'第 '+d.t+' 拍')));
   $('message').textContent='原轨迹'+human(state.original)+'，共 '+state.decisions.length+' 个决策拍。其中 '+state.fixed+' 拍有成功替代。';
   $('axis').replaceChildren(...state.decisions.map(d=>{
      const v=d.n>0?d.ok/d.n:0;
      const b=node('button');
      let color=d.n?'#dce5e6':'#f1eadd';
      if(v>0){color='hsl(169,44%,'+(87-64*v)+'%)';if(v>.5)b.style.color='white';}
      b.style.setProperty('--f',color);
      b.title='第 '+d.t+' 拍，纵坐标 '+num(d.y)+' mm，'+d.n+' 个替代中有 '+d.ok+' 个抵达';
      b.append(node('b',d.t),node('small',d.n?d.ok+'/'+d.n:'—'));
      b.onclick=()=>go(d.t);
      return b;
   }));
   go(Number.isInteger(t)&&state.decisions[t]?t:state.last,slot);
 }
 function go(t,slot){
   frame=state.decisions[t];rows=unpack(frame);
   $('time').value=String(t);$('raw').href=frame.file;
   $('current').textContent='第 '+t+' 拍　臂尖 Y = '+num(frame.y)+' mm';
   $('show').value='';$('sort').value='rank';
   Array.from($('axis').children).forEach((e,i)=>e.setAttribute('aria-current',String(i===t)));
   const k=$('axis').children[t];
   if(k.offsetLeft+k.offsetWidth>$('axis').scrollLeft+$('axis').offsetWidth||k.offsetLeft<$('axis').scrollLeft)
       $('axis').scrollLeft=k.offsetLeft-$('axis').offsetWidth/2;
   const x=rows.find(r=>r.slot===slot)||rows.find(r=>r.success&&r.link)||rows.find(r=>r.selected)||rows[0];
   choose(x);
 }
 function draw(group,ds){
   const here=group.filter(r=>r.ds===ds);
   const w=node('div',undefined,'mapbox');
   w.append(node('b',ds===0?'零送进':ds+' mm'));
   const root=svg('svg',{viewBox:'0 0 202 217',role:'group','aria-label':ds+' 毫米送进的可选方向'});
   const center=101,scale=95;
   const line=(x1,y1,x2,y2)=>root.append(svg('line',{x1,y1,x2,y2,stroke:'#bdcfce','stroke-width':1}));
   for(const rad of [.32,.51,.78])root.append(svg('circle',{cx:center,cy:center,r:scale*rad,fill:'none',stroke:'#ccdbd9','stroke-width':1}));
   line(10,101,192,101);line(101,10,101,192);
   root.append(svg('text',{x:186,y:96},'X'),svg('text',{x:106,y:17},'Z'));
   const rank=r=>r.slot===selected?.slot?2:r.selected?1:0;
   for(const r of here.sort((a,b)=>rank(a)-rank(b))){
     const x=center+r.dx*scale,y=center-r.dz*scale;
     const focus=r.slot===selected?.slot;
     const g=svg('g',{transform:'translate('+x+','+y+')','role':'button','aria-pressed':String(focus),tabindex:0,'aria-label':'槽 '+r.slot+'，'+human(r.status)});
     g.append(svg('title',{},'槽 '+r.slot+' · 第 '+(r.rank+1)+' 名　'+human(r.status)+'　下帧 +'+r.next_gain+' 格'));
     if(focus)g.append(svg('circle',{r:10,fill:'none',stroke:'#0d3349','stroke-width':1.5}));
     if(r.selected)g.append(svg('circle',{r:7.25,fill:'white',stroke:'#c36b1c','stroke-width':2}));
     g.append(svg('circle',{r:5.5,fill:r.success?'#008270':r.risk?'#be483a':'#9badbd',stroke:'#fff','stroke-width':1.15}));
     g.onclick=()=>choose(r,true);
     g.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();choose(r,true);}};
     root.append(g);
   }
   root.append(svg('text',{x:101,y:210,'text-anchor':'middle'},here.filter(r=>r.success).length+' / '+here.length+' 抵达'));
   w.append(root);return w;
 }
 function selectRows(){
   const mode=$('show').value,k=$('sort').value;
   const x=rows.filter(r=>!mode||(mode==='pass'&&r.success)||(mode==='risk'&&r.risk)||(mode==='join'&&r.join>=0)||(mode==='play'&&r.link));
   const sign=['rank','slot'].includes(k)?1:-1;
   x.sort((a,b)=>sign*(a[k]-b[k])||a.rank-b.rank);
   $('listTitle').textContent='显示 '+x.length+' / '+rows.length+' 个候选　·　'+frame.ok+' 个可恢复';
   const body=$('outcomes');
   body.replaceChildren(...x.map(r=>{
     const tr=node('tr');tr.dataset.slot=r.slot;
     if(selected&&selected.slot===r.slot)tr.className='focus';
     const tb=node('button',r.slot+(r.selected?' · 原':''));tb.title='选择槽 '+r.slot;
     const td=node('td');td.append(tb);tr.append(node('td',r.rank+1),td);
     for(let value of [num(r.score,3),num(r.ds,1),num(r.gap),r.next_gain,r.net_gain,num(r.y)])tr.append(node('td',value));
     const tail=node('td');tail.append(node('span',human(r.status),'tag '+mood(r)));tr.append(tail);
     const link=node('td');
     if(r.link&&pack.ready){
        const href=node('a',r.join>=0?'再会 ↗':'替换 ↗');href.href=svgPair(r.link,frame.t);link.append(href);
     }else link.textContent=r.selected?'原轨迹':'—';
     tr.append(link);
     tr.onclick=e=>{if(!e.target.closest('a'))choose(r,false,true);};
     return tr;
   }));
   if(!x.length){
      const empty=node('td',rows.length?'当前条件没有匹配项。':'无合规端点。');
      empty.colSpan=10;const tr=node('tr');tr.append(empty);body.append(tr);
   }
 }
 function choose(r,graph=false,byTable=false){
   resetLink();selected=r;
   $('slotLabel').textContent=r?'槽 '+r.slot+(r.selected?'　原选择':'　替代')+' · 第 '+(r.rank+1)+' 名':'本拍无可选槽位';
   $('out').textContent=r?human(r.status):'无端点';
   $('out').className=r?mood(r):'ended';
   if(r)fill($('record'),[
     ['原评分',num(r.score,3)],['申请送进',num(r.ds,1)+' mm'],['下帧新增',r.next_gain+' 格'],['此后总新增',r.net_gain+' 格'],
     ['末坐标 Y',num(r.y)+' mm'],['总帧数',r.frames+' / 26']
   ]);else fill($('record'),[['已测端点库','空'],['本拍序号',frame.t],['最后可挽回',state.last+' 拍']]);
   $('maps').replaceChildren(...[22,11,0].map(ds=>draw(rows,ds)));
   const control=!r||r.selected,has=Boolean(r?.link)&&pack.ready;
   $('playBranch').hidden=!(control||has);
   $('playBranch').href=has?svgPair(r.link,frame.t):rawPair(state,frame.t);
   $('playBranch').textContent=has?'并排回放 ↗':'原轨迹与触须法 ↗';
   const meet=Boolean(memory&&r&&r.join>=0);
   $('memoryLink').hidden=!meet;
   if(meet)setMeeting(r.link);
   $('regen').value=control?'./research.sh trace confirm test '+state.key.slice(0,-3)+' '+Number(state.key.slice(-2))+' R2':
       './research.sh branch '+state.key+' '+frame.t+' '+r.slot;
   if(graph)$('show').value='';
   const scroll=$('outcomes').parentElement.parentElement;
   const start=scroll.scrollTop;
   selectRows();
   scroll.scrollTop=byTable?start:0;
   const h=$('outcomes').querySelector('.focus');
   if(h&&(graph||!byTable))scroll.scrollTop=Math.max(0,h.offsetTop-scroll.clientHeight*.42);
 }
 function setMeeting(k){
    if(!k||!pack.memory[k])return;
    $('meet').value=k;matchKey=k;
    const d=pack.memory[k],v=meetMap.get(k);
    const a=records[v.i];
    $('samePair').href=svgPair(k,d.j);
    $('joins').textContent='原轨迹 '+a.key+'，第 '+v.t+' 拍改为槽 '+v.slot+'，第 '+d.j+' 拍再会。最大角分量差 '+d.dq.toExponential(2)+' rad，送进差 '+num(d.ds,6)+' mm。';
    evaluate();
 }
 function evaluate(){
   if(!matchKey)return;
   resetLink();
   const m=pack.memory[matchKey],source=m.table.slice(16*physical,16*(physical+1)).map(r=>obj(pack.labels,r)),z=source[mask];
   $('position').value=String(physical);
   $('switches').replaceChildren(...['M 已测点云和体素图','V 已访问的相机位姿','T 送进时臂尖轨迹','U 上次送进方向'].map((s,i)=>{
      const line=node('div',undefined,'mixrow'),name=node('span');
      name.append(node('strong',s[0]),document.createTextNode(s.slice(2)));line.append(name);
      const b=1<<(3-i),buttons=node('div',undefined,'stepbuttons');
      for(const [j,u] of ['A','B'].entries()){
         const bt=node('button',u);bt.setAttribute('aria-label',s+' 选 '+u);bt.setAttribute('aria-pressed',String(Boolean(mask&b)===Boolean(j)));
         bt.onclick=()=>{mask=j?(mask|b):(mask&~b);evaluate();};buttons.append(bt);
      }
      line.append(buttons);return line;
   }));
   $('bits').replaceChildren(...source.map((r,i)=>{
      const g=node('button',undefined,mood(r));
      const tag=i.toString(2).padStart(4,'0').replaceAll('0','A').replaceAll('1','B');
      g.setAttribute('aria-pressed',String(i===mask));
      g.title=tag+'　槽 '+(r.chosen<0?'—':r.chosen)+'　Y = '+num(r.next_y)+' mm';
      g.append(node('b',tag),node('span',human(r.outcome)));
      g.onclick=()=>{mask=i;evaluate();};return g;
   }));
   $('ending').className=mood(z);$('ending').textContent=human(z.outcome);
   fill($('conclusion'),[['下一槽号',z.chosen>=0?z.chosen:'无'],['中间连接点',z.bridges>=0?z.bridges:'—'],['当前测点',z.points],['已见 ROI 格',z.seen],['重复拒绝',z.repeat],['末坐标 Y',num(z.next_y)+' mm']]);
 }
 $('trial').onchange=()=>init(Number($('trial').value));
 $('time').onchange=()=>go(Number($('time').value));
 $('toLast').onclick=()=>go(state.last);
 $('prev').onclick=()=>init((records.indexOf(state)+records.length-1)%records.length);
 $('next').onclick=()=>init((records.indexOf(state)+1)%records.length);
 $('sort').onchange=$('show').onchange=selectRows;
 $('regen').onclick=()=>$('regen').select();
 $('bookmark').onclick=statusLink;
 $('allA').onclick=()=>{mask=0;evaluate();};
 $('allB').onclick=()=>{mask=15;evaluate();};
 $('meet').onchange=()=>{const k=$('meet').value,v=meetMap.get(k);init(v.i,v.t,v.slot);};
 $('position').onchange=()=>{physical=Number($('position').value);evaluate();};
 const number=(k,d)=>q.has(k)&&/^\d+$/.test(q.get(k))?Number(q.get(k)):d;
 mask=Math.min(number('mix',0),15);physical=Math.min(number('physical',0),1);
 const initial=records.findIndex(c=>c.key===(q.get('case')||'duct_520071_12'));
 const demo=!q.has('case');
 init(Math.max(0,initial),number('tick',demo?10:undefined),number('slot',demo?111:undefined));
 if(memory)setMeeting(pack.memory[q.get('meet')]?q.get('meet'):matchKey||meetings[0][0]);
 document.body.dataset.ready='1';
})();
