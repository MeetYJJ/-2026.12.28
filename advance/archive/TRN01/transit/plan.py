#!/usr/bin/python3
"""Seal first, then run each disjoint stage only after predecessor checks."""
from results import *
DEPS=['transit-plan','curve-base','curve-final','hull-next','hull-choice','workarc-tuned','junction','junction-seeds']
def study():
    return dict(cohorts={s:config(s) for s in PLAN},first=spec(),
        branches={key:dict(laws=spec(key),primary=primary(key)) for key in FACTOR})
def seal():
    for k in DEPS:verify_lock(k)
    prior='F01 CUR01 CUR02 CUR03 HG01 HG02 WAC01 JCT01 STOP01'.split()
    for v in prior:verify(v)
    fixed('transit/design.json',encode(study())+b'\n')
    files=[p for p in Path('transit').rglob('*') if p.is_file() and p.suffix!='.pyc']
    files+=[Path('archive')/v/'code.lock' for v in prior]
    files+=['manifests/'+f+'.lock' for f in DEPS]
    files+=['scripts/'+f+'.py' for f in 'common freeze metrics batch inference formal design equivalence paired_build promote'.split()]
    files+='analysis/curve_val/selection.json analysis/curve_hull_val/selection.json analysis/curve_geometry/curve_transit_sample.csv analysis/transit_sample/check.csv analysis/workarc_tune/selected.json config/curve_junction_dev.json'.split()
    files+='docs/入口分层与剩余行程的分解.md docs/细分入口与转向的配对验证.md config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/entry audit/arc_guard audit/confirmation.py audit/prove_arcs.py junction/generator junction/steer workarc/sim'.split()
    for label in ['sample','pilot','review']:
        f='logs/transit-'+label+'.txt'
        assert Path(f).read_text().splitlines()[-1].startswith('PASS'),f
        files.append(f)
    snapshot(LABEL,files)
    locks('transit',files+['archive/'+LABEL+'/code.lock'])
    print('PASS',stamp(),LABEL,digest('manifests/transit.lock'),flush=True)
def record(split):
    return dict(dev='transit',val='transit-dev-done',test='transit-choice')[split]
def lockname(split):
    return 'transit-held' if split=='test' else 'transit-'+split
def prepare(split):
    verify_lock('transit');verify_lock(record(split))
    design0=read('transit/design.json')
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
    perform('transit_'+split,'transit_'+split,opts,j,release=LABEL,exe=EXE)
    assert checked(k)['n']==len(opts)*PLAN[split][1]*12
    analysis(split)
    dest,top=paths(split)
    files=['manifests/'+lockname(split)+'.lock',dest/'conditions.csv',dest/'branches.csv.gz',dest/'summary.lock.json',
              top/'primary.csv',top/'effects.csv',top/'trace.json']
    mark='transit-'+split+'-done'
    if split=='val':
        files.append(dest/'choice.json');mark='transit-choice'
    locks(mark,files)
    print('PASS',stamp(),split,mark,digest('manifests/'+mark+'.lock'),flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':seal()
    else:execute(sys.argv[1],int(sys.argv[2]))

