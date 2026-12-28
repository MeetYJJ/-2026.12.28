#!/usr/bin/python3
"""Checkpoint by original matrix family. All four combinations are required."""
from probe import *
def freeze_run():
    adapter()
    t=Path('logs/partition-check.txt').read_text().strip().splitlines()[-1]
    assert 'PASS' in t and '80 development runs 40 matched archives 40 fixed-sensing prefixes' in t
    src=['manifests/'+k+'.lock' for k in ('partition-plan','opening','final-inputs')]
    src+=[f'partition/{k}' for k in 'audit.hpp structure.py sim.cpp sim Makefile probe.py run.py tables.py'.split()]
    src+=['data/scenes/test/worlds.json','config/arm.json','config/confirm.json','config/opening.json','opening/first.cpp',
          'bin/sim','opening/rigid','audit/guard','audit/guard.cpp','archive/F01/code.lock','src/engine.hpp']
    src+=[f'scripts/{k}.py' for k in 'paired_build common batch metrics freeze'.split()]+['curve/base.py']
    src+=list(map(str,Path('src').glob('*.hpp')))
    snapshot('PAR01',src)
    locks('partition',src+['archive/PAR01/code.lock'])
    print('PASS',stamp(),'locked',digest('manifests/partition.lock'),flush=True)
def fixed_sources():
    verify_lock('partition');adapter();verify('PAR01')
    return digest('manifests/partition.lock'),base_tables(),inputs()
def pointer(name,seal):
    f=here/'parts'/(name+'.json.gz')
    h=f.with_suffix('').with_suffix('.ok')
    m=read(h)
    assert m['sha']==digest(f) and m['file']==str(f) and m['name']==name and m['seal']==seal
    x=read(f)
    assert x['seal']==seal and x['name']==name
    assert len(x['items'])==m['count']==(4 if name=='pair' else 20)
    return m,x['items']
def consistent(row,meta,ctrl,rule):
    assert row['setup']==meta
    z=row['runs']
    assert set(z)==set(designs)==set(row['guard'])
    for k,o in z.items():
        validate(o)
        assert o['stream']==meta['stream'] and o['method']==rule
        s=o['summary']['status']
        witness=row['guard'][k]
        assert witness['contact']==int(s=='contact') and witness['uncertified']==int(s=='uncertified')
        assert not witness['unproved'] or s!='success'
    assert prefix(z['A'],z['B'])==row['ab']
    assert prefix(z['C'],z['D'])==row['cd']
    m=int(meta['source']==meta['j'])
    assert without_time(ctrl[m])==without_time(z['AD'[m]]),(meta,m)
def check_one(name,seal,settings,source):
    ptr,items=pointer(name,seal)
    work=list(context(name,*source))
    assert len(work)==len(items)
    for (meta,pair,ctrl),row in zip(work,items):
        consistent(row,meta,ctrl,settings[meta['tag']])
    return ptr
def execute():
    seal,settings,source=fixed_sources()
    here.mkdir(exist_ok=True,parents=True)
    lock=(here/'guard.lck').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    index=[];since=time.monotonic()
    with Pipe('partition/sim') as sim,Pipe('audit/guard') as check,(here/'events.jsonl').open('a',buffering=1) as log:
        for name in list(groups())[::-1]:
            file=here/'parts'/(name+'.json.gz')
            ok=file.with_suffix('').with_suffix('.ok')
            if not ok.exists():
                resource()
                data=[]
                for meta,pair,ctrl in context(name,*source):
                    z=crossed(sim,pair,settings[meta['tag']],meta['stream'])
                    item=dict(setup=meta,runs=z,ab=prefix(z['A'],z['B']),cd=prefix(z['C'],z['D']),guard=guard(check,pair,z))
                    consistent(item,meta,ctrl,settings[meta['tag']])
                    data.append(item)
                dump(file,dict(name=name,seal=seal,items=data))
                fixed(ok,encode(dict(file=str(file),name=name,sha=digest(file),count=len(data),seal=seal))+b'\n')
                log.write(encode(dict(event='commit',time=stamp(),**read(ok))).decode()+'\n')
            ptr=check_one(name,seal,settings,source);index.append(ptr)
            if len(index)==1 or time.monotonic()-since>45:
                print(stamp(),len(index),'of 201',4*sum(p['count'] for p in index),'of 16016',flush=True)
                since=time.monotonic()
    index.reverse();assert sum(p['count'] for p in index)==4004
    fixed(here/'index.json',encode(index)+b'\n')
    print('PASS',stamp(),'16016 episodes, 4004 original records, 8008 fixed-sensing prefixes, independent edge checks')
if __name__=='__main__':
    os.chdir(root)
    dict(freeze=freeze_run,run=execute)[sys.argv[1]]()

