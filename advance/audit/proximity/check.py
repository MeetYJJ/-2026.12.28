#!/usr/bin/python3
"""Independent extrema search and controls on pre-existing debug scenes."""
import sys,os
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/s) for s in ('curve','scripts','audit')]
from base import *
from check_fit import untime
from scipy.spatial.transform import Rotation
from scipy.optimize import minimize_scalar
import numpy as np
binaries=Path('review/proximity-build')
def approx(state,o):
    side=np.asarray(o['h']);a=np.asarray(o['c']);B=np.asarray(o['r']);radius=o['radius']
    direction=side-a
    def gap(X):
        v=X-a
        if radius:
            if direction@direction>1.e-16:
                v=v-np.clip(v@direction/(direction@direction),0,1)[...,None]*direction
        else:v=np.maximum(0.,np.abs(v@B.T)-side)
        return np.linalg.norm(v,axis=-1)-30-radius
    current=np.array([0.,state['feed']-470.,0.]);R=np.eye(3);best=1.e100
    for a0,b0 in np.reshape(state['q'],(5,2)):
        w=np.array([b0,0.,a0]);theta=np.linalg.norm(w)
        def x(t):
            t=np.asarray(t)
            return current+88*((t*np.sinc(theta*t/np.pi))[...,None]*R[:,1]+
                 (.5*t*t*np.sinc(theta*t/(2*np.pi))**2)[...,None]*(R@np.cross(w,[0,1,0])))
        t=np.linspace(0,1,65);z=gap(x(t));best=min(best,float(z.min()))
        # An interior minimum less than half a grid spacing from either
        # endpoint need not appear as a discrete local minimum.
        inner=1+np.nonzero((z[:-2]>=z[1:-1])&(z[2:]>z[1:-1]))[0]
        for j in np.unique(np.r_[1,inner,len(t)-2]):
            y=minimize_scalar(lambda u:float(gap(x(u))),method='bounded',bounds=(t[j-1],t[j+1]),options={'xatol':1.e-12})
            best=min(best,y.fun)
        current=x(1.);R=R@Rotation.from_rotvec(w).apply(np.eye(3)).T
    return best
def distances():
    rng=np.random.default_rng(1673500)
    rows=[]
    with Pipe(binaries/'measure') as bound:
        for i in range(256):
            a=rng.uniform(-np.pi,np.pi,5)
            angle=rng.uniform(0,25*np.pi/180,5)
            angle[:]=[np.zeros(5),angle,np.full(5,1.e-12),angle,angle,np.full(5,25*np.pi/180),angle,angle][i%8]
            q=np.column_stack((np.cos(a),np.sin(a)))*angle[:,None]
            s=dict(q=q.ravel().tolist(),feed=rng.uniform(0,394))
            c=rng.normal(0,48,3);c[1]+=s['feed']-245+rng.uniform(-200,200)
            r=Rotation.from_rotvec(rng.normal(size=3)).apply(np.eye(3)).T
            radius=float(rng.uniform(.5,8)) if i%3 else 0
            if i%11==3:radius=1.
            side=(c+rng.normal(0,40,3) if i%11!=3 else c) if radius else rng.uniform(.1,35,3)
            o=dict(c=c.tolist(),r=r.tolist(),h=side.tolist(),radius=radius)
            v=bound(dict(items=[s],geom=[o]))[0]
            lo,hi=v['lb'],v['ub']
            z=approx(s,o)
            assert lo<=z+5.e-9 and z<=hi+5.e-9 and hi-lo<.000101,(i,z,lo,hi,s,o)
            vertical=''
            if max(angle)<1.e-10 and radius>0.:
                dv=side-c;idx=[0,2];d=dv[idx]
                u=np.clip(-d@c[idx]/(d@d),0.,1.) if d@d else 0.
                p=c+u*dv
                if s['feed']-470<=p[1]<=s['feed']-30.:
                    vertical=float(np.linalg.norm(p[idx])-30.-radius)
                    assert abs(vertical-z)<1.e-7
            rows.append(dict(i=i,radius=radius,angle=max(angle),opt=z,vertical=vertical,lower=lo,upper=hi,width=hi-lo,depth=v['depth']))
    save_csv('analysis/proximity/check.csv',rows)
    print('PASS',stamp(),len(rows),'bounded comparisons',max(p['width'] for p in rows),'max bracket width',flush=True)
def makepolicy(a,b,t,now,later):
    assert a['method']=='R2' and b['method']=='Area'
    return dict(old=a,next=b,tick=t,now=bool(now),later=bool(later))
def controls():
    methods=read('area/study.json')['methods']
    old,alt=(methods[k].copy() for k in ('R2','Area'))
    opt=old.pop('options');assert alt.pop('options')==opt
    count=0;mixes=0;equal=0;blind=0
    with Pipe('area/controller') as reference, Pipe(binaries/'choose') as probe:
        for i in range(12):
            f,k=('port',930000) if i%2==0 else ('coil',940000)
            w=read('data/curve_smoke/%s_%d.json.gz'%(f,k+i//6))['scenes'][i%6]
            v=[reference(request(w,m,23812+i,**opt)) for m in (old,alt)]
            for j in (0,1):
                a=probe(request(w,makepolicy(old,alt,0,j,j),23812+i,**opt))
                a['method']=v[j]['method']
                assert untime(a)==untime(v[j]);count+=1
            tick=next((t for t,(x,y) in enumerate(zip(v[0]['steps'],v[1]['steps'])) if x.get('execution')!=y.get('execution')),None)
            if tick is None:equal+=1;continue
            for j in (0,1):
                p=makepolicy(old,alt,tick,j,1-j)
                o=probe(request(w,p,23812+i,**opt));validate(o)
                assert untime(o['steps'][:tick])==untime(v[0]['steps'][:tick])
                assert untime(o['steps'][tick])==untime(v[j]['steps'][tick]);mixes+=1
                wb=dict(geom=w['geom']+[dict(c=[2000.,2000.,2000.],r=np.eye(3).tolist(),h=[.2,1.,100.],radius=0.)])
                extra=probe(request(wb,p,23812+i,**opt))
                assert untime(o)==untime(extra);blind+=1
    assert count==24 and mixes>0
    print('PASS',stamp(),count,'ordinary',mixes,'branches',blind,'out-of-sight',equal,'unchanged',flush=True)
if __name__=='__main__':
    os.chdir(root)
    verify_lock('proximity-plan')
    if sys.argv[1]=='distances':distances()
    elif sys.argv[1]=='controls':controls()
    else:raise ValueError(sys.argv[1])
