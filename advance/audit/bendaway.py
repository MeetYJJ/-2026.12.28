#!/usr/bin/python3
"""Cross-check development strata from geometry, then reconstruct first differences.
Diagnose the price of demanding a clear *straight* corridor through bends.
Does not participate in version selection, and never changes an episode.
"""
from depth import *
import collections
def read_pair(base,name):
    spec,index=check_all(base)
    alt=check_all(name)[1] if base!=name else index
    a={v['id']:v for v in index if v['tag']=='R2'}
    b={v['id']:v for v in alt if v['tag']=='Dual'}
    assert a.keys()==b.keys()
    return spec,a,b
def earliest(A,B):
    for t,(p,q) in enumerate(zip(A['steps'],B['steps'])):
        for attr in 'state points seen new observation'.split():
            assert p.get(attr)==q.get(attr)
        get=lambda z:z.get('plan',{}).get('extra',{}).get('slot',-1)
        if get(p)!=get(q) or p.get('execution')!=q.get('execution'):return t
    assert len(A['steps'])==len(B['steps'])
    assert A['summary']['status']==B['summary']['status']
    return -1
def closest(pts,point,u,d):
    v=np.array([u[0],1.,u[1]])
    proj=np.clip((pts-point)@v/(v@v),0,d)
    sq=np.sum((pts-point-v*proj[:,None])**2,axis=1)
    k=np.argmin(sq)
    return np.sqrt(sq[k])-30,point+v*proj[k],pts[k]
def crossing(arc,t,y0):
    prev=arc['steps'][t]['state']
    if prev['tip'][1]>=y0:return np.array(prev['tip'])
    for s in arc['steps'][t:]:
        for e in s.get('execution') or []:
            nxt=e['command']
            if nxt['tip'][1]>=y0:
                a=0.;b=1.
                for i in range(47):
                    h=(a+b)/2
                    q=(1-h)*np.array(prev['q'])+h*np.array(nxt['q'])
                    feed=(1-h)*prev['feed']+h*nxt['feed']
                    p=fk(q,feed,True)[0][-1]
                    if p[1]>=y0:b=h
                    else:a=h
                assert abs(p[1]-y0)<1e-8
                return p
            prev=nxt
    return None
def reconstruct(M,spec,src,scene,idx,world,t,A,B):
    req=task_request(spec,'R2',scene,src,idx,world)
    ref=M(dict(req,full=True))
    subset(A,ref)
    acc={}
    for f in ref['steps'][:t+1]:
        y=np.array(f['range'])
        o,D=rays(f)
        for pt in o+y[y>0,None]*D[y>0]:
            acc.setdefault(tuple(np.floor(pt/2.6).astype(int)),pt)
    X=np.array(list(acc.values()));p0=np.array(f['state']['tip'])
    assert len(X)==f['points'],(src['id'],idx,t,len(X),f['points'])
    data={'npoints':len(X),'y':p0[1]}
    for lab,arc in [('R2',A),('Dual',B)]:
        part=arc['steps'][t].get('plan',{})
        if part.get('status')!='ok':continue
        u=part['u'];g80=closest(X,p0,u,80)[0]
        g128,p,x=closest(X,p0,u,128)
        cost=.5*min(20,max(0,-g128))
        score=part['score'];near=score if lab=='R2' else part['terms']['near_score']
        res=0
        if lab=='Dual':
            w=part['terms']
            res=max(abs(g128-w['long_gap']),abs(min(g80,20)-w['near_capped']),abs(cost-w['long_cost']),abs(score-near+cost))
            assert res<1.e-6,(src['id'],idx,t,w,g80,g128,cost)
        entry=dict(slot=part['extra']['slot'],ds=part['ds'],ux=u[0],uz=u[1],near=near,far=near-cost,g80=g80,g128=g128,
                cost=cost,residual=res,reach=0,bound=max(0,-g128))
        for prefix,val in [('obstacle',x),('prediction',p)]:
            entry.update({prefix+'_'+s:v for s,v in zip('xyz',val)})
        if arc['summary']['success']:
            r=crossing(arc,t,p[1])
            if r is not None:
                dist=np.linalg.norm(r-x);actual=np.linalg.norm(r-p)
                assert dist>30-1e-6 and actual+g128>=-1e-6
                entry.update(reach=1,offset=actual,first_distance=dist)
                entry.update({'crossing_'+s:v for s,v in zip('xyz',r)})
        data.update({lab+'_'+k:v for k,v in entry.items()})
    return data
