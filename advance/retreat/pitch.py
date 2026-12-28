#!/usr/bin/python3
"""Replay a fixed failure at every tested 4:3 resolution. Preserve policy and field of view."""
from point_target import *
from functools import lru_cache
@lru_cache(2)
def optical(w):
    h=w*3//4
    sy,sx=np.indices((h,w),dtype=float)
    a=2.2*(sx.ravel()+.5)/w-1.1
    b=.825-1.65*(sy.ravel()+.5)/h
    r=np.column_stack([a,np.ones(h*w),b])
    return r/np.linalg.norm(r,axis=1)[:,None]
def probe(row,w,p):
    cam=row['state']['cam']
    y=np.array(cam['f']);z=np.array(cam['up'])
    ori=p-cam['p']
    xp,d,zp=(np.stack([np.cross(y,z),y,z]))@ori
    uv=np.array([xp,d,zp])
    g=min(d*1.1-abs(xp),d*.825-abs(zp))
    rad=d*1.1*math.sqrt(2)/w if d>0 and g>=0 else None
    if rad is not None:assert np.linalg.norm(uv)+rad<600.
    line=optical(w);t=np.clip(line@uv,0,600)
    dist=np.linalg.norm(t[:,None]*line-uv,axis=1)
    live=dist<=.75
    if rad is not None:assert np.min(dist)<=rad+1.e-9
    if 'range' in row:
        test=np.array(row['range'])[live]
        assert np.max(np.abs(test-t[live]+np.sqrt(.75**2-dist[live]**2)),initial=0.)<1.e-7
    near=row['plan']['extra']['near_frame']
    assert near==live.sum(),(w,near,int(live.sum()))
    return dict(depth=d,wall=g,certificate=rad if rad is not None else '',exact=dist.min(),hits=near,
                image=row['observation'])
def inspect():
    verify_lock('sampling-plan');verify_lock('retreat');verify_lock('retreat-optics')
    world=make();source=Path('data/pixel_loss');a=read(source/'spec.json');assert a==world
    center=np.array(a['ball'][-1]['c'])
    controls=read('config/arm.json')['sensor']
    assert controls['tan_x']==1.1 and controls['tan_z']==.825
    cold={k:read(source/(k+'.json.gz')) for k in ['ball_Lift','ball_Flat','rod_Lift','rod_Flat','open_Lift','open_Flat']}
    base=Path('data/pixel_pitch');dest=Path('analysis/pixel_pitch')
    output=[];details=[];pairs=[]
    ver=sha(encode([digest(f) for f in ('manifests/sampling-plan.lock',EXE,'audit/arc_guard','config/arm.json','retreat/world.py')]))
    with Pipe(EXE) as sim,Pipe('audit/arc_guard') as guard:
        for w in range(16,193,4):
            h=w*3//4
            for kind in ('Flat','Lift'):
                saved={}
                for name in ('open','ball','rod'):
                    file=base/('%03d'%w)/(name+'_'+kind+'.json.gz')
                    method=picker(kind,1)
                    req=task_request(dict(methods={kind:method}),kind,'',dict(id='hull_982040'),6,dict(geom=a[name]))
                    req['override']['sensor']=dict(width=w,height=h)
                    if w==64:req['full']=True
                    key=sha(encode([req,ver]))
                    if file.exists():
                        e=read(file)
                        assert key==e['lock'] and e['hash']==sha(encode(e['out']))
                        rec=e['out']
                    else:
                        rec=sim(req)
                        validate(rec)
                        dump(file,dict(lock=key,hash=sha(encode(rec)),out=rec,request=req))
                    saved[name]=rec
                    s=rec['summary'];frames=rec['steps'][:9]
                    assert len(frames)==9 and frames[-1]['plan']['extra']['stage']=='align'
                    previous=cold[name+'_'+kind]
                    if w==64:assert without_time(previous)==without_time(rec)
                    assert all(x['state']['q']==y['state']['q'] and x['state']['cam']==y['state']['cam']
                            for x,y in zip(frames,previous['steps']))
                    v=guard(dict(geom=a[name],items=[trial(rec)]))[0]
                    assert v['contact']==int(s['status']=='contact') and not v['unproved']
                    axis=frames[-1]['plan']['extra']['axis']
                    returns=[int(q['plan']['extra']['near_frame']) for q in frames]
                    key0=dict(width=w,height=h,tag=kind)
                    output.append(dict(**key0,world=name,status=s['status'],success=s['success'],hit=v['contact'],near=sum(returns),
                        first=next((t for t,q in enumerate(returns) if q),-1),axis_x=axis[0],axis_z=axis[1],
                        shift=math.hypot(*axis),steps=v['steps'],unresolved=v['unproved'],feed=s['feed'],
                        file=str(file),sha=digest(file)))
                    if name=='ball':
                        geom=[probe(r,w,center) for r in frames]
                        details.extend([dict(**key0,tick=i,**b) for i,b in enumerate(geom)])
                        bound=min(b['certificate'] for b in geom if b['certificate']!='')
                        best=min(b['exact'] for b in geom)
                        assert (best<=.75)==bool(sum(returns))
                        if not sum(returns):
                            assert all(m['observation']==n['observation'] for m,n in zip(frames,saved['open']['steps']))
                        pairs.append(dict(**key0,sufficient=int(bound<=.75),threshold=bound*w/.75,upper=bound,actual=best,
                                  count=sum(returns),hits=int(sum(returns)>0),contact=v['contact'],status=s['status']))
            if w%16==0:print(stamp(),w,h,len(output),len(details),flush=True)
    assert len(output)==270
    save_csv(dest/'runs.csv',output)
    save_csv(dest/'rays.csv',details)
    save_csv(dest/'ball.csv',pairs)
    print('PASS',stamp(),len(output),'traces',sum(x['steps'] for x in output),'edges',len(details),'sphere frames',flush=True)
if __name__=='__main__':os.chdir(root);inspect()

