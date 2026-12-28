#!/usr/bin/python3
"""Registered transfer of point-cloud work, the proposal and the early-stop rule."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','stop')]
from base import *
from grouped_comparisons import infer_grouped
from inference import checked,Paired
import stats as stop_stats
import numpy as np
release='WAC01'
exe='workarc/sim'
arms=('Work','VisualWork','LPax','LPvis','LPmix')
def config():
    v={}
    fit=fitting()
    assert fit==dict(curve=6,movement=25,passes=2)
    for key in ('tune','lp_tune'):
        for tag,d in cfg(key).items():
            if tag.rsplit('_',1)[0] in arms:v[tag]=task(d,fit)
    assert all(len([k for k in v if k.startswith(a+'_')])==8 for a in arms) and len(v)==40
    return dict(parameters=v,worlds={
        'workarc_test':dict(version='CUR01',generator='curve/generator',design=design(7000,200)),
        'workarc_plain':dict(version='F01',generator='bin/unfiltered',design=[dict(type='plain',start=968000,size=320)])})
def freeze_study():
    for k in ('workarc-plan','curve-base','look-validation','stop-selection','stop','look','scenes-curve_tune'):verify_lock(k)
    for v in ('F01','CUR01','CUR02','CUR03','STOP01'):verify(v)
    assert 'hidden geometry checks' in Path('logs/workarc-check.txt').read_text().splitlines()[-1]
    fixed('workarc/spec.json',encode(config())+b'\n')
    files=['workarc/'+k for k in ('spec.json Makefile assemble.py arcwork.hpp field.inc differential.hpp driver.hpp sim.cpp trial.cpp trial sim plan.py check.py').split()]
    files+=['scripts/'+k+'.py' for k in 'metrics batch common freeze inference formal design promote grouped_comparisons'.split()]
    files+=['manifests/'+k+'.lock' for k in 'workarc-plan curve-base look-validation stop-selection stop look scenes-curve_tune'.split()]
    files+=['archive/'+k+'/code.lock' for k in ('F01','CUR01','CUR02','CUR03','STOP01')]
    files+='config/arm.json config/lp_tune.json config/tune.json baseline/config/p0.json baseline/config/comparison.json docs/连续体点云总功与停止规则联合复核.md curve/base.py curve/check_geometry.py audit/confirmation.py stop/stats.py stop/tests.py'.split()
    snapshot(release,files);locks('workarc',files+['archive/'+release+'/code.lock'])
def stage(name,which,methods,j):
    verify_lock('workarc')
    verify_lock('scenes-'+which)
    c=experiment(methods,vers=release,split=which,program=exe)
    fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:c}))+b'\n')
    if Path('analysis/'+name+'/summary.lock.json').exists():
        checked(name);old,idx=check_all(name)
        assert all(old[k]==v for k,v in c.items()) and all(digest(t['file'])==t['hash'] for t in idx)
        print(stamp(),'verified',name,len(idx),flush=True)
    else:
        run(name,c,min(j,5));process(name,min(j,3))
def tune(j):
    x=config();assert x==read('workarc/spec.json')
    name='workarc_tune'
    stage(name,'curve_tune',x['parameters'],j)
    checked(name);d=select(name);assert set(d)==set(arms)
    p=Path('analysis')/name
    def rank(row):
        risk=int(row['fail_contact'])+int(row['fail_uncertified'])
        return (2*risk-int(row['successes']),risk,row['tag'])
    best=min(get_csv(p/'overall.csv'),key=rank)['tag']
    key=best.rsplit('_',1)[0]
    assert d[key]==x['parameters'][best]
    fixed(p/'winner.json',encode(dict(method=key,entry=best))+b'\n')
    locks('workarc-tuned',[p/k for k in 'overall.csv summary.lock.json selected.json choices.csv winner.json'.split()]+['manifests/workarc.lock'])
    print('PASS',stamp(),'tuned force for shared stopping',key,best,flush=True)
def methods_all():
    for k in ['workarc-tuned','curve-final','stop-selection','workarc']:verify_lock(k)
    a=read('analysis/curve_val/selection.json')
    assert a['chosen'] in ('R2','Dual','Sight') and a['methods']==read('look/validation.json')
    d=read('analysis/workarc_tune/selected.json')
    d.update({k:a['methods'][k] for k in ('TBSc','Contour','Q8','R4')})
    d.update(Active=a['methods'][a['chosen']],P0=task('P0',fitting()),P0F=task('P0F',fitting()))
    assert read('analysis/stop_val/selection.json')['preference']=='MaxRay'
    ray=read('analysis/stop_tune/selected.json')['MaxRay']
    assert (ray['tolerance'],ray['rule'])==(-1.5,'ray')
    f=read('analysis/workarc_tune/winner.json')['method']
    gates=dict(Ray='Active',RayForce=f,RayTBS='TBSc')
    for tag,base in gates.items():d[tag]=dict(d[base],rule=ray['rule'],tolerance=ray['tolerance'])
    assert len(d)==15 and all(p['options']==d['Active']['options'] for p in d.values())
    return dict(methods=d,selected=a['chosen'],force=f,gates=gates,primary=[['Active',m] for m in arms])
def prepare():
    d=methods_all()
    out='workarc/controllers.json'
    fixed(out,encode(d)+b'\n')
    locks('workarc-final',[out]+['manifests/'+k+'.lock' for k in 'workarc-tuned curve-final stop-selection workarc'.split()])
    x=config();assert x==read('workarc/spec.json')
    for k,spec in x['worlds'].items():
        scenes(k,spec);integrity(k)
        if k=='workarc_test':check(k)
        locks('scenes-'+k,['data/scenes/'+k+'/'+t+'.json' for t in ['worlds','spec']])
    locks('workarc-held',['manifests/'+k+'.lock' for k in ('workarc-final','scenes-workarc_test','scenes-workarc_plain')])
    print('PASS',stamp(),'frozen',d['selected'],d['force'],digest('manifests/workarc-held.lock'),flush=True)
def confirm(k,j):
    assert k in ('test','plain')
    verify_lock('workarc-held')
    d=methods_all();assert d==read('workarc/controllers.json')
    name='workarc_'+k
    stage(name,name,d['methods'],j)
    primary=list(map(tuple,d['primary'])) if k=='test' else []
    dimensions=((200,200),6) if k=='test' else ((320,),16)
    refs=['Active','Ray','RayForce','RayTBS']
    infer_grouped(name,[name],refs,primary,dimensions,['manifests/workarc-held.lock','manifests/workarc-final.lock'])
    stop_stats.reference=d['gates']
    stop_stats.check_prefixes(name)
    if k=='plain':
        p=Paired([name]);z=np.array([family(s,i)['scenes'][j]['barrier']['blocked'] for s,f,i,j,*_ in p.keys],dtype=bool)
        assert p.val('success')[:,z].sum()==0
        path=Path('analysis/results')/name
        save_csv(path/'by_proof.csv',(a for b in (False,True) for a in p.summary(z==b,blocked=int(b))))
        proof={(i,j):b for (s,f,i,j,*_),b in zip(p.keys,z)}
        r=list(get_csv('analysis/'+name+'/prefixes.csv.gz'))
        parts=[]
        for tag in d['gates']:
            for blocked in (0,1):
                group=[a for a in r if a['tag']==tag and proof[a['id'],int(a['idx'])]==blocked]
                parts.append(dict(tag=tag,blocked=blocked,n=len(group),
                    **{col:sum(int(u[col]) for u in group) for col in ('lost','avoided','unused','remaining','stop','late')}))
        save_csv(path/'stops_by_proof.csv',parts)
    print('PASS',name,stamp(),'all gate prefixes',flush=True)
if __name__=='__main__':
    os.chdir(root)
    key=sys.argv[1];j=int(sys.argv[2]) if len(sys.argv)>2 else 1
    if key=='freeze':freeze_study()
    elif key=='tune':tune(j)
    elif key=='prepare':prepare()
    else:confirm(key,j)

