#!/usr/bin/python3
"""Staged locking, single validation, held-out mixtures, and stress-only cohorts."""
from evidence import organize
from geometry import collect
from result import *
from prove_arcs import verify_arcs
import fcntl
def freeze_inputs():
    for k in ['relay-plan','transit','duet','corridor']:verify_lock(k)
    for k in ['TRN01','JCT01','XFR01','CUR01','WAC01','HG02','YLD01']:verify(k)
    for k,term in [('relay-check','raw and alignment tests'),('relay-stats','identical counts'),('relay-sample','unique, witnesses'),
                   ('relay-open','256 view subsets'),('relay-flow','raw evidence and prefixes')]:
        assert term in Path('logs/'+k+'.txt').read_text().splitlines()[-1],k
    files=['relay/'+f for f in ('Makefile assemble.py generator.cpp geometry.inc mixed.hpp inspect.cpp steer.cpp generator steer inspect '
        'scheme.py compare.py geometry.py proof.py check.py check_stats.py result.py evidence.py launch.py').split()]
    files+=['archive/'+k+'/code.lock' for k in ['JCT01','TRN01','XFR01','YLD01','HG02','F01','WAC01','CUR01','CUR03']]
    files+=['archive/JCT01/junction/generator.cpp','archive/XFR01/external/generator.cpp','archive/CUR01/curve/generator.cpp',
            'audit/entry','audit/depth.py','audit/arc_guard','audit/prove_arcs.py','audit/arc_guard.cpp','audit/confirmation.py',
            'analysis/curve_geometry/curve_relay_sample.csv','analysis/curve_transit_val/choice.json',
            'analysis/relay/controls.csv','analysis/relay/subsets.csv','analysis/relay/empty.csv',
            'analysis/corridor/selection.json','config/curve_transit_val.json','config/curve_corridor_val.json',
            'workarc/controllers.json','corridor/gate.hpp','curve/base.py','curve/check_geometry.py','config/arm.json',
            'baseline/config/p0.json','baseline/config/comparison.json','manifests/relay-plan.lock']
    for k in ['transit','relay-plan']:
        files.extend(v for h,v in (line.split('  ',1) for line in Path('manifests/'+k+'.lock').read_text().splitlines()))
    files+=['scripts/'+k+'.py' for k in 'metrics batch common freeze inference formal design promote replays'.split()]
    files+=['logs/'+k+'.txt' for k in 'relay-check relay-stats relay-open relay-sample relay-steer relay-inspect relay-build'.split()]
    files+=['relay/check_flow.py','logs/relay-flow.txt']
    files+=list(Path('data/relay_sample').glob('*.json.gz'))
    fixed('relay/design.json',encode(registry())+b'\n')
    files.append('relay/design.json')
    snapshot(LABEL,files)
    locks('relay',files+['archive/'+LABEL+'/code.lock'])
    print('PASS',stamp(),LABEL,'frozen',digest('manifests/relay.lock'),flush=True)
def registry():
    return dict(spec={k:distributions(k) for k in NAMES},validation=profiles(),
      options={k:dict(test=profiles(k),edge=profiles(k,True),tests=primary_keys(k)) for k in ['Serial','Relay']})
def stage(k):
    return 'relay-'+k
def ready(k):
    return Path('manifests/'+k+'.lock').exists()
def prep(keys0):
    label='relay-validation' if keys0==['val'] else 'relay-held'
    parent='relay' if keys0==['val'] else 'relay-choice'
    verify_lock(parent)
    if ready(label):verify_lock(label);return
    ims=['manifests/'+parent+'.lock']
    for k in keys0:
        name=NAMES[k]
        collect(k)
        f='config/'+name+'.json'
        fixed(f,encode(dict(worlds={},batches={name:setup(k)}))+b'\n')
        ims.extend((f,'manifests/scenes-'+name+'.lock'))
        if k!='plain':ims.append('analysis/curve_geometry/'+name+'.csv')
    locks(label,ims)
    print('PASS',stamp(),label,digest('manifests/'+label+'.lock'),flush=True)
def execute(k,j):
    name=NAMES[k];config=setup(k);batchname=stage(k)+'-done'
    assert config==read('config/'+name+'.json')['batches'][name]
    verify_lock('scenes-'+name)
    a=Path('analysis',name);b=Path('analysis/results',name)
    if not (a/'summary.lock.json').exists():
        run(name,config,min(5,j));process(name,min(3,j))
    result=checked(name);cfg0,files=check_all(name)
    assert cfg0['lock']==verify(LABEL)[1] and all(cfg0[z]==config[z] for z in config)
    assert all(digest(x['file'])==x['hash'] for x in files)
    n=collections.Counter(v['tag'] for v in files)
    assert set(n)==set(config['methods'])
    if ready(batchname):verify_lock(batchname);return
    phase=stage(k)+'-evidence'
    if not ready(phase):
        organize(k)
        locks(phase,[a/f for f in 'actions.csv.gz matched.csv.gz centered.csv.gz switch.csv contrasts.csv summary.lock.json'.split()])
    verify_lock(phase)
    phase=stage(k)+'-report'
    if not ready(phase):
        before(k)
        locks(phase,list(b.glob('*'))+([a/'decision.json'] if k=='val' else []))
    verify_lock(phase)
    verify_arcs(name)
    files=list(a.glob('*'))+list(b.glob('*'))+[Path('analysis/arc_guard',name,'totals.csv')]
    locks(batchname,[t for t in files if t.is_file()])
    print('PASS',stamp(),k,result['n'],'episodes, trajectories, prefixes and estimates',flush=True)
def go(param,j):
    verify_lock('relay');verify(LABEL)
    assert read('relay/design.json')==registry()
    if param in ('all','val'):
        prep(['val']);execute('val',j)
        locks('relay-choice',['manifests/relay-val-done.lock','manifests/relay-validation.lock',
             'analysis/curve_relay_val/decision.json','manifests/relay.lock'])
        q=choices()
        print('PASS',stamp(),'selected',q['choice'],'eligibility',q['qualified'],digest('manifests/relay-choice.lock'),flush=True)
        if param=='val':return
    verify_lock('relay-choice')
    keys=['test','plain','pin']
    prep(keys)
    if param=='prepare':return
    for k in keys:execute(k,j)
    locks('relay-complete',['manifests/relay-held.lock','manifests/relay-choice.lock']+
          ['manifests/relay-'+k+'-done.lock' for k in keys])
    print('PASS',stamp(),'RLY01 complete',digest('manifests/relay-complete.lock'),flush=True)
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['freeze','val','prepare','held','all'])
    ap.add_argument('jobs',type=int,nargs='?',default=3)
    args=ap.parse_args()
    if not 1<=args.jobs<=5:ap.error('worker count 1..5')
    with Path('review/relay.lck').open('w') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.mode=='freeze':freeze_inputs()
        else:go(args.mode,args.jobs)

