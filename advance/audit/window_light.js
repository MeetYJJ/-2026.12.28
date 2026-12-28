#!/usr/bin/env node
/* Offline and read-only on all simulation inputs. Launch at advance/. */
'use strict';
const fs=require('node:fs'), crypto=require('node:crypto'), zlib=require('node:zlib'), path=require('node:path');
const {Optic:o}=require('../viewer/optic.js');
const flag=x=>process.argv.includes(x),now=()=>new Date().toISOString();
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const hash=f=>sha(fs.readFileSync(f));
const source=sha(hash(__filename)+hash('viewer/optic.js'));
const mode=flag('--smoke')?'smoke':flag('--all')?'complete':'chosen',run='review/light/'+mode;
fs.mkdirSync(run,{recursive:true});
const assert=(x,s='assertion')=>{if(!x)throw Error(s);};
function load(name,start){
 const a=fs.readFileSync(name,'utf8').trim();
 assert(a.startsWith(start)&&a.endsWith(');'),name);
 return JSON.parse('['+a.slice(start.length,-2)+']');
}
function state(id){
 const ep='viewer/exposures/'+id+'.js',vw='viewer/poses/'+id+'.js',key=sha(source+hash(vw)+hash(ep));
 const target=run+'/'+id+'.json.gz';
 if(fs.existsSync(target)){
   const p=JSON.parse(zlib.gunzipSync(fs.readFileSync(target)).toString('utf8'));
   assert(p.receipt===sha(JSON.stringify(p.output)),target);
   if(p.key===key)return p.output;
 }
 const [name,raw]=load(vw,'window.openChoices('),[other,d]=load(ep,'window.recastInput(');
 assert(name===id&&other===id&&raw.id+'_'+raw.slot===id&&d.state===id&&raw.seen===d.seen,id);
 const q=o.restore(d),cache=new Map(),miss=[],methods={},examples=[];
 const tally={id,history:q.history.length,history_count:q.n,expected_history:raw.seen,mismatch_history:+!q.match,
   options:0,skipped:0,arrived:0,masked:0,read:0,mismatch:0,unique:0,changed:0,
   decided:0,checked:0,wrong:0,miss_visible:0,max_d:0,err:0};
 let minmax=0;
 for(const [k,p] of Object.entries(raw.methods)){
  const score={arrived:0,blocked:0,eligible:p.data.length,novel:0,visible:0,mismatch:0};
  if(p.chosen>=0)tally.decided++;
  tally.options+=p.data.length;
  for(let i=0;i<p.data.length;i++){
   const a=p.data[i],main=i===p.chosen;
   if(mode!=='complete'&&!main){tally.skipped++;continue;}
   if(a[12]!=='arrived'){tally.masked++;score.blocked++;continue;}
   const c=d.methods[k]?.[i]||a.slice(20,23);
   const seq=JSON.stringify(c);
   let u=cache.get(seq);
   if(!u){
    const x=o.after(raw,d,q,k,i);
    u={gain:x.gain,visible:x.visible,valid:x.valid};cache.set(seq,u);
    minmax=Math.max(minmax,x.err);
    tally.unique++;
   }
   score.visible+=u.visible;score.novel+=u.gain;score.arrived++;
   tally.arrived++;tally.read+=u.valid;
   if(main)tally.checked++;
   if(u.visible!==a[14]||u.gain!==a[13]){
    const err={id,k,i,order:a[0],chosen:+main,logged:a[13],found:u.gain,visible:a[14],recast:u.visible};
    miss.push(err);score.mismatch++;tally.mismatch++;
    if(main)tally.wrong++;
    if(u.visible!==a[14])tally.miss_visible++;
    if(u.gain!==a[13])tally.changed++;
    tally.max_d=Math.max(tally.max_d,Math.abs(u.gain-a[13]),Math.abs(u.visible-a[14]));
   }
  }
  if(p.chosen>=0){
   const c=p.data[p.chosen];
   examples.push([k,p.chosen,c[12],c[13],c[14]]);
  }
  methods[k]=score;
 }
 tally.err=minmax;
 // The older hinged viewer stores q rounded to eight decimal places.
 // Its error in p is bounded by 2*(5*30+15*88)*5e-9 mm. Both recasts
 // use unrounded camera poses regardless of the displayed backbone.
 assert(tally.skipped+tally.arrived+tally.masked===tally.options&&tally.err<(d.pcc?1e-7:2e-5),id);
 const output={tally,miss,methods,examples};
 const cachefile={key,output,receipt:sha(JSON.stringify(output))};
 fs.writeFileSync(target+'.part',zlib.gzipSync(JSON.stringify(cachefile)));
 fs.renameSync(target+'.part',target);
 return output;
}
function save(f,rows,fields){
 let body=fields.join(',')+'\n';
 for(const r of rows){body+=fields.map(k=>r[k]).join(',')+'\n';}
 const base=mode==='smoke'?run+'/':flag('--release')?'analysis/null_proof/':run+'/';
 const p=base+'light_'+mode+'_'+f+'.csv';fs.writeFileSync(p+'.part',body);fs.renameSync(p+'.part',p);
}
let ids=fs.readdirSync('viewer/exposures').filter(x=>x.endsWith('.js')).map(x=>x.slice(0,-3)).sort();
if(mode==='smoke')ids=ids.filter(x=>x.includes('000_')||x==='coil_1660049_limit'||x==='port_1650049_middle'||x==='coil_1660017_entry');
else if(!flag('--ready'))assert(ids.length===1280,'Expected both optical exports to be complete');
if(flag('--ready'))assert(!flag('--release')&&ids.length>0);
let stats=[],allmiss=[],cycles=0,ago=Date.now();console.log(now(),mode,'start',ids.length,process.version,source);
for(const id of ids){
 const {tally,miss}=state(id);stats.push(tally);allmiss.push(...miss);cycles+=tally.unique;
 if(!tally.mismatch_history&&miss.length===0){}else console.log(now(),'difference',id,JSON.stringify(tally),JSON.stringify(miss.slice(0,2)));
 if(Date.now()-ago>45000||stats.length%64===0){console.log(now(),stats.length,'/',ids.length,cycles,'endpoint exposures');ago=Date.now();}
}
save('states',stats,Object.keys(stats[0]));
save('delta',allmiss,'id k i order chosen logged found visible recast'.split(' '));
for(const model of ['pcc','rigid']){
 let s=stats.filter(v=>(/^(coil|port)_/.test(v.id))===(model==='pcc'));
 if(!s.length)continue;
 let a={};
 for(const k of Object.keys(s[0]).slice(1)){
  const v=s.map(q=>q[k]);a[k]=['max_d','err'].includes(k)?Math.max(...v):v.reduce((x,y)=>x+y,0);
 }
 console.log(now(),model,JSON.stringify(a));
}
console.log(now(),allmiss.length||stats.some(t=>t.mismatch_history)?'CHECK':'PASS',mode,cycles,'distinct endpoint exposures',stats.length,'histories',allmiss.length,'different candidates');

