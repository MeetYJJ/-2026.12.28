#!/usr/bin/python3
"""Geometry-only regression and measurement audit for interrupted moves."""
import sys,os,math,random
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/k) for k in ('scripts','curve')]
from base import *
from inference import checked
import numpy as np
from scipy.spatial.transform import Rotation
DEST=Path('analysis/throat')
FIX=Path('audit/throat/analyze')
EXT=Path('audit/proximity/measure')
def make(x,rng,h):
    q=np.array(x['q']).reshape((5,2));p=np.array([0.,x['feed']-470.,0.])
    knots=[];R=np.eye(3)
    for z,a in q:
        axis=np.array([a,0.,z])
        mid=Rotation.from_rotvec(axis[None,:]*((np.arange(h)+.5)/h)[:,None])
        u=mid.apply([0.,1.,0.])
        increments=(u@R.T)*(88./h)*np.sinc(np.linalg.norm(axis)/(2*np.pi*h))
        knots.append(p)
        piece=p+np.cumsum(increments,axis=0)
        knots.extend(piece[:-1]);p=piece[-1]
        R=R@Rotation.from_rotvec(axis).apply(np.eye(3)).T
    knots.append(p)
    path=np.stack(knots)
    t=rng.integers(0,len(path),size=4)
    return path,(path[t]+rng.normal(size=(4,3))*28).tolist()
def unit():
    verify_lock('throat-plan')
    verify_lock('proximity')
    rng=np.random.default_rng(170917)
    h=256;cases=[];res=[]
    with Pipe(FIX) as distance,Pipe(EXT) as measure:
        for i in range(160):
            psi=rng.uniform(-math.pi,math.pi,size=5)
            theta=rng.uniform(0,math.radians(25),size=5)
            if i%5==1:theta[:]=math.radians(25)
            if i%5==2:theta[:]=0.
            if i%5==3:theta[:]=1e-12
            x=dict(q=np.column_stack((np.cos(psi)*theta,np.sin(psi)*theta)).ravel().tolist(),feed=rng.uniform(0.,394.))
            trace,abc=make(x,rng,h)
            cases.append(dict(x,points=abc))
            out=distance(dict(distances=[cases[-1]]))['distances'][0]
            trial=[dict(r=np.eye(3).tolist(),c=u,h=u,radius=.5) for u in abc]
            q=measure(dict(geom=trial,items=[x],tol=1.e-5))[0]
            assert q['lb']<=min(out)-.5<=q['ub']
            for j,(u,v) in enumerate(zip(abc,out)):
                check0=float(np.min(np.linalg.norm(trace-np.array(u),axis=1))-30.)
                assert -1.e-7<=check0-v<=44./h+1.e-7
                res.append(dict(case=i,point=j,x=u[0],y=u[1],z=u[2],analytic=v,sampled=check0,
                    minimum=min(out),lower=q['lb']+.5,upper=q['ub']+.5))
    assert len(res)==640
    save_csv(DEST/'numeric.csv',res)
    print('PASS',stamp(),len(res),'random point-arc checks, 160 support bounds, dense step',88./h,
          'largest difference',max(v['sampled']-v['analytic'] for v in res))
def item(w,r,o,measure,sim):
    steps=o['steps'];front=steps[-1];final=front['execution'][-1]
    j=final['obj'];target=w['geom'][j]
    assert j==int(r['hit_obj']) and int(r['hit_link'])==final['link']
    assert target['tag']==r['hit_tag']
    edge=front['execution'];a=front['state'] if len(edge)==1 else edge[-2]['command']
    b=final['command'];t=final['until_t']
    upper={k:(np.array(a[k])+t*(np.array(b[k])-np.array(a[k]))).tolist() for k in ('q','feed')}
    ls=[final['stop'],final['command'],upper]
    close=measure(dict(geom=[target],items=ls,tol=1.e-5))
    tip=close[0]['surface']
    # safe_t can precede the first positively detected hit by a nonzero
    # interval. Test the contact witness at until_t, not at the stopped pose.
    assert close[0]['ub']>=-1.e-7 and final['safe_t']<=t
    if r['status']=='contact':assert close[2]['lb']<=1.e-7
    observed=sim(dict(geom=w['geom'],surface=tip,steps=steps))
    history=observed.pop('history');near=observed.pop('closest')
    assert len(history)==len(steps)
    assert sum(d['seen'] for d in history)==observed['hit_returns']
    head=dict(tag=r['tag'],id=r['id'],idx=int(r['idx']),family=r['type'],n=int(r['n']),width=int(float(r['width'])))
    body=dict(**head,status=r['status'],obj=j,link=1+final['link'],start=front['state']['feed'],last=final['stop']['feed'],
           requested=final['command']['feed'],frames=len(steps),bridge=int(front['plan']['bridges']>0),
           margin=front['plan']['margin'],before=front['plan']['map_gap'],near=near['kept']*1,range=near['range'],
           pixel=near['pixel'],foot_x=tip[0],foot_y=tip[1],foot_z=tip[2],stop_lower=close[0]['lb'],stop_upper=close[0]['ub'],
           witness_lower=close[2]['lb'],witness_upper=close[2]['ub'],t_width=t-final['safe_t'],
           predicted_lower=close[1]['lb'],predicted_upper=close[1]['ub'],original=r['file'],digest=r['file_sha'],**observed)
    for f in history:f['valid']=f.pop('n')
    return body,[dict(**head,**t) for t in history]
