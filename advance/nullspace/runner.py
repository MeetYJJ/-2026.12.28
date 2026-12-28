#!/usr/bin/python3
"""Frozen common observations on the continuous backbone. NUL01, no selection."""
import sys,math,random,numpy as np,contextlib,fcntl,multiprocessing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
VER='NUL01'
GEO='curve_null'
DIR=Path('data')/GEO
SIM='nullspace/single'
PREFIX='R2 Contour TBSc Q8'.split()
FIXED='R2 H0 R4 Q8 TBSc Contour'.split()
IK='A AR ARflex ARaxis'.split()
RAND='P0 B C randomDir noNoise noGuide noFK EndF Feed FeedEnd Row Null RowEq NullEq'.split()
TAGS=RAND+IK+FIXED
TIMES=[15,40,80]
TICKS={'entry':0,'first':5,'middle':11,'limit':-1}
def inputs():
    frozen=read('analysis/curve_val/selection.json')['methods']
    opts={k:frozen[k] for k in FIXED}
    [h]=set(encode(t['options']) for t in opts.values())
    common=opts['R2']['options']
    for k in FIXED:
        assert opts[k]['method']==k
        del opts[k]['options']
    opts.update({k:dict(method=k) for k in RAND+IK})
    return dict(version=VER,methods=opts,prefix=PREFIX,settings=common,stream=706531,
                slots=TICKS,attempts=135,time=TIMES,maximum=65536,
                worlds={GEO:dict(version='CUR01',generator='curve/generator',design=design(720000,96))})
