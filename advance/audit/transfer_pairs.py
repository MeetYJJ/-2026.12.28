#!/usr/bin/python3
"""Descriptive transfer contrasts from CUR03 independent trajectory receipts.

This script does not import inference/selection code. No confirmatory testing
was specified for this transfer group. The resampling unit is the entire
16-condition mother, within each of the two geometric families.
"""
from pathlib import Path
import sys,os,argparse,numpy as np,collections
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import read,dump,digest,get_csv,save_csv,root,stamp
def main(where):
    base=where/'curve_transfer'
    src=Path('analysis/results/curve_transfer')
    x=read(base/'count.json');r=read(src/'trace.json')
    assert x['geometry']==128 and x['n']==47104 and not r['primary']
    assert x['inputs']==digest(base/'inputs.json')
    assert x['index']==digest(base/'index.json') and x['table']==digest(base/'recomputed_table.csv')
    assert read(base/'inputs.json')['analysis']==digest('audit/recheck_curve.py')
    methods=r['methods']
    assert len(methods)==23 and len(r['refs'])==5 and r['B']==20000 and r['boot']==733108
    all0=collections.defaultdict(dict)
    for t in get_csv(base/'episodes.csv.gz'):
        assert t['expected']==t['replay']
        block=t['family'],t['id'],int(t['idx']),int(t['stream'])
        assert t['tag'] not in all0[block]
        gain=(int(t['final'])-int(t['roi0']))/int(t['den'])
        assert gain==float(t['gain']) and 0<=gain<=1
        safe=(1-int(t['risk']))*min(1.,max(0.,(float(t['y'])+30.)/340.))
        assert int(t['success'])==int(t['status']=='success')
        assert int(t['risk'])==int(t['status'] in ('contact','uncertified'))
        all0[block][t['tag']]=[int(t['success']),int(t['risk']),gain,safe,float(t['y']),float(t['q']),float(t['wire'])]
    keys=sorted(all0)
    assert len(keys)==2048 and all(len(k)==23 for k in all0.values())
    assert [k[2] for k in keys]==list(range(16))*128
    assert list(collections.Counter(k[0] for k in keys).values())==[1024,1024]
    assert list(collections.Counter(k[1] for k in keys).values())==[16]*128
    data=np.array([[all0[k][m] for m in methods] for k in keys])
    dims='success risk gain safe y q_motion sum_abs_spool'.split()
    agg=data.reshape(128,16,-1).sum(axis=1)
    rng=np.random.RandomState(733108)
    W=np.hstack([rng.multinomial(64,np.ones(64)/64,20000) for _ in range(2)])
    draws=(W.astype(float)@agg/2048.).reshape(20000,len(methods),-1)
    out=[]
    expected={(a,b) for a in r['refs'] for b in methods if a!=b}
    for ref in get_csv(src/'effects.csv'):
        a,b=ref['ref'],ref['other'];expected.remove((a,b))
        assert ref['confirmatory']=='0' and ref['p_holm']=='' and ref['passes']==''
        j,k=map(methods.index,(a,b));row={}
        delta=data[:,j]-data[:,k]
        lo,hi,p95=np.percentile(draws[:,j]-draws[:,k],[2.5,97.5,95],axis=0)
        for i,n in enumerate(dims):
            for f,value in [('d',delta[:,i].mean()),('lo',lo[i]),('hi',hi[i]),
                            ('ref',data[:,j,i].mean()),('other',data[:,k,i].mean())]:
                row[n+'_'+f]=value
            if i<2:
                row[n+'_plusgroups']=int((delta[:,i].reshape(-1,16)>0).any(axis=1).sum())
                row[n+'_plus']=int((delta[:,i]>0).sum())
                row[n+'_minus']=int((delta[:,i]<0).sum())
                row[n+'_both']=int((data[:,j,i]*data[:,k,i]).sum())
        row['zero_floor']=0 if row['risk_plusgroups'] else 1-.05**(1./128)
        row['risk_boot_U95']=p95[1]
        row['risk_upper95']=p95[1] if row['risk_plusgroups'] else max(p95[1],row['zero_floor'])
        for field,v in row.items():
            assert abs(v-float(ref[field]))<1.e-9,(a,b,field,v,ref[field])
        out.append(dict(ref=a,other=b,groups=128,variants=16,episodes=2048,**row))
    assert not expected and len(out)==110
    save_csv(base/'recomputed_effects.csv',out)
    dump(base/'transfer_check.json',dict(rows=len(out),columns=dims,fields=len(row),B=len(draws),
          digests={str(f):digest(f) for f in [Path('audit/transfer_pairs.py'),base/'episodes.csv.gz',
            src/'trace.json',src/'effects.csv',base/'count.json',base/'recomputed_effects.csv']}))
    print('PASS',stamp(),len(out),'descriptive transfer contrasts,',len(row),'fields each, all 47104 measured rows',flush=True)
if __name__=='__main__':
    os.chdir(root)
    p=argparse.ArgumentParser()
    p.add_argument('-j',type=int)
    p.add_argument('--out',type=Path,default=Path('review/curve_replay'))
    p.add_argument('--tiny',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if not a.tiny:main(a.out)

