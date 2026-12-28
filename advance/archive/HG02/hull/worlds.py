#!/usr/bin/python3
"""HG01. Synthetic unknown convex apertures and structure-breaking controls."""
from pathlib import Path
import sys,math,random
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('curve','scripts','audit')]
from base import *
from math import sin,cos,pi,hypot
plans0={'pilot':(982000,8),'dev':(982100,24),'val':(982200,48),'test':(983000,320)}
def box(c,h,tag,a=0.):
    return dict(c=c,h=h,tag=tag,r=[[cos(a),0,sin(a)],[0,1,0],[-sin(a),0,cos(a)]],radius=0)
def generate0(seed):
    rng=random.Random(seed)
    draw=rng.uniform
    radial=draw(4,12);a=draw(-pi,pi)
    m=(radial*cos(a),radial*sin(a))
    end=draw(420,475);width=draw(114,155);height=draw(114,155)
    wall=[box([0,end+4,0],[200,4,200],'end')]
    for s in (1,-1):
        wall+=[box([s*(width+4),end/2,0],[4,end/2,200],'wall'),box([0,end/2,s*(height+4)],[200,end/2,4],'wall')]
    plan=[]
    for i,depth in enumerate((draw(6,8.5),draw(16,18),draw(28,31))):
        theta=draw(-pi,pi)
        gap=draw(.3,1.5) if i else 0.
        plan.append(dict(depth=depth,t=draw(1.5,3.5),n=rng.choice((4,6)),psi=draw(-pi,pi),
                         x=m[0]+gap*cos(theta),z=m[1]+gap*sin(theta)))
    cases=[]
    for count in (1,3):
        for diameter in (68,76,92):
            geom=wall[:]
            for r in plan[:count]:
                for i in range(r['n']):
                    phi=r['psi']+i*2*pi/r['n']
                    b=diameter*.5+180.
                    c=[r['x']+b*cos(phi),r['depth']+.5*r['t'],r['z']+b*sin(phi)]
                    geom.append(box(c,[180.,.5*r['t'],350.],'leaf',phi))
            cases.append(dict(geom=geom,n=count,width=diameter,kind='convex',layers=plan[:count]))
    cases.append(dict(geom=wall,n=0,width=-1,kind='open',layers=[]))
    cases.append(dict(geom=wall+[box([0,11,0],[200,1.5,200],'closed')],n=1,width=-1,kind='closed',layers=[]))
    k=draw(-pi,pi);r=draw(1.2,2.4);l=draw(9.,22.);y=draw(11,18)
    pin=box([l*cos(k),y,l*sin(k)],[174*cos(k),y,174*sin(k)],'pin')
    pin['radius']=r
    cases.append(dict(geom=wall+[pin],n=1,width=-1,kind='pin',layers=[]))
    assert len(cases)==9
    return dict(type='hull',seed=seed,center=list(m),scenes=cases)
def alignment(d):
    x,z=d
    t=hypot(x,z);lo,hi=0.,.176
    if t==0:return [0.]*10
    for k in range(60):
        angle=(lo+hi)*.5
        if 352*sin(.5*angle)**2/angle<t/.91:lo=angle
        else:hi=angle
    a,b=-x/t*angle,z/t*angle
    assert abs(176*(1-cos(angle))/angle-t/.91)<1e-9
    return [a,b,-a,-b]+[0.]*6
def pathway(d):
    q=alignment(d)
    return [dict(q=q,feed=s) for s in list(range(2,333,22))+[341]]
def add_proofs(group,g,eye):
    cases=group['scenes']
    images=eye(dict(worlds=[dict(geom=w['geom']) for w in cases]))
    for k,(w,info) in enumerate(zip(cases,images)):
        w['initial']=info
        if k<3:assert images[6]['changed'][k]==0
        if w['kind'] in ('convex','open'):
            w['route']=pathway(group['center'] if k<6 else [0.,0.])
            w['proof']=g(dict(geom=w['geom'],items=[dict(path=w['route'])]))[0]
        else:w['route']=None
    return group
def worlds(stage):
    name='curve_hull_'+stage
    folder=Path('data/scenes')/name
    start,n=plans0[stage]
    rows=[];certs=0;needed=0
    spec=dict(design=[dict(type='hull',start=start,size=n)],generator='hull/worlds.py',generator_hash=digest('hull/worlds.py'),
              pilot=int(stage=='pilot'),guard=digest('audit/arc_guard'))
    fixed(folder/'spec.json',encode(spec)+b'\n')
    with Pipe('audit/arc_guard') as g,Pipe('audit/entry') as eye:
        for seed in range(start,start+n):
            ident='hull_'+str(seed)
            path=folder/(ident+'.json.gz')
            if path.exists():
                x=read(path)
                expected=generate0(seed)
                assert [w['geom'] for w in x['scenes']]==[w['geom'] for w in expected['scenes']]
            else:
                x=add_proofs(generate0(seed),g,eye)
                dump(path,x)
            for w in x['scenes']:
                if not w['route']:continue
                needed+=1;certs+=int(w['proof']['unproved']==0 and w['proof']['lower_mm']>0)
            rows.append(dict(id=ident,n=9,hash=digest(path),geometry=[sha(encode(w['geom'])) for w in x['scenes']]))
    fixed(folder/'worlds.json',encode(rows)+b'\n')
    integrity(name)
    locks('scenes-'+name,[folder/'worlds.json',folder/'spec.json'])
    print('PASS',stamp(),name,n,'mothers',len(rows)*9,'scenes',certs,'of',needed,'certified',flush=True)
    return name
def setup(picker='Hull',ring=27.,sweep=8,center=True,attempt=False,mask=False,phase=0.):
    return task(dict(method='Aperture',picker=picker,ring=ring,scans=sweep,center=center,phase=phase,
                     mask_peek=mask,**{'try':attempt}),fitting())
if __name__=='__main__':
    os.chdir(root)
    assert sys.argv[1]=='pilot'
    verify_lock('hull-plan')
    worlds('pilot')

