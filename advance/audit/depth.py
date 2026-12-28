#!/usr/bin/python3
"""Numerically independent ray-face / projected-cylinder intersections and plane-sorted grid audit."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from replays import *
def rays(f):
    w=grid['width'];h=grid['height']
    c=f['state']['cam'];p=np.array(c['p']);y=np.array(c['f']);z=np.array(c['up']);x=np.cross(y,z)
    v,u=np.indices((h,w))
    a=grid['tan_x']*((u.ravel()+.5)/(w*.5)-1.)
    b=grid['tan_z']*(1.-(v.ravel()+.5)/(h*.5))
    D=np.outer(a,x)+y+np.outer(b,z)
    D/=np.linalg.norm(D,axis=1)[:,None]
    return p,D
def box(lo,origin,D,o):
    R=np.asarray(o['r']);h=np.asarray(o['h']);u=R@(origin-np.array(o['c']));s=D@R.T
    for i in range(3):
        for side in [-1,1]:
            # Enumerate each front-facing rectangle directly and test its
            # two coordinates. The simulator instead intersects slab intervals.
            if u[i]*side<h[i]-1.e-10:continue
            j,k=(i+1)%3,(i+2)%3
            ids=np.flatnonzero(s[:,i]*side<-1.e-14)
            t=(side*h[i]-u[i])/s[ids,i]
            good=(t>=0)&(np.abs(u[j]+t*s[ids,j])<=h[j]+1e-9)&(np.abs(u[k]+t*s[ids,k])<=h[k]+1e-9)
            m=ids[good];lo[m]=np.minimum(lo[m],t[good])
def pipe(lo,origin,D,o):
    a,b=map(np.array,[o['c'],o['h']]);r2=o['radius']**2
    u=b-a;length=np.linalg.norm(u);u=u/length
    def candidates(base,d,end):
        dd=np.einsum('ij,ij->i',d,d)
        near=-(d@base)/np.maximum(1e-30,dd)
        q=base+near[:,None]*d
        height=r2-np.einsum('ij,ij->i',q,q)
        t=near-np.sqrt(np.maximum(height,0)/np.maximum(dd,1e-30))
        active=(dd>1e-15)&(height>=0)&(t>=0)
        if not end:
            y=(origin-a)@u+t*(D@u)
            active&=(y>=0)&(y<=length)
        lo[active]=np.minimum(lo[active],t[active])
    for p in [a,b]:candidates(origin-p,D,True)
    p0=origin-a
    candidates(p0-u*(p0@u),D-np.outer(D@u,u),False)
def observe(p,D,dist):
    m=dist>0
    if not m.any():return set(),set()
    N=np.array([nx,ny,nz]);stride=np.array([1,nx,nx*ny])
    d=D[m];t=dist[m,None]
    def voxels(X):
        a=np.floor((X-lo)/step).astype(np.int64)
        valid=((a>=0)&(a<N)).all(axis=1)
        return set((a[valid]@stride).tolist())
    spots=voxels(p+d*(t+1e-7))
    axis=[t,np.zeros_like(t)]
    for j in range(3):
        planes=lo[j]+step*np.arange(N[j]+1)
        z=d[:,j,None]
        times=(planes-p[j])/np.where(np.abs(z)>1e-14,z,np.inf)
        axis.append(np.where((times>0)&(times<t),times,0))
    a=np.sort(np.concatenate(axis,axis=1),axis=1)
    i,j=np.where(np.diff(a,axis=1)>1.e-9)
    mid=.5*(a[i,j]+a[i,j+1])
    return voxels(p+d[i]*mid[:,None])-spots,spots
def audit(world,f):
    p,D=rays(f)
    dist=np.full(len(D),1.e20)
    for o in world['geom']:
        (box if o['radius']==0 else pipe)(dist,p,D,o)
    dist[(dist>600)|(dist<=0)]=-1.
    z=np.array(f['range'])
    assert not f.get('masked')
    true=observe(p,D,z)
    ref=(set(f['free'] or []),set(f['hit'] or []))
    return dict(pixels=len(D),valid=int((z>0).sum()),max_delta=float(abs(dist-z).max()),
                changed=int((np.abs(dist-z)>1.e-6).sum()),
                free=len(true[0]),hit=len(true[1]),diff_free=len(ref[0]^true[0]),diff_hit=len(ref[1]^true[1]))
def run(name,which,groups):
    cfg,_=check_all(name)
    output=[];tally=collections.Counter()
    folder=Path('analysis/independent_depth')
    place=verify(cfg['version'])[0]
    program=cfg.get('program','bin/sim')
    with Pipe(program,cwd=place) as sim:
        for split,x in cases(cfg):
            ident=x['id'];ty=ident.split('_')[0]
            if tally[ty]>=groups:continue
            t=tally[ty];tally[ty]+=1
            f=family(split,ident);k=(t*7+1)%len(f['scenes'])
            w=f['scenes'][k]
            a=task_request(cfg,which,split,x,k,w)
            assert not a.get('override',{}).get('sensor')
            p=path(name,split,ident,which);h=digest(p)
            assert h==read(p.with_suffix('.ok'))['hash']
            v=read(p)[k]
            detail=sim(dict(a,full=True))
            subset(v,detail);frames=detail['steps']
            for j in sorted(set([0,len(frames)//4,len(frames)//2,3*len(frames)//4,len(frames)-1])):
                s=frames[j];a=audit(w,s)
                output.append(dict(run=name,tag=which,id=ident,idx=k,step=j,file=str(p),sha=h,**a))
    save_csv(folder/(name+'_'+which+'.csv.gz'),output)
    def total(k):return sum(r[k] for r in output)
    print('AUDIT',name,which,tally,'frames',len(output),'pixels',total('pixels'),'max abs. mm',max(v['max_delta'] for v in output),
          'changed',total('changed'),'free XOR',total('diff_free'),'occupied XOR',total('diff_hit'),flush=True)
    assert total('changed')==total('diff_free')==total('diff_hit')==0
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:
        key,tag,num=k.split(',');run(key,tag,int(num))