def records(split):
    assert split in ('dev','test')
    scene='curve_'+split
    log='curve_look_dev' if split=='dev' else scene
    spec,left,right=read_pair(scene,log)
    assert len(left)==(48 if split=='dev' else 400)
    out=[];details=[]
    with Pipe(spec['program'],cwd=root/'archive'/spec['version']) as M:
        for ident in sorted(left):
            wx=family(scene,ident)
            def load(v):
                assert digest(v['file'])==v['hash']
                return read(v['file'])
            a,b=map(load,(left[ident],right[ident]))
            assert len(a)==len(b)==len(wx['scenes'])==6
            for j,(world,A,B) in enumerate(zip(wx['scenes'],a,b)):
                assert A['stream']==B['stream']
                fam=wx['type'];m=world['n'];w=world['width']
                assert fam in ('port','coil')
                if fam=='port':
                    assert len(world['ports'])==m and all(c['diameter']==w for c in world['ports'])
                    assert sum(z['tag']=='port' for z in world['geom'])==sum(c['facets'] for c in world['ports'])
                else:assert sum(z['tag']=='pin' for z in world['geom'])==m
                assert m==wx['counts'][j//3] and w==wx['widths'][j%3]
                t=earliest(A,B)
                x,y=A['summary'],B['summary']
                d=int(y['success'])-int(x['success'])
                row=dict(id=ident,idx=j,type=fam,n=m,width=w,delta=d,tick=t,diff=int(t>=0),R2=x['status'],Dual=y['status'])
                out.append(row)
                if d:
                    assert t>=0
                    extra=reconstruct(M,spec,left[ident],scene,j,world,t,A,B)
                    details.append(dict(row,**extra))
                    if len(details)%15==0:print(stamp(),len(details),ident,j,flush=True)
    folder=Path('analysis/mechanisms')/('density_'+split)
    cells=list(get_csv(folder/'cells.csv'))
    stat=[]
    for key in sorted(set((r['type'],r['n'],r['width']) for r in out)):
        subset0=[r for r in out if (r['type'],r['n'],r['width'])==key]
        tag,count,width=key
        [ref]=[r for r in cells if r['family']==tag and r['ref']=='Dual' and r['other']=='R2'
               and int(r['count'])==count and r['width']!='all' and float(r['width'])==width]
        totals=collections.Counter(r['delta'] for r in subset0)
        assert [int(ref[k]) for k in ('plus','minus','n')]==[totals[1],totals[-1],len(subset0)]
        stat.append(dict(family=tag,count=count,width=width,n=len(subset0),changes=sum(s['diff'] for s in subset0),plus=totals[1],minus=totals[-1]))
    fields=list(dict.fromkeys(k for r in details for k in r))
    save_csv(folder/'first_turn.csv.gz',out)
    save_csv(folder/'verified_cells.csv',stat)
    save_csv(folder/'bendaway.csv',[{k:r.get(k,'') for k in fields} for r in details])
    print(stamp(),'verified cells including counts from geometry',len(stat),'differences',sum(r['diff'] for r in out),'of',len(out))
    print('max score and margin residual',max(v['Dual_residual'] for v in details if 'Dual_residual' in v))
    print('net',[(z,k,sum(r['delta']==k and (r['n']==2)==z for r in out)) for z in (True,False) for k in (1,-1)])
    keep=[r for r in details if r['delta']==-1 and r.get('R2_reach') and r['R2_bound']>0]
    print('PASS',stamp(),'avoided projected obstruction',len(keep),'of',sum(r['delta']==-1 for r in out))
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:records(k)