def normal(records):
    order=sorted(set().union(*(r.keys() for r in records)))
    return ({k:r.get(k,'') for k in order} for r in records)
def tally(items):
    n=len(items);count=lambda predicate:sum(predicate(x) for x in items)
    return dict(ncase=n,contact=count(lambda t:t['status']=='contact'),last_link=count(lambda t:t['link']==5),
        early=count(lambda t:50<=t['last']<100),span=count(lambda t:t['predicted_lower']>0.),
        unseen=count(lambda t:t['hit_returns']==0),outside=count(lambda t:t['cone']==0),
        occluded=count(lambda t:t['cone']>0 and t['sight']==0),line=count(lambda t:t['sight']>0),
        raw0=count(lambda t:t['end_raw']<=0),raw08=count(lambda t:t['end_raw']<=.8),
        raw26=count(lambda t:t['end_raw']<=2.6),ret26=count(lambda t:t['end_kept']<=2.6),
        within=count(lambda t:t['end_raw']<=t['margin']),lost=count(lambda t:t['end_raw']<=t['margin']<t['end_kept']),
        hitwithin=count(lambda t:t.get('end_hit',1.e5)<=t['margin']),
        stop08=count(lambda t:t['stop_raw']<=.8),foot26=count(lambda t:t['foot_gap']<=2.6),
        mr=float(np.median([r['end_raw'] for r in items])),mk=float(np.median([r['end_kept'] for r in items])),
        px=sum(r['raw_n'] for r in items),frames=sum(r['frames'] for r in items))
def run(key,small):
    name='curve_slots'
    for y in ('throat-plan','proximity','area','area-held'):verify_lock(y)
    if not small:verify_lock('throat')
    assert checked(name)['n']==26400
    cfg,src=check_all(name)
    order=[x for x in get_csv(rows_file(name)) if x['risk']=='1']
    assert len(order)==sum(int(t['risk_n']) for t in get_csv('analysis/results/'+name+'/all.csv'))
    index={(x['id'],x['tag']):x for x in src}
    if small:order=[next(t for t in order if t['type']==f and t['tag']==k) for k in sorted(cfg['methods']) for f in ['rail','slot']]
    inputs=[str(q) for q in [EXT,FIX,Path(__file__).resolve().relative_to(root),'config/arm.json','data/curve_slots/index.json',
                            'analysis/curve_slots/summary.lock.json','manifests/throat-plan.lock']]
    inputs={k:digest(k) for k in inputs}
    key0=sha(encode(inputs))
    storage=Path('review/throat-sample' if small else 'data/throat')
    current=[];allframes=[];time0=time.monotonic()
    with Pipe(EXT) as measure,Pipe(FIX) as sim:
        for i,r in enumerate(order):
            ref=index[r['id'],r['tag']]
            assert ref['file']==r['file'] and digest(r['file'])==r['file_sha']==ref['hash']
            v=storage/r['id']/(r['tag']+'_'+r['idx']+'.json.gz')
            check=sha(encode([r,key0]))
            if v.is_file():
                x=read(v);assert x['key']==check and sha(encode(x['body']))==x['hash']
                result=x['body']
            else:
                j=int(r['idx']);w=family(name,r['id'])['scenes'][j]
                o=read(r['file'])[j]
                result=item(w,r,o,measure,sim)
                dump(v,dict(body=result,hash=sha(encode(result)),key=check))
            current.append(result[0]);allframes.extend(result[1])
            if time.monotonic()-time0>60:
                print(stamp(),len(current),'of',len(order),len(allframes),'frames',flush=True);time0=time.monotonic()
    dest=DEST/('sample' if small else '')
    summaries=[]
    for t in sorted(cfg['methods']):
        for f in ['slot','rail','all']:
            a=[x for x in current if x['tag']==t and (f=='all' or x['family']==f)]
            summaries.append(dict(tag=t,family=f,**tally(a)))
    save_csv(dest/'events.csv',normal(current));save_csv(dest/'frames.csv.gz',normal(allframes))
    save_csv(dest/'summary.csv',summaries)
    dump(dest/'audit.json',dict(inputs=inputs,n=len(order),frames=len(allframes),
       outputs={k:digest(dest/k) for k in ('events.csv','frames.csv.gz','summary.csv')}))
    print('PASS',stamp(),len(order),'risk cases',len(allframes),'frames',sum(v['raw_n'] for v in current),'depth returns')
if __name__=='__main__':
    os.chdir(root)
    method=sys.argv[1]
    if method=='unit':unit()
    else:
        assert method in ('sample','run')
        run(method,method=='sample')

