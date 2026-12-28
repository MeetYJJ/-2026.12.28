#!/usr/bin/python3
"""Locked, final development round for the continuous-curvature sensor."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','sight')]
from base import *
from run import acceptance,files_for,row,checked
from projection import inspect
from grouped_comparisons import infer_grouped
release='CUR03'
exe='look/sim'
def inputs():
    verify_lock('look-plan')
    assert read('analysis/curve_sight_dev/decision.json')['passes']==0
    start=methods()['R2']
    assert start==task(dict(method='R2',beta=2,feed=12,look=80),fitting())
    space={'Dual_%02d'%i:dict(start,method='Dual',long_mm=d,loss=w,cap_mm=20) for i,(d,w) in
           enumerate((d,w) for d in (128,160) for w in (.5,1.,2.,4.))}
    space.update({'Long_%02d'%i:dict(start,look=d) for i,d in enumerate(range(80,193,16))})
    return space
def freeze_look():
    for name in ('curve-base','sight','look-plan'):verify_lock(name)
    assert 'PASS' in Path('logs/look-test.txt').read_text().splitlines()[-1]
    fixed('look/space.json',encode(inputs())+b'\n')
    files=files_for('sight')+files_for('look-plan')
    files+=['look/'+k for k in 'Makefile dual.hpp sim.cpp sim check.py series.py space.json diagnose.py'.split()]
    files+=['scripts/grouped_comparisons.py','audit/confirmation.py','audit/depth.py','scripts/replays.py','manifests/sight.lock','manifests/look-plan.lock']
    snapshot(release,files)
    locks('look',files+['archive/'+release+'/code.lock'])
def extra():
    checked('curve_look_tune')
    best=read('analysis/curve_look_tune/selected.json')
    a=best['Dual']
    # g_D >= -r. Setting the cap to 30 mm is exactly uncapped here.
    return dict(best,NoCap=dict(a,cap_mm=30),SameD=dict(methods()['R2'],look=a['long_mm']))
def versions():
    return dict(bases(),**extra(),**read('analysis/curve_sight_tune/selected.json'))
def stage(subset,j):
    verify_lock('look')
    return perform(subset,subset,versions(),j,False,release,exe)
def develop(j):
    verify_lock('look')
    tune=inputs();assert tune==read('look/space.json')
    models=perform('look_tune','tune',tune,j,True,release,exe)
    assert sorted(models)==['Dual','Long']
    perform('look_dev','dev',extra(),j,False,release,exe)
    a=row('curve_dev','R2')
    b=row('curve_look_dev','Dual')
    out=acceptance('R2','Dual',a,b)
    fixed('analysis/curve_look_dev/decision.json',encode(out)+b'\n')
    print('PASS',stamp(),'second development',out,flush=True)
    items=['analysis/curve_look_dev/decision.json','analysis/curve_look_tune/selected.json','manifests/look.lock','curve/early.json']
    for m in ['curve_dev','curve_look_dev','curve_look_tune','curve_sight_dev','curve_sight_tune']:
        checked(m)
        for k in ('summary.lock.json','overall.csv'):items.append('analysis/'+m+'/'+k)
    fixed('look/validation.json',encode(versions())+b'\n')
    locks('look-validation',items+['look/validation.json'])
    print('PASS',stamp(),'all settings locked',digest('manifests/look-validation.lock'),flush=True)


def validate_once(j):
    for lock in ('look','look-validation'):verify_lock(lock)
    settings=read('look/validation.json')
    assert versions()==settings
    generate('val')
    stage('val',j)
    name='curve_val';checked(name)
    anchor='R2';log=[];alternatives=[]
    observed={r['tag']:r for r in get_csv('analysis/'+name+'/overall.csv')}
    assert list(sorted(observed))==sorted(settings)
    def decide(tag):
        return acceptance(anchor,tag,observed[anchor],observed[tag])
    for tag in ('Sight','Dual'):
        rec=decide(tag);log.append(rec)
        if rec['passes']:anchor=tag
    for tag in ('FixedStraight','FixedAxial','Contour','Q8','Deep','TBSc','R4','Long','SameD','NoCap'):
        alternatives.append(decide(tag))
    pairs=[('FixedR2',s) for s in ('Exact','Mean')]+[(anchor,s) for s in ('Q8','Contour','Deep','TBSc','R2') if s!=anchor]
    refs=list(dict.fromkeys([anchor,'FixedR2','R2','Dual','R4','Sight']))
    x=dict(chosen=anchor,chronology=log,alternatives=alternatives,primary=pairs,refs=refs,methods=settings,
           lock=digest('manifests/look-validation.lock'))
    p=Path('analysis/curve_val')
    fixed(p/'selection.json',encode(x)+b'\n')
    save_csv(p/'adoption.csv',log+alternatives)
    items=[p/k for k in ('selection.json','adoption.csv','overall.csv','summary.lock.json')]
    items+=['manifests/look-validation.lock','manifests/scenes-curve_val.lock','look/series.py','scripts/grouped_comparisons.py',
            'audit/confirmation.py','scripts/metrics.py','scripts/inference.py','curve/early.json','look/sim']
    locks('curve-final',items)
    print('PASS',stamp(),'selection',anchor,log,'lock',digest('manifests/curve-final.lock'),flush=True)
def prepare_final():
    for lock in ('look','look-validation','curve-final'):verify_lock(lock)
    spec=read('analysis/curve_val/selection.json')
    assert spec['methods']==versions()
    items=['manifests/curve-final.lock','manifests/look.lock']
    for key in ('test','transfer'):
        generate(key)
        name='curve_'+key
        cfg0=experiment(versions(),vers=release,split=name,program=exe)
        path0='config/'+name+'.json'
        fixed(path0,encode(dict(worlds={},batches={name:cfg0}))+b'\n')
        items.extend([path0,'manifests/scenes-'+name+'.lock'])
    locks('curve-held',items)
    print('PASS',stamp(),'settings, analysis and geometry sealed before outcomes',digest('manifests/curve-held.lock'),flush=True)
def confirm(key,j):
    assert key in ('test','transfer')
    for lock in ('look','look-validation','curve-final','curve-held'):verify_lock(lock)
    x=read('analysis/curve_val/selection.json')
    name='curve_'+key
    assert x['methods']==versions() and x['refs'][0]==x['chosen']
    stage(key,j)
    audit(name,'H0','R2')
    primary=list(map(tuple,x['primary'])) if key=='test' else []
    dimensions=((200,200),6) if key=='test' else ((64,64),16)
    infer_grouped(name,[name],x['refs'],primary,dimensions,['manifests/curve-final.lock','manifests/curve-held.lock'])
    inspect(name)
    print('PASS',stamp(),'checked paired data',name,flush=True)
if __name__=='__main__':
    os.chdir(root)
    arg=sys.argv[1]
    if arg=='freeze':freeze_look()
    elif arg=='dev':develop(int(sys.argv[2]))
    elif arg=='val':validate_once(int(sys.argv[2]))
    elif arg=='prepare':prepare_final()
    elif arg in ('test','transfer'):confirm(arg,int(sys.argv[2]))
    else:raise ValueError('freeze | dev j | val j | prepare | test j | transfer j')

