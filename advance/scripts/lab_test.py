#!/usr/bin/python3
"""Custom offline simulation harness. Never touches official samples."""
from lab import *
from common import subprocess
def must_fail(obj):
    try:check_world(dict(geom=[obj]))
    except ValueError:return
    raise AssertionError('expected rejection '+str(obj))
def trials():
    for v in [dict(),dict(c=[0,0,0],h=[2,-1,1]),dict(c=[0,0],h=[1]*3),
              dict(c=[0,0,0],h=[1,2,3],radius=float('nan')),dict(c=[1]*3,h=[1]*3,r=[[1,0,0]]*3),
              dict(c=[1,1,1],h=[1,2,3],tag='<script>'),dict(c=[1,1,1],h=[1,2,3],extra=True)]:
        must_fail(v)
    for mode in ('plates','ribs'):
        for k in range(10):
            cases=[check_world(create(mode,998+k,n,85,22,10)) for n in [0,1,3,5,12]]
            for a,b in zip(cases,cases[1:]):
                assert b['geom'][:len(a['geom'])-1]==a['geom'][:-1]
                assert b['features'][:a['n']]==a['features']
            w=create(mode,998+k,12,101,22,10)
            assert w['features']==cases[-1]['features']
    print('PASS rejection of 7 invalid solids and nesting across 20 scene seeds',flush=True)
    def runlab(values):
        child=subprocess.run(['./research.sh','lab']+values.split(),check=True,stdout=subprocess.PIPE,encoding='utf-8')
        print(child.stdout,flush=True)
        folder=Path(child.stdout.splitlines()[0].split(' ')[-1])
        subprocess.run(['sha256sum','--quiet','--strict','-c','hashes.sha256'],cwd=folder,check=True)
        for e in read(folder/'catalog.json'):
            for opt in e['options']:
                assert opt['sha']==digest(folder/'records'/(opt['token']+'.js'))
        from metrics import get_csv
        a=list(get_csv(folder/'summary.csv'));assert a
        return folder,a
    d,r=runlab('--family plates --model both --counts 0 1 --widths 60 90 --offset 0 --roll 0 --methods pcc:FixedStraight joint:Straight')
    for x in r:
        assert int(x['success'])==int(int(x['obstacles'])==0 or float(x['width_mm'])>60)
        if x['success']=='1':assert float(x['peak_deg'])==0
    _,s=runlab('--model both --geometry config/lab_sample.json --methods R2 TBSc')
    _,r=runlab('--model both --family ribs --seed 92341 --counts 2 --widths 88 114 --methods R2')
    assert len(s)==len(r)==4
    print('PASS',stamp(),'16 user trials: control, imported plate and rod, two widths with intrusions')
if __name__=='__main__':os.chdir(root);trials()

