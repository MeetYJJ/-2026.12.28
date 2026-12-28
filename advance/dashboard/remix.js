/* Matched empirical contrasts, by cell, with fixed per-mother resamples. */
'use strict';
(function(root){
function boot(info){
 const raw=atob(info.draws),view=new DataView(Uint8Array.from(raw,c=>c.charCodeAt(0)).buffer);
 if(raw.length!==info.reps*48)throw Error('分片长度异常');
 const z=new Int16Array(view.byteLength/2);
 for(let i=0;i<z.length;i++)z[i]=view.getInt16(i*2,true);
 return z;
}
function normalize(values){
 if(values.length!==12||values.some(q=>q<0||!Number.isFinite(q)))throw Error('权重无效');
 const s=values.reduce((x,y)=>x+y,0);
 if(s===0)return null;
 return values.map(x=>x/s);
}
function bound(data,draw,w){
 const n=data.reps,store=[new Float64Array(n),new Float64Array(n)];
 for(let i=0;i<n;i++){
  let j=i*24,x=0,y=0;
  for(let k=0;k<12;k++){x+=draw[j++]*w[k];y+=draw[j++]*w[k];}
  store[0][i]=x/data.n;store[1][i]=y/data.n;
 }
 for(const a of store)a.sort();
 const pct=(x,q)=>{const t=(n-1)*q,i=Math.floor(t);return x[i]+(x[i+1]-x[i])*(t-i);};
 return [.025,.975].flatMap(q=>store.map(x=>pct(x,q)));
}
function predict(d,w){
 const avg=v=>d.outcomes.map((_,k)=>w.reduce((s,x,i)=>s+x*v[i][k],0));
 const a=avg(d.left),b=avg(d.right),delta=a.map((z,i)=>z-b[i]);
 const contributions=w.map((p,k)=>p*(d.left[k][0]-d.right[k][0]));
 return {a,b,delta,contributions,shift:.5*w.reduce((s,x)=>s+Math.abs(x-1/12),0)};
}
function limit(d,amount,sign=1){
 const v=d.left.map((x,i)=>sign*(x[0]-d.right[i][0]));
 const k=v.map((_,i)=>i).sort((a,b)=>v[a]-v[b]);
 const w=new Array(12).fill(1/12);
 for(let p=11;p>0;p--){
  const m=Math.min(amount,w[k[p]]);
  w[k[p]]-=m;w[k[0]]+=m;amount-=m;
 }
 return {w,rate:predict(d,w).delta[0]};
}
root.Mix={boot,normalize,bound,predict,limit};
})(typeof module==='object'?module.exports:window);

