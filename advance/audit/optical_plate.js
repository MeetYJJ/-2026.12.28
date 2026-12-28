#!/usr/bin/env node
// A paired, offline optical plate. Use the same sampling code as the reader.
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const O=require('../viewer/optic.js').Optic;
const digest=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const ensure=x=>{if(!x)throw Error('optical cross-check');};
let raw,d;
global.window={openChoices:(id,r)=>{raw=r;},recastInput:(id,v)=>{d=v;},};
const load=f=>require(path.resolve(f));
const dest=process.argv.includes('--release')?'analysis/null_proof':'review/plates';
fs.mkdirSync(dest,{recursive:true});
const cases='viewer/poses/arcs.js';load(cases);
const rows=window.arcIndex.examples;
const hashes=Object.fromEntries(['viewer/optic.js','audit/optical_plate.js',cases].map(f=>[f,digest(f)]));
let table=[],pictures=[];
for(const key of ['arc_fk','arc_no_fk','arc_view','arc_shape']){
  let r=rows.find(x=>x.case===key);
  const a='viewer/poses/'+r.scene+'.js',b='viewer/exposures/'+r.scene+'.js';
  load(a);load(b);hashes[a]=digest(a);hashes[b]=digest(b);
  ensure(d.state===r.scene&&raw.id+'_'+raw.slot===r.scene&&digest(raw.file)===raw.hash);
  hashes[raw.file]=raw.hash;hashes[d.source]=d.source_sha;
  const pr=O.restore(d);ensure(pr.match);
  const p=pr.history[pr.history.length-1];
  const methods=key.startsWith('arc_fk')||key==='arc_no_fk'?['P0','noFK']:['RowEq','NullEq'];
  const both=methods.map(m=>O.after(raw,d,pr,m,raw.methods[m].chosen));
  const z=[0,0,0];let distinct=0,overlap=0;
  for(let i=0;i<pr.known.length;i++){
    if(pr.known[i])continue;
    const u=+!!both[0].cells[i],v=+!!both[1].cells[i];
    if(u+v)distinct++;if(u*v)overlap++;
  }
  const plates=[];
  for(const [j,t] of [p,...both].entries()){
    const k=j?methods[j-1]:'prior';
    const w=raw.methods[k],item=w?w.data[w.chosen]:null;
    const f=item?Object.fromEntries(raw.field.map((q,i)=>[q,item[i]])):{};
    if(j)ensure(t.match&&t.gain===f.gain&&t.visible===f.visible);
    const zones=Array.from(t.image);
    const record={key,scene:r.scene,idx:d.idx,method:k,known:pr.n,request:j?f.order+1:0,ref:j?f.ref+1:0,
      G:f.G,F:f.F,P:f.P,Q:f.Q,S:f.score,err_mm:f.error,err_deg:f.full,opt_mm:f.delta_mm,opt_deg:f.delta_deg,
      returns:t.valid,old_rays:zones.filter(v=>v===1).length,new_rays:zones.filter(v=>v===2).length,
      seen:t.visible,gain:t.gain,union_new:distinct,intersection_new:overlap};
    table.push(record);
    plates.push({info:record,distance:Array.from(t.range),zone:zones});
  }
  ensure(distinct+overlap===both[0].gain+both[1].gain);pictures.push(plates);
}
fs.writeFileSync(dest+'/recast.json',JSON.stringify({hashes,pictures})+'\n');
const fields=Object.keys(table[0]),txt=[fields.join(','),...table.map(r=>fields.map(k=>r[k]).join(','))];
fs.writeFileSync(dest+'/recast.csv',txt.join('\n')+'\n');
console.log('PASS',new Date().toISOString(),pictures.length,'comparisons',table.length,'directly recalculated frames');

