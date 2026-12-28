#!/usr/bin/python3
"""Register every possible DSP01 branch before drawing the XFR01 holdout."""
from report import *
DEPS=['external-plan','dispatch','transit','transit-choice','curve-base','curve-final','workarc-tuned']
def design0():
    return dict(cohorts={k:config(k) for k in SPLITS},program=EXE,version=RELEASE,
                branches={k:dict(laws=laws(k),primary=tests(k)) for k in CHOICES})
def check():
    # Verify aggregates against the actual pilot, plus exact combinatorial routines.
    exact.check()
    files=list(get_csv('analysis/external_sample/check.csv'));assert len(files)==220
    laws0=design0()
    assert set(laws0['branches'])==set(CHOICES)
    recorded=[];cache={}
    for r in files:
        key=r['id'];i=int(r['idx'])
        if key not in cache:cache[key]=read('data/external_sample/'+key+'.json.gz')
        w=cache[key]['scenes'][i]
        rec=dict(family=cache[key]['type'],kind=w['kind'],near=w['entrance'],qty=w['n'],far=w['width'])
        for k,v in r.items():
            if v=='True':v=1
            if v=='False':v=0
            rec[k]=v if not v or k in ('status','id','choice','hit','tag') else float(v)
        rec['idx']=i
        recorded.append(rec)
    table=marginals(recorded)
    assert sum(t['episodes'] for t in table if t['family']=='all' and t['cell']=='joint')==176
    assert max(t['episodes'] for t in table)==16
    assert set(r['choice'] for r in files)==set(CHOICES)
    assert len({r['id'] for r in files})==16
    for a in CHOICES:
        assert all(b in laws(a) and c in laws(a) for b,c in tests(a))
    print('PASS',stamp(),'pilot strata, entry checks, three branches, exact test',len(table),'rows',flush=True)
def freeze():
    for s in DEPS:verify_lock(s)
    prior='F01 CUR01 CUR02 CUR03 HG01 HG02 WAC01 JCT01 STOP01 TRN01 DSP01'.split()
    for v in prior:verify(v)
    fixed('external/design.json',encode(design0())+b'\n')
    files=[k for k in Path('external').rglob('*') if k.is_file() and k.suffix!='.pyc']
    files+=['archive/'+n+'/code.lock' for n in prior]+['manifests/'+n+'.lock' for n in DEPS]
    files+=['scripts/'+k+'.py' for k in 'common freeze metrics batch inference formal design equivalence paired_build promote replays'.split()]
    files+='analysis/curve_geometry/curve_external_sample.csv analysis/external_sample/check.csv analysis/curve_val/selection.json docs/矩形盲口与反向弯曲的跨几何外推.md config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/entry audit/arc_guard audit/confirmation.py audit/prove_arcs.py dispatch/steer transit/steer workarc/sim'.split()
    for label in ['sample','pilot','check']:
        f='logs/external-'+label+'.txt'
        assert Path(f).read_text().splitlines()[-1].startswith('PASS'),f
        files.append(f)
    snapshot(LABEL,files)
    locks('external',files+['archive/'+LABEL+'/code.lock'])
    print('PASS',stamp(),LABEL,digest('manifests/external.lock'),flush=True)
def prepare():
    verify_lock('external');verify_lock('dispatch-choice')
    prior=read('analysis/curve_dispatch_val/choice.json')['selection']
    assert encode(read('external/design.json'))==encode(design0())
    selected=laws(prior)
    config_file='config/'+NAME+'.json'
    spec=experiment(selected,vers=RELEASE,split=NAME,program=EXE)
    fixed(config_file,encode(dict(worlds={},batches={NAME:spec}))+b'\n')
    if not Path('manifests/external-method.lock').exists():
        locks('external-method',['manifests/external.lock','manifests/dispatch-choice.lock',config_file,'analysis/curve_dispatch_val/choice.json'])
    verify_lock('external-method')
    if not Path('manifests/external-held.lock').exists():
        print('METHOD',stamp(),prior,digest('manifests/external-method.lock'),flush=True)
        geometry('test')
        cells='analysis/curve_geometry/'+NAME+'.csv'
        assert len(list(get_csv(cells)))==3200
        locks('external-held',['manifests/external-method.lock','manifests/scenes-'+NAME+'.lock',cells,config_file])
        print('HELD',stamp(),digest('manifests/external-held.lock'),flush=True)
    verify_lock('external-held')
    return prior
def execute(workers):
    sel=prepare()
    perform('external','external',laws(sel),workers,release=RELEASE,exe=EXE)
    if Path('manifests/external-done.lock').exists():verify_lock('external-done');return
    main(sel)
    files=['manifests/external-held.lock',OUT/'branches.csv.gz',OUT/'summary.lock.json',OUT/'conditions.csv']
    files+=[TOP/v for v in ('all.csv','primary.csv','indexed.csv','paired.csv.gz','effects.csv','by_family.csv','trace.json')]
    locks('external-done',files)
    print('PASS',stamp(),'XFR01',sel,digest('manifests/external-done.lock'),flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='check':check()
    elif sys.argv[1]=='freeze':freeze()
    elif sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='run':execute(int(sys.argv[2]))
    else:raise ValueError(sys.argv)

