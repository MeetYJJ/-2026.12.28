#!/usr/bin/python3
"""Four sensor settings sharing one mechanism and one set of geometries."""
import sys,copy,os,numpy as np
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/j) for j in ('curve','scripts','audit')]
from base import *
from paired_build import without_time
from inference import *
from check_geometry import design as cur_design
from replays import subset
NAME='curve_fov';RULE='FOV01';EXE='fov/run'
SENSORS=dict(W64=(64,48,1.10,.825),N40=(40,30,.6875,.515625),W40=(40,30,1.10,.825),N64=(64,48,.6875,.515625))
ALL=['R2','Dual','TBSc','Contour','R4','Masked','Align','Small','Draw','Drop']
MAIN=['R2','Masked','Align','TBSc']
TRIG=['R4','Masked','Align','Small','Draw','Drop']
OTHER=['R2','Dual','TBSc','Contour','R4','Masked']
def config():
    z=read('analysis/curve_val/selection.json')['methods']
    assert z['Masked']==dict(z['R4'],mask_peek=True)
    assert z['R4']==dict(z['R2'],method='R4',lateral=3,needed=2)
    arms={k:z[k] for k in OTHER}
    for k in ['Align','Small','Draw','Drop']:arms[k]=dict(z['Masked' if k=='Drop' else 'R4'],condition=k)
    methods={}
    for setting,p in SENSORS.items():
        for k in ALL:
            opt=copy.deepcopy(arms[k])
            opt['options']['override']['sensor']=dict(zip(['width','height','tan_x','tan_z'],p))
            methods[setting+'__'+k]=opt
    assert len(set(map(encode,methods.values())))==40
    return dict(worlds={NAME:dict(version='CUR01',generator='curve/generator',design=cur_design(1170000,160))},
                batches={NAME:experiment(methods,vers=RULE,split=NAME,program=EXE,stream=160048)})
def peek(x):
    pos=[i for i,f in enumerate(x['steps']) if (f.get('plan',{}).get('extra') or {}).get('peek')]
    assert len(pos)<=1
    return pos[0] if pos else -1
def obs(f):
    return [f['state'],f['seen'],f['observation'],f['points'],f['new']]
def cmd(f):return [t['command'] for t in f.get('execution',[])]
def paired(g):
    t=peek(g['R4'])
    assert len(set(g))==10
    for z in g.values():
        validate(z)
        assert obs(z['steps'][0])==obs(g['R4']['steps'][0])
    r=g['R4']['steps'];d=[]
    for k,x in g.items():
        u=x['summary'];v=x['steps']
        assert peek(x)==(t if k in TRIG else -1)
        j=[m for m,f in enumerate(v) if f.get('masked',False)]
        assert j==([t+1] if k in ['Masked','Drop'] and t>=0 and t+1<len(v) else [])
        if k in TRIG+['R2']:
            n=t if t>=0 else len(r)
            assert len(v)>=n
            if t<0:assert len(v)==len(r) and without_time(u)==without_time(g['R4']['summary'])
            for a,b in zip(r[:n],v[:n]):
                assert cmd(a)==cmd(b) and obs(a)==obs(b)
            if t>=0:
                assert t<len(v) and obs(v[t])==obs(r[t])
                assert (v[t]['plan']['ds']>0)==(k in ('Drop','R2'))
                if k in ('Drop','Masked'):
                    y=g['R2' if k=='Drop' else 'R4']['steps']
                    assert u['roi_init']==g['R4']['summary']['roi_init']
                    assert v[t]['execution']==y[t]['execution']
                    assert (t+1<len(v))==(t+1<len(y))
                    if t+1<len(v):
                        assert v[t+1]['state']==y[t+1]['state'] and v[t+1]['new']==0
                if k in TRIG:
                    z=v[t]['plan']['extra']
                    assert z['rim']==r[t]['plan']['extra']['rim']
                    if k in ('Align','Draw','Small'):
                        assert z['original_slot']==r[t]['plan']['extra']['slot'] and z['eligible']>0
        row=dict(tag=k,at=t,acted=int(t>=0 and k in TRIG+['R2']),masked=int(bool(j)),
            status=u['status'],success=u['success'],contact=int(u['status']=='contact'),
            risk=int(u['status'] in ('contact','uncertified')),roi_init=u['roi_init'],denom=u['roi_total'],
            gain=(u['roi_after']-u['roi_init'])/u['roi_total'],looks=u['looks'],q_motion=u['q_motion'],
            spool=u['sum_abs_spool'],online=u['decision_ms']+u['fusion_ms'],same='',exposure='',new_roi='',next_same='')
        if t>=0 and k in TRIG+['R2']:
            row.update(same=int(cmd(v[t])==cmd(r[t])),exposure=int(t+1<len(v)))
            if t+1<len(v):row['new_roi']=v[t+1]['new']
            if t+1<min(len(r),len(v)):row['next_same']=int(cmd(v[t+1])==cmd(r[t+1]))
        d.append(row)
    return d
