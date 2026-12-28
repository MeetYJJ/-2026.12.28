#!/usr/bin/env node
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {Mix:M}=require('../dashboard/remix.js');
const index=JSON.parse(fs.readFileSync('dashboard/mix/manifest.json'));
const sha=name=>crypto.createHash('sha256').update(fs.readFileSync(name)).digest('hex');
const assert=(x,hint='component')=>{if(!x)throw Error(hint);};
let info;global.window={openMix:q=>{info=q;}};
let error=0,count=0,extra=0;
for(const s of index){
 assert(sha(s.file)===s.sha);require(path.resolve(s.file));
 assert(info.code===s.key&&info.n===s.n&&info.token===s.token);
 const r=M.boot(info);
 for(let j=-1;j<12;j++){
  const w=M.normalize(info.cells.map((_,i)=>+(i!==j)));
  const p=M.predict(info,w);
  const d=p.delta.slice(0,2).concat(M.bound(info,r,w));const q=s.verify[j+1];
  const err=Math.max(...d.map((x,i)=>Math.abs(x-q[i])));
  error=Math.max(error,err);
  assert(d.length===6&&q.length===6&&err<1e-10,s.key);
  count++;
 }
 for(let u=0;u<=24;u++){
  const t=u/24,a=M.limit(info,t,1),b=M.limit(info,t,-1);
  assert(a.rate<=b.rate+1e-12);
  for(const q of [a,b]){
   assert(q.w.length===12&&q.w.every(v=>v>=-1e-10));
   assert(Math.abs(q.w.reduce((x,y)=>x+y)-1)<1e-10);
   assert(M.predict(info,q.w).shift<=t+1e-10);extra++;
  }
 }
 console.log('PASS',s.key,13,'weight cases');
}
console.log('PASS',new Date().toISOString(),index.length,'pairs',count,'bootstrap comparisons',extra,'extreme weights',error,'max numerical discrepancy');

