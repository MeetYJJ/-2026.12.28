#!/usr/bin/python3
"""MRY01. Beam-only memory ablations. The full map remains available for feasibility."""
import sys,numpy as np
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/d) for d in ('curve','scripts','audit')]
from base import *
from paired_build import without_time
from replays import subset
import depth
from itertools import product
RUN='curve_retain';SPLIT='curve_transit_test';EXE='memstudy/retain';LABEL='MRY01'
KEYS=['11','01','10','00'];RULES=['U','D']
PRIMARY=[(a+'11',a+t) for a in RULES for t in ['01','10']]
def study():
    source=cfg(SPLIT)
    opts={}
    for a,s in product(RULES,KEYS):
        assert source[a+'1']['controller']['method']==('Dual' if a=='D' else 'R2')
        opts[a+s]=dict(source[a+'1'],views=s[0]=='1',insert=s[1]=='1')
    return experiment(opts,vers=LABEL,split=SPLIT,program=EXE)
def keep(t,key):
    return t==0 or t>=14 or key[1 if t<=8 else 2]=='1'
def action(f):return [z['command'] for z in f.get('execution',[])]
def measures(f):return [f[k] for k in ('state','points','seen','new','observation')]
def same(old,o):
    x=without_time(o);del x['method']['views'];del x['method']['insert']
    for f in x['steps']:
        assert f.pop('kept') and f.pop('scoring')==f['points']
        f.pop('rank_cloud',None)
    assert without_time(old)==x
def diverge(o,p):
    s=o['steps'];f=p['steps']
    for i,(x,y) in enumerate(zip(s,f)):
        assert measures(x)==measures(y)
        if action(x)!=action(y):
            assert i>=14
            return i
        assert x.get('execution')==y.get('execution')
        if i<14:assert without_time(x.get('plan'))==without_time(y.get('plan'))
    assert len(s)==len(f)
    # Equal physical actions do not imply equal reasons for failing to act.
    assert o['summary']['success']==p['summary']['success']
    assert o['summary']['status'] not in ('contact','uncertified') or o['summary']['status']==p['summary']['status']
    return -1
def inspect(out):
    assert len({v['stream'] for v in out.values()})==1
    desc={};first=out['U11']
    for key,o in out.items():
        validate(o)
        p=o['steps'];s=o['summary'];n=0
        assert o['method']['views']==(key[1]=='1') and o['method']['insert']==(key[2]=='1')
        for k,f in enumerate(p):
            kept=keep(k,key)
            assert f['kept']==kept and f['scoring']>=n
            if not kept:assert f['scoring']==n
            if key[1:]=='11':assert f['scoring']==f['points']
            if 'plan' in f:assert (f['plan']['extra']['phase']=='steer')==(k>=14)
            n=f['scoring']
        present=len(p)>14
        assert present==(len(first['steps'])>14)
        if present:assert p[14]['state']['feed']==112
        t=diverge(o,first)
        near=diverge(o,out[key[0]+'11'])
        z=dict(success=int(s['success']),risk=int(s['status'] in ('contact','uncertified')),status=s['status'],
            stage=int(present),n14=p[14]['scoring'] if present else '',all14=p[14]['points'] if present else '',final=n,
            final_all=p[-1]['points'],first_move=near,first_U=t,at14=int(near==14),changed=int(near>=0),
            frames=len(p),feed=s['feed'],q_motion=s['q_motion'],spool=s['sum_abs_spool'],gain=(s['roi_after']-s['roi_init'])/s['roi_total'])
        desc[key]=z
    for i in KEYS:
        x=desc['U'+i];y=desc['D'+i]
        assert (x['n14'],x['all14'])==(y['n14'],y['all14'])
        j=diverge(out['U'+i],out['D'+i])
        for a in [x,y]:a.update(changed_scale=int(j>=0),first_scale=j)
    return desc
def reconstruct(o):
    if len(o['steps'])<=14:return None
    d={};z=[]
    for i,row in enumerate(o['steps'][:15]):
        if row['kept']:
            p,v=depth.rays(row);t=np.asarray(row['range']);a=t>0
            cloud=p+t[a,None]*v[a]
            bins=np.floor(cloud/2.6).astype(int)
            for k,q in zip(map(tuple,bins),cloud):d.setdefault(k,q)
        assert len(d)==row['scoring'],(len(d),row['scoring'],i)
        z.append(len(d))
    mem=np.asarray(o['steps'][14]['rank_cloud'])
    err=float(np.abs(mem-np.asarray(list(d.values()))).max());assert err<1.e-7
    return dict(initial=z[0],probe=z[8],insert=z[13],turn=z[14],err=err)
def pilot():
    opt=study()['methods'];direct=cfg(SPLIT)
    data=[];ids=brute=pairs=0;checks=[]
    with Pipe(EXE) as sim,Pipe('transit/steer') as old:
        def get(w,law,binary=sim,**extra):
            m=copy.deepcopy(law)
            job=request(w,m,1153,**m.pop('options'),**extra)
            h=sha(encode([job]+[digest(f) for f in [binary.exe,'config/arm.json','baseline/config/p0.json','baseline/config/comparison.json']]))
            p=Path('review/retain_sample')/(h+'.json.gz')
            if p.is_file():
                t=read(p);assert t['key']==h and t['digest']==sha(encode(t['out']));r=t['out']
            else:
                r=binary(job);dump(p,dict(key=h,digest=sha(encode(r)),out=r))
            validate(r);return r
        for k in range(12):
            name='elbow_'+str(1900000+k%6)
            scene=read('data/transit_sample/'+name+'.json.gz')['scenes']
            w=scene[k]
            out={t:get(w,m) for t,m in opt.items()}
            for t,z in inspect(out).items():data.append(dict(tag=t,id=name,idx=k,**z))
            for a in RULES:
                same(get(w,direct[a+'1'],old),out[a+'11']);ids+=1
            if k in (0,3,6,10):
                for t,law in opt.items():
                    full=get(w,law,full=True);subset(out[t],full)
                    r=reconstruct(full)
                    if r is not None:checks.append(dict(id=name,idx=k,tag=t,**r))
                    base=copy.deepcopy(law);ctrl=base['controller'];ctrl['brute']=True
                    if t[0]=='U':ctrl.update(long_mm=128.,loss=0.,cap_mm=20.)
                    ref=get(w,base)
                    assert diverge(out[t],ref)==-1 and ref['summary']['status']==out[t]['summary']['status']
                    brute+=1
            if k==0:
                for t,law in opt.items():
                    p,q=[get(scene[h],law,full=True,one=True)['steps'][0] for h in (2,9)]
                    assert p['range']==q['range'] and without_time(p['plan'])==without_time(q['plan'])
                    pairs+=1
            if k==11:assert all(o['summary']['roi_after']==0 for o in out.values())
            print(stamp(),k,len(data),len(checks),'point clouds',flush=True)
    assert len(data)==96 and ids==24 and pairs==8 and brute==32 and len(checks)>=16
    save_csv('analysis/retain_sample/check.csv',data);save_csv('analysis/retain_sample/fusion.csv',checks)
    print('PASS',stamp(),len(data),'closed loops',ids,'originals',pairs,'blind pairs',brute,'exhaustive matches',
        len(checks),'clouds',max(v['err'] for v in checks),'max error')
if __name__=='__main__':os.chdir(root);pilot()