def smoke():
    opt=config()['batches'][NAME];settings=opt['methods']
    fpath=Path('review/fov_samples')
    seen=blind=matches=0;records=[]
    hashes=[digest(f) for f in [EXE,'archive/CUR03/look/sim','config/arm.json','baseline/config/p0.json','baseline/config/comparison.json']]
    with Pipe(EXE) as sim, Pipe('archive/CUR03/look/sim') as ref:
        def ask(w,t,proc=sim,**kwargs):
            law=copy.deepcopy(settings[t])
            args=request(w,law,499331,**law.pop('options'),**kwargs)
            assert set(args['scene'])=={'geom'}
            h=sha(encode([hashes,args,proc.exe]))
            dst=fpath/(h+'.json.gz')
            if not dst.is_file():
                u=proc(args);dump(dst,dict(request=h,result=u,digest=sha(encode(u))))
            z=read(dst);assert z['request']==h and sha(encode(z['result']))==z['digest']
            validate(z['result'])
            return z['result']
        for i,(fam,id,idx) in enumerate([('port',930000,0),('port',930001,3),('coil',940000,1),('coil',940001,5)]):
            w=read('data/curve_smoke/%s_%d.json.gz'%(fam,id))['scenes'][idx]
            a=ask(w,'W64__R4',full=True,one=True)['steps'][0]
            b=ask(w,'N40__R4',full=True,one=True)['steps'][0]
            assert np.array_equal(np.array(a['range']).reshape(48,64)[9:39,12:52].ravel(),b['range'])
            for s in SENSORS:
                g={k:ask(w,s+'__'+k) for k in ALL}
                for r in paired(g):records.append(dict(setting=s,family=fam,seed=id,idx=idx,**r))
                if s in ['W64','W40','N64'] and i<2:
                    for k in OTHER:
                        p=ask(w,s+'__'+k,ref)
                        assert without_time(g[k])==without_time(p)
                        matches+=1
                seen+=int(peek(g['R4'])>=0)
                print(stamp(),id,idx,s,len(records),matches,seen,flush=True)
            if i==0:
                # A plane behind the camera, outside all primary positive-y rays.
                w2=copy.deepcopy(w)
                w2['geom'].append(dict(c=[185,-190,0],h=[10,14,30],r=np.eye(3).tolist(),radius=0.,tag='hidden'))
                for t in settings:
                    forfull=ask(w,t,one=True,full=True)['steps'][0]
                    after=ask(w2,t,one=True,full=True)['steps'][0]
                    assert forfull['range']==after['range'] and without_time(forfull['plan'])==without_time(after['plan'])
                    blind+=1
    assert len(records)==160 and blind==40 and matches==36 and seen>0
    save_csv('analysis/fov_smoke/control.csv',records)
    print('PASS',stamp(),len(records),'closed-loop runs',matches,'archived traces',blind,'blind probes',seen,'peek groups',4800,'same central returns')
if __name__=='__main__':
    os.chdir(root);smoke()
