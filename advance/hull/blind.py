#!/usr/bin/python3
"""Construct, simulate and independently verify indistinguishable prefixes.
This falsification study is separate from all performance denominators."""
from worlds import *
from paired_build import without_time
from prove_arcs import trial
from check import proof
import numpy as np
import depth
PILOT='curve_hull_recheck'
BASE='hull_982040'
IDX=6
A=['Hull','Rim','Even','Cycle']
B=['R2','Q8','R4','Contour','TBSc']
PROG='hull/filtered'
data=Path('data/hidden_rod')
out=Path('analysis/hidden_rod')
lset=np.arange(720,dtype=float)*np.pi/360.
U=np.column_stack((np.cos(lset),np.sin(lset)))
def normals(cam):
    p=np.array(cam['p']);y=np.array(cam['f']);z=np.array(cam['up']);x=np.cross(y,z)
    normal=[]
    for sx in (-1,1):
        for sz in (-1,1):
            a=x*sx-1.10*y;b=z*sz-.825*y
            normal.extend([a*k+b*(8-k) for k in range(9)])
    n=np.array(normal)
    n=n/np.linalg.norm(n,axis=1)[:,None]
    for sx in (-1,1):
        for sz in (-1,1):
            assert max(n@(y+sx*1.1*x+sz*.825*z))<1.e-12
    return p,n

def eyes(o):
    assert o['summary']['success']==1 and o['summary']['looks']==8
    h=o['steps'][:10]
    assert [t['state']['feed'] for t in h]==[0]*9+[2]
    assert h[8]['plan']['extra']['gate_ok']
    tip=h[-1]['execution'][-1]['command']
    assert tip['feed']==24 and len(h[-1]['execution'])==1
    return [normals(t['state']['cam']) for t in h],np.asarray(tip['tip'])
def lower_limit(cam,r):
    o,n=cam
    slopes=n[:,[0,2]]@U.T
    h=(n@([0,6+r,0]-o)-r-.01)[:,None]
    # Positive slope: the inner endpoint is limiting. Otherwise the
    # far endpoint is limiting and changing the length has no effect.
    lower=np.where(slopes>1.e-14,-h/np.maximum(slopes,1.e-14),
                   np.where(230.*slopes+h>=0,0.,1.e4))
    return np.min(lower,axis=0)
def certificate(o,pin):
    a,b=map(np.array,(pin['c'],pin['h']))
    r=pin['radius'];views,tip=eyes(o);sep=[]
    for j,(p,n) in enumerate(views):
        u=np.minimum(n@(a-p),n@(b-p))-r
        k=int(np.argmax(u))
        sep.append(dict(tick=j,normal=n[k].tolist(),slack=float(u[k])))
    return sep,30.+r-np.linalg.norm(tip-a)
def controls():
    methods={tag:setup(tag) for tag in A}
    methods.update({tag+'Plus':dict(setup(tag),consistency=True) for tag in A})
    methods.update({tag:bases()[tag] for tag in B})
    return methods
def open_case():
    return family(PILOT,BASE)['scenes'][IDX]
def make(t,env):
    return task_request(dict(methods=controls()),t,PILOT,dict(id=BASE),IDX,env)
def construct():
    verify_lock('hull-blind-plan')
    env=open_case()
    initial={}
    with Pipe(PROG) as sim:
        for t in A:
            v=sim(make(t,env));validate(v)
            if t!='Cycle':
                old=read(path(PILOT,PILOT,BASE,t))[IDX]
                assert without_time(old)==without_time(v)
            initial[t]=v
    dataset={k:eyes(o) for k,o in initial.items()}
    attempts=[];saved=[];worlds0=[dict(**env,hidden=None)]
    claims={}
    left=list(A)+['All']
    for mm in range(24,0,-1):
        if not left:break
        r=.25*mm;y=6+r;lvals=np.arange(18+r,29.001,.25)
        angle=U[:,None,:]*lvals[None,:,None]
        feasible={}
        for k,(cams,tip) in dataset.items():
            bound=np.max([lower_limit(cam,r) for cam in cams],axis=0)
            gap=(np.sum((angle-tip[[0,2]])**2,axis=2)+(tip[1]-y)**2)
            feasible[k]=(lvals[None,:]>=bound[:,None])&(gap<=(30+r-.01)**2)
        feasible['All']=np.all([feasible[k] for k in A],axis=0)
        for t in left[:]:
            ok=feasible[t];N=int(ok.sum())
            row=dict(method=t,radius=r,grid=ok.size,feasible=N,phi='',l='',variant='')
            if N:
                i,j=np.argwhere(ok)[0]
                u=U[i];l=lvals[j]
                pin=box([l*u[0],y,l*u[1]],[230*u[0],y,230*u[1]],'hidden')
                pin.update(radius=r)
                which=[i for i,w in enumerate(worlds0) if w['hidden']==pin]
                if not which:
                    variant=len(worlds0)
                    worlds0.append(dict(geom=env['geom']+[pin],kind='pin',hidden=pin,n=1,width=-1,
                            route=pathway(-14.*u),id=variant))
                else:variant=which[0]
                row.update(phi=i*.5,l=l,variant=variant)
                group=A if t=='All' else [t]
                for q in group:
                    normals0,d=certificate(initial[q],pin)
                    assert d>=.00999999 and all(x['slack']>.00999999 for x in normals0)
                    claims.setdefault(str(variant),{})[q]=dict(separation=normals0,depth=float(d))
                saved.append(row.copy())
                left.remove(t)
            attempts.append(row)
    for t in left:saved.append(dict(method=t,radius='',grid=sum(x['grid'] for x in attempts if x['method']==t),
                                          feasible=0,phi='',l='',variant=''))
    with Pipe('audit/arc_guard') as guard:
        for w in worlds0:
            e=guard(dict(geom=w['geom'],items=[dict(path=w['route'])]))[0]
            assert e['lower_mm']>0 and not e['unproved']
            w['witness_guard']=e
    save_csv(out/'search.csv',attempts);save_csv(out/'witnesses.csv',saved)
    # Immutable inputs. Omit machine-dependent solve time.
    spec=dict(key=BASE,original=IDX,scenes=worlds0,claims=claims,methods=controls(),
              streams=stream(44129,BASE,IDX),program=PROG,hash=digest(PROG))
    fixed(data/'spec.json',encode(spec)+b'\n')
    locks('hull-blind',['manifests/hull-blind-plan.lock','hull/blind.py','hull/filtered','audit/arc_guard',
                        str(out/'search.csv'),str(out/'witnesses.csv'),str(data/'spec.json')])
    print('PASS',stamp(),'frozen',len(worlds0),'worlds',len(attempts),'steps',len(left),'unresolved',flush=True)
    for row in saved:print(row,flush=True)
if __name__=='__main__':
    os.chdir(root)
    construct()
