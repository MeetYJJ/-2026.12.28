#!/usr/bin/python3
"""Recompute every centered release from raw poses and source rays.
There is no tolerance added to the release threshold. The optional check
traces triangles of individual box faces and rods independently.
"""
from scheme import *
import depth
import numpy as np
SIZE=64*48
EPS=1.e-6
def vecs(row,world=None):
    f=dict(state=dict(cam=dict(p=row['eye'],f=row['f'],up=row['up'])))
    eye,D=depth.rays(f)
    dist=np.array(row['depth'])
    assert len(D)==len(dist)==SIZE
    if world is not None:
        a=np.full(len(D),1.e20)
        for z in world:
            (depth.box if z['radius']==0 else depth.pipe)(a,eye,D,z)
        a[(a>600.)|(a<=0.)]=-1.
        assert max(abs(dist-a))<1.e-6
    P=eye+dist[:,None]*D
    hits=(dist>0)&(P[:,1]>0)&(P[:,1]<=36)&(np.hypot(P[:,0],P[:,2])<50)
    n=int(hits.sum())
    assert n==row['near_pixels']
    return n,eye,D,dist
def recheck(out,world=None,required=None):
    """A cell is authorized by one ray that passes both faces and both normals."""
    rows=out['steps']
    points=0;origin=[];dirs=[];ranges=[];allowed=[]
    for i,r in enumerate(rows):
        n,p,D,d=vecs(r,world)
        origin.append(p);dirs.append(D);ranges.append(d);points+=n
        allowed.append(i>0 and not points and min(r['bound'])-32.62>EPS)
    if required is not None:
        assert allowed[-1]==required and not any(allowed[:-1])
    g=out['grid'];src=np.array(g['source']).reshape(30,144)
    c=np.array(g['support']).reshape(30,144)
    assert c.shape==src.shape==(30,144)
    assert np.array_equal(np.min(c,axis=0),rows[-1]['bound'])
    has=src>=0
    assert np.all(c[~has]==-1.e6)
    if allowed[-1]:assert np.all(has)
    i,j=np.nonzero(has);index=src[i,j];t=index//SIZE
    a=np.array(origin)[t]
    D=np.concatenate(dirs)[index];z=np.concatenate(ranges)[index]
    assert (D[:,1]>0).all() and (z>0).all()
    assert np.all(a[:,1]+z*D[:,1]>=7+i+1.e-7-2.e-12)
    values=[]
    for dep in (i+6,i+7):
        b=a+D*((dep-a[:,1])/D[:,1])[:,None]
        for end in (0,1):
            phi=2*math.pi*((j+end)%144)/144
            values.append(np.cos(phi)*b[:,0]+np.sin(phi)*b[:,2])
    estimate=np.min(np.array(values),axis=0)
    delta=np.abs(estimate-c[has]).max(initial=0)
    assert delta<1.e-8
    if allowed[-1]:assert estimate.min()>32.62+EPS and not points
    return dict(near=points,cells=int(has.sum()),min_h=float(c.min()),release=int(allowed[-1]),
                error=float(delta),returns=sum(int((d>0).sum()) for d in ranges),pixels=len(ranges)*SIZE)
def subsets():
    # All 256 subsets. No estimator or entry label is used here.
    with Pipe('relay/inspect') as probe:
        a=probe(dict(open=True,poses=[-1],scene={'geom':[]}))
        h0=np.asarray(a['grid']['support'])
        pieces=[]
        for i in range(8):
            b=probe(dict(open=True,poses=[i],scene={'geom':[]}))
            r=b['steps'][0];angle=i*math.pi/4
            assert np.linalg.norm(np.array(r['eye'])[::2]-30*np.array([math.cos(angle),math.sin(angle)]))<1.e-7
            pieces.append(np.array(b['grid']['support']))
        rows=[]
        for m in range(256):
            chosen=[i for i in range(8) if m&(1<<i)]
            h=np.maximum.reduce([h0]+[pieces[i] for i in chosen])
            rows.append(dict(mask=m,size=len(chosen),directions=' '.join(map(str,chosen)),minimum=h.min(),
                  missing=int((h.min(axis=0)<=32.62+EPS).sum()),passed=int(h.min()>32.62+EPS)))
        trails=[]
        for name,order in [('Serial',list(range(8))),('Relay',[0,2,4,6,7,5,3,1])]:
            s=probe(dict(open=True,poses=[-1]+order,scene={'geom':[]}))
            code=0
            for n,p in enumerate(s['steps']):
                if n:code+=1<<order[n-1]
                assert abs(rows[code]['minimum']-min(p['bound']))<1.e-8
                trails.append(dict(tag=name,**rows[code]))
        save_csv('analysis/relay/subsets.csv',rows);save_csv('analysis/relay/empty.csv',trails)
        print('PASS',stamp(),len(rows),'view subsets, earliest possible in open tube',
            min((r['size'] for r in rows if r['passed']),default=None),
            [(r['tag'],r['size'],round(r['minimum'],3)) for r in trails if r['passed']],flush=True)
def inspect_trial(probe,w,o,choice,independent=False):
    states=[]
    for t,r in enumerate(o['steps']):
        x=(r.get('plan') or {}).get('extra') or {}
        if x.get('phase') not in ['scan','commit']:break
        assert r['state']['feed']==0 and not r.get('masked')
        states.append(r['state']['q'])
    assert states
    out=probe(dict(poses=states,scene=dict(geom=w['geom'])))
    status=recheck(out,w['geom'] if independent else None,choice)
    n=0
    for r,c in zip(o['steps'],out['steps']):
        x=r['plan']['extra'];n+=c['near_pixels']
        assert x['near_pixels']==c['near_pixels'] and n==x['near_total']
        assert abs(min(c['bound'])-32.62-x['center_slack'])<1.e-9
    return status
if __name__=='__main__':subsets()

