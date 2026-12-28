#!/usr/bin/python3
"""Independent clearance brackets for the true front plate, not an online test.
A supporting plane of distance to a convex solid, and the curvature bound of
each arc, enclose the spatial minimum. The path variable is sampled separately.
"""
from pathlib import Path
import sys,collections,itertools,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import numpy as np
from scipy.spatial.transform import Rotation
from math import sin,cos,hypot
def pose(v):
    return np.asarray(v['q'],float).reshape((5,2)),float(v['feed'])
def blend(a,b,t):
    qa,sa=pose(a);qb,sb=pose(b)
    return dict(q=(1-t)*qa+t*qb,feed=(1-t)*sa+t*sb)
class Shape:
    def __init__(self,x):
        q,s=pose(x);self.s=s
        r=np.eye(3);o=np.array([0.,s-470.,0.])
        self.X=[];self.T=[];self.H=[];self.b=[]
        for z,u in q:
            v=np.array([u,0.,z]);a=hypot(u,z)
            p=r[:,1]
            w=np.cross(v/ max(a,1.e-30),[0.,1.,0.])
            h=r@w
            self.X.append(o);self.T.append(p);self.H.append(h);self.b.append(a)
            o=o+88*(np.sinc(a/np.pi)*p+.5*a*np.sinc(.5*a/np.pi)**2*h)
            r=r@Rotation.from_rotvec(v).apply(np.eye(3)).T
        self.tip=o;self.X=np.array(self.X);self.T=np.array(self.T)
        self.H=np.array(self.H);self.b=np.array(self.b)
        if 'tip' in x:assert np.linalg.norm(self.tip-x['tip'])<1.e-8
        assert np.max(self.b)<=np.deg2rad(25)+1.e-10
    def value(self,j,t):
        a=(self.b[j]*t)[:,None];m=np.sinc(.5*a/np.pi)
        v=np.cos(a)*self.T[j]+np.sin(a)*self.H[j]
        return self.X[j]+88*t[:,None]*(np.sinc(a/np.pi)*self.T[j]+.5*a*m*m*self.H[j]),v
class Portal:
    def __init__(self,w):
        p=w['ports'][0]
        self.c=np.array(p['c'])
        self.size=p['diameter']*.5
        self.h=.5*p['thickness']
        self.off=5
        self.ob=w['geom'][5:5+p['facets']]
        # Serialized r[k] is the k-th local axis in the world frame.
        self.norm=np.array([np.asarray(x['r'])[0] for x in self.ob])
        assert len(self.norm)==p['facets'] and np.abs(self.norm[:,1]).max()<1.e-10
        assert np.linalg.norm(self.c[[0,2]])<12.001
        for r,n in zip(self.ob,self.norm):
            assert np.allclose(np.array(r['c'])-self.c,n*(160+.5*self.size),atol=1.e-10,rtol=0)
            assert np.allclose(r['h'],[160-.5*self.size,self.h,318.],rtol=0,atol=1.e-10)
            assert np.allclose(np.asarray(r['r'])[1],[0,1,0],atol=1.e-10,rtol=0)
            assert r['radius']==0
    def bound(self,x,tol=2.e-8):
        arm=Shape(x)
        # Each box is an extrusion of a half space over the plate thickness,
        # restricted to the finite radial and tangential extents checked below.
        j=np.repeat(np.arange(5),8);t=np.tile((np.arange(8)+.5)/8,5)
        span=88./16;top=1.e6;best=None
        for iteration in range(40):
            p,v=arm.value(j,t)
            r=p-self.c
            assert np.linalg.norm(r[:,[0,2]],axis=1).max()+span<317.99
            lateral=np.maximum(0.,self.size-r@self.norm.T)
            y=r[:,1:2];signed=np.sign(y)*np.maximum(0.,np.abs(y)-self.h)
            d=np.hypot(lateral,signed)
            # Convex distance has a supporting plane at the midpoint.
            # Its change along the tangent is the following subgradient.
            slope=(-lateral*(v@self.norm.T)+signed*v[:,1:2])/np.maximum(1.e-30,d)
            lower=np.maximum(0.,d-span*np.abs(slope)-(.5*span*span/88.)*arm.b[j,None])
            a,b=np.unravel_index(np.argmin(d),d.shape)
            if d[a,b]<top:
                top=d[a,b];w=p[a]
                best=dict(x=w[0],y=w[1],z=w[2],link=int(j[a])+1,part=t[a],obj=b+self.off)
                box=self.ob[b]
                dd=np.linalg.norm(np.maximum(np.abs(np.array(box['r'])@(w-box['c']))-box['h'],0))
                assert abs(dd-top)<2.e-10
            cur=lower.min();assert top>=cur-1.e-10
            if top-cur<=tol:
                return dict(lo=cur-30.-1.e-10,hi=top-30.+1.e-10,**best)
            keep=lower.min(axis=1)<=top+1.e-10
            j=np.repeat(j[keep],2);t=np.repeat(t[keep],2)
            span*=.5;t[::2]-=span/88.;t[1::2]+=span/88.
            assert len(j)<100000
        raise RuntimeError('gap bracket did not converge')
