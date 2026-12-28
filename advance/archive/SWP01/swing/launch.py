#!/usr/bin/python3
"""SWP01 staged execution. Each stage checks the previous lock."""
import argparse,fcntl
from profiles import *
from swing.record import assemble
from swing.geometry import collect as geometry_batch
from swing.stats import analyze
from audit.accurate.verify import dispatch as certify_arcs

def ready(label):return Path('manifests/'+label+'.lock').exists()
def freeze_swing():
    for h in ['swing-plan','relay','sil','sil-choice','arc-refined']:verify_lock(h)
    parents=['F01','CUR01','CUR02','CUR03','STOP01','WAC01','HG02','CLR01','TRN01','YLD01','RLY01','SIL01']
    for k in parents:verify(k)
    for k,token in [('unit','65536 positions'),('worlds','184 unique'),('check','pilot identities'),('stats','identical counts')]:
        t=Path('logs/swing-'+k+'.txt').read_text().splitlines()[-1]
        assert t.startswith('PASS') and token in t,t
    fixed('swing/ledger.json',encode(registry())+b'\n')
    inputs=['swing/'+f for f in ('assemble.py cut.inc envelope.hpp controller.hpp pilot.cpp pilot generator.cpp generator '
         'test.cpp test verify.cpp verify Makefile profiles.py geometry.py checks.py stats.py check_stats.py record.py launch.py ledger.json').split()]
    for folder in ['transit/edition','swing/edition']:
        inputs+=list(Path(folder).glob('*.hpp'))
    inputs+=['archive/'+k+'/code.lock' for k in parents]
    for key in ('swing-plan','arc-refined'):
        inputs+=[s.split('  ',1)[1] for s in Path('manifests/'+key+'.lock').read_text().splitlines()]
    inputs+=['scripts/'+k+'.py' for k in 'batch metrics inference formal freeze promote design common replays equivalence'.split()]
    inputs+=['audit/'+k for k in 'arc_guard arc_guard.cpp confirmation.py depth.py entry'.split()]
    inputs+=['logs/swing-'+s+'.txt' for s in 'unit build build-geometry test-build verifier check stats worlds'.split()]
    inputs+='curve/base.py curve/check_geometry.py config/arm.json baseline/config/p0.json baseline/config/comparison.json'.split()
    inputs+='config/curve_sil_val.json config/curve_sil_dev.json config/curve_relay_val.json manifests/arc-refined.lock'.split()
    inputs+='analysis/curve_sil_val/decision.json analysis/curve_geometry/curve_swing_sample.csv manifests/swing-plan.lock manifests/sil-choice.lock'.split()
    inputs+='analysis/swing_debug/trials.csv analysis/swing_debug/support.csv'.split()
    inputs+='transit/strategy.hpp transit/section.hpp corridor/gate.hpp sil/sweepview.hpp sil/cones.hpp'.split()
    inputs+='relay/mixed.hpp relay/steer relay/compare.py relay/inspect relay/proof.py relay/scheme.py sil/controller'.split()
    inputs+='archive/CLR01/area/generator.cpp archive/RLY01/relay/geometry.inc archive/CUR01/curve/generator.cpp'.split()
    inputs+=list(Path('data/swing_sample').glob('*.json.gz'))
    snapshot(LABEL,inputs)
    locks('swing',inputs+['archive/'+LABEL+'/code.lock'])
    print('PASS',stamp(),LABEL,'code and design',digest('manifests/swing.lock'),flush=True)

def prepare(ks):
    label='swing-'+(ks[0] if len(ks)==1 else 'held')
    parent='swing' if ks==['dev'] else ('swing-dev-done' if ks==['val'] else 'swing-choice')
    verify_lock(parent)
    if ready(label):
        verify_lock(label);return
    selected_files=['manifests/'+parent+'.lock']
    for k in ks:
        name=NAMES[k]
        geometry_batch(k)
        config='config/'+name+'.json'
        fixed(config,encode(dict(worlds={},batches={name:setup(k)}))+b'\n')
        selected_files.extend([config,'manifests/scenes-'+name+'.lock','analysis/curve_geometry/'+name+'.csv'])
    locks(label,selected_files)
    print('PASS',stamp(),label,digest('manifests/'+label+'.lock'),flush=True)
def execute(k,j):
    config=setup(k);name=NAMES[k]
    a=Path('analysis')/name
    b=Path('analysis/results')/name
    key='swing-'+k+'-done'
    verify_lock('scenes-'+name)
    assert read('config/'+name+'.json')['batches'][name]==config
    if not (a/'summary.lock.json').exists():
        run(name,config,j)
        process(name,min(j,3))
    result=checked(name)
    saved,index=check_all(name)
    assert saved['lock']==verify(LABEL)[1] and all(saved[k]==v for k,v in config.items())
    assert all(digest(r['file'])==r['hash'] for r in index)
    assert len(index)==len(saved['methods'])*sum(v['size'] for v in distributions(k)['design'])
    if ready(key):
        verify_lock(key);return
    stage='swing-'+k+'-raw'
    if not ready(stage):
        assemble(k)
        locks(stage,[a/p for p in 'actions.csv.gz matched.csv.gz support.csv.gz rejections.csv.gz credit.json switch.csv contrasts.csv summary.lock.json'.split()])
    verify_lock(stage)
    stage='swing-'+k+'-report'
    if not ready(stage):
        analyze(k)
        locks(stage,list(b.glob('*'))+([a/'decision.json'] if k=='val' else []))
    verify_lock(stage)
    certify_arcs(name)
    entries=[x for x in list(a.glob('*'))+list(b.glob('*')) if x.is_file()]
    locks(key,entries+[Path('analysis/arc_guard',name,'totals.csv')])
    print('PASS',stamp(),k,result['n'],'episodes and arc audit',digest('manifests/'+key+'.lock'),flush=True)
def launch(mode,j):
    if mode=='freeze':freeze_swing();return
    verify_lock('swing');verify(LABEL)
    assert registry()==read('swing/ledger.json')
    if mode=='check':
        for label in ['dev','dev-done','val','val-done','choice','held','test-done','twin-done','pin-done','complete']:
            if ready('swing-'+label):verify_lock('swing-'+label)
        print('PASS',stamp(),LABEL,'design and recorded checkpoints')
        return
    if mode in ['all','dev','val']:
        prepare(['dev']);execute('dev',j)
        if mode=='dev':return
        prepare(['val']);execute('val',j)
        locks('swing-choice',['manifests/swing.lock','manifests/swing-val.lock','manifests/swing-val-done.lock',
             'analysis/'+NAMES['val']+'/decision.json'])
        result=choices()
        print('PASS',stamp(),result['choice'],result['qualified'],digest('manifests/swing-choice.lock'),flush=True)
        if mode=='val':return
    verify_lock('swing-choice')
    ks=['test','twin','pin']
    prepare(ks)
    if mode=='prepare':return
    for k in ks:execute(k,j)
    locks('swing-complete',['manifests/swing-choice.lock','manifests/swing-held.lock']+
          ['manifests/swing-'+k+'-done.lock' for k in ks])
    print('PASS',stamp(),LABEL,'complete',digest('manifests/swing-complete.lock'),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['all','check','freeze','dev','val','prepare','held'])
    p.add_argument('workers',type=int,nargs='?',default=3,choices=range(1,7))
    opt=p.parse_args()
    with open('logs/.swing-run','a') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        launch(opt.mode,opt.workers)

