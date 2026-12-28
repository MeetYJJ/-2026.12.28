#!/usr/bin/python3
"""Reproduce full traces with the exact release and compare all shared telemetry."""
from metrics import *
import base64,struct,math,copy
import numpy as np
viewroot=Path('viewer')
real=read(root/'config/arm.json')
grid=real['sensor'];step=grid['voxel'];lo=np.array(grid['lo'],dtype=float)
nx,ny,nz=np.ceil((np.array(grid['hi'])-lo)/step).astype(int)
roi0,roi1=real['task']['roi']
def coords(k):
    return (lo[0]+step*(.5+(k%nx)),lo[1]+step*(.5+(k//nx)%ny),lo[2]+step*(.5+k//(nx*ny)))
def in_roi(k):
    p=coords(k);return all(a<=b<c for a,b,c in zip(roi0,p,roi1))
def initial():
    q=set()
    for z in range(nz):
        if abs(lo[2]+step*(z+.5))>34:continue
        for x in range(nx):
            if abs(lo[0]+step*(x+.5))>34:continue
            for y in range(ny):
                k=int(x+nx*(y+ny*z));p=coords(k)
                dx=max(0,abs(p[0])-4);dz=max(0,abs(p[2])-4)
                dy=max(0,-470-p[1]-4,p[1]+30-4)
                if dx*dx+dy*dy+dz*dz<=900+1e-9:q.add(k)
    return q
init=initial()
def keyset(seq):
    b=bytearray();old=0
    for k in sorted(seq):
        d=int(k)-old;old=int(k)
        if d<0:raise ValueError('negative code')
        while d>127:b.append(128+(d&127));d>>=7
        b.append(d)
    return base64.b64encode(b).decode('ascii')
def encoded_distance(values):
    # 0.02 mm in the preview only. The renderer never uses this quantization for physics.
    v=[round(x*50) if x>0 else 0 for x in values]
    return base64.b64encode(struct.pack('<%dH'%len(v),*v)).decode('ascii')
def compact(x):
    if isinstance(x,dict):return {k:compact(v) for k,v in x.items()}
    if isinstance(x,list):return [compact(v) for v in x]
    if isinstance(x,float):return round(x,8)
    return x
def subset(a,b,path=''):
    if a is None and isinstance(b,(list,dict)):return
    if isinstance(a,dict):
        for k,v in a.items():
            if k.endswith('_ms'):continue
            if k not in b:raise ValueError((path,k))
            subset(v,b[k],path+'/'+k)
    elif isinstance(a,list):
        assert len(a)==len(b),path
        for j,(x,y) in enumerate(zip(a,b)):subset(x,y,path+'/%d'%j)
    elif a!=b:raise ValueError((path,a,b))
def fk(q,s,circular):
    M=np.eye(3);p=np.array([0.,-470+s,0.])
    loc=[p.copy()];L=88.;segs=[];l=np.zeros(20)
    for j,(a,b) in enumerate(zip(q[::2],q[1::2])):
        if circular:
            theta=math.hypot(a,b)
            v=np.array([-a,0.,b])/theta if theta else np.array([1.,0.,0.])
            e=np.array([0.,1.,0.])
            R=np.eye(3)+np.sin(theta)*(np.outer(v,e)-np.outer(e,v))+(np.cos(theta)-1)*(np.outer(v,v)+np.outer(e,e))
            def at(t):
                if theta<1e-8:return p+t*L*M[:,1]
                return p+L/theta*M.dot(np.sin(theta*t)*e+2*np.sin(.5*theta*t)**2*v)
            segs.extend(at(i/12) for i in range(12));p=at(1.)
        else:
            ca,sa,cb,sb=np.cos(a),np.sin(a),np.cos(b),np.sin(b)
            R=np.array([[ca,-sa*cb,sa*sb],[sa,ca*cb,-ca*sb],[0,sb,cb]])
            p=p+L*(M@R)[:,1]
        for i in range(4*j,20):
            u=(i//4-2)*np.pi/20+(i%4)*np.pi/2
            x,z=20*np.cos(u),20*np.sin(u)
            l[i]+=(x*a-z*b if circular else np.linalg.norm(R@[x,16.,z]-np.array([x,-16.,z]))-32.)
        M=M@R;loc.append(p.copy())
    if circular:segs.append(p)
    return loc,segs,p+30*M[:,1],M[:,1],M[:,2],l
def validate_state(v,circular):
    loc,arcs,p,f,u,l=fk(v['q'],v['feed'],circular)
    for k,t in [(loc,v['line']),(p,v['cam']['p']),(f,v['cam']['f']),(u,v['cam']['up']),(l,v['cable'])]:
        assert np.max(np.abs(np.subtract(k,t)))<1e-7
    if circular:assert np.max(np.abs(np.subtract(arcs,v['arc'])))<1.e-7
def pack(name,ss,ident,index,tag):
    cfg=read('data/'+name+'/run.json');p=path(name,ss,ident,tag)
    h=digest(p);ok=read(p.with_suffix('.ok'));assert ok['hash']==h
    geom=fpath(ss,ident);w=read(geom)['scenes'][index]
    assert ok['key']==sha(encode([digest('data/'+name+'/run.json'),ss,digest(geom),tag]))
    ask=task_request(cfg,tag,ss,{'id':ident},index,w)
    ask['full']=True
    assert not ask.get('override',{}).get('sensor')
    sim=cfg.get('program','bin/sim');circular=sim.endswith('/pcc')
    cwd,lock=verify(cfg['version']);assert lock==cfg['lock']
    with Pipe(sim,cwd=cwd) as execute:detail=execute(ask)
    raw=read(p)[index]
    subset(raw,detail);validate(detail)
    d=dict(run=name,set=ss,id=ident,idx=index,method=tag,arm=real['arm'],sensor=grid,task=real['task'],
           overrides=ask.get('override',{}),kind='pcc' if circular else 'uj',world=w['geom'],n=w.get('n',-1),
           width=w.get('width',-1),source=str(p),hash=h,geometry=digest(geom),version=cfg['version'],
           stream=raw['stream'],settings=raw['method'],summary=raw['summary'],initial=keyset(init))
    free=init.copy();occ=set();knownroi=set();frames=[];queries=0;checks=0;reps=0
    for ix,(a,r) in enumerate(zip(raw['steps'],detail['steps'])):
        v=r['state'];validate_state(v,circular);checks+=1
        hit=set(r['hit'] or []);cleared=set(r['free'] or [])
        assert not hit&cleared
        old=free|occ
        newroi={k for k in (hit|cleared)-old if in_roi(k)}
        free.update(cleared);occ.update(hit);free.difference_update(occ)
        knownroi.update(newroi)
        assert len(knownroi)==r['seen'] and len(newroi)==r['new'],(name,ident,index,tag,ix)
        assert len(free)+len(occ)==r['known'],(ix,len(free),len(occ),r['known'])
        z=dict(state=v,observation=a['observation'],seen=r['seen'],added=r['new'],
               range=encoded_distance(r['range']),newroi=keyset(newroi),mark=keyset(hit),empty=keyset(cleared),
               front=keyset(r.get('front') or []),centers=r.get('patch',[]),points=r['points'],
               known=r['known'],masked=r.get('masked',False),nfront=len(r.get('front') or []),
               decision=a.get('decision_ms',0.),fusion=a.get('fusion_ms',0.),sensor=a['sensor_ms'],
               free=len(free),occ=len(occ))
        if 'plan' in r:
            plan=r['plan'];z['plan']=plan
            queries+=plan['trials']
            for c in plan.get('candidates',[]):
                # Keep exact endpoints; omit surrogate q samples not executed in this rollout.
                c['end']={k:c['end'][k] for k in ('tip','cam','max_deg','peak_mm')}
                c.pop('via',None)
            if plan['chosen']>=0:assert plan['candidates'][plan['chosen']]['rank']==plan['rank']
        if 'execution' in r:
            z['motion']=[]
            for e in r['execution']:
                end=e.get('stop',e['command']);validate_state(end,circular);checks+=1
                item=dict(end=end,touched='stop' in e,lower=e['lower'],points=e['queries'])
                if 'stop' in e:
                    item.update(uncertified=e['uncertified'],obj=e['obj'],link=e['link'],t0=e['safe_t'],t1=e['until_t'])
                z['motion'].append(item)
            if ix+1<len(raw['steps']):assert end['q']==raw['steps'][ix+1]['state']['q']
        frames.append(z)
    d['frames']=frames
    assert queries==d['summary']['attempts']
    token='%s_%s_%02d_%s'%(name,ident,index,tag)
    data=encode(compact(d));dest=viewroot/'records'/(token+'.js')
    atomic(dest,b'window.openTrial('+encode(token)+b','+data+b');\n')
    return dict(method=tag,token=token,run=name,sha=digest(dest),file=str(p),file_sha=h,status=raw['summary']['status'],
                count=len(frames),states=checks,initial=frames[0]['seen'],end=frames[-1]['seen'],trials=queries)
def catalog(items):
    output=[]
    for key,title,ss,ident,index,tick,tag,groups in items:
        opts=[]
        for name,methods in groups:
            for k in methods.split():
                info=pack(name,ss,ident,index,k)
                print('PASS',info['token'],info['count'],info['status'],flush=True);opts.append(info)
        assert len(set(x['method'] for x in opts))==len(opts) and tag in [x['method'] for x in opts]
        w=family(ss,ident)['scenes'][index]
        output.append(dict(key=key,title=title,set=ss,id=ident,index=index,tick=tick,start=tag,
                     n=w.get('n',-1),width=w.get('width',-1),options=opts))
    dump(viewroot/'catalog.json',output)
    atomic(viewroot/'catalog.js',b'window.trials='+encode(output)+b';\n')
    return output
def starter():
    peek=next(v for v in get_csv('analysis/r4dev/rim_probe.csv') if v['direct_risk']=='1' and v['aimed_ok']=='1')
    return [
        ('tunnel','折弯通道与横管','dev','duct_220000',12,8,'R2',[('r4dev','R2 R4 Masked'),('devbase','H0 P3F Contour Q8'),('originals','P0')]),
        ('glance','补看避开接触','dev',peek['id'],int(peek['index']),int(peek['tick']),'R4',[('r4dev','R4 R2 Masked'),('devbase','H0 P3F Contour'),('originals','P0')]),
        ('sealed','封闭目标区','control','sealed_690002',0,4,'R2',[('limiting','R2 Contour TBSc P0')]),
        ('small','直径 60.1 mm 的近临界孔','diameter','diameter_680003',0,6,'R2',[('limiting','R2 H0 Contour Straight')])]
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1:]==['starter']:catalog(starter())
    elif len(sys.argv)==6:print(pack(*sys.argv[1:4],int(sys.argv[4]),sys.argv[5]))
    else:raise ValueError('starter or run set id index tag')

