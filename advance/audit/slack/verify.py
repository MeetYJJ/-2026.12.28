#!/usr/bin/python3
"""Diagnostic only. Independently ray-cast and certify all positive lower bounds."""
from pathlib import Path
import csv,sys,os,math,collections,gzip,time
root=Path(__file__).resolve().parents[2]
os.chdir(root);sys.path[:0]=[str(root/x) for x in ('audit','scripts')]
import numpy as np
from scipy.spatial import cKDTree
from metrics import read,digest,Pipe,save_csv,stamp,dump,sha,encode
from depth import rays,box,pipe
C=(math.pi*5./36.)*math.sqrt((1+.94**2)**3)/88.
EXE='audit/slack/trace'
OUT=Path('analysis/slack')
def locks(name):
    for line in Path('manifests',name+'.lock').read_text().splitlines():
        h,p=line.split('  ',1)
        assert digest(p)==h,p
def cloud(world,steps,ans):
    P=[];error=0;masked=0
    norms=ans.pop('ranges')
    assert len(norms)==len(steps)
    for frame,val in zip(steps,norms):
        x,D=rays(frame)
        q=np.full(len(D),np.inf)
        for prim in world['geom']:(pipe if prim['radius'] else box)(q,x,D,prim)
        q[(q>600)|(q<=0)]=-1.
        v=np.asarray(val);yes=v>0
        assert len(v)==len(D)==3072 and yes.sum()==frame['observation']['valid']
        if yes.any():error=max(error,float(np.max(abs(v[yes]-q[yes]))))
        masked+=int(((q>0)&~yes).sum())
        P.append(x+q[yes,None]*D[yes])
    # Use only measured rays. Missing values were not returned by the virtual camera.
    assert error<1.e-8,error
    raw=np.vstack(P)
    ids=np.asarray(ans.pop('index'))
    assert len(raw)==ans['all'] and len(ids)==ans['filtered'] and np.all(np.diff(ids)>0)
    assert np.max(np.abs(np.asarray(steps[-1]['state']['tip'])-ans['origin']))<1.e-9
    return raw,raw[ids],error,masked
def bernstein(x,H,w,L):
    """On u in [0,1], certify ||x - H*u*a||^2 - (L - C*H^2*u*(1-u)/2)^2 > 0.
    Power to Bernstein basis followed by de Casteljau bisection. This does not
    use the reference solver's point-to-segment / end-slack interval bound."""
    a=np.array([w[0],1.,w[1]]);k=.5*C*H*H
    assert np.linalg.norm(w)<=.94 and 0<H<=80 and L>28.5 and L-k/4>0
    c0=np.einsum('ij,ij->i',x,x)-L*L
    c1=-2*H*(x@a)+2*L*k;c2=H*H*np.dot(a,a)-2*L*k-k*k
    c3=2*k*k;c4=-k*k
    B=np.column_stack([c0,c0+c1*.25,c0+c1*.5+c2/6,c0+.75*c1+.5*c2+c3*.25,c0+c1+c2+c3+c4])
    count=0;minimal=math.inf
    for level in range(48):
        count+=len(B)
        fine=B.min(axis=1)>1.e-9
        if fine.any():minimal=min(minimal,float(B[fine].min()))
        B=B[~fine]
        if not len(B):return dict(splits=level,count=count,minpoly=minimal)
        assert np.min(B[:,[0,-1]])>0
        assert len(B)<500000
        left=[];right=[]
        for j in range(5):
            left.append(B[:,0]);right.append(B[:,-1])
            if j<4:B=(B[:,1:]+B[:,:-1])*.5
        B=np.vstack([np.column_stack(left),np.column_stack(right[::-1])])
    raise RuntimeError("Bernstein bound did not close")
def proof(ans,Y):
    """Reconstruct the larger tree from leaf addresses only."""
    g=ans['wide'];assert ans['stop']=='wide' and g['reason']=='covered'
    records={c['code']:c for c in ans['cells']}
    assert len(records)==len(ans['cells'])>0
    stack=[(1,0,0,0)];visited=0;seen=set();bound=-math.inf
    idx=cKDTree(Y);p=np.array(ans['origin'])
    while stack:
        code,d,i,j=stack.pop();L=2**d
        m=max(0,L-2*i-2,2*i-L);n=max(0,L-2*j-2,2*j-L)
        if m*m+n*n>L*L:continue
        visited+=1
        if code in records:
            seen.add(code)
            r=records[code];err,k=idx.query(r['sample'])
            assert err<1.e-8 and 0<=r['t']<=ans['H']
            t=r['t']
            U=max(np.linalg.norm(Y[k]-p-t*np.array([.94*(2*u/L-1),1.,.94*(2*v/L-1)]))
                  for u in [i,i+1] for v in [j,j+1])+C*.5*t*(ans['H']-t)
            assert U<28.5-9.e-8 and abs(U-r['U'])<1.e-8
            bound=max(bound,float(U))
        else:
            assert d<14
            stack.extend((code*4+2*u+v,d+1,2*i+u,2*j+v) for u in [0,1] for v in [0,1])
    assert seen==set(records) and visited==g['nodes']<=8191
    return 28.5-bound
