#!/usr/bin/python3
"""Alternative analytic contact check for the two failed HG01 pilot insertions.
Use rotational symmetry to reduce distance to a finite arc and a straight line.
No guard, support routine, spatial search, or live controller is called."""
from worlds import *
import numpy as np

def clearance(id,goal):
    n='curve_hull_recheck'
    key='hull_'+str(id)
    scene=family(n,key)['scenes'][8];pin=scene['geom'][-1]
    forward=np.array(pin['h'])-np.array(pin['c'])
    lateral=forward[[0,2]];lateral/=np.linalg.norm(lateral)
    p=np.array(pin['c'])[[0,2]]
    assert pin['tag']=='pin' and np.linalg.norm(p-lateral*np.linalg.norm(p))<1e-8 and abs(forward[1])<1e-8
    f=path(n,n,key,'Hull')
    o=read(f)[8];s=o['summary'];stop=o['steps'][-1]['execution'][-1]
    assert s['status']=='contact' and stop['obj']==len(scene['geom'])-1
    g=o['steps'][8]['plan']['extra'];assert g['gate_ok']
    d=np.array(g['axis']);u=d/np.linalg.norm(d)
    # Every point on the arm is on the side away from the pin, so its
    # closest point along the centre of the pin is always the rounded end.
    assert u@lateral<0
    q=np.array(o['steps'][8]['execution'][-1]['command']['q'])
    assert np.linalg.norm(q[:2]+q[2:4])+np.linalg.norm(q[4:])<1.e-12
    a=np.linalg.norm(q[:2]);R=88./a;D=2*R*(1.-cos(a))
    np.testing.assert_allclose(D,np.linalg.norm(d)/.91,atol=1.e-10)
    m=p@u;v=np.linalg.norm(p-m*u);y=pin['c'][1];r=pin['radius']
    def section(feed):
        j=feed-470+2*R*sin(a)
        h=np.clip(math.atan2(j-y,m-D+R),0.,a)
        x=D-R*(1-cos(h));yp=j-R*sin(h)
        straight_gap=math.sqrt((D-m)**2+(np.clip(y,j,j+264)-y)**2+v*v)-30.-r
        arc_gap=math.sqrt((x-m)**2+(yp-y)**2+v*v)-30.-r
        if straight_gap<arc_gap:x,yp=D,np.clip(y,j,j+264)
        return dict(id=key,feed=feed,straight=straight_gap,arc=arc_gap,lower=min(straight_gap,arc_gap),
                    arc_b=h*R,point_x=x*u[0],point_y=yp,point_z=x*u[1],tip=j+264)
    # The terminal record contains the last safe and first intersecting fractions.
    last=o['steps'][-1]['state']['feed'];end=stop['command']['feed']
    lo=last+(end-last)*stop['safe_t'];hi=last+(end-last)*stop['until_t']
    assert abs(lo-s['feed'])<1.e-9 and section(lo)['lower']>=0 and section(hi)['lower']<=0
    a0,b0=lo,hi
    for t in range(55):
        c=(a0+b0)/2
        if section(c)['lower']>0:a0=c
        else:b0=c
    hit=section(b0)
    assert abs(hit['lower'])<1.e-9
    assert hit['straight']>1.e-6 or hit['arc']>1.e-6
    assert (hit['arc']<hit['straight'])==(stop['link']==1)
    out=dict(**hit,offset=np.linalg.norm(d),angle=a,axial=D,pin_length=np.linalg.norm(p),pin_radius=r,
            pin_x=p[0],pin_y=y,pin_z=p[1],signed_angle_cos=lateral@u,left=lo,right=hi,
            link=stop['link'],source=str(f),digest=digest(f))
    goal.extend(section(s) for s in np.linspace(2.,341.,1357))
    print('PASS',stamp(),key,'clamp',lo,hi,'direct',hit,flush=True)
    return out

if __name__=='__main__':
    os.chdir(root)
    a=[]
    b=[clearance(key,a) for key in (982042,982047)]
    save_csv('analysis/hull_profile/first_contact.csv',b)
    save_csv('analysis/hull_profile/geometric_gap.csv',a)

