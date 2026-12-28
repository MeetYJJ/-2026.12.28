#!/usr/bin/python3
"""JCT01. Freeze full alternatives up front. Lock selected val arm before constructing test."""
from stats import *
DEPS=['junction-plan','curve-base','curve-final','hull-next','hull-choice']
def study():
    return dict(cohorts={s:config(s) for s in PLAN},first=policies(),
        branches={key:dict(laws=policies(True,key),primary=primary(key)) for key in FACTORS})
def seal():
    for k in DEPS:verify_lock(k)
    prior='F01 CUR01 CUR02 CUR03 HG01 HG02'.split()
    for v in prior:verify(v)
    interventions()
    fixed('junction/design.json',encode(study())+b'\n')
    files=[p for p in Path('junction').rglob('*') if p.is_file() and p.suffix!='.pyc']
    files+=[Path('archive')/v/'code.lock' for v in prior]
    files+=['manifests/'+f+'.lock' for f in DEPS]
    files+=['scripts/'+f+'.py' for f in 'common freeze metrics batch inference formal design equivalence paired_build promote'.split()]
    files+='analysis/curve_val/selection.json analysis/curve_hull_val/selection.json analysis/curve_geometry/curve_junction_sample.csv analysis/junction_sample/policies.csv'.split()
    files+='docs/偏心入口后的连续转向试验.md docs/入口后转向的约束拟合与见证.md config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/entry audit/arc_guard audit/confirmation.py audit/prove_arcs.py'.split()
    for label in ['kkt','check','sample']:
        f='logs/junction-'+label+'.txt'
        assert Path(f).read_text().splitlines()[-1].startswith('PASS'),f
        files.append(f)
    snapshot(LABEL,files)
    locks('junction',files+['archive/'+LABEL+'/code.lock'])
def record(split):
    if split=='dev':return 'junction'
    if split=='val':return 'junction-dev-done'
    if split=='test':return 'junction-choice'
    raise ValueError(split)
def lockname(split):
    return 'junction-held' if split=='test' else 'junction-'+split
def prepared(split):
    verify_lock('junction')
    verify_lock(record(split))
    spec=read('junction/design.json')
    assert encode(spec)==encode(study())
    if split=='test':
        winner=read(paths('val')[0]/'choice.json')['selection']
        return spec['branches'][winner]['laws']
    return spec['first']
def ensure(split,opts):
    new=lockname(split)
    if Path('manifests',new+'.lock').exists():
        verify_lock(new);return
    geometry(split)
    ids={s:set(range(a,a+n)) for s,(a,n) in PLAN.items()}
    assert sum(len(g) for g in ids.values())==len(set.union(*ids.values()))
    for p in Path('data/scenes').glob('*/worlds.json'):
        if p.parent.name==name(split):continue
        assert not any(int(t['id'].rsplit('_',1)[1]) in ids[split] for t in read(p)),p
    k=name(split)
    table='analysis/curve_geometry/'+k+'.csv'
    assert len(list(get_csv(table)))==PLAN[split][1]*12
    cfg=experiment(opts,vers=LABEL,split=k,program=EXE)
    path='config/'+k+'.json'
    fixed(path,encode(dict(worlds={},batches={k:cfg}))+b'\n')
    files=['manifests/'+record(split)+'.lock','manifests/scenes-'+k+'.lock',table,path]
    locks(new,files)
    print(stamp(),split,new,digest('manifests/'+new+'.lock'),flush=True)
def execute(split,workers):
    opts=prepared(split)
    ensure(split,opts)
    k=name(split)
    perform('junction_'+split,'junction_'+split,opts,workers,release=LABEL,exe=EXE)
    assert checked(k)['n']==len(opts)*PLAN[split][1]*12
    analysis(split)
    dest,top=paths(split)
    files=['manifests/'+lockname(split)+'.lock',dest/'conditions.csv',dest/'branches.csv.gz',dest/'summary.lock.json',
              top/'primary.csv',top/'effects.csv',top/'trace.json']
    mark='junction-'+split+'-done'
    if split=='val':
        files.append(dest/'choice.json');mark='junction-choice'
    locks(mark,files)
    print('PASS',stamp(),split,mark,digest('manifests/'+mark+'.lock'),flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':seal()
    else:execute(sys.argv[1],int(sys.argv[2]))

