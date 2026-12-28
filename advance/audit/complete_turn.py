#!/usr/bin/python3
"""TRN01 audit of commands interrupted at the first leg of a bridge.

The short log only stores submitted legs. Retrieve any missing *planned*
endpoint from the candidate pool of the identical full archived replay.
Do not substitute it into actual motions, outcomes or prefix comparisons.
"""
from pathlib import Path
import os,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'transit'))
import plan,checks,results
from laws import *
from inference import checked
os.chdir(root)
DIR=Path('analysis/transit_endpoints')
def identical(a,b):
    # All non-clock fields of the compact log must recur in the full log.
    if isinstance(a,list):
        assert isinstance(b,list) and len(a)==len(b)
        for s,t in zip(a,b):identical(s,t)
    elif isinstance(a,dict):
        for k,v in a.items():
            # Detailed diagnostics add optional terms to compact nulls.
            if k=='terms' and v is None and isinstance(b[k],dict):continue
            if not k.endswith('_ms'):identical(v,b[k])
    else:assert a==b,(a,b)
def interrupted(f):
    z=f.get('execution',[])
    return len(z)==1 and 'stop' in z[0] and f['plan'].get('bridges',0)>0
def examine():
    path,h=verify(LABEL)
    assert digest(path/EXE)==digest(EXE)
    for key in ['transit','transit-choice','transit-held']:verify_lock(key)
    lookup={};rows=[];counts=[]
    with Pipe(EXE,cwd=path) as simulator:
        for k in ['dev','val','test']:
            key=name(k)
            spec=read('config/'+key+'.json')['batches'][key]
            results0=checked(key)
            candidates=total=number=0
            for z in get_csv(rows_file(key)):
                total+=1
                if z['risk']=='0' or z['used_bridge']=='0':continue
                candidates+=1
                assert digest(z['file'])==z['file_sha']
                idx=int(z['idx']);label=z['id'];tag=z['tag']
                raw=read(z['file'])[idx]
                f=raw['steps'][-1]
                assert raw['summary']['status'] in ('contact','uncertified') and 'stop' in f['execution'][-1]
                assert not any(interrupted(s) for s in raw['steps'][:-1])
                if not interrupted(f):continue
                k0=len(raw['steps'])-1
                w=family(key,label)['scenes'][idx]
                request0=task_request(spec,tag,key,dict(id=label),idx,w)
                request0.update(full=True)
                assert request0['stream']==raw['stream'] and request0['policy']==raw['method']
                body=simulator(request0)
                identical(raw,body)
                p=body['steps'][-1]['plan'];c=p['candidates'][p['chosen']]
                v=c['via'];assert len(v)==1
                via=f['execution'][0]['command']
                identical(via,v[0])
                end=c['end']
                assert abs(end['feed']-f['state']['feed']-p['ds'])<1.e-8
                sig=sha(encode([k0,via]))
                assert sig not in lookup or lookup[sig]==end
                lookup[sig]=end
                number+=1
                a=checks.slack(via,k0);b=checks.slack(end,k0)
                is_steer=(f['plan']['extra'] or {}).get('phase')=='steer'
                reserve=bool(raw['method'].get('reserve',False))
                if reserve and is_steer:assert b>=-1.e-7
                rows.append(dict(batch=key,id=label,idx=idx,tag=tag,tick=k0,reserve=int(reserve),steer=int(is_steer),
                    bridge_y=via['tip'][1],bridge_s=via['feed'],target_y=end['tip'][1],target_s=end['feed'],
                    wrong=a,correct=b,via_sha=sig,status=z['status'],file=z['file'],file_sha=z['file_sha']))
            assert total==results0['n']
            counts.append(dict(batch=key,total=total,risk_with_bridge=candidates,interrupted=number))
            print(stamp(),counts[-1],flush=True)
    assert rows and any(t['wrong']<0<=t['correct'] and t['reserve'] and t['steer'] for t in rows)
    save_csv(DIR/'cases.csv',rows)
    save_csv(DIR/'counts.csv',counts)
    fixed(DIR/'commands.json',encode(lookup)+b'\n')
    print('PASS',stamp(),len(rows),'bridges interrupted',len(lookup),'distinct omitted targets',flush=True)
def finish():
    verify_lock('transit-complete-turn')
    lookup=read(DIR/'commands.json')
    original=checks.slack
    paired=results.pair
    def audited(out,chosen):
        omitted={}
        for t,o in out.items():
            f=o['steps'][-1]
            if interrupted(f):
                via=f['execution'][0]['command'];step=len(o['steps'])-1
                omitted[id(via)]=lookup[sha(encode([step,via]))]
        # Only the planned-target deadline uses the unexecuted endpoint.
        # All stored poses and every command comparison remain unchanged.
        try:
            checks.slack=lambda cmd,k:original(omitted.get(id(cmd),cmd),k)
            return paired(out,chosen)
        finally:checks.slack=original
    results.pair=audited
    plan.execute('test',2)
    a=Path('analysis/curve_transit_test/branches.csv.gz')
    total=0
    for row in get_csv(a):
        if row['tag'].endswith('B') and row['min_slack']!='':
            assert float(row['min_slack'])>=-1.e-7
            total+=1
    print('PASS',stamp(),total,'protected traces with issued steering commands',flush=True)
if __name__=='__main__':
    if sys.argv[1]=='inspect':examine()
    elif sys.argv[1]=='finish':finish()
    else:raise ValueError('inspect or finish')

