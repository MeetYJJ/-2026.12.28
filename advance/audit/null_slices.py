#!/usr/bin/python3
"""Descriptive slices of continuous-backbone single exposures, grouped by mother."""
import numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
A=Path('analysis/curve_null');OUT=Path('analysis/null_proof')
def audit():
    assert all(digest(p)==h for p,h in read(A/'report.json')['files'].items())
    slots=['entry','first','middle','limit']
    all1={}
    for r in get_csv(A/'count.csv.gz'):
        all1[r['id'],r['slot'],r['tag']]=r
    assert len(all1)==18432
    ids=sorted({i for i,s,t in all1})
    tags=sorted({t for i,s,t in all1})
    assert len(ids)==192 and set(i.split('_')[0] for i in ids[:96])=={'coil'}
    assert set(i.split('_')[0] for i in ids[96:])=={'port'}
    def col(t,k,dtype=float):
        return np.array([[all1[i,s,t][k] for s in slots] for i in ids],dtype=dtype)
    anchors=col('P0','n_reference')
    assert (anchors==0).sum()==30
    zeros=np.zeros_like(anchors)
    groups=[('all',zeros==0),('pool',anchors>0),('empty',anchors==0)]
    groups+=[(s,np.broadcast_to(np.arange(4)==k,anchors.shape)) for k,s in enumerate(slots)]
    cols='gain useful risk dy q_cost sel_relax relax_gain had_useful valid50 valid200 n_relax n_exact decided'.split()
    tables=[];fx=[]
    values={t:{k:col(t,k) for k in cols} for t in tags}
    rng=np.random.default_rng(91237)
    w=np.concatenate([rng.multinomial(96,np.ones(96)/96,20000) for i in range(2)],axis=1)
    for k,b in groups:
        n=int(b.sum());mask=b.sum(axis=1);den=w@mask
        assert (den>0).all()
        for t,d in values.items():
            rec=dict(slot=k,tag=t,groups=int(mask.astype(bool).sum()),n=n)
            for f,g in d.items():
                rec[f]=float(g[b].mean())
                if f not in ('dy','q_cost'):rec[f+'_n']=int(g[b].sum())
            rec['given']=rec['gain_n']/rec['useful_n'] if rec['useful_n'] else ''
            rec['outside']=rec['gain_n']-rec['relax_gain_n']
            rec['near_fraction']=rec['relax_gain_n']/rec['gain_n'] if rec['gain_n'] else ''
            tables.append(rec)
            if t=='P0':continue
            q=dict(slot=k,ref='P0',other=t,groups=rec['groups'],n=n)
            dims=['gain','useful','risk','dy']
            delta=np.stack([(values['P0'][h]-d[h])*b for h in dims],axis=2).sum(axis=1)
            band=np.percentile((w@delta)/den[:,None],[2.5,97.5],axis=0)
            for j,h in enumerate(dims):
                q[h+'_d']=float(delta[:,j].sum()/n)
                q[h+'_lo'],q[h+'_hi']=map(float,band[:,j])
            fx.append(q)
    save_csv(OUT/'strata.csv',tables)
    save_csv(OUT/'slices.csv',fx)
    print('PASS',stamp(),'192 paired clusters, 30 states without a reference,',len(tables),'groups,',len(fx),'P0 contrasts')
if __name__=='__main__':os.chdir(root);audit()

