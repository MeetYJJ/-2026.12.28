#!/usr/bin/python3
"""Independent replay and verification of every certified slope cell."""
from pathlib import Path
import math,sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/f) for f in ('scripts','stop')]
from replays import subset
from spatial import rebuild,independent
from inference import *
from scipy.spatial import cKDTree
M=.94
def check_disk(out,pts,p,H,mode):
    # Reconstruct the exact dyadic partition from leaf addresses only.
    # Ignore all stored centres and U when checking coverage and clearance.
    C=(math.pi*5/36)/88*math.sqrt((1+M*M)**3) if mode=='arc' else 0.
    assert out['stop']==mode and abs(out['C']-C)<1.e-14 and abs(H-out['H'])<1.e-8
    assert 0<H<=80 and out[mode]['reason']=='covered' and out['line']['reason']=='covered'
    leaf=out['cells'];n=len(leaf)
    assert n>0 and len({r['code'] for r in leaf})==n==out[mode]['leaves']
    ids={r['code']:i for i,r in enumerate(leaf)}
    stack=[(1,0,0,0)];checked=0;seen=0;v=np.empty((n,2));a=np.empty(n)
    while stack:
        code,d,ix,iz=stack.pop()
        L=2**d
        # In radius-normalised integer units, [2*i-L,2*i+2-L].
        def nearest(i):return max(0,2*i-L,L-2-2*i)
        if nearest(ix)**2+nearest(iz)**2>L**2:continue
        checked+=1
        if code in ids:
            i=ids[code]
            v[i]=[M*(2*ix+1-L)/L,M*(2*iz+1-L)/L];a[i]=M/L;seen+=1
        else:
            assert d<8,(code,ix,iz)
            stack.extend((4*code+2*i+j,d+1,2*ix+i,2*iz+j) for i in [0,1] for j in [0,1])
    assert seen==n and checked==out[mode]['nodes']<=255
    assert np.max(np.abs(v-np.array([q['v'] for q in leaf])))<1.e-12
    assert np.max(np.abs(a-np.array([q['a'] for q in leaf])))<1.e-12
    raw=np.asarray(pts);assert len(raw)>0
    z=np.array([q['sample'] for q in leaf]);t=np.array([q['t'] for q in leaf])
    assert np.all((t>=0)&(t<=H+1.e-9))
    dist,idx=cKDTree(raw).query(z)
    assert dist.max()<1.e-8
    # Enumerate the four *actual corners*, using the raw reconstructed return.
    d=raw[idx]-np.asarray(p)
    corners=v[None,:,:]+a[None,:,None]*np.array([[-1,-1],[1,-1],[-1,1],[1,1]])[:,None,:]
    residual=np.sum((d[None,:,::2]-t[None,:,None]*corners)**2,axis=-1)+(d[:,1]-t)**2
    cert=np.sqrt(np.max(residual,axis=0))+.5*C*t*(H-t)
    error=np.max(np.abs(cert-np.array([q['U'] for q in leaf])))
    assert error<1.e-8 and cert.max()<28.5-9.9e-8
    assert abs(out['margin']-28.5+cert.max())<1.e-8
    return dict(leaves=n,checks=checked,margin=28.5-cert.max(),unique=len(set(idx)),sample_error=dist.max(),bound_error=error)
def verify_batch(name):
    cfg,index=check_all(name)
    checked(name)
    src=verify(cfg['version'])[0]
    base=Path('analysis')/name
    entries={(v['id'],v['tag']):v for v in index}
    records=[];clock=time.monotonic();old=0
    folder=Path('data/corridor_checks')/name
    code=[digest(t) for t in ('corridor/cert.py','stop/spatial.py','scripts/replays.py')]
    with Pipe(cfg['program'],cwd=src) as replay:
        for x in get_csv(base/'prefixes.csv.gz'):
            mode=x['reason']
            if mode not in ('line','arc','cover'):continue
            k=x['id'];tag=x['tag'];h=entries[k,tag];i=int(x['idx'])
            assert digest(h['file'])==h['hash']==x['sha']
            loc=folder/(k+'_'+str(i)+'_'+tag+'.json.gz')
            lock=sha(encode([code,h,x]))
            if loc.exists():
                a=read(loc);assert a['lock']==lock and sha(encode(a['record']))==a['hash']
                records.append(a['record']);old+=1;continue
            w=family(h['set'],k)['scenes'][i]
            req=task_request(cfg,tag,h['set'],h,i,w)
            o=replay(dict(req,full=True))
            subset(read(h['file'])[i],o)
            final=o['steps'][-1];p=final['state']['tip'];data=rebuild(o['steps'])
            z=final['plan']['extra'];assert z['stop']==mode
            row=dict(id=k,tag=tag,mode=mode,idx=i,tick=x['tick'],returns=len(data),source=x['file'],sha=x['sha'],
                     sample_error='',bound_error='',leaves='',checks='',margin='',unique='')
            if mode=='cover':
                r=z['radius'];dy=z['delta']
                assert r==dy*.94+11 and p[1]+dy<=310
                depth,count,gap=independent(data,p,dy,r)
                row.update(checks=count,margin=gap)
            else:row.update(check_disk(z,data,p,min(80.,310-p[1]),mode))
            # Store Python scalars only, including on old NumPy versions.
            row={k:(v.item() if isinstance(v,np.generic) else v) for k,v in row.items()}
            records.append(row)
            dump(loc,dict(lock=lock,record=row,hash=sha(encode(row))))
            if time.monotonic()-clock>=50:
                print(stamp(),name,'certificates',len(records),'reused',old,flush=True);clock=time.monotonic()
    assert len(records)>0
    save_csv(base/'certificates.csv',records)
    print('PASS',stamp(),name,len(records),'positive obstructions',sum(r['returns'] for r in records),'measured returns',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for x in sys.argv[1:]:verify_batch(x)
