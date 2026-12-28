#!/usr/bin/python3
"""PCC-specific campaign. Base solver and policies only; no reader of held-out results."""
from pathlib import Path
import sys,copy,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
from check_geometry import design,check
from equivalence import audit
from design import experiment
import design as original_design
version='CUR01'
program='curve/select'
def cfg(name):
    return read('config/'+name+'.json')['batches'][name]['methods']
def task(method,fit=None,mean=False):
    v=dict(method=method) if type(method) is str else copy.deepcopy(method)
    if fit is not None:
        assert not mean
        v['options']=dict(override=dict(task=dict(fit=fit)))
    elif mean:v['options']=dict(override=dict(task=dict(smooth_follow=True)))
    return v
def plans():
    fit={f'F_{i:02}':task(cfg('confirm')['R2'],dict(curve=a,movement=b,passes=2))
         for i,(a,b) in enumerate((a,b) for a in [6,16,26,36] for b in [10,25])}
    worlds={'curve_'+k:dict(version=version,generator='curve/generator',design=design(offset,n)) for k,offset,n in
           [('tune',1000,12),('dev',2000,24),('val',3000,48),('test',4000,200),('reserve',5000,200)]}
    worlds['curve_transfer']=dict(version='S01',design=original_design.design(936000,946000,64))
    groups=collections.defaultdict(dict)
    for name in ('tune','tbs_tune','r4tune'):
        for key,p in cfg(name).items():
            group,no=key.rsplit('_',1)
            if group not in ('Contour','Q8','Deep','H0','TBS','R4'):continue
            label={'H0':'R2','TBS':'TBSc'}.get(group,group)
            groups[label][label+'_'+no]=dict(p,method=label)
    assert len(groups)==6 and all(len(g)==8 for g in groups.values())
    return dict(worlds=worlds,fits=fit,methods=dict(groups))
def snapshot(release,files):
    dest=Path('archive')/release
    if (dest/'release.json').exists():verify(release);return
    records=[]
    for file in sorted(set(map(str,files))):
        q=dest/file;q.parent.mkdir(parents=True,exist_ok=True)
        if not q.exists():shutil.copy2(file,q)
        assert digest(q)==digest(file)
        records.append(digest(q)+'  '+file+'\n')
    fixed(dest/'code.lock',''.join(records).encode())
    h=digest(dest/'code.lock')
    fixed(dest/'release.json',encode(dict(release=release,files=len(records),lock=h,created=stamp()))+b'\n')
    verify(release)
    print(stamp(),'frozen',release,h,len(records),flush=True)
def locks(name,paths):
    fixed('manifests/'+name+'.lock',''.join(digest(k)+'  '+k+'\n' for k in sorted(set(map(str,paths)))).encode())
def verify_lock(name):
    for line in Path('manifests/'+name+'.lock').read_text().splitlines():
        h,k=line.split('  ',1)
        assert digest(k)==h,k
def freeze():
    for name in ('curve-plan','final-inputs','continuum'):verify_lock(name)
    assert 'PASS' in Path('logs/curve-sanity.txt').read_text().splitlines()[-1]
    assert 'PASS' in Path('logs/curve-geometry.txt').read_text().splitlines()[-1]
    inputs='curve/Makefile curve/select curve/generator curve/check_geometry.py curve/generator.cpp curve/conditioning.py curve/base.py curve/check_fit.py curve/linear.hpp curve/fit.hpp curve/assemble.py'.split()
    inputs+=[p for p in Path('curve/overlay').glob('*') if p.name!='assembled']
    inputs+=['config/'+k+'.json' for k in ('tune','tbs_tune','r4tune','confirm','arm')]
    inputs+=['baseline/config/p0.json','baseline/config/comparison.json','docs/连续体局部拟合与参数.md',
             'docs/连续体专用选向试验计划.md','manifests/curve-plan.lock','scripts/batch.py','scripts/metrics.py','scripts/common.py',
             'scripts/design.py','scripts/equivalence.py','scripts/freeze.py','audit/entry','curve/early.json']
    fixed('curve/early.json',encode(plans())+b'\n')
    snapshot(version,inputs)
    locks('curve-base',inputs+['archive/'+version+'/code.lock'])
