#!/usr/bin/python3
"""Analytic counterexamples to finite-ray and all-straight-line blocking."""
from cert import *
def natural_controls():
    u=np.r_[math.cos(math.pi/12),math.sin(math.pi/12)]*.415
    b=np.r_[u[0],1.,u[1]]
    f=b/np.linalg.norm(b)
    x=np.cross(f,[0.,0.,1.]);x/=np.linalg.norm(x)
    z=np.cross(x,f)
    def ring(p,x,z,r,n=80):
        return [p+r*(np.cos(t)*x+np.sin(t)*z) for t in np.arange(n)*(2*np.pi/n)]
    A=np.eye(3)[0];B=np.eye(3)[2]
    # Rigid 30 mm sphere centred at p+yb clears the perpendicular ring by >0.10 mm.
    fringe=np.array([q for r in [30.15,40.,55.,75.,95.,115.,135.] for q in ring(52*b,x,z,r)])
    # Parabola in the x-y plane with curvature everywhere <= gamma. At
    # y=40 a point on this ring has squared distance >= R1^2+
    # (1-R1*gamma)(y-40)^2. At 80 the tip slope Lipschitz inequality
    # gives d >= R2/sqrt(1+(40*gamma)^2) for the second ring.
    gamma=.00493
    r1=30.02;r2=30.61
    assert gamma<np.deg2rad(25)/88. and r1>30 and 1-r1*gamma>0 and r2/np.hypot(1,40*gamma)>30
    arc=np.array(ring([800*gamma,40,0],A,B,r1)+ring([0,80,0],A,B,r2))
    # Plane with a radial opening exactly tangent to the strict 28.5 mm test.
    # Keep the cardinal tangent exactly representable; avoid rounding
    # trigonometric radii a few ulps below the threshold.
    tangent=np.array(ring([0.,48.,0.],A,B,28.5+1.e-10))
    tangent[0]=[28.5,48.,0.]
    wall=np.array([[i,44.,j] for i in range(-68,69,4) for j in range(-68,69,4)])
    return dict(misaligned=(fringe,b),bend=(arc,None),tangent=(tangent,None),wall=(wall,None),empty=(np.empty((0,3)),None))
def measure(z,b,H=80):
    if not len(z):return float('inf')
    t=np.clip(z@b/(b@b),0,H)
    return np.linalg.norm(z-t[:,None]*b,axis=1).min()
def rays():
    # At the initial centred, axially aligned state, the five special
    # headings are all the axis if history is axial. Include duplicates.
    return [np.array([0.,1.,0.])]*5+[np.array([r*math.cos(t),1.,r*math.sin(t)])
            for r in [.16,.32,.51,.78] for t in np.arange(12)*math.pi/6]
def examples(verbose=False):
    with Pipe('corridor/fixture') as sim:
        rows=[]
        for k,(pts,b) in natural_controls().items():
            e=sim(dict(p=[0,0,0],cloud=pts.tolist(),h=80.,echo=True))
            z=np.array(e.get('cloud',[]))
            best=max(measure(z,d) for d in rays())
            if b is not None:assert measure(pts,b)>30.
            got=[]
            for mode in ('dense','line','arc'):
                a=e[mode];stop=a.get('stop')==mode;got.append(stop)
                if stop and mode!='dense':check_disk(a,z,[0.,0.,0.],80.,mode)
                rows.append(dict(case=k,method=mode,ray_stop=int(best<28.5),finite_best=best if len(z) else '',
                    conditional_stop=int(stop),tests=a['tests'],margin=a.get('margin',''),leaves=len(a.get('cells',[])),
                    reason=a.get('stop') or (a.get(mode) or a.get('line',{})).get('reason','sample_clear')))
            print(stamp(),k,len(z),round(best,5),got,e['line']['line'],e['arc'].get('arc'),flush=True)
            if verbose:continue
            if k=='misaligned':assert best<28.5 and not got[1] and not got[2]
            if k=='bend':assert best<28.5 and got[1] and not got[2]
            if k=='empty':assert not any(got)
            if k=='tangent':assert best==28.5 and not got[1] and not got[2]
            if k=='wall':assert all(got)
        if verbose:return
        save_csv('analysis/corridor/check_cases.csv',rows)
        checks=0
        rng=np.random.RandomState(1643)
        for j in range(64):
            p=rng.uniform(-35,35,3);h=rng.uniform(10.,80.)
            pts=p+np.c_[rng.uniform(-90,90,100),rng.uniform(5,h+10,100),rng.uniform(-90,90,100)]
            out=sim(dict(p=p.tolist(),cloud=pts.tolist(),h=h,echo=True))
            z=np.asarray(out['cloud'])
            for mode in ['line','arc']:
                row=out[mode]
                if row.get('stop'):
                    check_disk(row,z,p,h,mode)
                    for i in range(96):
                        a=rng.uniform(-math.pi,math.pi);r=.94*math.sqrt(rng.rand())
                        assert measure(z-p,np.r_[r*math.cos(a),1.,r*math.sin(a)],h)<28.5;checks+=1
                elif row.get(mode,{}).get('reason')=='free_line':
                    w=row[mode]['open']
                    assert measure(z-p,np.r_[w[0],1.,w[1]],h)>=28.5-1.e-9
    assert checks>0
    print('PASS',stamp(),'certificate re-evaluation, independent lines',checks,flush=True)
if __name__=='__main__':
    os.chdir(root)
    examples(len(sys.argv)>1)
