#!/usr/bin/python3
"""Prepare, run and resume YLD01. Test geometries are downstream of validation."""
from assess import *
from cert import verify_batch
sys.path.append(str(root/'audit'))
from prove_arcs import verify_arcs
def selftest():
    # Locked tie handling in exact integer counts, including boundary ties.
    a={k:dict(n=100,s=50,r=2) for k in ('R2','Ray','Dense','Line','Arc')}
    b={k:dict(n=100,s=50,r=2) for k in a}
    b['R2'].update(s=51,r=5)
    assert pick(a,b)[0]=='Ray'
    a['Line']['s']=53;a['Arc']['s']=54
    assert pick(a,b)[0]=='Line'
    a['Dense']['s']=53;assert pick(a,b)[0]=='Dense'
    b['Dense']['r']=4;assert pick(a,b)[0]=='Line'
    a['Arc']['s']=55;assert pick(a,b)[0]=='Arc'
    a['Line']['r']=4;a['Arc']['r']=4;assert pick(a,b)[0]=='Ray'
    for key in ('workarc_test','workarc_plain'):
        saved=list(get_csv('analysis/results/'+key+'/effects.csv'))
        p=Paired([key])
        q=next(x for x in saved if x['ref']=='Ray' and x['other']=='Active')
        for field in ['risk','success']:
            z=score(p,'Ray','Active',field)
            for k,v in [('lo','lo'),('hi','hi'),('d','effect')]:
                assert abs(z[v]-float(q[field+'_'+k]))<1.e-10
            if field=='risk':assert abs(z['upper_guarded']-float(q['risk_upper95']))<1.e-10
        z=score(p,'Ray','Ray','success');assert z['count']==0 and z['p_sign']==z['sign_exact']==1
    print('PASS',stamp(),'frozen both-domain estimates and decision boundaries',flush=True)
def freeze_release():
    for k in ['corridor-plan','workarc-held','curve-final','stop-selection']:verify_lock(k)
    history='F01 CUR01 CUR02 CUR03 WAC01 STOP01'.split()
    for v in history:verify(v)
    assert 'archived identical' in Path('logs/corridor-check.txt').read_text().splitlines()[-1]
    assert 'PASS' in Path('logs/corridor-estimate.txt').read_text().splitlines()[-1]
    fixed('corridor/spec.json',encode(dict(validation=laws(),drafts={t:laws(t) for t in algos[:-1]},
          worlds={t:worlds(t) for t in ('val','test')}))+b'\n')
    files=['corridor/'+k for k in 'spec.json Makefile fixture.cpp choose.cpp gate.hpp fixture choose assess.py cert.py examples.py check.py laws.py launch.py'.split()]
    files+=['scripts/'+k+'.py' for k in 'metrics batch common freeze inference formal design promote grouped_comparisons replays'.split()]
    files+=['manifests/'+k+'.lock' for k in 'corridor-plan workarc-held curve-final stop-selection'.split()]
    files+=['archive/'+k+'/code.lock' for k in history]
    files+='config/arm.json baseline/config/p0.json baseline/config/comparison.json docs/连续方向与曲率的停止条件.md curve/base.py curve/check_geometry.py audit/entry audit/confirmation.py audit/prove_arcs.py audit/arc_guard audit/arc_guard.cpp stop/stats.py stop/tests.py stop/spatial.py workarc/controllers.json analysis/stop_val/selection.json analysis/curve_val/selection.json analysis/corridor/check_cases.csv logs/corridor-build.txt logs/corridor-check.txt logs/corridor-estimate.txt'.split()
    snapshot(Y,files)
    locks('corridor',files+['archive/'+Y+'/code.lock'])
    print('PASS',stamp(),Y,digest('manifests/corridor.lock'),flush=True)
