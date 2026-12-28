#!/usr/bin/python3
"""Paired, rotated thin entry plates and controls. No outcome conditioning."""
from pathlib import Path
import sys,math,random
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from batch import *
SPLIT='lip'
N=128
def box(c,h,tag,R=None):
    if R is None:R=[[1,0,0],[0,1,0],[0,0,1]]
    return dict(c=c,h=h,tag=tag,r=R,radius=0)
def family0(seed):
    gen=random.Random(seed)
    left=gen.uniform(125,158);height=gen.uniform(125,158);end=gen.uniform(432,470)
    yaw=gen.uniform(-math.pi/2,math.pi/2)
    d=gen.uniform(1,4);a=gen.uniform(21,29);t=gen.uniform(2,6)
    tall=gen.uniform(76,112)
    far=gen.uniform(42,60)
    cabinet=[box([0,end+3,0],[200,3,200],'end')]
    for sign in [-1,1]:
        cabinet.extend([box([sign*(left+3),end/2,0],[3,end/2,200],'wall'),
                        box([0,end/2,sign*(height+3)],[200,end/2,3],'wall')])
    variants=[]
    for stage,gap,depth in [('unilateral',0,d)]+[('slot',w,d) for w in [64,72,88,112]]+[('distant',72,far)]:
        for sign in [1,-1]:
            u,v=sign*math.cos(yaw),sign*math.sin(yaw)
            R=[[u,0,v],[0,1,0],[-v,0,u]]
            center=depth+t/2
            geom=cabinet[:]
            def panel(x0,x1,z0,z1):
                x=.5*(x1+x0);z=.5*(z1+z0)
                geom.append(box([u*x-v*z,center,v*x+u*z],[(x1-x0)/2,t/2,(z1-z0)/2],'lip',R))
            panel(a,500,-500,500)
            if gap>0:
                panel(-500,a-gap,-500,500)
                panel(a-gap,a,-500,-tall/2)
                panel(a-gap,a,tall/2,500)
            variants.append(dict(geom=geom,width=gap,n=len(geom)-5,kind=stage,orientation=sign,
                            depth=depth,angle=yaw,near=a,thickness=t,height=tall,axis=[u,v],
                            incompatible=int(a*a+(depth+10)**2<900)))
    variants.append(dict(geom=cabinet,width=-1,n=0,kind='open',orientation=0,depth=0,angle=0,near=0,thickness=0,height=0,axis=[0,0],incompatible=0))
    variants.append(dict(geom=cabinet+[box([0,d+t/2,0],[260,t/2,260],'closed')],width=-1,n=1,kind='closed',
                         orientation=0,depth=d,angle=0,near=0,thickness=t,height=0,axis=[0,0],incompatible=0))
    assert len(variants)==14
    return dict(seed=seed,scenes=variants,type='lip')
def witness(w):
    if w['kind']=='closed':return None
    dx,dz=[-(32-w['near'])*s for s in w['axis']]
    commands=[]
    for i in range(1,17):
        s=22*i
        y=470-s+w['depth']+w['thickness']/2
        q=[math.atan2(-dx,y),math.atan2(dz,math.hypot(dx,y))]+[0]*8
        commands.append(dict(q=q,feed=s))
    return commands
def audit(x,guard,eye):
    rows=x['scenes']
    d=eye(dict(worlds=[dict(geom=q['geom']) for q in rows]))
    for j,(w,r) in enumerate(zip(rows,d)):
        if j<10 and j>0:assert all(z==0 for z in r['changed'])
        if w['kind']=='open':assert all(z==0 for z in r['changed'][:10])
        w['initial']=r
        route=witness(w)
        w['route']=route
        if route:w['proof']=guard(dict(geom=w['geom'],items=[dict(path=route)]))[0]
    return x
def build():
    base=Path('data/scenes')/SPLIT;folder=base/'worlds.json';rows=[]
    others=set();this=set();nr=fail=0
    for z in sorted(Path('data/scenes').glob('*/worlds.json')):
        if z!=folder:
            for v in read(z):others.update(v['geometry'])
    with Pipe('audit/guard') as g,Pipe('audit/entry') as e:
        for seed in range(880000,880000+N):
            name='lip_'+str(seed)
            sample=audit(family0(seed),g,e)
            p=base/(name+'.json.gz')
            if p.exists():assert read(p)==sample
            else:dump(p,sample)
            hh=[]
            for w in sample['scenes']:
                if w['route']:
                    nr+=1;fail+=int(w['proof']['unproved']>0)
                item=sha(encode(w['geom']));hh.append(item)
                assert item not in others and item not in this
                this.add(item)
            rows.append(dict(id=name,hash=digest(p),n=len(hh),geometry=hh))
            if len(rows)%32==0:print(stamp(),len(rows),'groups',nr,'witnesses',fail,'not proved',flush=True)
    fixed(folder,encode(rows)+b'\n')
    assert len(this)==N*14
    print('PASS',len(this),'geometries disjoint from',len(others),'previous geometries')

