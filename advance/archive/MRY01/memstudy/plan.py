#!/usr/bin/python3
"""MRY01. No reference-arm outcomes are reopened until the post-run match."""
from report import *
def check():
    a=list(get_csv('analysis/retain_sample/check.csv'));assert len(a)==96
    obs=[]
    for j in range(12):
        v=[x for x in a if int(x['idx'])==j]
        assert set(x['tag'] for x in v)==set(study()['methods'])
        for row in v:
            q=dict(row)
            for k,s in q.items():
                if s and k not in ['id','status','tag']:q[k]=float(s)
            q['idx']=j;q['kind']='joint' if j<8 else ('near','far','open','closed')[j-8]
            q['qty']=[1,1,4,4][j%4] if j<8 else 0;obs.append(q)
    vals=list(conditions(obs))
    assert sum(c['n'] for c in vals if c['cell']=='joint')==8*8
    assert len(list(get_csv('analysis/retain_sample/fusion.csv')))>=16
    assert set(PRIMARY)=={('D11','D10'),('D11','D01'),('U11','U10'),('U11','U01')}
    exact.check()
    print('PASS',stamp(),len(vals),'pilot conditions',len(a),'histories, four planned ablations')
def freeze():
    deps=['transit','transit-held','transit-choice','curve-base','curve-final','retain-plan','scenes-'+SPLIT]
    for k in deps:verify_lock(k)
    prev='F01 CUR01 CUR02 CUR03 HG02 WAC01 TRN01'.split()
    for v in prev:verify(v)
    config='config/'+RUN+'.json'
    fixed(config,encode(dict(worlds={},batches={RUN:study()}))+b'\n')
    files=[p for p in Path('memstudy').rglob('*') if p.is_file() and p.suffix!='.pyc']
    files+=['archive/'+v+'/code.lock' for v in prev]+['manifests/'+k+'.lock' for k in deps]
    files+=['scripts/'+f+'.py' for f in 'common freeze metrics batch inference formal design equivalence paired_build promote replays'.split()]
    files+='analysis/retain_sample/check.csv analysis/retain_sample/fusion.csv config/curve_transit_test.json docs/转向时保留哪些历史测点.md config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/confirmation.py audit/arc_guard audit/prove_arcs.py audit/depth.py transit/steer'.split()
    files+=[config]
    for k in ['check','stats']:
        f='logs/retain-'+k+'.txt';assert Path(f).read_text().splitlines()[-1].startswith('PASS'),f
        files.append(f)
    snapshot(LABEL,files);locks('retain',files+['archive/'+LABEL+'/code.lock'])
    print('PASS',stamp(),LABEL,digest('manifests/retain.lock'))
def execute(j):
    verify_lock('retain')
    if Path('manifests/retain-done.lock').exists():verify_lock('retain-done');return
    perform('retain','transit_test',study()['methods'],j,release=LABEL,exe=EXE)
    summarize()
    paths=['manifests/retain.lock',OUT/'commands.csv.gz',OUT/'conditions.csv',OUT/'interactions.csv',OUT/'density.csv',OUT/'summary.lock.json']
    paths+=[TOP/k for k in ['all.csv','effects.csv','primary.csv','trace.json','paired.csv.gz']]
    locks('retain-done',paths)
    print('PASS',stamp(),'MRY01 complete',digest('manifests/retain-done.lock'))
if __name__=='__main__':
    os.chdir(root)
    k=sys.argv[1]
    if k=='check':check()
    elif k=='freeze':freeze()
    elif k=='run':execute(int(sys.argv[2]))
    elif k=='match':verify_originals()
    else:raise ValueError(k)