def get_setup(split):
    verify_lock('corridor')
    verify(Y)
    spec=read('corridor/spec.json')
    assert spec['worlds'][split]==worlds(split)
    if split=='val':
        setup=spec['validation'];assert setup==laws()
        return setup,'corridor-validation','corridor'
    assert split=='test'
    verify_lock('corridor-choice')
    choice=read('analysis/corridor/selection.json')
    setup=spec['drafts'][choice['chosen']]
    assert setup==laws(choice['chosen'])==choice['setup']
    return setup,'corridor-held','corridor-choice'
def prepare(split):
    setup,lock,parent=get_setup(split)
    src=['manifests/'+parent+'.lock']
    for name,spec in worlds(split).items():
        scenes(name,spec);integrity(name)
        if 'corridor' in name:check(name)
        seeds={o['seed'] for o in expand(spec)}
        for fp in Path('data/scenes').glob('*/worlds.json'):
            if fp.parent.name!=name:
                old={int(v['id'].split('_')[-1]) for v in read(fp) if v['id'].split('_')[-1].isdigit()}
                assert not seeds.intersection(old),(fp,seeds.intersection(old))
        locks('scenes-'+name,['data/scenes/'+name+'/'+t+'.json' for t in ['worlds','spec']])
        cfg=experiment(setup['methods'],vers=Y,split=name,program=exe)
        fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:cfg}))+b'\n')
        src+=['manifests/scenes-'+name+'.lock','config/'+name+'.json']
    locks(lock,src)
    print('PASS',stamp(),'worlds frozen',lock,digest('manifests/'+lock+'.lock'),flush=True)
def phase(split,j):
    setup,lock,parent=get_setup(split)
    if not Path('manifests/'+lock+'.lock').exists():prepare(split)
    verify_lock(lock)
    entries=['manifests/'+lock+'.lock']
    for name in worlds(split):
        verify_lock('scenes-'+name)
        cfg=read('config/'+name+'.json')['batches'][name]
        assert cfg==experiment(setup['methods'],vers=Y,split=name,program=exe)
        path=Path('analysis')/name;res=Path('analysis/results')/name
        done='corridor-ok-'+name
        if Path('manifests/'+done+'.lock').exists():
            verify_lock(done)
            c,idx=check_all(name)
            assert all(digest(x['file'])==x['hash'] for x in idx)
            checked(name)
        else:
            if not (path/'summary.lock.json').exists():
                run(name,cfg,min(4,j));process(name,min(j,3))
            checked(name)
            if not (path/'analysis.lock').exists():
                analyze(name,setup,lock)
                fixed(path/'analysis.lock',encode({str(f):digest(f) for f in [res/'trace.json',res/'effects.csv',path/'prefixes.csv.gz',path/'changes.csv']})+b'\n')
            assert all(digest(f)==h for f,h in read(path/'analysis.lock').items())
            if not (path/'certificates.csv').exists():verify_batch(name)
            verify_arcs(name)
            records=[path/k for k in 'analysis.lock summary.lock.json overall.csv episodes.csv.gz truncations.csv prefixes.csv.gz discrepancies.csv.gz changes.csv certificates.csv'.split()]
            records+=list(res.glob('*.csv'))+[res/'trace.json',res/'paired.csv.gz',Path('analysis/arc_guard')/name/'totals.csv']
            locks(done,records)
        entries.append('manifests/'+done+'.lock')
    if split=='val':
        select_gate()
        entries+=['analysis/corridor/selection.json','analysis/corridor/ranking.csv']
        locks('corridor-choice',entries)
    else:
        primary()
        entries+=['analysis/results/corridor/'+f for f in ('primary.csv','limits.csv','decision.json')]
        locks('corridor-complete',entries)
    print('PASS',stamp(),Y,split,'all decisions and verifications',flush=True)
if __name__=='__main__':
    os.chdir(root)
    s=sys.argv[1]
    if s=='freeze':freeze_release()
    elif s=='selftest':selftest()
    elif s=='prepare':prepare(sys.argv[2])
    elif s in ('val','test'):phase(s,int(sys.argv[2]))
    else:raise ValueError(s)
