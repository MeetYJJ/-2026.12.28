#!/usr/bin/python3
"""SIL01. Bounded worker count, restart by verified shard and completed phase."""
import argparse,fcntl
from design_sil import *
from record import assemble
from worlds import inspect_geometry
from estimates import write_sil
from prove_arcs import verify_arcs

def ready(label):return Path('manifests/'+label+'.lock').exists()
def freeze_sil():
    for h in ['sil-plan','area-held','throat','curve-final','workarc-final']:verify_lock(h)
    parents=['F01','CUR01','CUR02','CUR03','STOP01','WAC01','CLR01']
    for k in parents:verify(k)
    for k,token in [('grid','8704'),('worlds','108 unique'),('check','closed-loop, shared entry'),('unit-stats','Holm')]:
        t=Path('logs/sil-'+k+'.txt').read_text().splitlines()[-1]
        assert t.startswith('PASS') and token in t,t
    fixed('sil/ledger.json',encode(ledger())+b'\n')
    inputs=['sil/'+f for f in ('cones.hpp sweepview.hpp controller.cpp generator.cpp test.cpp test generator controller Makefile '
         'ledger.json design_sil.py estimates.py record.py check_sil.py worlds.py check_tests.py launch.py').split()]
    inputs+=['archive/'+k+'/code.lock' for k in parents]
    inputs+=[s.split('  ',1)[1] for s in Path('manifests/sil-plan.lock').read_text().splitlines()]
    inputs+=['scripts/'+k+'.py' for k in 'batch metrics inference formal freeze promote design common replays equivalence'.split()]
    inputs+=['audit/'+k for k in 'arc_guard arc_guard.cpp prove_arcs.py confirmation.py depth.py portholes.py entry'.split()]
    inputs+=['logs/sil-'+s+'.txt' for s in 'grid check worlds unit-stats build-geom build-unit build'.split()]
    inputs+='curve/base.py curve/check_geometry.py area/geometry.py config/arm.json config/curve_slots.json'.split()
    inputs+='baseline/config/p0.json baseline/config/comparison.json analysis/curve_val/selection.json manifests/sil-plan.lock'.split()
    inputs+='analysis/curve_geometry/area_sample.csv analysis/curve_geometry/curve_sil_debug.csv analysis/curve_geometry/curve_sil_original.csv'.split()
    inputs+='analysis/sil_debug/images.csv analysis/sil_debug/controls.csv'.split()
    inputs+=list(Path('data/sil_sample').glob('*.json.gz'))
    snapshot(LABEL,inputs)
    locks('sil',inputs+['archive/'+LABEL+'/code.lock'])
    print('PASS',stamp(),LABEL,'code and design',digest('manifests/sil.lock'),flush=True)
def prepare(ks):
    label='sil-'+(ks[0] if len(ks)==1 else 'held')
    parent='sil' if ks==['dev'] else ('sil-dev-done' if ks==['val'] else 'sil-choice')
    verify_lock(parent)
    if ready(label):
        verify_lock(label);return
    selected_files=['manifests/'+parent+'.lock']
    for k in ks:
        name=NAME[k]
        inspect_geometry(k)
        config='config/'+name+'.json'
        fixed(config,encode(dict(worlds={},batches={name:scheme(k)}))+b'\n')
        selected_files.extend([config,'manifests/scenes-'+name+'.lock','analysis/curve_geometry/'+name+'.csv'])
    locks(label,selected_files)
    print('PASS',stamp(),label,digest('manifests/'+label+'.lock'),flush=True)
def execute(k,j):
    config=scheme(k);name=NAME[k]
    a=Path('analysis')/name
    b=Path('analysis/results')/name
    key='sil-'+k+'-done'
    verify_lock('scenes-'+name)
    assert read('config/'+name+'.json')['batches'][name]==config
    if not (a/'summary.lock.json').exists():
        run(name,config,j)
        process(name,min(j,3))
    result=checked(name)
    saved,index=check_all(name)
    assert saved['lock']==verify(LABEL)[1] and all(saved[k]==v for k,v in config.items())
    assert all(digest(r['file'])==r['hash'] for r in index)
    assert len(index)==len(saved['methods'])*sum(v['size'] for v in design_sil(k)['design'])
    if ready(key):
        verify_lock(key);return
    stage='sil-'+k+'-raw'
    if not ready(stage):
        assemble(k)
        locks(stage,[a/p for p in ('actions.csv.gz','scope.csv','summary.lock.json')]+list(a.glob('crossings.csv.gz')))
    verify_lock(stage)
    stage='sil-'+k+'-report'
    if not ready(stage):
        write_sil(k)
        locks(stage,list(b.glob('*'))+([a/'decision.json'] if k=='val' else []))
    verify_lock(stage)
    verify_arcs(name)
    entries=[x for x in list(a.glob('*'))+list(b.glob('*')) if x.is_file()]
    locks(key,entries+[Path('analysis/arc_guard',name,'totals.csv')])
    print('PASS',stamp(),k,result['n'],'episodes and arc audit',digest('manifests/'+key+'.lock'),flush=True)
def launch(mode,j):
    if mode=='freeze':freeze_sil();return
    verify_lock('sil');verify(LABEL)
    assert ledger()==read('sil/ledger.json')
    if mode=='check':
        for label in ['dev','dev-done','val','val-done','choice','held','test-done','frames-done','usual-done','complete']:
            if ready('sil-'+label):verify_lock('sil-'+label)
        print('PASS',stamp(),LABEL,'design and recorded checkpoints')
        return
    if mode in ['all','dev','val']:
        prepare(['dev']);execute('dev',j)
        if mode=='dev':return
        prepare(['val']);execute('val',j)
        locks('sil-choice',['manifests/sil.lock','manifests/sil-val.lock','manifests/sil-val-done.lock',
             'analysis/'+NAME['val']+'/decision.json'])
        result=selected()
        print('PASS',stamp(),result['choice'],result['qualified'],digest('manifests/sil-choice.lock'),flush=True)
        if mode=='val':return
    verify_lock('sil-choice')
    ks=['test','frames','usual']
    prepare(ks)
    if mode=='prepare':return
    for k in ks:execute(k,j)
    locks('sil-complete',['manifests/sil-choice.lock','manifests/sil-held.lock']+
          ['manifests/sil-'+k+'-done.lock' for k in ks])
    print('PASS',stamp(),LABEL,'complete',digest('manifests/sil-complete.lock'),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['all','check','freeze','dev','val','prepare','held'])
    p.add_argument('workers',type=int,nargs='?',default=3,choices=range(1,7))
    opt=p.parse_args()
    with open('logs/.sil-run','a') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        launch(opt.mode,opt.workers)

