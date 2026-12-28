#!/usr/bin/python3
"""Matched scan counts and one measured-point handoff rule, LIP02."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('curve','entrance','scripts','audit')]
from base import *
import geometry
from paired_build import without_time
from inference import checked,permutations,holm,boot_weights,BOOT,SIGN,B,P
import confirmation
import numpy as np
N=400
start=881000
split='lip2'
runID='handoff'
version2='LIP02'
folder=Path('analysis')/runID
fixed_methods=['R2','E6','E8','E8R']
def law():
    frozen=read('entrance/spec.json')['methods']
    methods0={k:frozen[k] for k in fixed_methods}
    trace=[30,330,270,210,150,90,60,120]
    def extra(n,seq=None,gate=False):
        return dict(frozen['E8'],method='Handoff',count=n,adapt=seq is None,gate=gate,degrees=seq or [])
    methods0.update(Even8=extra(8,list(range(0,360,45))),Trace8=extra(8,trace),Phase6=extra(6,trace[:6]),
                    Active6=extra(6),Gate=extra(8,gate=True),FixedGate=extra(8,list(range(0,360,45)),True))
    return dict(version=version2,program='handoff/sim',methods=methods0,set=split,stream=92431)
def peeks(x):
    return [t for t in x['steps'] if (t.get('plan',{}).get('extra') or {}).get('peek')]
def check_input(results):
    assert len({p['stream'] for p in results.values()})==1
    assert len({encode(p['steps'][0]['observation']) for p in results.values()})==1
    for a,b in [('E8','E8R'),('Gate','E8'),('Active6','E8'),('FixedGate','Even8'),('Phase6','Trace8')]:
        l,r=peeks(results[a]),peeks(results[b])
        assert len(l)==len(r[:6] if a in ('Active6','Phase6') else r)
        for u,v in zip(l,r):
            assert u['state']==v['state'] and u.get('execution')==v.get('execution')
    for tag,z in results.items():
        validate(z)
        steps=z['steps'];f=peeks(z)
        if tag=='R2':continue
        assert len(f)<=law0['methods'][tag]['count']
        for i,s in enumerate(f):
            assert s==steps[i]
            if 'execution' not in s:continue
            tip=s['execution'][-1]['command']['tip']
            assert abs(np.hypot(tip[0],tip[2])-17.16)<1e-6
            theta=round(np.rad2deg(np.arctan2(tip[2],tip[0])))%360
            if tag in ('Even8','Trace8','Phase6','FixedGate'):
                assert theta==law0['methods'][tag]['degrees'][i]
        if tag in ('Gate','FixedGate'):
            branch=[t['plan']['extra'] for t in steps if 'at_switch' in (t.get('plan',{}).get('extra') or {})]
            assert len(branch)<=1
            if branch:
                k=branch[0]
                assert k['at_switch']==k['layer_points']
                assert k['use_r2']==(k['at_switch']==0)
                assert all(bool((t['plan']['extra'] or {}).get('handoff'))==k['use_r2'] for t in steps[len(f):] if 'plan' in t)
                baseline='E8R' if k['use_r2'] else 'E8'
                if tag=='Gate' or (tag=='FixedGate' and not k['use_r2']):
                    if tag=='FixedGate':baseline='Even8'
                    ref=results[baseline]['steps']
                    assert len(ref)==len(steps)
                    for a,b in zip(ref,steps):
                        assert a['state']==b['state'] and a.get('execution')==b.get('execution')
def smoke():
    worlds=geometry.family0(7777)['scenes']
    n=0
    with Pipe('entrance/sim') as old,Pipe('handoff/sim') as sim:
        for i in (0,2,9,10,12,13):
            w=worlds[i]
            data={k:sim(request(w,v,816791)) for k,v in law0['methods'].items()}
            check_input(data)
            for key in fixed_methods:
                assert without_time(data[key])==without_time(old(request(w,law0['methods'][key],816791)))
                n+=1
            print(stamp(),i,n,'unchanged, shared scans',sum(len(peeks(z)) for z in data.values()),flush=True)
        w['geom'].append(geometry.box([0,200,0],[8,2,6],'hidden'))
        for k,v in law0['methods'].items():
            x=sim(request(w,v,816791,full=True))['steps'][0];y=data[k]['steps'][0]
            assert x['seen']==y['seen']==0
            z=sim(request(w,v,816791))['steps'][0]
            assert z['plan']==y['plan'] and z['observation']==y['observation']
        print('PASS',stamp(),'unchanged',n,'first-decision and hidden intervention',len(data),flush=True)
def freeze_inputs():
    for name in ('handoff-plan','entrance-settings','entrance','curve-base'):verify_lock(name)
    assert 'PASS' in Path('logs/handoff-test.txt').read_text().splitlines()[-1]
    fixed('handoff/spec.json',encode(law0)+b'\n')
    files=['handoff/'+k for k in 'plan.py details.py Makefile rule.hpp sim.cpp sim spec.json'.split()]
    files+=['scripts/'+k+'.py' for k in ('batch','metrics','formal','common','inference','paired_build')]
    files+=['audit/confirmation.py','audit/twin_follow.cpp','audit/entry','audit/guard','entrance/geometry.py','entrance/spec.json',
            'entrance/strategy.hpp','curve/base.py','config/arm.json','baseline/config/p0.json','baseline/config/comparison.json',
            'docs/等帧入口试验与转交条件.md','manifests/handoff-plan.lock','manifests/entrance-settings.lock']
    files+=[str(p) for s in ['src','baseline'] for p in Path('archive/F01',s).glob('*.hpp')]
    files.append('archive/LIP01/entrance/strategy.hpp')
    snapshot(version2,files)
    locks('handoff-inputs',files+['archive/LIP02/code.lock'])
def generate_new():
    verify_lock('handoff-inputs')
    base=Path('data/scenes')/split
    rows=[];n=k=0
    with Pipe('audit/guard') as g,Pipe('audit/entry') as first:
        for seed in range(start,start+N):
            ident='lip_'+str(seed)
            q=geometry.audit(geometry.family0(seed),g,first)
            path0=base/(ident+'.json.gz')
            if path0.exists():assert read(path0)==q
            else:dump(path0,q)
            ids=[]
            for v in q['scenes']:
                ids.append(sha(encode(v['geom'])))
                if v['route']:n+=1;k+=int(v['proof']['unproved']>0)
            rows.append(dict(id=ident,hash=digest(path0),geometry=ids,n=len(ids)))
    fixed(base/'worlds.json',encode(rows)+b'\n')
    integrity(split)
    assert n==13*N
    locks('handoff',['manifests/handoff-inputs.lock',base/'worlds.json'])
    print('PASS',stamp(),len(rows),'groups, routes',n,'unproved',k,digest('manifests/handoff.lock'),flush=True)
def main():
    arg=sys.argv[1]
    if arg=='check':smoke();return
    if arg=='freeze':freeze_inputs();generate_new();return
    for s in ('handoff-inputs','handoff'):verify_lock(s)
    assert read('handoff/spec.json')==law0
    j=max(1,min(5,int(sys.argv[2])))
    if arg=='run':run(runID,law0,j)
    elif arg=='stats':
        if not (folder/'summary.lock.json').exists():process(runID,j)
        checked(runID)
        import details
        details.allstats()
    else:raise ValueError('check | freeze | run j | stats j')
os.chdir(root)
law0=law()
if __name__=='__main__':main()

