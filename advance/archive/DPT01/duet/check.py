#!/usr/bin/python3
"""Analytic and randomized supporting examples, comparisons and leakage checks."""
from scheme import *
from verify import bounds,paired,verify as check_proof,M,C,CUT
from examples import natural_controls
from tests import plain,prefix
from spatial import rebuild
import math,numpy as np
def mixture():
    rng=np.random.RandomState(371054)
    p=[0.]*3
    # At x=y=40, two opposing points at 24 mm transverse radius.
    # Neither individual disk is covered. Common deviation cannot escape
    # on both sides. A 4 mm gap between the planes leaves the result strict.
    nr=0;ne=0;checks=0
    with Pipe('duet/fixture') as test:
        for i in range(802):
            if i<2:
                H=80.;x=40.;y=40.+4*i;w=.5;a=.005;v=np.zeros(2)
                S=np.array([[24.,x,0.],[-24.,y,0.]])
            else:
                H=rng.uniform(.2,80.);x,y=sorted(rng.uniform(0,H,2))
                if i%3==0:y=x
                w=rng.randint(1,8)/8;a=rng.uniform(0,.94)
                v=rng.uniform(-M,M,2);S=rng.uniform(-70.,70.,(2,3))
                S[:,1]=rng.uniform(0.,H,2)
            spec=dict(x=x,y=y,v=v.tolist(),a=a,w=w)
            o=test(dict(probe=spec,p=p,h=H,cloud=S.tolist()))
            Q=bounds(p,H,v,a,x,S[0],C);R=bounds(p,H,v,a,y,S[1],C)
            B,A=paired(Q,R,w,a,H)
            for u,r in zip([B,A,Q['solo']**2,R['solo']**2],['B','separate','one','two']):
                assert abs(u-o[r])<1.e-8,(i,r,u,o)
            if i<2:assert min(Q['solo'],R['solo'],math.sqrt(A))>28.5 and math.sqrt(B)<CUT
            nr+=x!=y;ne+=x==y
            # Independent piecewise-constant accelerations. Remove interpolation
            # through the two endpoints after double integration at knots.
            K=11;t=np.arange(K)*H/K;dt=H/K
            q=rng.normal(size=(24,K,2));q*=C/np.linalg.norm(q,axis=2)[:,:,None]
            s=rng.uniform(-1.,1.,(len(q),2))*a+v
            def integrate(x):
                coef=.5*(np.maximum(0,x-t)**2-np.maximum(0,x-t-dt)**2)
                return (q*coef[None,:,None]).sum(axis=1)
            end=integrate(H)
            def gap(i,x):
                r=integrate(x)-end*x/H+s*x-S[i,::2]
                return (r*r).sum(axis=1)+(x-S[i,1])**2
            d1,d2=gap(0,x),gap(1,y)
            assert np.max(w*d1+(1-w)*d2)<=B+1e-8
            assert d1.max()<=Q['solo']**2+1e-8 and d2.max()<=R['solo']**2+1e-8
            checks+=len(d1)
        print('PASS',stamp(),ne,'same and',nr,'different-depth mixtures,',checks,'sample paths',flush=True)
def room():
    scenarios=natural_controls()
    for radius in [19.,22.,24.,26.,27.]:
        q=np.array([[(radius+r)*math.cos(t),40.,(radius+r)*math.sin(t)]
             for t in np.arange(72)*math.pi/36 for r in np.arange(0.,55.,5.)])
        scenarios['ring'+str(int(radius))]=(q,None)
    solos=pairs=0;tests=[]
    with Pipe('duet/fixture') as test:
        for k,(pts,b) in scenarios.items():
            r=test(dict(p=[0.]*3,h=80.,cloud=pts.tolist(),echo=True))
            trial=dict(example=k)
            order=[]
            for key in ('line','joint','solo','arc'):
                o=r[key];yes='stop' in o;order.append(int(yes))
                if k in ('empty','tangent','misaligned'):assert not yes
                if k=='bend' and key!='line':assert not yes
                if k=='wall':assert yes
                trial[key]=o.get('basis',o.get('stop','open'))
                if yes:
                    z,p=check_proof(o,np.array(r['cloud']),np.zeros(3),80.)
                    solos+=z['solo'];pairs+=len(p)
            assert sorted(order,reverse=True)==order
            tests.append(trial);print(stamp(),trial,flush=True)
    save_csv('analysis/duet/unit.csv',tests)
    assert pairs>0
    print('PASS',stamp(),'positive proofs',solos,'single and',pairs,'dual leaves',flush=True)
def policy():
    walls=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
    hide=walls['geom']+[dict(c=[-6,260,1],h=[45,10,30],r=[[1,0,0],[0,1,0],[0,0,1]],tag='blind',radius=0)]
    s=settings();ident=full=previous=rows=blind=0
    with Pipe(program) as execute,Pipe(exe) as archive,Pipe('bin/unfiltered') as create:
        for label in tags:
            a=task_request(s,label,'unit',dict(id='plain_95'),1,walls)
            f=execute(dict(a,one=True,full=True));g=execute(dict(a,scene=dict(geom=hide),one=True,full=True))
            assert f['steps'][0]['seen']==g['steps'][0]['seen']==0 and plain(f)==plain(g)
            blind+=1
        for j in range(20):
            w=create(dict(type='plain',seed=714+j))['scenes'][(j*5+4)%16]
            runs={}
            for tag in tags:
                req=task_request(s,tag,'unit',dict(id='plain_'+str(j)),0,w)
                o=execute(req);validate(o);rows+=1;runs[tag]=o
                if tag in tags[:5]:
                    a=archive(req);assert plain(o)==plain(a);ident+=1
                if tag!='R2':
                    mark=prefix(runs['R2'],o,deep=False)
                    if mark:
                        assert mark==tag.lower()
                        if tag in tags[3:]:
                            expanded=execute(dict(req,full=True));u=expanded['steps']
                            assert plain(expanded['summary'])==plain(o['summary'])
                            points=rebuild(u);p=u[-1]['state']['tip']
                            check_proof(u[-1]['plan']['extra'],points,p,min(80.,310.-p[1]));full+=1
                    previous+=1
            nested(runs)
        assert full>0
        print('PASS',stamp(),rows,'runs',ident,'archive matches',previous,'prefixes',full,'proofs',blind,'hidden swaps',flush=True)
if __name__=='__main__':
    os.chdir(root)
    mixture();room();policy()