def check(r,steps,w,proc):
    t=int(r['time']);k=int(r['idx'])
    q=steps[:t+1];f=q[-1]
    z=f['plan']['extra']
    if r['reason']!='stopped':z=z['gate']
    prefix=[dict(q=a['state']['q'],feed=a['state']['feed'],n=a['points']) for a in q]
    ans=proc(dict(scene=dict(geom=w['geom']),prefix=prefix))
    assert z['line']==ans['line'] and z['arc']==ans['arc'],(r,z['line'],ans['line'],z['arc'],ans['arc'])
    assert (ans['arc']['reason']=='covered')==(r['reason']=='stopped')
    assert abs(min(80.,310.-ans['origin'][1])-ans['H'])<1.e-10
    raw,kept,err,miss=cloud(w,q,ans)
    d=dict(**r,initial=ans['arc']['reason'],H=ans['H'],filtered=len(kept),all=len(raw),
           ray_max=err,masked=miss,wide=ans.get('wide',{}).get('reason','not_needed'),
           wide_count=ans.get('wide',{}).get('nodes',''),tried=ans.get('tried',''),unclear=ans.get('unclear',''),
           improved=int(ans.get('stop')=='wide'),wide_gap='')
    if d['improved']:d['wide_gap']=proof(ans,kept)
    for name,pts in [('kept',kept),('raw',raw)]:
        ok=name+'_v' in ans
        v=ans.get(name+'_v',['','']);lo=ans.get(name+'_low','')
        info=bernstein(pts-np.asarray(ans['origin']),ans['H'],v,lo-5.e-8) if ok else {}
        for a,item in dict(valid=int(ok),x=v[0],z=v[1],low=lo,**{k:info.get(k,'') for k in ['splits','count','minpoly']}).items():
            d[name+'_'+a]=item
    assert d['raw_valid']<=d['kept_valid'] and d['improved']+d['kept_valid']<=1
    return d,ans


def aggregate(rows):
    by=collections.defaultdict(list);records=[]
    for r in rows:
        for key in set(['all',r['family']]):
            scopes=['all',r['reason']]
            if int(r['added']):scopes+=['risk_added']
            if int(r['recovered']):scopes+=['success_gained']
            if r['blocked']:scopes+=['barrier_'+str(r['blocked'])]
            for q in scopes:by[key,q].append(r)
    for (family,q),a in sorted(by.items()):
        z=dict(family=family,group=q,n=len(a))
        for k in ('improved','kept_valid','raw_valid','added','recovered','later','never','masked','all','filtered'):
            z[k]=sum(int(t[k]) for t in a)
        z['unknown']=sum(int(t['kept_valid']==t['improved']==0 and t['reason']!='stopped') for t in a)
        z['coverage']=sum(t['reason']=='stopped' for t in a)
        z['max_depth_error']=max(t['ray_max'] for t in a)
        assert z['unknown']+z['kept_valid']+z['improved']+z['coverage']==z['n']
        records.append(z)
    return records
def run(name,trial=False):
    assert name in ['curve_'+a+'_'+b for a in ['corridor','direct'] for b in ['val','test']]
    locks('slack-plan')
    if not trial:locks('slack')
    p=Path('analysis')/name/'discrepancies.csv.gz'
    with gzip.open(p,'rt') as f:rows=[r for r in csv.DictReader(f) if r['ref']=='Line' and r['other']=='Arc']
    assert len(set((r['id'],r['idx']) for r in rows))==len(rows)>0
    if name.endswith('_val'):assert len(rows)==(16 if 'corridor' in name else 473)
    if trial:
        groups=collections.defaultdict(list)
        for r in rows:groups[r['reason'],r['added']].append(r)
        rows=[v for g in groups.values() for v in g[:3]]
    code=[digest(t) for t in (EXE,'audit/slack/verify.py','audit/depth.py','config/arm.json','scripts/replays.py',p)]
    req={};hist=[];start=time.monotonic()
    with Pipe(EXE) as run:
        for i,r in enumerate(rows):
            ident=r['id'];k=int(r['idx']);src=r['source']
            geo=Path('data/scenes')/name/(ident+'.json.gz')
            if ident not in req:
                g=read(geo);o=read(src)
                assert digest(src)==r['sha']
                req={ident:(g,o,digest(geo))}
            g,o,h=req[ident]
            sig=sha(encode([r,code,h]))
            store=Path('data/slack')/name/(ident+'_'+str(k)+'.json.gz')
            if trial:store=Path('review/limits')/name/store.name
            if store.exists():
                old=read(store)
                assert old['key']==sig and sha(encode(old['pair']))==old['hash']
                row=old['pair'][0]
            else:
                w=g['scenes'][k]
                row,u=check(r,o[k]['steps'],w,run)
                value=[row,u]
                dump(store,dict(key=sig,hash=sha(encode(value)),pair=value))
            hist.append(row)
            if trial or time.monotonic()-start>=50:
                print(stamp(),name,len(hist),'/',len(rows),'original/extended/witness/raw/error',
                    sum(e['initial']=='covered' for e in hist),*[sum(e[k] for e in hist) for k in ('improved','kept_valid','raw_valid')],
                    max(e['ray_max'] for e in hist),flush=True)
                start=time.monotonic()
    directory=OUT/('pilot' if trial else 'main')/name
    save_csv(directory/'details.csv.gz',({k:r[k] for k in sorted(r)} for r in hist))
    report=aggregate(hist)
    save_csv(directory/'result.csv',report)
    print('PASS',stamp(),name,next(r for r in report if r['family']==r['group']=='all'),flush=True)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='check':
        try:
            bernstein(np.array([[.1,0,1.]]),80.,[0,0],28.501)
        except AssertionError:pass
        else:raise AssertionError('false positive')
        assert bernstein(np.array([[20,40,0.],[30.,.0,.0]]),80.,[0,0],28.501)['splits']>0
        for name in ('curve_direct_val','curve_corridor_val'):run(name,True)
    else:
        assert mode=='run' and len(sys.argv)>2
        for name in sys.argv[2:]:run(name)

