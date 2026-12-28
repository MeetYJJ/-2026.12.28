#!/usr/bin/python3
"""Seal first, then run each disjoint stage only after predecessor checks."""
from results import *
DEPS=['dispatch-plan','transit','curve-base','curve-final','hull-next','hull-choice','workarc-tuned','junction','junction-seeds']
def study():
    return dict(cohorts={s:config(s) for s in PLAN},first=spec(),
        branches={key:dict(laws=spec(key),primary=primary(key)) for key in FACTOR})
def seal():
    for k in DEPS:verify_lock(k)
    prior='F01 CUR01 CUR02 CUR03 HG01 HG02 WAC01 JCT01 STOP01 TRN01'.split()
    for v in prior:verify(v)
    fixed('dispatch/design.json',encode(study())+b'\n')
    files=[p for p in Path('dispatch').rglob('*') if p.is_file() and p.suffix!='.pyc']
    files+=[Path('archive')/v/'code.lock' for v in prior]
    files+=['manifests/'+f+'.lock' for f in DEPS]
    files+=['scripts/'+f+'.py' for f in 'common freeze metrics batch inference formal design equivalence paired_build promote'.split()]
    files+='analysis/curve_val/selection.json analysis/curve_hull_val/selection.json analysis/curve_geometry/curve_dispatch_sample.csv analysis/dispatch_sample/check.csv analysis/workarc_tune/selected.json config/curve_junction_dev.json'.split()
    files+='docs/有界余量与换视停止时机.md scripts/replays.py analysis/dispatch_sample/outer.csv config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/entry audit/arc_guard audit/confirmation.py audit/prove_arcs.py junction/generator junction/steer workarc/sim'.split()
    for label in ['sample','pilot','choices','evidence']:
        f='logs/dispatch-'+label+'.txt'
        assert Path(f).read_text().splitlines()[-1].startswith('PASS'),f
        files.append(f)
    snapshot(LABEL,files)
    locks('dispatch',files+['archive/'+LABEL+'/code.lock'])
    print('PASS',stamp(),LABEL,digest('manifests/dispatch.lock'),flush=True)
def record(split):
    return dict(val='dispatch',test='dispatch-choice')[split]
def lockname(split):
    return 'dispatch-held' if split=='test' else 'dispatch-'+split
def prepare(split):
    verify_lock('dispatch');verify_lock(record(split))
    design0=read('dispatch/design.json')
    assert encode(design0)==encode(study())
    if split=='test':
        tag=read(paths('val')[0]/'choice.json')['selection']
        return design0['branches'][tag]['laws']
    return design0['first']
def ensure(split,opts):
    new=lockname(split)
    if Path('manifests',new+'.lock').exists():
        verify_lock(new);return
    geometry(split)
    ids={s:set(range(a,a+n)) for s,(a,n) in PLAN.items()}
    assert sum(len(g) for g in ids.values())==len(set.union(*ids.values()))
    k=name(split)
    for p in Path('data/scenes').glob('*/worlds.json'):
        if p.parent.name==k:continue
        assert not any(int(t['id'].rsplit('_',1)[1]) in ids[split] for t in read(p)),p
    table='analysis/curve_geometry/'+k+'.csv'
    assert len(list(get_csv(table)))==PLAN[split][1]*12
    cfg0=experiment(opts,vers=LABEL,split=k,program=EXE)
    path='config/'+k+'.json'
    fixed(path,encode(dict(worlds={},batches={k:cfg0}))+b'\n')
    files=['manifests/'+record(split)+'.lock','manifests/scenes-'+k+'.lock',table,path]
    locks(new,files)
    print(stamp(),split,new,digest('manifests/'+new+'.lock'),flush=True)
def execute(split,j):
    opts=prepare(split);ensure(split,opts)
    k=name(split)
    perform('dispatch_'+split,'dispatch_'+split,opts,j,release=LABEL,exe=EXE)
    assert checked(k)['n']==len(opts)*PLAN[split][1]*12
    analysis(split)
    dest,top=paths(split)
    files=['manifests/'+lockname(split)+'.lock',dest/'conditions.csv',dest/'branches.csv.gz',dest/'summary.lock.json',
              top/'primary.csv',top/'effects.csv',top/'trace.json',dest/'swaps.csv',dest/'bounds.csv.gz',dest/'assigned.csv.gz']
    mark='dispatch-'+split+'-done'
    if split=='val':
        files.append(dest/'choice.json');mark='dispatch-choice'
    locks(mark,files)
    print('PASS',stamp(),split,mark,digest('manifests/'+mark+'.lock'),flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':seal()
    else:execute(sys.argv[1],int(sys.argv[2]))

