#!/usr/bin/python3
"""RET01. Scenes and nominal interventions separate from controller inputs."""
from pathlib import Path
import sys,math,random
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hull'))
from worlds import *
from paired_build import without_time
from inference import checked
EXE='retreat/trial'
VERSION='RET01'
BASE='curve_retreat_'
STAGES={'dev':(1402000,20),'val':(1402100,48),'test':(1403000,320)}
ARMS=('Lift','Flat','Arc','Track','Field')
EXTERNAL=('R2','TBSc','Q8','Contour','R4')
def picker(label,no):
    assert label in ARMS and 0<=no<8
    ring=24.+(no//2)*3.
    beta=[.265,.29,.315,.338][no//2]
    angle=(no%2)*22.5
    q=task(dict(method='Retreat',picker=dict(Arc='Even',Track='Even',Field='Rim').get(label,label),
                 scans=8,phase=angle,center=label in ('Track','Field'),mask_peek=False),fitting())
    if label in ('Lift','Flat'):q.update(tilt=beta)
    else:q.update(ring=ring)
    return q
def plan():
    return {k+'_%02d'%j:picker(k,j) for k in ARMS for j in range(8)}
def env(seed):
    rng=random.Random(seed);u=rng.uniform
    off=u(7.,14.);alpha=u(0.,2.*pi)
    m=[off*cos(alpha),off*sin(alpha)]
    end=u(420,475);width=u(114,155);height=u(114,155)
    wall=[box([0,end+4,0],[200,4,200],'end')]
    for s in [-1,1]:
        wall+=[box([s*(width+4),end/2,0],[4,end/2,200],'wall'),
               box([0,end/2,s*(height+4)],[200,end/2,4],'wall')]
    params=[]
    for j in [0,2,5,1,3,4,6]:
        pad=20 if not j else 8
        theta=alpha+pi+2*pi*j/7+math.radians(u(-pad,pad))
        r=u(.75,3.75)
        y=u(6.,10. if not j else 28.)+r
        assert y+r<36
        params.append((cos(theta),sin(theta),r,y))
    cases=[]
    for n in (1,3,7):
        for W in (66,72,82):
            solids=wall[:]
            for x,z,r,y in params[:n]:
                def axis(l):return [m[0]+x*l,y,m[1]+z*l]
                h=box(axis(W*.5+r),axis(255.),'spoke')
                assert abs(h['h'][0])>width or abs(h['h'][2])>height
                h.update(radius=r)
                solids.append(h)
            cases.append(dict(n=n,width=W,geom=solids,kind='rods',route=pathway(m)))
    cases.append(dict(n=0,width=-1,geom=wall,kind='open',route=pathway([0.,0.])))
    cases.append(dict(n=1,width=0,geom=wall+[box([0,11,0],[200,1.5,200],'closed')],kind='closed',route=None))
    return dict(type='retreat',seed=seed,shift=m,offset=off,params=params,scenes=cases)
def worlds_for(stage):
    verify_lock('retreat-plan');name=BASE+stage
    start,n=STAGES[stage];d=Path('data/scenes')/name
    design=[dict(type='retreat',start=start,size=n)]
    spec=dict(design=design,generator='retreat/world.py',generator_hash=digest('retreat/world.py'),guard=digest('audit/arc_guard'))
    fixed(d/'spec.json',encode(spec)+b'\n')
    count=0;checked=0;rows=[]
    with Pipe('audit/arc_guard') as guard,Pipe('audit/entry') as first:
        for seed in range(start,start+n):
            ident='retreat_'+str(seed)
            path=d/(ident+'.json.gz')
            x=env(seed);cases=x['scenes']
            if path.exists():
                saved=read(path)
                assert len(saved['scenes'])==11
                for v,w in zip(cases,saved['scenes']):
                    assert all(w[k]==z for k,z in v.items())
                cases=saved['scenes']
            else:
                images=first(dict(worlds=[dict(geom=v['geom']) for v in cases]))
                for w,info in zip(cases,images):
                    w['initial']=info
                    if w['route']:
                        w['proof']=guard(dict(geom=w['geom'],items=[dict(path=w['route'])]))[0]
                dump(path,x)
            for w in cases:
                if w['route']:
                    count+=1
                    checked+=int(not w['proof']['unproved'] and w['proof']['lower_mm']>0)
            rows.append(dict(id=ident,n=len(cases),hash=digest(path),geometry=[sha(encode(w['geom'])) for w in cases]))
            if (seed-start)%32==0:print(stamp(),name,len(rows),'of',n,flush=True)
    assert count==10*n and len(rows)==n
    fixed(d/'worlds.json',encode(rows)+b'\n')
    integrity(name)
    locks('scenes-'+name,[d/'spec.json',d/'worlds.json'])
    print(stamp(),name,'mothers',n,'worlds',11*n,'direct route proofs',checked,'of',count,flush=True)
    return name

