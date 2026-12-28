#!/usr/bin/python3
"""Read-only verification of committed cases, geometry, streams and headline tables."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from batch import cases,verify,path,stream
from common import digest,sha,encode,read,root,stamp
from collections import Counter,defaultdict
import csv
os.chdir(root)
def check(run,selected=(),folder=None):
    folder=folder or run
    dr=Path('data',run)
    cfg=read(dr/'run.json')
    assert cfg['lock']==verify(cfg['version'])[1]
    key=digest(dr/'run.json')
    jobs=list(cases(cfg))
    assert cfg['worlds']==sha(encode(jobs))
    total=good=count=0
    part=set()
    stats=defaultdict(Counter)
    for s,g in jobs:
        for tag in cfg['methods']:
            total+=g['n']
            file=path(run,s,g['id'],tag)
            ok=file.with_suffix('.ok')
            if not ok.exists():continue
            row=read(ok)
            assert row==dict(file=str(file),id=g['id'],tag=tag,n=g['n'],set=s,hash=digest(file),
                 key=sha(encode([key,s,g['hash'],tag]))),str(ok)
            good+=row['n']
            part.add(ok)
            if tag not in selected:continue
            episodes=read(file)
            assert len(episodes)==g['n']
            for idx,obj in enumerate(episodes):
                assert obj['stream']==stream(cfg.get('stream',44129),g['id'],idx)
                z=obj['summary']
                assert bool(z['success'])==(z['status']=='success')
                stats[tag][z['status']]+=1
                count+=1
    assert part==set((dr/'parts').glob('*/*/*.json.ok'))
    print(stamp(),run,len(part),'shards',good,'/',total,'episodes',count,'reread',flush=True)
    if selected:
        assert good==total and set(stats)==set(selected)
        with open('analysis/results/'+folder+'/all.csv') as f:
            table={r['tag']:r for r in csv.DictReader(f)}
        for tag in selected:
            r=stats[tag];a=table[tag]
            values=(sum(r.values()),r['success'],r['contact'],r['contact']+r['uncertified'])
            assert values==tuple(int(a[k]) for k in ('episodes','success_n','contact_n','risk_n'))
            print(tag,*values,flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('requires assertions')
    if 'partial' in sys.argv:
        for name in ['curve_dispatch_test','curve_external','curve_swing_dev']:check(name)
    else:
        for name,sel in [('curve_sil_test','Vertical Dual VMute R4 Pair Adjust'),('curve_relay_test','Serial Dual D1 STBSc'),
                         ('curve_sil_usual','Vertical Dual'),('curve_sil_frames','Vertical Dual'),('curve_relay_pin','Serial Dual')]:
            check(name,sel.split())
        for name in ['confirm','comparison']:
            tags=[t for t in ['P0','R2','H0','TBSc','Contour'] if t in read('data/'+name+'/run.json')['methods']]
            check(name,tags,'main')
    print('PASS',stamp(),flush=True)

