#!/usr/bin/python3
"""The two co-located FOV01 failures in the independent arc verifier."""
import math,sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/p) for p in ('curve','scripts','audit')]
from base import *
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import minimize_scalar
from prove_arcs import trial
import math
os.chdir(root)
OUT=Path('analysis/arc_refined/regression')
C='audit/accurate/guard'
def independent(q,tgt):
    P=np.array([0.,q['feed']-470.,0.])
    Q=np.array(q['q']).reshape((5,2))
    R=np.eye(3)
    for z,x in Q[:3]:
        w=np.array([x,0,z])
        half=Rotation.from_rotvec(w*.5)
        P=P+88*np.sinc(np.linalg.norm(w)/(2*np.pi))*R@half.apply([0.,1.,0.])
        R=R@Rotation.from_rotvec(w).apply(np.eye(3)).T
    z,x=Q[3];w=np.array([x,0,z])
    def distance(t):
        t=np.atleast_1d(t)
        d=88*t*np.sinc(t*np.linalg.norm(w)/(2*np.pi))
        X=Rotation.from_rotvec(.5*t[:,None]*w).apply([0.,1.,0.])
        Y=P+(X*d[:,None])@R.T
        T=(Y-tgt['c'])@np.asarray(tgt['r']).T
        return np.linalg.norm(np.maximum(0.,np.abs(T)-tgt['h']),axis=1)-30.
    axis=np.linspace(.375,.5,200001)
    g=distance(axis)
    where=np.flatnonzero((g[:-2]>g[1:-1])&(g[1:-1]<g[2:]))+1
    candidates=[0,len(axis)-1,*where]
    points=[]
    for j in candidates:
        sol=minimize_scalar(lambda t:float(distance(t)[0]),bounds=(axis[max(0,j-5)],axis[min(len(axis)-1,j+5)]),method='bounded',options=dict(xatol=1.e-13))
        points.append((min(float(g[j]),float(sol.fun)),float(sol.x) if sol.fun<g[j] else float(axis[j])))
    best,at=min(points)
    save_csv(OUT/'distance.csv', (dict(t=t,distance=d) for t,d in zip(axis[::50],g[::50])))
    save_csv(OUT/'minima.csv',(dict(estimate=v,theta=s) for v,s in sorted(points)))
    return best,at
def main():
    ident='port_2100142';i=3;name='curve_fov'
    world=family(name,ident)['scenes'][i]
    out=[]
    with Pipe(C) as verify,Pipe('audit/proximity/measure') as check:
        for tag in ['W40__Drop','W40__R2']:
            file=path(name,name,ident,tag)
            o=read(file)[i];x=o['steps'][-1]
            event=x['execution'][-1];a=x['state'] if len(x['execution'])==1 else x['execution'][-2]['command']
            b=event['command'];t=event['until_t']
            item={k:(np.array(a[k])+t*(np.array(b[k])-np.array(a[k]))).tolist() for k in ('q','feed')}
            obj=world['geom'][event['obj']]
            assert event['link']==3 and event['obj']==15
            numeric,at=independent(item,obj)
            z=check(dict(geom=[obj],items=[item],tol=1.e-7))[0]
            assert z['lb']<=numeric<=z['ub'] and numeric<0.
            r=verify(dict(geom=world['geom'],items=[trial(o)]))[0]
            assert r['contact']==1 and r['old_missed'] and r['contact_high']<0.
            assert r['contact_low']<=numeric<=r['contact_high']
            out.append(dict(batch=name,id=ident,idx=i,tag=tag,source=str(file),digest=digest(file),at=at,numeric=numeric,
                 lower=z['lb'],upper=z['ub'],**r))
            print(stamp(),tag,r['old_distance'],numeric,r['contact_low'],r['contact_high'],flush=True)
    save_csv(OUT/'regression.csv',out)
    print('PASS',stamp(),len(out),'missed original minima, both contacts independently verified')
if __name__=='__main__':main()

