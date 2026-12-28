#!/usr/bin/python3
"""Independent equality-constrained least squares with the KKT system."""
from geometry import *
def coordinates(q):
    return q.reshape((5,2))*np.array([-1,1])[None,:]
def solve(d):
    a=coordinates(np.asarray(d['before']))
    b=coordinates(np.asarray(d['seed']))
    r=np.asarray(d['res']);tip=np.asarray(d['head'])
    t=d['task']['fit']
    # 5 unit-curvature basis functions integrated on the straight arm
    s=np.arange(1,21)[:,None]*22.
    diff=s-88.*np.arange(5)[None,:]
    part=np.clip(diff,0,88)
    F=(part**2*.5+(diff-part)*part)/88.
    B=F[:-1]
    T=F[-1:]
    delta=tip+T@b
    if t['anchor']:
        T=np.vstack([T,np.eye(5)[:2]])
        delta=np.vstack([delta,a[:2]])
    G=B.T@B+(t['curve']**2+t['movement']**2)*np.eye(5)
    Z=np.block([[G,T.T],[T,np.zeros((len(T),len(T)))]])
    w=B.T@(r+B@b)+t['movement']**2*a
    sol=np.linalg.solve(Z,np.vstack([w,delta]))
    return sol[:5],T,delta
def run_all():
    rng=np.random.RandomState(3325011)
    rows=[]
    with Pipe('junction/probe') as sim:
        for i in range(512):
            f={'curve':6.,'movement':25.,'passes':2}
            v=dict(task=dict(fit=f),before=rng.uniform(-.3,.3,10).tolist(),seed=rng.uniform(-.26,.26,10).tolist(),
                   res=rng.normal(0,11,(19,2)).tolist(),head=rng.uniform(-14.,14.,2).tolist())
            for k in [False,True]:
                f['anchor']=k
                out=coordinates(np.array(sim(v)['q']))
                alt,T,target=solve(v)
                err=np.max(np.abs(out-alt));c=np.max(np.abs(T@out-target))
                if k:assert np.array_equal(out[:2],coordinates(np.array(v['before']))[:2])
                assert err<1.e-9 and c<1.e-8
                rows.append(dict(id=i,hold=int(k),norm=float(np.linalg.norm(out)),component_error=err,eq_error=c))
    save_csv('analysis/junction_sample/kkt.csv',rows)
    print('PASS',stamp(),len(rows),'systems',max(x['component_error'] for x in rows),max(x['eq_error'] for x in rows))
if __name__=='__main__':os.chdir(root);run_all()

