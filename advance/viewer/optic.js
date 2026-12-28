/* Independent browser-side reconstruction of the fixed optical protocol.
   This module has no planner or score search. Geometry arrives after a fixed
   decision has been selected for offline inspection. No missing return is free. */
'use strict';
(function(root) {
const I=[[1,0,0],[0,1,0],[0,0,1]],N=12500;
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,s)=>[s*a[0],s*a[1],s*a[2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const unit=x=>mul(x,1/Math.sqrt(dot(x,x)));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const rotate=(R,x)=>add(mul(R[0],x[0]),add(mul(R[1],x[1]),mul(R[2],x[2])));
const px=[];
for(let j=0;j<48;j++) for(let i=0;i<64;i++)
  px.push(unit([1.1*((i+.5)/32-1),1,.825*(1-(j+.5)/24)]));
function shape(q,feed,curve) {
 let R=I,p=[0,-470+feed,0],path=[p],knots=[p];
 for(let j=0;j<5;j++) {
  const a=q[2*j],b=q[2*j+1];
  let rot;
  if(curve){
   const t=Math.hypot(a,b),d=t?[-a/t,0,b/t]:I[0],f=I[1],c=Math.cos(t),s=Math.sin(t);
   rot=I.map(v=>add(v,add(mul(d,(c-1)*dot(d,v)+s*v[1]),mul(f,(c-1)*v[1]-s*dot(d,v)))));
   for(let k=1;k<=12;k++){
    const u=k/12;
    const dr=t<1e-12?mul(f,88*u):mul(add(mul(f,Math.sin(u*t)),mul(d,2*Math.sin(u*t/2)**2)),88/t);
    path.push(add(p,rotate(R,dr)));
   }
   p=path[path.length-1];
  }else{
   const x=Math.cos(a),y=Math.sin(a),z=Math.cos(b),w=Math.sin(b);
   rot=[[x,y,0],[-y*z,x*z,w],[y*w,-x*w,z]];
  }
  R=rot.map(v=>rotate(R,v));
  if(!curve){p=add(p,mul(R[1],88));path.push(p);}
  knots.push(p);
 }
 return {knots,path,cam:{p:add(p,mul(R[1],30)),f:R[1],up:R[2]}};
}
// Coordinates in the orthonormal basis of a rectangular block.
function block(p,o) {
 const offset=sub(p,o.c),b=o.r.map(v=>dot(v,offset));
 const lo=[],hi=[];
 for(let i=0;i<3;i++){lo.push(-o.h[i]-b[i]);hi.push(o.h[i]-b[i]);}
 return {basis:o.r,lo,hi};
}
function face(g,d,cap){
 let s=0,e=cap;
 for(let k=0;k<3;k++){
  const v=dot(g.basis[k],d),l=g.lo[k],u=g.hi[k];
  if(Math.abs(v)<1e-14){if(l>0||u<0)return cap;continue;}
  if(v>0){s=Math.max(s,l/v);e=Math.min(e,u/v);}
  else{s=Math.max(s,u/v);e=Math.min(e,l/v);}
  if(s>e)return cap;
 }
 return s;
}
function round(p,a,b,r){
 const u=sub(b,a),n=Math.sqrt(dot(u,u)),axis=n?mul(u,1/n):I[1],v=sub(p,a),h=dot(axis,v);
 const w=sub(p,b),rad=sub(v,mul(axis,h));
 return {v,w,n,axis,h,r2:r*r,rad,rs:dot(rad,rad)-r*r,first:dot(v,v)-r*r,last:dot(w,w)-r*r};
}
function pill(z,d,t){
 const k=dot(z.axis,d),r=1-k*k,c=dot(z.rad,d);
 if(z.n&&r>1e-14){
  const b=c*c-r*z.rs;
  if(b>=0){
   const y=(-c-Math.sqrt(b))/r;
   if(y>=0&&y<t&&z.h+y*k>=0&&z.h+y*k<=z.n)t=y;
  }
 }
 let off=dot(z.v,d),disc=off*off-z.first;
 if(z.first<=0)return 0;
 if(disc>=0&&off<0)t=Math.min(t,-off-Math.sqrt(disc));
 off=dot(z.w,d);disc=off*off-z.last;
 if(z.last<=0)return 0;
 if(disc>=0&&off<0)t=Math.min(t,-off-Math.sqrt(disc));
 return t;
}
// The 8 mm cells have centres inside [-100,100) x [260,420) x [-100,100).
// Their union starts 4 mm before the first centre. x changes fastest.
const low=[-104,256,-104],high=[96,416,96],sizes=[25,20,25],stride=[1,25,500];
function center(k){return [-100+8*(k%25),260+8*(Math.floor(k/25)%20),-100+8*Math.floor(k/500)];}
function walk(p,d,t,cells,old){
 let l=0,h=t;
 for(let k=0;k<3;k++){
  const v=d[k];if(Math.abs(v)<1e-14){if(p[k]<low[k]||p[k]>=high[k])return 0;continue;}
  const a=(low[k]-p[k])/v,b=(high[k]-p[k])/v;
  if(v>0){l=Math.max(l,a);h=Math.min(h,b);}else{l=Math.max(l,b);h=Math.min(h,a);}
  if(l>h+2e-7)return 0;
 }
 const reach=t+1e-7;
 let mark=0;
 const ix=Math.floor((p[0]+d[0]*reach-low[0])/8),iy=Math.floor((p[1]+d[1]*reach-low[1])/8),iz=Math.floor((p[2]+d[2]*reach-low[2])/8);
 if(ix>=0&&iy>=0&&iz>=0&&ix<25&&iy<20&&iz<25){
  const k=ix+25*iy+500*iz;
  cells[k]=2;mark=old[k]?1:2;
 }
 if(l+1e-9>=h)return mark;
 const pos=[0,0,0],step=[0,0,0],dt=[0,0,0],next=[0,0,0];let key=0;
 for(let k=0;k<3;k++){
  const v=d[k],start=Math.floor((p[k]+(l+1e-9)*v-low[k])/8);
  if(start<0||start>=sizes[k])return mark;
  pos[k]=start;key+=start*stride[k];
  step[k]=v>0?1:-1;
  if(Math.abs(v)<1e-14)next[k]=dt[k]=Infinity;
  else {
    next[k]=(low[k]+8*(start+(v>0?1:0))-p[k])/v;
    dt[k]=Math.abs(8/v);
  }
 }
 while(l<h-1e-9){
  const z=Math.min(h,next[0],next[1],next[2]);
  if(z>l+1e-10){if(!cells[key])cells[key]=1;mark=old[key]?Math.max(1,mark):2;}
  if(z>=h-1e-9)return mark;
  for(let k=0;k<3;k++)if(next[k]<=z+1e-10){
   pos[k]+=step[k];if(pos[k]<0||pos[k]>=sizes[k])return mark;
   key+=step[k]*stride[k];next[k]+=dt[k];
  }
  l=z;
 }
 return mark;
}
function sense(frame,geom,known) {
 const {p,f,up}=frame.cam,axes=[cross(f,up),f,up];
 const boxes=[],bars=[],mask=[];
 for(const o of geom){
  if(o.radius>0)bars.push(round(p,o.c,o.h,o.radius));
  else boxes.push(block(p,o));
 }
 for(let j=0;j<4;j++){
  const a=frame.knots[j],b=frame.knots[j+1];
  if(Math.max(dot(sub(a,p),f),dot(sub(b,p),f))+30>0)mask.push(round(p,a,b,30));
 }
 const cells=new Uint8Array(N),range=new Float64Array(px.length),image=new Uint8Array(px.length);
 let valid=0,visible=0,gain=0;
 for(let i=0;i<px.length;i++){
  const d=rotate(axes,px[i]);let t=601;
  for(let j=0;j<boxes.length;j++)t=face(boxes[j],d,t);
  for(let j=0;j<bars.length;j++)t=pill(bars[j],d,t);
  if(!(t>0&&t<=600))continue;
  for(let j=0;j<mask.length;j++)if(pill(mask[j],d,t+1)<=t){t=0;break;}
  if(t<=0)continue;
  range[i]=t;valid++;
  image[i]=walk(p,d,t,cells,known);
 }
 for(let k=0;k<N;k++)if(cells[k]){visible++;if(!known[k])gain++;}
 return {cells,range,image,valid,visible,gain,frame};
}
function restore(d){
 const known=new Uint8Array(N),history=[];let n=0;
 for(const h of d.history){
  const frame=shape(h.q,h.feed,d.pcc);frame.cam=h.cam;
  const v=sense(frame,d.geom,known);
  n+=v.gain;
  for(let j=0;j<N;j++)if(v.cells[j])known[j]=Math.max(known[j],v.cells[j]);
  v.total=n;v.expected=h.seen;history.push(v);
 }
 return {known,n,history,match:n===d.seen&&history.every(v=>v.expected==null||v.expected===v.total)};
}
function after(raw,d,prefix,method,i){
 if(i<0)return null;
 const a=raw.methods[method].data[i];
 if(!a)return null;
 const x=shape(a[19],raw.state.feed+a[5],d.pcc);
 const c=d.methods[method]?.[i]||a.slice(20,23);
 const err=Math.max(...[x.cam.p,x.cam.f,x.cam.up].map((u,j)=>Math.hypot(...sub(u,c[j]))));
 x.cam={p:c[0],f:c[1],up:c[2]};
 if(a[12]!=='arrived')return {blocked:a[12],frame:x,err,match:true};
 const v=sense(x,d.geom,prefix.known);
 v.err=err;v.expected=a[13];v.truth=a[14];v.match=v.gain===v.expected&&v.visible===v.truth;
 return v;
}
root.Optic={shape,sense,restore,after,walk,center,add,sub,dot,mul,cross,unit,px,rotate};
})(typeof module==='object'?module.exports:window);