def integrity(key):
    raw=keys(key)
    fingerprints=[k for x in raw for k in x['geometry']]
    assert len(set(fingerprints))==len(fingerprints)
    others={}
    for p in sorted(Path('data/scenes').glob('*/worlds.json')):
        if p.parent.name==key:continue
        for x in read(p):
            for k in x['geometry']:others[k]=p.parent.name
    for p in Path('data/curve_smoke').glob('*.json.gz'):
        for q in read(p)['scenes']:others[sha(encode(q['geom']))]='smoke'
    earlier=set(others)&set(fingerprints)
    assert not earlier,(key,earlier)
    print(stamp(),'PASS no overlap',key,len(fingerprints),'against',len(others),'previously registered geometries',flush=True)
def generate(k):
    verify_lock('curve-base')
    name='curve_'+k
    specs=read('curve/early.json')['worlds']
    assert specs==plans()['worlds']
    scenes(name,specs[name])
    integrity(name)
    if k!='transfer':check(name)
    locks('scenes-'+name,['data/scenes/'+name+'/'+x for x in ('worlds.json','spec.json')])
def perform(stage,split,methods,workers=1,choose=False,release=version,exe=program):
    verify_lock('curve-base')
    verify_lock('scenes-curve_'+split)
    name='curve_'+stage
    spec=experiment(methods,vers=release,split='curve_'+split,program=exe)
    initial='config/'+name+'.json'
    fixed(initial,encode(dict(worlds={},batches={name:spec}))+b'\n')
    if Path('analysis/'+name+'/summary.lock.json').exists():
        from inference import checked
        old=checked(name);cfg0,index=check_all(name)
        assert all(cfg0[k]==v for k,v in spec.items())
        assert all(digest(t['file'])==t['hash'] for t in index)
        print(stamp(),'verified',name,old['n'],flush=True)
    else:
        run(name,spec,min(5,workers))
        process(name,min(3,workers))
    if choose:return select(name)
    return methods
def fitting():
    return read('analysis/curve_fits/selected.json')['F']['options']['override']['task']['fit']
def methods():
    trial=read('analysis/curve_methods/selected.json')
    more=read('analysis/curve_peeks/selected.json')
    return dict(trial,**more)
def bases():
    common=fitting()
    defaults=cfg('confirm')
    ret={k:task(defaults['R2'],None,s) for k,s in [('Exact',False),('Mean',True)]}
    for k in ('R2','TBSc','Q8','Contour','Deep','R4','Straight','Axial'):
        ret['Fixed'+k]=task(defaults[k],common)
    w=methods()
    ret.update(w)
    ret['H0']=dict(w['R2'],method='H0')
    ret['Masked']=dict(w['R4'],mask_peek=True)
    return ret
def early(j):
    inputs=read('curve/early.json')
    assert inputs==plans()
    perform('fits','tune',inputs['fits'],j,True)
    common=fitting()
    opt={k:task(p,common) for g,d in inputs['methods'].items() if g!='R4' for k,p in d.items()}
    best=perform('methods','tune',opt,j,True)
    x=best['R2']
    y={k:dict(p,**{t:x[t] for t in ('look','beta','feed')}) for k,p in inputs['methods']['R4'].items()}
    perform('peeks','tune',{k:task(p,common) for k,p in y.items()},j,True)
    chosen=bases()
    perform('dev','dev',chosen,j)
    audit('curve_dev','H0','R2')
    print(stamp(),'PASS shared fitter and directional development')
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':freeze()
    elif sys.argv[1]=='generate':
        for s in sys.argv[2:]:generate(s)
    elif sys.argv[1]=='run':early(int(sys.argv[2]))
    else:raise ValueError('freeze/generate/run')

