#!/usr/bin/python3
"""A second implementation of grouped paired inference, from logged episode files.
Independent of inference.py, grouped_comparisons.py, confirmation.py and all controllers.
"""
import sys,csv,gzip,math,itertools,collections,argparse,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *
import numpy as np
from fractions import Fraction
def exact(d):
    """Count subsets of weighted, nonzero votes. Collapse equal effects into binomials."""
    val=list(map(int,d))
    t=abs(sum(val))
    if not t:return Fraction(1)
    reps=collections.Counter(abs(s) for s in val if s)
    limit=(sum(k*v for k,v in reps.items())-t)//2
    tab={0:1}
    for k,g in sorted(reps.items(),reverse=True):
        coef=[math.comb(g,x) for x in range(1+min(g,limit//k))]
        ways=collections.defaultdict(int)
        for size,count in tab.items():
            for n,b in enumerate(coef):
                if size+k*n>limit:break
                ways[size+k*n]+=count*b
        tab=ways
    return Fraction(2*sum(tab.values()),2**sum(reps.values()))
def holm(values):
    p=[(v,j) for j,v in enumerate(values)]
    p.sort();ans=[1]*len(p)
    for i,(v,j) in enumerate(p):
        ans[j]=min(1,max(x*(len(p)-l) for l,(x,m) in enumerate(p[:i+1])))
    return ans
def signs(y,seed=941703,trials=100000):
    rng=np.random.RandomState(seed)
    target=abs(y.sum(axis=0));counts=np.zeros(y.shape[1],dtype=int)
    for l in range(0,trials,1000):
        toss=rng.randint(2,size=(1000,y.shape[0]),dtype=np.int8)
        draws=(toss.astype(float)@y)*2.-y.sum(axis=0)
        counts+=(np.abs(draws)>=target).sum(axis=0)
    return (counts+1.)/(trials+1)
def boot(y,blocks,seed=733108,n=20000):
    r=np.random.RandomState(seed)
    indices=[]
    for m in blocks:
        idx=r.multinomial(m,[1./m]*m,size=n)
        indices.append(idx)
    assert len(set(blocks))==1
    matrix=np.concatenate(indices,axis=1).astype(float)
    scores=(matrix@y)/sum(blocks)
    return np.percentile(scores,[2.5,97.5,95],axis=0)
def rows(p):
    with Path(p).open() as f:yield from csv.DictReader(f)
def extract(run,record,tags,limit):
    base=Path('analysis',run)
    assert read(base/'summary.lock.json')==record
    file=base/'episodes.csv.gz';assert digest(file)==record['episodes']
    with gzip.open(file,'rt') as f:
        reader=csv.reader(f)
        head=next(reader)
        pick=[head.index(k) for k in ('tag','type','id','idx','stream','status','success','risk')]
        t=pick[0]
        for row in reader:
            if row[t] not in tags:continue
            a,b,c,i,s,z,w,r=[row[p] for p in pick]
            if limit and int(i)>=limit:continue
            assert int(w)==int(z=='success') and int(r)==int(z in ('contact','uncertified'))
            yield a,(b,c),int(i),s,(int(w),int(r))
def rootname(d):
    tag=d.name
    if tag.startswith(('curve_junction_','curve_transit_','curve_dispatch_','curve_retain','curve_external')):return 8
    if tag.startswith('curve_hull_'):return 6
    if tag.startswith('curve_retreat_'):return 9
    return 0
def verify(base,claims):
    rec=base/'trace.json';other=base/'sources.json'
    if base.name=='stop_test':
        files=read(other);negative=True
    else:
        files=read(rec)['batches'];negative=base.name=='curve_fov'
    pairs=[(r['ref'],r['other']) for r in claims];tags={v for pair in pairs for v in pair}
    n=len(pairs)
    assert len(pairs)==len(set(pairs)) and n
    limit=rootname(base)
    table=collections.defaultdict(dict)
    for key,s0 in files.items():
        for label,group,i,s,v in extract(key,s0,tags,limit):
            k=group+(i,s)
            assert k not in table[label],(key,label,k)
            table[label][k]=v
    assert set(table)==tags
    master=sorted(next(iter(table.values())))
    assert all(sorted(v)==master for v in table.values())
    groups=sorted({k[:2] for k in master})
    width=len(master)//len(groups)
    size=len(groups)
    assert width*size==len(master) and (not limit or width==limit)
    families=collections.Counter(k[0] for k in groups)
    assert all([k[:3] for k in master[j*width:(j+1)*width]]==[g+(i,) for i in range(width)] for j,g in enumerate(groups))
    x={label:np.array([table[label][k] for k in master],dtype='int16').reshape(size,width,2) for label in tags}
    delta=np.stack([x[u]-x[v] for u,v in pairs],axis=2)
    y=delta.sum(axis=1)
    band=boot(y.reshape(size,n*2),[families[t] for t in sorted(families)]).reshape(3,n,2)/width
    test=y[:,:,int(negative)]
    approx=signs(test)
    exactval=[exact(col) for col in test.T]
    adj=holm(approx);verified=holm(exactval)
    records=[]
    for j,(u,v) in enumerate(pairs):
        r=claims[j]
        def agrees(key,value):
            assert abs(float(r[key])-value)<1.e-10,(base,u,v,key,r[key],value)
        assert (int(r['groups']),int(r['variants']),int(r['episodes']))==(size,width,len(master))
        agrees('p_sign',approx[j]);agrees('p_holm',adj[j])
        if 'p_exact' in r:agrees('p_exact',float(exactval[j]))
        if r.get('p_exact_holm'):agrees('p_exact_holm',float(verified[j]))
        for i,name in enumerate(['success','risk']):
            h=delta[:,:,j,i];q=u,v
            agrees(name+'_ref',x[u][:,:,i].mean());agrees(name+'_other',x[v][:,:,i].mean())
            agrees(name+'_d',h.mean());agrees(name+'_plus',int((h>0).sum()));agrees(name+'_minus',int((h<0).sum()))
            agrees(name+'_both',int((x[u][:,:,i]&x[v][:,:,i]).sum()))
            agrees(name+'_lo',band[0,j,i]);agrees(name+'_hi',band[1,j,i])
        zero=1.-.05**(1./size)
        if negative:
            loss=-y[:,j,0:1]
            high=boot(loss,[families[t] for t in sorted(families)])[2,0]/width
            extra=int((delta[:,:,j,0]<0).any(axis=1).sum())
            lo=high if extra else max(zero,high)
            agrees('loss_U95',lo)
            gate=100*int(y[:,j,1].sum())<=-len(master) and band[1,j,1]<0
        else:
            extra=int((delta[:,:,j,1]>0).any(axis=1).sum())
            lo=band[2,j,1] if extra else max(zero,band[2,j,1])
            agrees('risk_upper95',lo)
            gate=100*int(y[:,j,0].sum())>=3*len(master) and band[0,j,0]>0
        gate=gate and lo<=.01+1.e-12
        ok=int(gate and adj[j]<.05)
        assert ok==int(r['passes']),(base,u,v,ok,r['passes'])
        confirm=int(gate and verified[j]<Fraction(1,20))
        records.append(dict(table=base.name,ref=u,other=v,source=' '.join(sorted(files)),cut=limit,
              endpoint='risk' if negative else 'success',groups=size,per_group=width,episodes=len(master),
              ref_success=int(x[u][:,:,0].sum()),other_success=int(x[v][:,:,0].sum()),
              ref_risk=int(x[u][:,:,1].sum()),other_risk=int(x[v][:,:,1].sum()),
              success_d=delta[:,:,j,0].mean(),success_lo=band[0,j,0],success_hi=band[1,j,0],
              risk_d=delta[:,:,j,1].mean(),risk_lo=band[0,j,1],risk_hi=band[1,j,1],
              upper_for='loss' if negative else 'risk',upper=lo,new_groups=extra,
              signed_zero=int((test[:,j]==0).sum()),p_sign=approx[j],p_holm=adj[j],
              p_exact=float(exactval[j]),p_exact_holm=float(verified[j]),passes=ok,exact_passes=confirm,
              agree=int(ok==confirm),source_sha=digest(base/'effects.csv')))
    print('PASS',stamp(),base.name,n,len(groups),width,sum(r['passes'] for r in records),'passed',sum(r['agree'] for r in records),'unchanged with exact p',flush=True)
    return records
def claims_from(f):
    if f.parent.name!='curve_fov':
        return [r for r in rows(f) if r.get('confirmatory')=='1']
    sel=[r for r in rows(f) if r['risk_main']=='1']
    assert sel==list(rows(f.parent/'risk_primary.csv')) and len(sel)==4
    assert {r['ref'] for r in sel}=={'N40__R4'}
    assert {r['other'] for r in sel}=={'N40__'+k for k in ('R2','Align','Masked','TBSc')}
    for r in sel:
        r.update(p_sign=r['risk_sign'],p_holm=r['risk_holm'],p_exact=r['risk_exact'],
                 p_exact_holm=r['risk_exact_holm'],passes=r['risk_pass'],loss_U95=-float(r['success_lower95']))
    return sel
def run(args):
    out=[];checked=[]
    for f in sorted(Path('analysis/results').glob('*/effects.csv')):
        if args.tables and f.parent.name not in args.tables:continue
        selected=claims_from(f)
        if not selected:continue
        source=f.parent/('sources.json' if f.parent.name=='stop_test' else 'trace.json')
        lock=sha(encode([digest(f),digest(source),digest(__file__)]))
        file=Path('review/claims',f.parent.name+'.json')
        if file.exists() and not args.fresh and read(file)['lock']==lock:
            cached=read(file)
            assert cached['sha']==sha(encode(cached['rows']))
            result=cached['rows']
            for k in result[0]['source'].split():
                s=read(Path('analysis',k,'summary.lock.json'))
                assert digest(Path('analysis',k,'episodes.csv.gz'))==s['episodes']
                data=read(source)
                assert data.get('batches',data)[k]==s
            print('PASS',stamp(),f.parent.name,len(result),'validated from checkpoint',flush=True)
        else:
            result=verify(f.parent,selected)
            dump(file,dict(lock=lock,rows=result,sha=sha(encode(result))))
        out.extend(result);checked.append(f.parent.name)
    assert not set(args.tables).difference(checked) and out
    if args.release:assert not args.tables
    target='analysis/release/primary.csv' if args.release else 'review/claims/primary.csv'
    stream=io.StringIO()
    w=csv.DictWriter(stream,sorted(out[0]));w.writeheader();w.writerows(out)
    atomic(target,stream.getvalue().encode())
    print('PASS',stamp(),len(checked),'groups of comparisons',len(out),'contrasts',target,flush=True)
    if not args.tables and (args.release or Path('analysis/handoff/study.json').exists()):
        from handoff_claims import verify_lip
        verify_lip(args.release)
def selftest():
    for n in range(1,11):
        x=[(j*j+n*3)%9-4 for j in range(n)]
        y=sum(abs(sum(a*b for a,b in zip(x,s)))>=abs(sum(x)) for s in itertools.product([-1,1],repeat=n))
        assert exact(x)==Fraction(y,2**n)
    assert holm([.05,.01,.03,.5])==[.1,.04,.09,.5]
if __name__=='__main__':
    os.chdir(root)
    p=argparse.ArgumentParser()
    p.add_argument('--fresh',action='store_true')
    p.add_argument('--release',action='store_true')
    p.add_argument('tables',nargs='*')
    selftest();run(p.parse_args())