def slotid(seed):
    m=seed%10000
    assert 0<=m<96
    return m%6,PREFIX[(m//6)%4]
def history(prior,t,phase):
    if t>=0:
        return [dict(q=x['state']['q'],feed=x['state']['feed'],seen=x['seen']) for x in prior['steps'][:t+1]]
    a=math.radians(24.8)
    return [dict(q=[0.]*8+[a*math.cos(phase),a*math.sin(phase)],feed=0.)]
def op(scene,seq,slot,stream,plan,timed=False):
    order=[plan['methods'][k] for k in TAGS]
    random.Random(stream+31*TICKS[slot]+int(timed)*76591).shuffle(order)
    return dict(scene={'geom':scene['geom']},history=seq,methods=order,timed=timed,limit=slot=='limit',
                stream=stream,**plan['settings'])
def choice(v):
    i=v['plan']['chosen']
    if i<0:return None
    a=v['options'][i]
    return (a['end']['q'],a['ds'],a['score'],a['check'])
def assert_equal(v,other,slot,hit=None):
    x=v['plan']
    for key in ('status','score','ds','u','reasons','rank','bridges','chosen','n_path'):
        assert x.get(key)==other.get(key),(slot,key,x.get(key),other.get(key))
    if hit is not None and x['chosen']>=0:
        assert choice(v)[3]['gain']==hit,(slot,choice(v)[3],hit)
def matrix(z,attr):
    return np.array([u[attr] for u in z])
def inspect_record(r,slot,n,timed=False):
    assert r['state']['max_deg']<=25+1.e-9
    assert r['central_error']<1.e-7
    if slot=='limit':assert abs(r['state']['max_deg']-24.8)<1.e-9
    m=r['methods']
    assert set(m)==set(TAGS) and r['tick']==n-1
    for k,v in m.items():
        if timed:
            for t,item in zip(TIMES,v['timed']):
                assert item['budget']==t and item['finished_ms']<=t
                if item['chosen']>=0:assert item['check']['path']
            assert len(v['timed'])==len(TIMES)
            continue
        o=v.get('options') or []
        assert len(o)==v['valid']
        p=v['plan']
        if k not in FIXED:
            z=v.get('trials') or []
            assert len(z)==p['trials']==v['attempts']
            assert v['attempts']==135 or p['status']=='no_reference'
            assert v['valid']==sum(t['accepted']>=0 for t in z)
            for t in z:
                if t['accepted']>=0:
                    assert o[t['accepted']]['end']['q']==t['q']
                if k in IK and t['success']:
                    assert t['err_mm']<=(2 if k=='A' else 20)+1.e-8
                    assert t['err_axis' if k=='ARaxis' else 'err_full']<=(2 if k=='A' else 15)+1.e-8
            if k not in ['B','C','noGuide']:
                assert m['P0'].get('references')==v.get('references')
        if p['chosen']>=0:
            assert o[p['chosen']]['check']['path']
            if k not in ['R4','R2','TBSc']:
                assert not any(t['check']['path'] and t['score']>p['score'] for t in o),k
        assert all(0<=a['check']['gain']<=r['nroi']-r['seen'] for a in o)
    if timed:return
    assert choice(m['H0'])==choice(m['R2'])
    if m['P0']['attempts']==0:return
    table={k:v.get('trials',[]) for k,v in m.items()}
    def mat(k,att):return matrix(table[k],att)
    for k in ('Row','Null','RowEq','NullEq','noNoise','noFK','EndF'):
        for field in ['a','ref','guide']:assert np.array_equal(mat(k,field),mat('P0',field))
    for k in ('noFK','EndF'):
        assert np.array_equal(mat(k,'q'),mat('P0','q'))
    assert np.array_equal(mat('Feed','q'),mat('FeedEnd','q'))
    j=np.array(r['columns']).T
    assert j.shape==(6,10)
    U,s,V=np.linalg.svd(j,full_matrices=False)
    assert np.max(abs(s-r['sigma']))<1.e-9
    rank=sum(s>1.e-9)
    if slot=='entry':assert rank==4
    e=mat('P0','eps')
    d=mat('Row','eps');z=mat('Null','eps')
    assert max(abs((d+z-e).ravel()))<1.e-12
    assert np.max(abs(np.sum(d*z,axis=1)))<1.e-11
    assert np.max(abs(d-e@V[:rank].T@V[:rank]))<5.e-8
    assert np.max(abs(z@j.T))<1.e-9
    for k in ('Null','Row','NullEq','RowEq'):
        assert m[k]['rank']==rank
        if k.endswith('Eq'):
            u=mat(k,'eps')
            keep=np.linalg.norm(u,axis=1)>1.e-14
            assert sum(~keep)==m[k]['zero']
            assert np.allclose(np.linalg.norm(u[keep],axis=1),np.linalg.norm(e[keep],axis=1),rtol=1.e-12,atol=1.e-13)
        assert np.max(abs(mat(k,'q')-mat('noNoise','q')-mat(k,'eps')))<1.e-11
def pilot():
    plan=inputs()
    out=[]
    with Pipe(SIM) as f,Pipe('workarc/sim') as W,Pipe('curve/generator') as gen:
        for ty,d in enumerate(design(0,1)):
            g=gen(dict(type=d['type'],counts=d['counts'],widths=d['widths'],seed=d['start']))
            scene=g['scenes'][3]
            key=87481
            tag='R2' if ty==0 else 'Contour'
            v=W(request(scene,plan['methods'][tag],key,**plan['settings']))
            for slot,t in TICKS.items():
                h=history(v,t,.25*math.pi*ty)
                a=op(scene,h,slot,key,plan)
                r=f(a)
                inspect_record(r,slot,len(h))
                if slot!='limit':
                    j=len(h)-1
                    p=v['steps'][j]
                    assert p['seen']==r['seen'] and p['points']==r['points']
                    if p.get('plan'):
                        hit=v['steps'][j+1]['new'] if j+1<len(v['steps']) else 0
                        assert_equal(r['methods'][tag],p['plan'],slot,hit)
                if slot=='entry':
                    for ident in ['P0','Contour','Q8','TBSc','R2','R4']:
                        full=W(request(scene,dict(plan['methods'][ident],draws=135),key,**plan['settings']))
                        z=full['steps']
                        assert_equal(r['methods'][ident],z[0]['plan'],slot,z[1]['new'] if len(z)>1 else 0)
                    extra=dict(tag='remote',radius=0,c=[1500,2700,1900],h=[60,60,60],r=np.eye(3).tolist())
                    ctrl=f(dict(a,scene={'geom':scene['geom']+[extra]}))
                    for k in TAGS:
                        assert r['methods'][k]['plan']==ctrl['methods'][k]['plan']
                        assert choice(r['methods'][k])==choice(ctrl['methods'][k])
                y=f(op(scene,h,slot,key,plan,True))
                inspect_record(y,slot,len(h),True)
                ended=sum(u['cap'] for u in y['methods'].values())
                out.append(dict(type=d['type'],slot=slot,n=len(h),observed=r['seen'],cpu=sum(e['ms'] for e in r['methods'].values()),
                       err=r['central_error'],rank=r['methods']['Row']['rank'],cap=ended))
                print(stamp(),out[-1],flush=True)
    save_csv('analysis/null_pilot/check.csv',out)
    print('PASS',stamp(),'8 histories ×',len(TAGS),'policies, 2 budget modes, 12 external comparisons',flush=True)


def load_test():
    verify_lock('null-method')
    assert inputs()==read('nullspace/spec.json')
    a=inputs()
    scenes(GEO,a['worlds'][GEO]);integrity(GEO);check(GEO)
    locks('scenes-'+GEO,['data/scenes/'+GEO+'/'+k+'.json' for k in ['worlds','spec']])
    locks('null-held',['manifests/null-method.lock','manifests/scenes-'+GEO+'.lock','analysis/curve_geometry/'+GEO+'.csv'])
    print('PASS',stamp(),'held',digest('manifests/null-held.lock'),flush=True)
def freeze():
    verify_lock('null-plan')
    assert 'PASS' in Path('logs/null-pilot.txt').read_text().splitlines()[-1]
    assert 'PASS' in Path('logs/null-check.txt').read_text().splitlines()[-1]
    fixed('nullspace/spec.json',encode(inputs())+b'\n')
    files=['nullspace/'+k for k in 'single single.cpp mechanism.hpp assemble.py Makefile runner.py report.py spec.json'.split()]
    files+=['snapshot/poses.cpp','snapshot/analyse.py','snapshot/driver.py','nullspace/verify_pilot.py','logs/null-check.txt',
            'manifests/null-plan.lock','analysis/null_pilot/check.csv','analysis/curve_val/selection.json',
            'config/arm.json','logs/null-pilot.txt','curve/base.py','curve/check_geometry.py']
    files+=['archive/'+k+'/code.lock' for k in ['F01','CUR01','WAC01']]
    files+=['scripts/'+k+'.py' for k in ['common','metrics','batch','inference']]
    verify('F01');verify('CUR01');verify('WAC01')
    snapshot(VER,files[:8]+['snapshot/poses.cpp','config/arm.json','baseline/config/p0.json','baseline/config/comparison.json'])
    locks('null-method',files+['archive/NUL01/code.lock'])
    print('PASS',stamp(),'method lock',digest('manifests/null-method.lock'),flush=True)
def pathset(label,slot):
    raw=DIR/'raw'/label/(slot+'.json.gz')
    return raw,raw.with_suffix('.stamp')
def receipt(label,slot,lock):
    raw,checksum=pathset(label,slot)
    if not checksum.exists():return
    s=read(checksum)
    assert s['hash']==digest(raw) and s['input']==lock and s['file']==str(raw)
    return s
def labels():
    return [kind+'_'+str(z['start']+i) for z in inputs()['worlds'][GEO]['design'] for kind in [z['type']] for i in range(z['size'])]
def load_one(label,slot):
    got=receipt(label,slot,digest('manifests/null-held.lock'))
    assert got
    return read(got['file'])
def records(label):
    app=inputs();lock=digest('manifests/null-held.lock')
    slots=app['slots']
    results={k:receipt(label,k,lock) for k in slots}
    if all(results.values()):return results,False
    g=family(GEO,label)
    j,provider=slotid(g['seed'])
    key=app['stream']+g['seed']*8161
    scene=g['scenes'][j]
    theta=(math.pi/4)*(g['seed']%8)
    with Pipe(SIM,cwd=root/'archive'/VER) as f,Pipe('workarc/sim',cwd=root/'archive'/'WAC01') as W:
        prior=W(request(scene,app['methods'][provider],key,**app['settings']))
        for slot,tick in slots.items():
            if results[slot]:continue
            raw,chk=pathset(label,slot)
            h=history(prior,tick,theta)
            fields=dict(id=label,idx=j,slot=slot,provider=provider if tick>=0 else 'synthetic',stream=key,
                    type=g['type'],n=scene['n'],width=scene['width'],history=h,file=str(raw),prior_status=prior['summary']['status'])
            data={}
            for timed in [False,True]:
                a=op(scene,h,slot,key,app,timed)
                r=f(a)
                inspect_record(r,slot,len(h),timed)
                if slot!='limit' and not timed:
                    w=prior['steps'][len(h)-1]
                    assert w['points']==r['points'] and w['seen']==r['seen']
                    if w.get('plan'):
                        nxt=prior['steps'][len(h)]['new'] if len(prior['steps'])>len(h) else 0
                        assert_equal(r['methods'][provider],w['plan'],slot,nxt)
                data['timed' if timed else 'count']=r
            dump(raw,dict(fields=fields,**data))
            results[slot]=dict(id=label,slot=slot,file=str(raw),hash=digest(raw),input=lock,tick=len(h)-1,
                  options=sum(v['valid'] for v in data['count']['methods'].values()),end=stamp())
            dump(chk,results[slot])
    return results,True
def produce(j):
    for k in ['null-method','null-held','scenes-'+GEO]:verify_lock(k)
    for ver in ['F01','CUR01','WAC01',VER]:verify(ver)
    assert inputs()==read('nullspace/spec.json')
    DIR.mkdir(exist_ok=True,parents=True)
    names=labels()
    with open(DIR/'events.jsonl','a') as track:
        fcntl.flock(track,fcntl.LOCK_EX|fcntl.LOCK_NB)
        n=0;t0=time.time();prev=0;rows=[];new=0
        with multiprocessing.Pool(j) as work:
            for results,changed in work.imap_unordered(records,names,chunksize=1):
                n+=1
                if changed:
                    new+=1
                    track.write(encode(dict(t=stamp(),rows=list(results.values()))).decode()+'\n')
                    track.flush();os.fsync(track.fileno())
                rows+=list(results.values())
                if t0+prev<time.time()-48 or n==1:
                    prev=time.time()-t0
                    print('AT',stamp(),n,'/',len(names),'fresh',new,round(prev,2),'s',flush=True)
    rows.sort(key=lambda r:(r['id'],r['slot']))
    assert len(names)==192 and len(rows)==768 and len(set(r['file'] for r in rows))==768
    fixed(DIR/'table.json',encode(rows)+b'\n')
    print('PASS',stamp(),len(rows),'histories',len(TAGS),'policies',sum(r['options'] for r in rows),'options',flush=True)
if __name__=='__main__':
    os.chdir(root)
    opt=sys.argv[1]
    if opt=='smoke':pilot()
    elif opt=='freeze':freeze()
    elif opt=='prepare':load_test()
    elif opt=='run':produce(int(sys.argv[2]))
    else:raise KeyError(opt)

