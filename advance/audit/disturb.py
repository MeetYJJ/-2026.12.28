#!/usr/bin/python3
"""Mechanism audit conditional on the published frozen snapshot corpus."""
import math
from metrics import *
out=Path('analysis/disturb')
methods=['P0','noNoise','noGuide','randomDir']
def mag(a):
    return math.sqrt(sum(z*z for z in a))
def check(p,f,g,s):
    assert p['a']==f['a']==s['a'] and p['ref']==f['ref']==s['ref']
    assert p['guide']==f['guide'] and p['eps']==s['eps']==g['eps']
    assert abs(mag(p['guide'])-mag(s['guide']))<2e-10 and not any(f['eps']) and not g['a']
    assert p['ds']==f['ds']==g['ds']==s['ds']
    assert p['trial']==f['trial']==g['trial']==s['trial']
    assert max(abs(x-e-y) for x,e,y in zip(p['q'],p['eps'],f['q']))<1.e-12
def getcase(m,k,q):
    if k<0:return ('missing',-1,0,0.,-1)
    u=m['options'][k]
    x=u['check']
    if x['status']=='arrived':assert not x['risk']
    j=mag([a-b for a,b in zip(u['end']['q'],q)])
    return (x['status'],u['order'],x['gain'],j,x['bridges'])
def assess(z,r):
    raw=z['output'];m=raw['methods'];q=raw['state']['q']
    rows=[]
    def add(i,kind,tag,a,b):
        direct=a[0]=='arrived' and b[0]=='arrived' and a[4]==0 and b[4]==0
        rows.append(dict(id=r['id'],slot=r['slot'],stage=kind,k=i,other=tag,left=a[1],right=b[1],
           status=a[0],against=b[0],d=a[2]-b[2],actual=a[2],other_gain=b[2],both=int(direct),
           q=a[3] if direct else '',q2=b[3] if direct else '',dq=a[3]-b[3] if direct else '',
           rescues=int(a[2]>0 and b[2]==0),losses=int(b[2]>0 and a[2]==0),
           more=int(direct and a[3]>b[3]+1e-9),vain=int(direct and a[3]>b[3]+1.e-9 and a[2]<=b[2]),
           lost_more=int(direct and a[3]>b[3]+1e-9 and a[2]<b[2])))
    for v in methods:
        assert len(m[v]['trials'])==135
    for i,seq in enumerate(zip(*(m[t]['trials'] for t in methods))):
        check(*seq)
        data=[getcase(m[t],item['accepted'],q) for t,item in zip(methods,seq)]
        for tag,b in zip(methods[1:],data[1:]):add(i,'trial',tag,data[0],b)
    data=[getcase(m[t],m[t]['plan']['chosen'],q) for t in methods]
    for tag,b in zip(methods[1:],data[1:]):add(-1,'choice',tag,data[0],b)
    return rows
def main():
    ix='data/pose_frames/index.json'
    inputs=[r for r in read(ix) if r['mode']=='count']
    assert len(inputs)==512
    rows=[];summary=[]
    version=[digest(p) for p in ('audit/disturb.py','scripts/metrics.py',ix)]
    for j,r in enumerate(inputs):
        assert digest(r['file'])==r['hash']
        path=Path('data/disturb/parts',r['id'],r['slot']+'.json.gz')
        key=sha(encode([version,r]))
        if path.exists():
            result=read(path)
            assert result['key']==key
        else:
            result=dict(key=key,data=assess(read(r['file']),r))
            dump(path,result)
        rows.extend(result['data'])
        if j%64==63:print(stamp(),j+1,len(rows),flush=True)
    for method in methods[1:]:
        for kind in ['trial','choice']:
            h=[r for r in rows if r['other']==method and r['stage']==kind]
            for name in ['all','entry','first','middle','limit']:
                x=h if name=='all' else [r for r in h if r['slot']==name]
                n=len(x);assert n==(512 if name=='all' else 128)*(135 if kind=='trial' else 1)
                counts={k:sum(r[k] for r in x) for k in ['actual','other_gain','rescues','losses','both','more','vain','lost_more']}
                item=dict(method=method,stage=kind,slot=name,n=n,gain=(counts['actual']-counts['other_gain'])/n,**counts)
                for k in ['q','q2','dq']:
                    y=[r[k] for r in x if r['both']]
                    item[k]=sum(y)/len(y) if y else ''
                for field in ['status','against']:
                    item[field+'_arrived']=sum(r[field]=='arrived' for r in x)
                if kind=='choice' and name=='all':
                    z=next(t for t in get_csv('analysis/pose_frames/picked_summary.csv') if t['slot']=='all' and t['other']==method)
                    assert item['rescues']==int(z['rescued']) and item['losses']==int(z['lost'])
                    assert abs(item['gain']*512-(int(z['gain'])-int(z['loss'])))<1.e-9
                summary.append(item)
    save_csv(out/'comparisons.csv.gz',rows);save_csv(out/'summary.csv',summary)
    dump(out/'trace.json',dict(version=version,rows=len(rows),inputs=len(inputs),output=digest(out/'comparisons.csv.gz')))
    print('PASS',stamp(),'paired disturbances',len(rows),flush=True)
if __name__=='__main__':os.chdir(root);main()