PAIRS={'UniformKeep':'UniformHand','UniformReady':'UniformHandEarly','Keep':'Hand','Ready':'HandEarly'}
def source_episode(r):
    assert digest(r['file'])==r['sha']
    return read(r['file'])[int(r['idx'])]
def cases_of(name):
    a=list(get_csv(Path('analysis',name,'branches.csv.gz')))
    lookup={(z['id'],z['tag'],z['idx']):z for z in a}
    for z in a:
        if z['tag'] not in PAIRS or int(z['idx'])>=8 or z['hit']!='near':continue
        o=lookup[z['id'],PAIRS[z['tag']],z['idx']]
        yield z,o
def inspect(name):
    base=Path('analysis',name);report=[];curve=[];samples=[]
    for v,c in cases_of(name):
        x=source_episode(v);b=source_episode(c);idx=int(v['idx'])
        w=family(name,v['id'])['scenes'][idx]
        g=Portal(w)
        r=int(v['release']);assert r==int(c['release'])>=0
        at=len(x['steps'])-1
        def actions(t):return [o['command'] for o in t.get('execution',[])]
        div=next((j for j,(e,f) in enumerate(zip(x['steps'],b['steps'])) if actions(e)!=actions(f)),None)
        f=x['steps'][at];last=f['execution'][-1]
        start=f['state'] if len(f['execution'])==1 else f['execution'][-2]['command']
        end=last['command']
        assert last['obj']-5 in range(len(g.ob))
        s=last['safe_t'];u=last['until_t']
        assert 0<=s<=u<=1
        assert np.linalg.norm(pose(last['stop'])[0]-pose(blend(start,end,s))[0])<1.e-9
        actual=[('edge_start',start),('truncated',last['stop']),('monitored',blend(start,end,u)),('requested',end)]
        base_rec=dict(id=v['id'],idx=idx,tag=v['tag'],other=c['tag'])
        effect=dict(**base_rec,release=r,at=at,after=at-r,delivery=start['feed'],dest=end['feed'],via=int(len(f['execution'])>1),
                    divergent=div,link=last['link']+1,obj=last['obj'],safe=s,contact=u,
                    again=c['hit'],status=v['status'],other_status=c['status'],file=v['file'],hash=v['sha'])
        for key,y in actual:
            result=g.bound(y)
            samples.append(dict(**base_rec,where=key,**result))
            effect[key+'_hi']=result['hi'];effect[key+'_lo']=result['lo']
            if key=='monitored':
                effect['found_link']=result['link'];effect['found_obj']=result['obj']
                effect['confirmed']=int(result['hi']<0)
        report.append(effect)
        if name=='curve_junction_val' and (v['id'],idx,v['tag'])==('elbow_1822000',0,'UniformKeep'):
            assert div==r==at and f['state']==b['steps'][at]['state']
            for label,m in [(v['tag'],x),(c['tag'],b)]:
                p=m['steps'][at];assert len(p['execution'])==1
                o=p['execution'][0]
                for t in sorted(set(np.linspace(0.,1.,61).tolist()+[s,u])):
                    a=blend(start,o['command'],t)
                    d=g.bound(a)
                    arm=Shape(a)
                    q=pose(a)[0];q0=pose(start)[0]
                    curve.append(dict(tag=label,id=v['id'],idx=idx,slot=p['plan']['extra']['slot'],tick=at,time=t,
                      feed=a['feed'],proximal=np.linalg.norm(q[:2]-q0[:2]),distal=np.linalg.norm(q[2:]-q0[2:]),
                      tip_y=arm.tip[1],tip_x=arm.tip[0],tip_z=arm.tip[2],first_unsafe=u,safe=s,executed=int(t<=o.get('safe_t',1.)),**d))
    if report:
        save_csv(base/'held_contacts.csv',report);save_csv(base/'held_brackets.csv',samples)
    if curve:save_csv(base/'held_edge.csv',curve)
    counts=collections.Counter((e['tag'],e['link'],e['status']) for e in report)
    dump(base/'held_summary.json',dict(source=digest(__file__),branches=digest(base/'branches.csv.gz'),n=len(report),
          verified=sum(e['confirmed'] for e in report),link_match=sum(e['link']==e['found_link'] for e in report)))
    print('PASS',stamp(),name,'matched',len(report),'contacts or stops',dict(counts),read(base/'held_summary.json'),flush=True)
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:inspect(k)

