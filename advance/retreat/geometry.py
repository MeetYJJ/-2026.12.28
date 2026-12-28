#!/usr/bin/python3
"""Independent pilot verification. No parameters or scenes from development or later."""
from world import *
import numpy as np
from scipy.spatial import cKDTree
from math import pi,sin,cos,tan
import itertools
outbase=Path('analysis/retreat_pilot')
def optical():
    # Recompute the only two inconclusive bins with no other measured loss
    # using analytical poses, a ray nearest search and exhaustive fallback.
    results=list(get_csv(outbase/'rings.csv'))
    assert len(results)==144
    prior=[x for x in results if int(x['minus_unknown'])]
    assert len(prior)==1 and not any(int(x['minus_yes']) for x in results)
    u=prior[0]
    assert (u['number'],u['kind'],u['radius'],u['y'])==('1','sphere','30','28.75')
    poses=[x for x in get_csv(outbase/'probes.csv') if x['idx']=='0' and x['number']=='1']
    assert len(poses)==9
    axis=np.array([0.,1.,0.])
    xx,zz=np.meshgrid(1.10*((2*np.arange(64)+1)/64-1),.825*(1-(2*np.arange(48)+1)/48))
    v=np.column_stack([xx.ravel(),np.ones(xx.size),zz.ravel()])
    v/=np.linalg.norm(v,axis=1)[:,None]
    rays=[];origins=[]
    for j,row in enumerate(poses):
        b=.265 if 1<j<8 else (.23 if j else 0.)
        t=pi/8+pi/4*(j-1)
        n=np.array([cos(t),0.,sin(t)])
        # Rotate only in the (n,e_y) plane.
        d=v+((cos(b)-1)*v[:,1]-sin(b)*(v@n))[:,None]*axis+((cos(b)-1)*(v@n)+sin(b)*v[:,1])[:,None]*n
        rays.extend(d)
        origins.extend([[float(row[k]) for k in ('x','ya','z')]]*len(d))
    d=np.array(rays);o=np.array(origins)
    k=(28.75-o[:,1])/d[:,1]
    assert k.min()>0 and k.max()<600 and np.max(np.abs(np.linalg.norm(d,axis=1)-1))<1e-13
    tree=cKDTree((o+k[:,None]*d)[:,::2])
    def scan(index,half):
        sites=np.column_stack([30*np.cos(index),np.full(len(index),28.75),30*np.sin(index)])
        nd,I=tree.query(sites[:,::2],k=8)
        def dists(p,s,v):
            w=p[:,None]-s
            t=np.clip(np.sum(w*v,axis=-1),0,600)
            return np.min(np.linalg.norm(w-v*t[...,None],axis=-1),axis=1)
        upper=dists(sites,o[I],d[I])
        err=60*sin(half*.5)+1.e-8
        for i in np.flatnonzero(upper>=.75-err):
            upper[i]=dists(sites[i:i+1],o[None],d[None])[0]
        maybe=upper>=.75-err
        truly=upper>.75+err
        return index[maybe&~truly],index[truly],err,upper.max()
    m=14400;pos=np.arange(m)*2*pi/m;bound=pi/m
    out=[];rejected=[]
    bad=0.
    for level in range(15):
        uncertain,no,err,dist=scan(pos,bound)
        if not level:assert len(uncertain)==2 and not len(no)
        step=bound/pi
        for x in no:
            rejected.append(dict(level=level,angle=float(x),degrees=float(x*180/pi),half_deg=bound*180/pi))
        bad+=len(no)*step
        out.append(dict(level=level,centers=len(pos),error=err,worst_upper=dist,
                        unsure=len(uncertain),new_no=len(no),lost_min=bad,lost_max=bad+len(uncertain)*step))
        if not len(uncertain):break
        bound/=2;pos=np.r_[uncertain+bound,uncertain-bound]
    save_csv(outbase/'subdivide.csv',out)
    save_csv(outbase/'lost.csv',rejected)
    print('ring interval',out[-1],flush=True)

def spool(q):
    q=np.array(q).reshape(5,2)
    g=np.arange(4)*pi/2+(np.arange(5)[:,None]-2)*pi/20
    a,b=np.cumsum(q,axis=0).T
    return 20*(a[:,None]*np.cos(g)-b[:,None]*np.sin(g))
def excursion():
    arms=read('config/arm.json')['arm']
    assert arms['guide_r']==20 and abs(arms['stagger_rad']-pi/20)<1e-12
    rows=[];pair=[]
    scene=read('data/hidden_rod/spec.json')['scenes'][0]
    assert all(s.get('tag')!='hidden' for s in scene['geom'])
    analytic=.805*40*(1.+cos(pi/10)+sin(pi/10))
    with Pipe(EXE) as trial:
        for i in range(8):
            total={}
            for tag in ('Flat','Lift'):
                control=picker(tag,i)
                x=trial(task_request(dict(methods={tag:control}),tag,'',dict(id='hull_982040'),6,scene))
                assert x['summary']['success']==1
                a=x['steps'];turn=0.;cord=0.;peak=0.;change=0.
                for j in range(8):
                    assert len(a[j]['execution'])==1 and a[j]['plan']['origin']=='entry_look'
                    q=np.array(a[j]['state']['q']);u=np.array(a[j+1]['state']['q'])
                    cables=np.abs(spool(q)-spool(u))
                    step=np.linalg.norm(q-u);edge=np.max(np.linalg.norm((q-u).reshape(5,2),axis=1))
                    cord+=cables.sum();turn+=step;peak=max(peak,cables.max());change=max(change,step)
                    assert step<=.43 and edge<=.26 and cables.max()<=7
                    rows.append(dict(number=i,tag=tag,tick=j+1,tilt=control['tilt'],phase=control['phase'],
                        delta=step,delta_pair=edge,maximum=cables.max(),sum_abs=cables.sum(),proximal=cables[:4].sum()))
                total[tag]=(turn,cord,peak,change)
                # Open scene returns to the straight configuration directly.
                assert np.linalg.norm(a[9]['state']['q'])==0.
                assert abs(cord+np.abs(spool(a[8]['state']['q'])).sum()-x['summary']['sum_abs_spool'])<1e-8
            flat,lift=total['Flat'],total['Lift']
            diff=lift[1]-flat[1];assert abs(diff-analytic)<1.e-9
            pair.append(dict(number=i,flat_motion=flat[0],lift_motion=lift[0],
                flat_travel=flat[1],lift_travel=lift[1],added=diff,estimate=analytic,residual=abs(diff-analytic),
                worst_step=lift[3],peak_drive=max(lift[2],flat[2])))
    save_csv(outbase/'loads.csv',pair);save_csv(outbase/'load_steps.csv',rows)
    print('PASS',stamp(),len(rows),'steps',analytic,'extra',max(t['residual'] for t in pair),'residual',flush=True)
if __name__=='__main__':
    os.chdir(root);verify_lock('retreat')
    optical();excursion()

