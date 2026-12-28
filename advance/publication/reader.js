"use strict";
const $ = id=>document.getElementById(id);
const {store,root}=JSON.parse($('payload').textContent);
const filter=[...document.querySelectorAll('button[data-t]')];
const clean=s=>String(s).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const a=(url,name)=>'<a href="'+clean(url)+'">'+clean(name)+'</a>';
const norm=x=>String(x).normalize('NFKC').toLowerCase().replace(/\s+/g,'');
const qparams=new URLSearchParams(location.search);
const startingSlug=store.some(b=>b.slug==='short')?'short':'full';
let book,pg,which=['fig','eq','tab'].includes(qparams.get('type'))?qparams.get('type'):'text';
$('q').value=qparams.get('q')||'';
for(const volume of store){
  for(const p of volume.pages){
    p.terms=norm([p.text,p.source,...p.headings,...p.items.map(i=>i.files.concat([i.key]).join(' '))].join(' '));
  }
}
const idOf=n=>book.slug+'-'+n;
function parseAnchor(){
  let [slug,no,...extra]=location.hash.slice(1).split('-');
  book=store.find(x=>x.slug===slug)||store.find(x=>x.slug===startingSlug);
  no=Number(no);
  pg=book.pages[Number.isInteger(no)&&no>=1&&no<=book.pages.length?no-1:0];
  const pick=pg.items.find(x=>x.key===extra.join('-'));
  return pick&&pick.id;
}
function toc(center){
  let blocks=[],need=$('q').value.trim().split(/\s+/).filter(Boolean).map(norm);
  const match=v=>need.every(x=>v.includes(x)), exact=location.hash.slice(1), current=idOf(pg.n);
  filter.forEach(b=>b.setAttribute('aria-pressed',b.dataset.t===which?'true':'false'));
  for(let page of book.pages){
    const anchor=idOf(page.n);
    const add=(dest,prefix,title,extra='')=>{
      const mark=(dest===exact||anchor===current&&dest===anchor)?' aria-current="page"':'';
      blocks.push('<a class="record" href="#'+dest+'"'+mark+'><small>'+clean(prefix)+'</small><span>'+
        clean(title)+(extra?'<em>'+clean(extra)+'</em>':'')+'</span></a>');
    };
    if(which==='text'){
      if(!match(page.terms))continue;
      const parts=page.headings.filter(h=>/^4\.\d+\D/.test(h));
      const heading=page.headings[page.headings.length-1];
      let sub='';
      if(need.length){
        const line=page.text.split('\n').find(s=>s&&!s.startsWith('<!--')&&need.some(x=>norm(s).includes(x)));
        if(line){
          const i=Math.max(0,line.toLowerCase().indexOf(need[0])-14);
          sub=(i?'…':'')+line.slice(i,i+70);
        }else{
          const hit=page.items.flatMap(i=>i.files).find(f=>need.some(x=>norm(f).includes(x)));
          sub=hit||page.source;
        }
      }
      add(anchor,page.n,heading,sub);
    }else for(const rec of page.items){
      if(rec.kind!==which||!match(norm([rec.name,rec.text,rec.key,...rec.files,...page.headings].join(' '))))continue;
      add(rec.id,page.n,rec.name+'　'+(rec.kind==='eq'?page.title:rec.text),rec.kind==='eq'?rec.text:'');
    }
  }
  $('hits').textContent=blocks.length+(which==='text'?' 页':' 项');
  $('toc').innerHTML=blocks.join('')||'<div class="none">未找到匹配项。可切换文档或减少检索词。</div>';
  let active=$('toc').querySelector('[aria-current]');
  if(center&&active)$('toc').scrollTop=active.offsetTop-0.34*$('toc').clientHeight;
  else if(!center)$('toc').scrollTop=0;
}
function draw(){
  const oldbook=book, el=parseAnchor(), num=pg.n;
  if(book!==oldbook){
    $('books').innerHTML=store.map(v=>'<a class="book '+(v===book?'on':'')+'" href="#'+v.slug+'-1">'+
     v.label+'<span>'+v.pages.length+' 页</span></a>').join('');
  }
  const link=book.name;
  $('views').innerHTML=(book.pdf?a(link+'.pdf#page='+num,'PDF 本页'):'')+
       (book.doc?a(link+'.docx','Word'):'')+a(link+'.md','原文');
  $('meta').textContent=book.label+'　/　第 '+num+' 页　/　'+pg.headings[0];
  $('total').textContent=' / '+book.pages.length;$('no').value=num;
  $('prev').disabled=num<=1;$('next').disabled=num>=book.pages.length;
  $('page').innerHTML=pg.body;
  $('refs').innerHTML='<p>本页稿源　'+a(root+pg.source,pg.source)+'</p><p><code>'+clean(pg.sha)+'</code></p>'+
  (pg.items.length?'<div>'+pg.items.map(i=>a('#'+i.id,i.name)).join('')+'</div>':'');
  $('follow').innerHTML=(num>1?a('#'+idOf(num-1),'← 上一页'):'<span></span>')+
    (num<book.pages.length?a('#'+idOf(num+1),'下一页 →'):'');
  document.title=pg.title+' · '+book.label+' · 蛇形臂主动视觉';
  toc(true);
  $('main').scrollTop=0;
  if(el){
    const s=$(el);
    s.scrollIntoView({block:'start'});
    if(qparams.has('proof'))s.querySelector('details').open=true;
  }else if(matchMedia('(max-width: 780px)').matches && location.hash)$('main').scrollIntoView();
}
function jump(to){
  if(Number.isInteger(to)&&to>=1&&to<=book.pages.length){
    if(location.hash==='#'+idOf(to))draw();
    else location.hash=idOf(to);
  }else $('no').value=pg.n;
}
$('prev').onclick=()=>jump(pg.n-1);$('next').onclick=()=>jump(pg.n+1);
$('jump').onsubmit=ev=>{ev.preventDefault();jump(Number($('no').value));$('no').blur();};
$('no').onfocus=()=>{ $('no').select(); };
$('q').oninput=()=>toc(false);
$('now').onclick=()=>{$('q').value='';which='text';toc(true);};
filter.forEach(b=>b.onclick=()=>{which=b.dataset.t;toc(false);});
document.onkeydown=e=>{
  if(e.altKey||e.metaKey||e.ctrlKey||e.target.tagName==='INPUT')return;
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();jump(pg.n+(e.key==='ArrowLeft'?-1:1));}
  if(e.key==='/'){e.preventDefault();$('q').focus();}
};
window.addEventListener('hashchange',draw);
draw();

