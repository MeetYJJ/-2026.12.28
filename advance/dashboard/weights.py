#!/usr/bin/python3
"""Build offline condition-weight explorer. Replays exactly the paired sampling matrix."""
from pathlib import Path
import sys,os,base64
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/x) for x in ('audit','scripts')]
from pool_stats import *
OUT=Path('dashboard/mix')
BASE_SET=[('curve_cross','同一候选库的评分比较',[(a+k,b+k) for k in 'GVU' for a,b in [('R','T'),('R','F')]]),
 ('curve_test','连续弧独立检验',[('R2',x) for x in ['TBSc','Contour','Dual','R4','Q8','Mean','Exact']]),
 ('workarc_test','连续弧总功适配',[('Active',x) for x in ['VisualWork','Work','LPax','LPvis','LPmix','TBSc']])]
def check(plate,row):
    n=plate['n'];samples=plate['reps']
    W=np.frombuffer(base64.b64decode(plate['draws']),dtype='<i2').reshape(samples,12,2)
    d=np.subtract(plate['left'],plate['right'])
    for i,s in enumerate(('success','risk')):
        assert abs(d.mean(axis=0)[i]-float(row[s+'_d']))<1.e-9,(s,row['ref'],row['other'])
        a=np.percentile(W.sum(axis=1)[:,i]/(12*n),[2.5,97.5])
        assert np.max(abs(a-np.array([float(row[s+u]) for u in ['_lo','_hi']])))<1.e-8,(a,s,row['ref'],row['other'])
    for i,s in enumerate(TITLES):
        if s+'_d' in row:assert abs(d.mean(axis=0)[i]-float(row[s+'_d']))<1.e-9
    # Save the exact unweighted and each leave-one-cell-out check for JS QA.
    full=np.ones(12)
    test=[]
    for w in [full,*list(full[None,:]-np.eye(12))]:
        p=w/w.sum()
        ci=np.percentile((p@W)/n,[2.5,97.5],axis=0)
        test.append([*(p@d)[:2].tolist(),*ci.flatten().tolist()])
    return test
def export(batch,desc,plate,src,row):
    a,b=plate['a'],plate['b']
    code=batch+'-'+a+'-'+b
    signature=sha(encode([src,a,b,TITLES,'v2']))
    plate.update(batch=batch,label=desc,code=code,token=signature)
    tests=check(plate,row)
    key=OUT/(code+'.js')
    atomic(key,b'window.openMix('+encode(plate)+b');\n')
    return dict(key=code,left=a,right=b,study=batch,label=desc,token=signature,n=plate['n'],src=src,
        file=str(key),sha=digest(key),bm=tests[0],verify=tests)
def single(batch,desc,pairs):
    p=Paired([batch])
    out=Path('analysis/results')/batch
    mat=p.x[:,:, [fields.index(s) for s in ['success','risk','gain','q_motion','sum_abs_spool','y','contact']]]
    assert mat.shape[1:]==(2400,7)
    # Paired.cluster constructs the rows in sorted family order and then
    # sorts the mother keys within each family. Keep that exact order.
    sizes,mothers,x=p.cluster(np.ones(p.N,dtype=bool))
    assert sizes==(200,200)
    n=200
    W=boot_weights(sizes)*(n*len(sizes));seeds=[]
    indices={}
    for j,r in enumerate(p.keys):
        f,i,n1,w=r[1],r[2],r[5],int(r[6])
        indices[i,(f,n1,w)]=j
    assert len(indices)==2400
    ids=[];R=[]
    for c in CELLS:
        z=[(j,i) for j,i in enumerate(mothers) if (i,c) in indices]
        assert len(z)==n
        ids.append([indices[i,c] for j,i in z])
        R.append(W[:,[j for j,i in z]])
    data=mat[:,np.array(ids)]
    src={str(t):digest(t) for t in [out/'effects.csv',out/'trace.json',Path('analysis')/batch/'episodes.csv.gz',Path('scripts/inference.py')]}
    table={(r['ref'],r['other']):r for r in get_csv(out/'effects.csv')}
    for a,b in pairs:
        x=data[p.tags.index(a)];y=data[p.tags.index(b)]
        d=x[:,:,:2]-y[:,:,:2]
        reps=np.stack([z@d[j] for j,z in enumerate(R)],axis=1)
        assert reps.shape==(BATCH,12,2) and abs(np.rint(reps)-reps).max()<1.e-8
        o=dict(a=a,b=b,n=n,cells=CELLS,outcomes=TITLES,left=x.mean(axis=1).tolist(),right=y.mean(axis=1).tolist(),
          reps=BATCH,source=sha(encode(src)),draws=base64.b64encode(np.rint(reps).astype('<i2').tobytes()).decode('ascii'))
        yield export(batch,desc,o,src,table[a,b])
def synth():
    total=read(BASE/'synthesis.json')
    assert not total['debug'] and total['batch']==SET
    for k,h in total['hashes'].items():assert digest(k)==h
    for r in get_csv(BASE/'effects.csv'):
        a,b=r['ref'],r['other']
        p=BASE/'replicates'/(a+'-'+b+'.json.gz')
        files=[p,BASE/'synthesis.json',BASE/'effects.csv']
        src={str(k):digest(k) for k in files}
        yield export('pool','跨批复核 · 回顾性',read(p),src,r)
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    all1=[]
    for batch,desc,pairs in BASE_SET:
        all1.extend(single(batch,desc,pairs));print('PASS',stamp(),batch,len(pairs),flush=True)
    if '--complete' in sys.argv:all1.extend(synth())
    assert len(set(q['key'] for q in all1))==len(all1)
    dump(OUT/'manifest.json',all1)
    index=[{k:x[k] for k in ['key','left','right','study','label','token','n','bm']} for x in all1]
    atomic(OUT/'index.js',b'window.mixes='+encode(index)+b';\n')
    print('PASS',stamp(),'effects',len(all1),'verified in Python',len(all1)*13,'settings')
if __name__=='__main__':os.chdir(root);main()

