#!/usr/bin/python3
"""Technical rehearsal. Reuse one existing debug mother per class. No selection."""
from launch import *
from geometry import inspect_geometry
import evidence,importlib
def rehearse():
    ctl=profiles('Relay')
    inputs=['relay/steer','relay/check_flow.py','relay/mixed.hpp','relay/generator','relay/inspect',
         'config/arm.json','baseline/config/p0.json','baseline/config/comparison.json']
    checkfiles=['relay/'+s+'.py' for s in ('evidence','proof','scheme','compare')]
    settings=[digest(q) for q in inputs+checkfiles]
    base=root/'review/relay_flow'/sha(encode([settings,ctl]))[:14]
    base.mkdir(parents=True,exist_ok=True)
    specs=distributions('sample')
    for r in specs['design']:r['size']=1
    specs['version']='RLY_debug'
    name='curve_relay_debug'
    # Two old XFR01 seed values, unscored. Check the pin encoding only.
    with Pipe(GENERATOR) as sim,Pipe('audit/entry') as ax,Pipe('audit/arc_guard') as guard:
        for typ,seed in [('slotpin',2200000),('rodpin',2210000)]:
            a=sim(dict(type=typ,seed=seed))
            assert len(list(inspect_geometry(a,ax,guard)))==2
    os.chdir(base)
    importlib.import_module('freeze').root=base
    for n in ('audit','config','baseline','scripts','relay'):
        q=base/n
        if not q.exists():q.symlink_to(os.path.relpath(root/n,q.parent),target_is_directory=True)
        assert q.resolve()==root/n
    snapshot('RLY_debug',inputs+checkfiles)
    scenes(name,specs)
    for r in keys(name):assert digest(root/'data/relay_sample'/(r['id']+'.json.gz'))==r['hash']
    cfg0=experiment(ctl,vers='RLY_debug',split=name,program=PROGRAM)
    if not Path('analysis',name,'summary.lock.json').is_file():
        run(name,cfg0,2);process(name,2)
    # Exercise both paths and the 16-arm prefix code without issuing a
    # validation choice. This temporary data tree has no config outputs.
    NAMES['test']=name
    evidence.NAMES['test']=name
    evidence.setup=lambda k:cfg0
    evidence.choices=lambda:dict(choice='Relay')
    organize('test');verify_arcs(name)
    assert checked(name)['n']==640
    print('PASS',stamp(),base.relative_to(root),'5 old worlds, 16 arms, raw evidence and prefixes',flush=True)
if __name__=='__main__':rehearse()

