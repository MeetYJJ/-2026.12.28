#!/usr/bin/python3
"""Development-only, inspect proof arrival time and later longitudinal loss."""
import os,sys,numpy as np
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'scripts')]
from metrics import *
def report():
    name='curve_transit_dev'
    src,index=check_all(name)
    chosen=[r for r in index if r['tag']=='D1']
    assert len(chosen)==24
    data=[]
    for rec in chosen:
        h=digest(rec['file']);assert h==rec['hash']
        for i,x in enumerate(read(rec['file'])[:8]):
            gate=[k['plan']['extra'] for k in x['steps'][:9]]
            assert [k['phase'] for k in gate]==['scan']*8+['commit']
            pos=next(k for k in range(9) if gate[k]['found'])
            proof=gate[pos];last=gate[8]
            assert all(k['found'] for k in gate[pos:])
            diff=np.linalg.norm(np.subtract(proof['certified_d'],last['certified_d']))
            t=x['summary'];cap=354.
            gap=310.-t['y'];unused=cap-t['feed'];curve=t['feed']-30.-t['y']
            assert min(curve,unused)>-1e-7 and abs(gap-(unused+curve-14))<1.e-8
            data.append(dict(id=rec['id'],idx=i,near=68+12*(i//4),planes=1+3*(i//2%2),far=72+14*(i%2),
                first=pos,prefix=8-pos,surplus_first=proof['surplus'],surplus_all=last['surplus'],
                shift_change=diff,aligned=int(diff<1.e-9),success=t['success'],status=t['status'],
                y=t['y'],shortage=gap,unused=unused,bend_loss=curve,deficit=int(t['feed']<340),
                initial_scenario=rec['file'],hash=h))
    p=Path('analysis/dispatch_dev');p.mkdir(parents=True,exist_ok=True)
    save_csv(p/'timing.csv',data)
    result=[]
    for k in ['all',6,7,8]:
        for defect in ['all','success','budget','no_endpoint']:
            ds=[r for r in data if k in ('all',r['first']) and defect in ('all',r['status'])]
            if not ds:continue
            sums=dict(steps=sum(x['prefix'] for x in ds))
            sums.update({s:sum(x[s] for x in ds) for s in ['deficit','success','aligned']})
            sums.update({f:np.mean([x[f] for x in ds]) for f in ['unused','bend_loss','shift_change','surplus_first','surplus_all']})
            result.append(dict(first=k,type=defect,n=len(ds),**sums))
    assert len(data)==192 and sum(x['success'] for x in data)==165
    save_csv(p/'timing_summary.csv',result)
    print('PASS',stamp(),len(data),'D1 prefixes, development only',flush=True)
if __name__=='__main__':
    os.chdir(root);report()
