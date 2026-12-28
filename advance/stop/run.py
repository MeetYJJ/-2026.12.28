#!/usr/bin/python3
"""Prospective STOP01 tests. Fixed geometric choices, no data-dependent resampling."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
from inference import checked,Paired
from tests import checks
import importlib
release0='STOP01'
prog='stop/rigid'
def parameters():
    r=cfg('confirm')['R2']
    return {f'{name}_{i:02}':dict(r,rule=rule,tolerance=d)
            for name,rule,x in [('Cover','cover',[34.32,22,17.16,11,8.58,5.5,2.75,0]),
                                ('MaxRay','ray',[-17.16,-12,-8,-5,-3,-1.5,-.8,0])]
            for i,d in enumerate(x)}
def worlds():
    def plain(start,n):
        return dict(version='F01',generator='bin/unfiltered',design=[dict(type='plain',start=start,size=n)])
    return dict(stop_tune=plain(960000,24),stop_val=plain(961000,48),stop_test=plain(962000,400),
                stop_free=dict(version='S01',design=original_design.design(963000,964000,64)),
                stop_out=dict(version='F01',generator='bin/ood',design=[dict(type='lattice',start=965000,size=200)]))
def freeze0():
    for k in ['stop-plan','final-inputs','continuum']:verify_lock(k)
    for k in ['ARC01','F01','S01']:verify(k)
    assert 'PASS' in Path('logs/stop-test.txt').read_text().splitlines()[-1]
    fixed('stop/spec.json',encode(dict(parameters=parameters(),worlds=worlds()))+b'\n')
    files='config/arm.json config/confirm.json baseline/config/p0.json baseline/config/comparison.json docs/已测点停止规则与配对方案.md'.split()
    files+=['stop/'+p for p in 'cover.hpp main.cpp check.cpp rigid arc check Makefile tests.py run.py stats.py spatial.py spec.json'.split()]
    files+=['scripts/'+p+'.py' for p in 'metrics batch common freeze inference formal design promote'.split()]
    files+=['curve/base.py','curve/check_geometry.py','manifests/stop-plan.lock','manifests/final-inputs.lock','manifests/continuum.lock']
    snapshot(release0,files)
    locks('stop',files+['archive/STOP01/code.lock'])
def subset(name):
    verify_lock('stop')
    spec=worlds()[name]
    assert spec==read('stop/spec.json')['worlds'][name]
    scenes(name,spec)
    integrity(name)
    locks('scenes-'+name,['data/scenes/'+name+'/'+p for p in ('spec.json','worlds.json')])
def start(name,which,labels,j,p=prog):
    verify_lock('stop');verify_lock('scenes-'+which)
    x=experiment(labels,vers=release0,split=which,program=p)
    fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:x}))+b'\n')
    if Path('analysis/'+name+'/summary.lock.json').exists():
        checked(name);c,idx=check_all(name)
        assert all(c[k]==v for k,v in x.items())
        assert all(digest(r['file'])==r['hash'] for r in idx)
        print(stamp(),'checked',name,len(idx),flush=True)
    else:
        run(name,x,min(j,5))
        process(name,min(j,3))
def short():
    checked('stop_tune')
    best=read('analysis/stop_tune/selected.json')
    assert set(best)=={'Cover','MaxRay'}
    base=cfg('confirm')['R2']
    return dict(best,R2=base,Late=dict(base,rule='late'),CoverFixed=parameters()['Cover_02'],RayFixed=parameters()['MaxRay_07'])
def full():
    d=short()
    v=cfg('confirm')
    for tag in ['R4','TBSc','Contour']:
        d[tag]=v[tag]
        d['Cover'+tag]=dict(v[tag],rule='cover',tolerance=d['Cover']['tolerance'])
    return d
def arcs():
    q=short()
    return {'Arc'+k:task(q[k],mean=True) for k in ('R2','Cover','MaxRay')}
def ranking():
    z=short()
    assert read('data/stop_val/run.json')['methods']==z
    checked('stop_val')
    rows={r['tag']:r for r in get_csv('analysis/stop_val/overall.csv')}
    def risk(r):return int(r['fail_contact'])+int(r['fail_uncertified'])
    a=rows['R2'];n=int(a['episodes'])
    assert n==768
    keep=[];out=[]
    for k,v in sorted(rows.items()):
        assert n==int(v['episodes'])
        ds=int(v['successes'])-int(a['successes']);dr=risk(v)-risk(a)
        ok=100*ds>=-n and 100*dr<=-n
        score=int(v['successes'])-2*risk(v)
        if ok and k in ('Cover','MaxRay'):keep.append((-score,risk(v),int(k=='Cover'),k))
        out.append(dict(tag=k,n=n,delta_s=ds,delta_r=dr,score=score,threshold=int(ok)))
    select0=min(keep)[-1] if keep else 'R2'
    save_csv('analysis/stop_val/adoption.csv',out)
    final=dict(preference=select0,law=z[select0],joint=full(),arc=arcs(),summary=checked('stop_val'),
               source=digest('manifests/stop.lock'),decision=digest('analysis/stop_val/adoption.csv'))
    fixed('analysis/stop_val/selection.json',encode(final)+b'\n')
    paths=['analysis/stop_val/'+s for s in ('overall.csv','adoption.csv','selection.json')]
    paths+=['analysis/stop_tune/'+s for s in ('selected.json','choices.csv','overall.csv')]
    locks('stop-selection',paths+['manifests/stop.lock','stop/spec.json'])
    print('PASS',stamp(),'decision before new test',select0,out,flush=True)
def early0(j):
    subset('stop_tune')
    assert read('stop/spec.json')['parameters']==parameters()
    start('stop_tune','stop_tune',parameters(),j)
    select('stop_tune')
    subset('stop_val')
    start('stop_val','stop_val',short(),j)
    from stats import check_prefixes
    check_prefixes('stop_val')
    ranking()
def confirm0(j):
    from stats import analyze
    verify_lock('stop-selection')
    params=read('analysis/stop_val/selection.json')
    assert full()==params['joint'] and arcs()==params['arc']
    for n in ['stop_test','stop_free','stop_out']:
        subset(n)
        start(n,n,full(),j)
        start(n+'_arc',n,arcs(),j,'stop/arc')
        analyze(n)
if __name__=='__main__':
    os.chdir(root)
    k=sys.argv[1]
    if k=='freeze':freeze0()
    elif k=='early':early0(int(sys.argv[2]))
    elif k=='confirm':confirm0(int(sys.argv[2]))
    else:raise ValueError('freeze, early or confirm')

