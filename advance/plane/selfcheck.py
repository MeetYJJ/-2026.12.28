#!/usr/bin/python3
"""Numerical cross-checks independent of C++ vector implementation."""
from plan import *
from paired_build import without_time
import numpy as np,math
def call(sim,settings,frames):
    request0={k:v for k,v in settings.items() if k!='options'}
    return sim(dict(policy=request0,synthetic=frames))
def expected(p,seq):
    history=np.zeros(2);E=np.eye(3)
    for t in seq:
        rot=np.array(t['R']).T
        X=(np.array(t['points']).reshape(-1,3)-np.array(t['o']))@rot
        P=X[:,(0,2)]
        d=np.linalg.norm(P,axis=1)
        take=(abs(X[:,1]-p['D'])<p['B'])&(d>p['b'])
        G=P[take];r=d[take]
        f=np.mean(G/r[:,None]**3,axis=0) if len(G) else np.zeros(2)
        if p.get('off'):f*=0
        history=p['delta']*history+(1-p['delta'])*f
        mag=np.linalg.norm(history)
        eta=1-.5*math.tanh(.5*p['a']*mag)
        theta=min(.86,p['K']*(1-eta))
        axis=E[1] if not mag else E[1]*math.cos(theta)-math.sin(theta)*np.insert(history/mag,1,0)
        ray=rot@axis
        u=ray[[0,2]]/max(.15,ray[1]);norm=np.linalg.norm(u)
        if norm>.86:u*=.86/norm
        yield dict(count=len(G),eta=eta,theta=theta,forward=ray,requested=u,force=f.copy(),filtered=history.copy())
def numerical(sim):
    rng=np.random.RandomState(92013)
    I=np.eye(3)
    def points(*ps):return dict(o=[0.,0.,0.],R=I.tolist(),points=list(ps))
    def compare(g,frames):
        nonlocal error,n
        raw=call(sim,g,frames)
        assert len(raw)==len(frames)
        for b,v in zip(raw,expected(g,frames)):
            assert set(b)==set(v)
            for k in b:
                err=float(np.max(np.abs(np.asarray(b[k])-v[k])))
                error=max(error,err)
                assert err<2.e-11,(k,err)
            n+=1
        return raw
    error=0.;n=0
    grid=options()
    for k,g in grid.items():
        seq=[]
        for _ in range(20):
            R,Z=np.linalg.qr(rng.normal(size=(3,3)))
            if np.linalg.det(R)<0:R[:,2]*=-1
            o=rng.uniform(-100.,100.,3)
            q=rng.uniform(-1,1,(133,3))*[80,g['B']*2.,80]+[0,g['D'],0]
            P=(R@q.T).T+o
            seq.append(dict(o=o.tolist(),R=R.T.tolist(),points=P.tolist()))
        compare(g,seq)
        zero=compare(dict(g,off=True),seq[:3])
        assert all(x['eta']==1. and x['theta']==0. for x in zero)
    g=grid['Plane_00'];D=g['D'];B=g['B'];b=g['b']
    base=points([50,D,0])
    mirror=points([-50,D,0])
    check=points([b,D,0],[50,D+B,0],[50,D-B,0],[0,D,0],[11,D,0],[-11,D,0])
    eq=compare(g,[check,points(),base,points(),mirror])
    assert eq[0]['count']==2 and eq[0]['theta']==0 and eq[1]['count']==0
    assert 0<eq[3]['theta']<eq[2]['theta']
    L,R=(compare(g,[f])[0] for f in (base,mirror))
    assert L['requested'][0]<0<R['requested'][0] and L['requested'][0]==-R['requested'][0]
    assert abs(L['force'][0]-1./2500)<1.e-16 and L['force'][1]==0
    big=compare(grid['Plane_02'],[points([150,90,0])])[0]
    assert abs(L['eta']-big['eta'])<1e-14 and abs(L['theta']-3*big['theta'])<1.e-13
    print(stamp(),n,'sections, max error',error,'boundary, empty, mirror, balance and scale',flush=True)
def controls(sim):
    grid=options();jobs=original()
    test=experiment(dict(jobs,**grid),vers=release,split='curve_tune',program=binary)
    s='curve_tune';src=read('data/scenes/'+s+'/worlds.json');n=m=q=0
    assert len(src)==24
    with Pipe('curve/select') as base:
        for x in (src[0],src[-1]):
            assert x['hash']==digest(fpath(s,x['id']))
            scenes0=family(s,x['id'])['scenes']
            for i,w in enumerate(scenes0):
                for tag in jobs:
                    j=task_request(test,tag,s,x,i,w)
                    a=sim(j);b=base(j)
                    validate(a);validate(b);assert without_time(a)==without_time(b);n+=1
                if i==0:
                    for tag,g in grid.items():
                        j=task_request(test,tag,s,x,i,w)
                        a=sim(j);b=sim(j);validate(a);validate(b)
                        assert without_time(a)==without_time(b);m+=1
                        assert 'section' in a['steps'][0]['plan']['extra']
        stop=family('control','sealed_690002')['scenes'][0]
        for tag in grid:
            j=task_request(test,tag,'control',dict(id='sealed_690002'),0,stop)
            a=sim(dict(j,full=True,one=True))['steps'][0]
            j['scene']['geom']=list(j['scene']['geom'])+[dict(c=[11,300,0],h=[11,5,32],r=np.eye(3).tolist(),tag='unseen',radius=0)]
            b=sim(dict(j,full=True,one=True))['steps'][0]
            assert a['seen']==b['seen']==0 and a['range']==b['range']
            assert without_time(a['plan'])==without_time(b['plan']);q+=1
    print(stamp(),n,'compatible trajectories,',m,'repeated trajectories,',q,'invisible interventions',flush=True)
if __name__=='__main__':
    os.chdir(root);verify_lock('plane-plan');verify_lock('curve-final');verify_lock('scenes-curve_tune')
    assert configuration()['comparison']['R2']==read('look/validation.json')['FixedR2']
    with Pipe(binary) as sim:numerical(sim);controls(sim)
    print('PASS sectional tests',stamp())

