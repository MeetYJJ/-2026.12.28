#!/usr/bin/python3
"""NAV01: controlled adaptations of centering vs. simultaneous advancement."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
from check import candidates
from grouped_comparisons import infer_grouped,checked
ver='NAV01'
keys0=['Switch','Servo','Blob','QServo']
def interface():
    return {'rigid':dict(program='centering/rigid',train='tune',test='stop_free',rules=candidates()),
            'pcc':dict(program='centering/pcc',train='curve_tune',test='curve_test',
                        rules={k:task(v,fitting()) for k,v in candidates().items()})}
def seal():
    for version0 in ['F01','CUR01','STOP01']:
        verify(version0)
    for key in ['nav-plan','curve-base','stop','final-inputs','scenes-curve_tune']:
        verify_lock(key)
    for task0 in ('check','controls'):
        lines=Path('logs/nav-'+task0+'.txt').read_text().splitlines()[-2:]
        for key,line in zip(['rigid','pcc'],lines):
            assert line.startswith('PASS') and key in line
    assert 'PASS' in Path('logs/paired-groups.txt').read_text().splitlines()[-1]
    for label,t in interface().items():
        assert not Path('data/scenes/'+t['test']+'/worlds.json').exists()
        assert len(t['rules'])==32
    files=['centering/'+k for k in 'Makefile check.py controls.py plan.py guidance.hpp sim.cpp rigid pcc parameters.json'.split()]
    files+=[s.split('  ',1)[1] for s in Path('manifests/nav-plan.lock').read_text().splitlines()]
    files+=['scripts/'+q+'.py' for q in ('common','batch','metrics','design','inference','formal','grouped_comparisons')]
    files+='config/arm.json config/confirm.json baseline/config/p0.json baseline/config/comparison.json'.split()
    files+=['manifests/'+q+'.lock' for q in ['curve-base','stop','final-inputs','nav-plan','scenes-curve_tune']]
    files+='curve/base.py curve/check_fit.py curve/check_geometry.py analysis/curve_fits/selected.json audit/confirmation.py'.split()
    files+=[f'data/scenes/{key}/{n}.json' for key in ['tune','curve_tune'] for n in ['worlds','spec']]
    fixed('centering/parameters.json',encode(interface())+b'\n')
    snapshot(ver,files)
    locks('nav',files+['archive/'+ver+'/code.lock'])
    print('PASS',stamp(),'NAV01 and 2x32 parameters sealed',flush=True)
def batch0(name,key,split,methods,j):
    verify_lock('nav')
    t=interface()
    assert t==read('centering/parameters.json')
    data=t[key]
    which=data[split]
    if which!='tune':verify_lock('scenes-'+which)
    spec=experiment(methods,vers=ver,split=which,program=data['program'])
    fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:spec}))+b'\n')
    if Path('analysis/'+name+'/summary.lock.json').exists():
        checked(name);cf,roster=check_all(name)
        assert all(cf[k]==val for k,val in spec.items())
        assert all(digest(r['file'])==r['hash'] for r in roster)
        print('verified',name,len(roster),flush=True)
    else:
        run(name,spec,min(4,j));process(name,min(3,j))
def tune(key,j):
    name='curve_nav_tune' if key=='pcc' else 'nav_tune'
    data=interface()[key]
    batch0(name,key,'train',data['rules'],j)
    z=select(name)
    assert set(z)==set(keys0)
    if key=='rigid':
        z.update({k:cfg('confirm')[k] for k in ('Q8','Deep','Contour','TBSc','R2')})
    p=Path('analysis',name)
    fixed(p/'recommended.json',encode(z)+b'\n')
    locks('nav-'+key,[p/(k+'.json') for k in ('recommended','selected','summary.lock')]+
          [p/'choices.csv',p/'overall.csv','manifests/nav.lock'])
    print('PASS',stamp(),key,'selection frozen',flush=True)
def confirm(key,j):
    verify_lock('nav-'+key)
    arc=key=='pcc'
    name='curve_nav' if arc else 'nav'
    v=read('analysis/'+name+'_tune/recommended.json')
    batch0(name,key,'test',v,j)
    if arc:
        master=read('analysis/results/curve_test/trace.json')
        chosen=master['refs'][0]
        assert read('data/curve_test/run.json')['methods']['R2']==methods()['R2']
        infer_grouped(name,['curve_test',name],['R2']+([chosen] if chosen!='R2' else []),
            [('R2',k) for k in keys0],((200,200),6),['manifests/nav-pcc.lock','analysis/results/curve_test/trace.json'])
    else:
        infer_grouped(name,[name],['R2'],[],((64,64),16),['manifests/nav-rigid.lock'])
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':seal()
    elif sys.argv[1] in ['tune','test']:
        (tune if sys.argv[1]=='tune' else confirm)(sys.argv[2],int(sys.argv[3]))
    else:raise ValueError('freeze, tune or test with rigid/pcc WORKERS')

