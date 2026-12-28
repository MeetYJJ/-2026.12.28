#!/usr/bin/python3
"""Post-hoc geometry of the final recorded backbone. No online policy involved."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
from replays import fk
L=88.
tol=1.e-7;tg=1.e-8
def shape(pose):
    v=np.array(pose['q']).reshape(5,2)
    R=np.eye(3);p=np.array([0.,pose['feed']-470.,0.]);parts=[];check=[]
    t=np.linspace(0.,1.,161)[:,None]
    # Independent Rodrigues update using the local bend axis (b,0,a).
    for a,b in v:
        theta=math.hypot(a,b)
        assert theta<=math.radians(25)+tol
        ux,uz=(b/theta,a/theta) if theta>0 else (1.,0.)
        u=R[:,1];n=R@np.array([-uz,0.,ux])
        parts.append((p,u,n,theta))
        # Dense control from integrating the tangent with sinc for stability.
        g=t*theta*.5
        samples=p+L*t*np.sinc(g/math.pi)*(np.cos(g)*u+np.sin(g)*n)
        check.append(samples[:-1])
        p=samples[-1]
        S=np.array([[0.,-uz,0.],[uz,0.,-ux],[0.,ux,0.]])
        R=R@(np.eye(3)+math.sin(theta)*S+(1.-math.cos(theta))*(S@S))
    check=np.vstack(check+[p])
    assert max(abs(p-np.asarray(pose['tip'])))<tol
    return parts,check
def roots(part,c,N):
    p,u,n,th=part
    v=float(N@(p-c));U=float(N@u);V=float(N@n)
    def fun(t):
        if th<1.e-12:return v+L*U*t
        return v+L/th*(U*math.sin(t*th)+2*V*math.sin(.5*t*th)**2)
    def make(t):
        h=.5*t*th
        return t,p+L*t*(math.sin(h)/h if h else 1.)*(math.cos(h)*u+math.sin(h)*n),U*math.cos(2*h)+V*math.sin(2*h)
    ts=[0.,1.]
    if th>1.e-12:
        # tan(th*t) = -U/V with a period of pi, th<=25 degrees.
        a=math.atan2(-U,V)%math.pi
        if 0<a<th:ts.insert(1,a/th)
    ds=[fun(t) for t in ts]
    flat=all(abs(d)<=tol for d in ds) and max(abs(U),abs(V*th))<tg
    found=[make(t) for t,d in zip(ts,ds) if abs(d)<=tol]
    for i,(a,b) in enumerate(zip(ts,ts[1:])):
        da,db=ds[i:i+2]
        if da*db>=0 or min(abs(da),abs(db))<=tol:continue
        for _ in range(47):
            x=.5*(a+b);d=fun(x)
            if (d>0)==(da>0):a=x
            else:b=x
        found.append(make(.5*(a+b)))
    return sorted(found,key=lambda v:v[0]),flat
def classify(parts,xyz,gate,slot):
    c=np.array(gate['center'])
    X,N,Z=map(np.asarray,[gate['x'],gate['normal'],gate['along']])
    assert max(np.abs(np.cross(X,N)-Z))<1.e-10
    levels=(xyz-c)@N;front=levels[-1];base=levels[0]
    spans=base<-tol and front>tol
    result=dict(start=base,end=front,span=int(spans),plane=gate['index'],flat=0,ambiguous=0,
                end_out=0,side_out=0,short_mm='',long_mm='',crossings=0,repeat=0,proper=0)
    prev=-1.;records=[]
    for j,arc in enumerate(parts):
        found,flat=roots(arc,c,N)
        if flat:result.update(flat=1,ambiguous=1)
        for t,p,slope in found:
            h=j+t
            assert abs((p-c)@N)<=tol+1.e-10
            if abs(h-prev)<1.e-12:continue
            prev=h
            x,y=float((p-c)@X),float((p-c)@Z)
            short=.5*gate['gap']-30.-abs(x);length=.5*gate['length']-(30. if slot else 0.)-abs(y)
            if min(abs(short),abs(length))<=tol or abs(slope)<=tg or h*L<=tol or (5-h)*L<=tol:result['ambiguous']=1
            if short< -tol:result['side_out']=1
            if length< -tol:result['end_out']=1
            records.append(dict(link=j+1,t=t,length=L*h,short=x,long=y,short_clear=short,long_clear=length,slope=slope))
    if records:
        result.update(short_mm=min(z['short_clear'] for z in records),long_mm=min(z['long_clear'] for z in records))
    # Every sign change in a fine independent grid must have a zero
    # in that interval, allowing exactly sampled roots at a joint.
    sample=np.flatnonzero(abs(levels)>tol)
    cross=np.flatnonzero(levels[sample[:-1]]*levels[sample[1:]]<0)
    for i in cross:
        assert any(sample[i]/160.-1.e-8<=z['length']/L<=sample[i+1]/160.+1.e-8 for z in records)
    if not records:assert not spans
    if abs(base)<=tol or abs(front)<=tol:result['ambiguous']=1
    result.update(crossings=len(records),repeat=int(len(records)>1),
        proper=int(bool(spans and records and not any(result[k] for k in ('ambiguous','end_out','side_out')))))
    return result,records
def unit():
    u=np.eye(3);plane=dict(center=[0.,0.,0.],x=u[0],normal=u[1],along=u[2],index=2,gap=66.,length=144.)
    s=dict(q=[0.]*10,feed=294.,tip=[0.,264.,0.])
    arcs,xyz=shape(s)
    for offset,slot,key in [([0.,0.,0.],True,'proper'),([0.,0.,0.],False,'proper'),([3.,0.,0.],True,'ambiguous'),
                             ([5.,0.,0.],False,'side_out'),([0.,0.,90.],False,'end_out'),([0.,0.,55.],True,'end_out')]:
        r,pts=classify(arcs,xyz,dict(plane,center=offset),slot)
        assert r[key] and r['span'] and len(pts)==1 and pts[0]['length']==176.
    r,_=classify(arcs,xyz,dict(plane,center=[0.,300.,0.]),False);assert not r['span'] and not r['proper']
    r,_=classify(arcs,xyz,dict(plane,x=u[1],normal=u[0],along=-u[2]),False)
    assert r['flat'] and r['ambiguous']
    a=.4;normal=np.array([math.cos(.2),-math.sin(.2),0.])
    part=(np.zeros(3),u[1],u[0],a)
    high=normal*(L/a)*(math.cos(.2)-1.)
    for delta,count in [(0.,1),(.5,2),(-.5,0)]:
        x,f=roots(part,high+delta*normal,normal)
        assert len(x)==count and not f
    # Analytic arc modes, common endpoints, and independent final positions.
    counts=0
    for kind,seed in [('slot',1700000),('rail',1710000)]:
        for j in range(4):
            w=family('curve_slots',kind+'_'+str(seed+j))
            t=w['witness'][-1];arcs,xyz=shape(t)
            loc=fk(t['q'],t['feed'],True)[0]
            assert np.max(np.abs(np.asarray(loc)-xyz[::160]))<tol
            for q in w['scenes'][3]['gates']:
                row,pts=classify(arcs,xyz,q,kind=='slot')
                assert row['proper'] and encode([row,pts]);counts+=1
    print('PASS',stamp(),counts,'archived witness cuts, tangent, coplanar, joint, bypass and boundary',flush=True)
def stats():
    name='curve_slots'
    checked(name)
    plan,cfg=check_all(name);assert len(plan['methods'])==11 and len(cfg)==4400
    for k in ('portholes-plan','portholes'):
        for s in Path('manifests/'+k+'.lock').read_text().splitlines():
            h,f=s.split('  ',1);assert digest(f)==h
    root0=Path('data/portholes')
    allrows=[];cuts=[];points=[]
    origin=digest('manifests/portholes.lock')
    clock=time.monotonic()
    for entry in cfg:
        tag=entry['tag'];ident=entry['id'];src=entry['file']
        assert digest(src)==entry['hash']
        record=root0/ident/(tag+'.json.gz')
        lock=sha(encode([origin,entry]))
        if record.exists():
            v=read(record)
            assert lock==v['lock'] and sha(encode(v['records']))==v['hash']
            a,b,c=v['records']
        else:
            a=[];b=[];c=[]
            f=family(name,ident);kind=f['type']
            for i,(world,o) in enumerate(zip(f['scenes'],read(src))):
                s=int(o['summary']['success']);k=world['n']
                key=dict(id=ident,idx=i,tag=tag,family=kind,n=k,width=world['width'])
                detail=dict(**key,success=s,status=o['summary']['status'],source=src,source_hash=entry['hash'])
                gates=[]
                if s:
                    t=o['steps'][-1]['state'];arcs,xyz=shape(t)
                    assert t['tip'][1]>=310.
                    for g in world['gates']:
                        row,pts=classify(arcs,xyz,g,kind=='slot')
                        gates.append(row);b.append(dict(**key,**row))
                        c.extend(dict(**key,plane=g['index'],**x) for x in pts)
                assert len(gates)==s*k
                a.append(dict(**detail,complete=int(s and all(y['proper'] for y in gates)),
                    missing=int(any(not u['span'] for u in gates)),**{t:int(any(u[t] for u in gates)) for t in ('repeat','ambiguous','end_out','side_out')}))
            dump(record,dict(lock=lock,hash=sha(encode([a,b,c])),records=[a,b,c]))
        allrows+=a;cuts+=b;points+=c
        if time.monotonic()-clock>=60:
            print(stamp(),len(allrows),'episodes',len(cuts),'planes',flush=True);clock=time.monotonic()
    dest=Path('analysis/portholes')
    assert len(allrows)==26400
    for key,v in [('episodes.csv.gz',allrows),('gates.csv.gz',cuts),('points.csv.gz',points)]:save_csv(dest/key,v)
    groups=collections.defaultdict(list)
    for r in allrows:
        for family,n,w in [('all',0,0),(r['family'],0,0),(r['family'],r['n'],r['width'])]:
            groups[(r['tag'],family,n,w)].append(r)
    out=[]
    for (tag,family,n,w),vals in sorted(groups.items()):
        row=dict(tag=tag,family=family,n=n,width=w,episodes=len(vals))
        row.update({k:sum(r[k] for r in vals) for k in ('success','complete','missing','ambiguous','repeat','end_out','side_out')})
        if family=='all':
            assert row['success']==int(next(r for r in get_csv('analysis/curve_slots/overall.csv') if r['tag']==tag)['successes'])
            print(tag,row['success'],row['complete'],row['end_out'],row['side_out'],row['missing'],flush=True)
        out.append(row)
    save_csv(dest/'report.csv',out)
    print('PASS',stamp(),len(allrows),'runs',len(cuts),'gate checks',len(points),'isolated roots',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='unit':unit()
    elif sys.argv[1]=='stats':stats()
    else:raise ValueError(sys.argv[1])
