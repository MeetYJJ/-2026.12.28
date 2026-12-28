#!/usr/bin/python3
"""Policy-neutral stopping tests; ground truth appears only in offline routines."""
from laws import *
from paired_build import without_time

def action(f):return [a['command'] for a in f.get('execution',[])]
def point(f):
    return [f[k] for k in ('state','points','seen','observation','new')]
def same(a,b,n):
    xs,ys=a['steps'],b['steps']
    assert n<=min(len(xs),len(ys))
    for x,y in zip(xs[:n],ys[:n]):assert point(x)==point(y) and action(x)==action(y)
def drop(o):
    s=without_time(o);s.pop('method')
    for f in s['steps']:
        ext=f.get('plan',{}).get('extra') or {}
        ext.pop('dispatch',None)
    return s
def arm(o):
    m=o['method'];r=o['summary'];fs=o['steps']
    assert len(fs)==r['frames']
    n=m['max_scans'];aim=m['stop_when']
    rec=dict(status=r['status'],success=r['success'],risk=int(r['status'] in ('contact','uncertified')),
        first=-1,cap=8,images=0,start=-1,proved=-1,later=-1,exited=0,stop='',shift='',axis_x='',axis_z='',
        margin='',upper='',active=0,decision_ms=r['decision_ms'],fusion_ms=r['fusion_ms'],
        q_motion=r['q_motion'],cables_mm=r['sum_abs_spool'],feed=r['feed'],looks=r['looks'],y=r['y'],
        gain=(r['roi_after']-r['roi_init'])/r['roi_total'])
    found=-1;state=None;last=-1.e8;high=1.e100
    for tick,f in enumerate(fs):
        if 'plan' not in f:continue
        p=f['plan'];z=p['extra']
        if z['phase']=='steer':
            if rec['start']<0:rec['start']=tick
            assert rec['proved']==1 and tick>=rec['cap']+6
            continue
        if z['phase']=='insert':
            assert rec['proved']==1 and tick>rec['cap']
            continue
        assert z['phase'] in ('scan','commit') and rec['proved']==-1
        assert tick<=n and f['state']['feed']==0.
        positive=z['found'];lo=z['surplus']
        assert positive==(lo>1e-6) and lo>=last-1.e-8
        last=lo
        if positive and tick>=6 and found<0:
            found=tick;state=z;rec['first']=found
        info=z['dispatch']
        assert info['first']==found and not info.get('conflict',False)
        if 'upper' in info:
            assert aim=='bound' and info['size']>0 and lo<=info['upper']+1.e-6 and info['upper']<=high+1.e-8
            high=info['upper']
        due=(tick==n or (found>=0 and
             (aim=='first' or (aim=='bound' and lo>=high*m['fraction']) or (aim=='late' and tick>=7)
              or (aim=='plus' and tick>found))))
        assert due==(z['phase']=='commit')
        if due:
            rec.update(proved=int(positive),cap=tick,later=tick-found if found>=0 else -1,exited=int(tick<8),
                       margin=lo,upper=info.get('upper',''),stop=z.get('stop',''),active=int(tick<n))
            assert z['gate_ok']==positive
            if positive:
                used=state if aim=='cache' else z
                assert z['axis']==used['certified_d']
                rec.update(shift=np.linalg.norm(z['axis']),axis_x=z['axis'][0],axis_z=z['axis'][1])
            else:assert p['chosen']<0 and z['stop']=='missing_support' and r['status']=='stuck'
        else:
            if p['chosen']>=0:rec['images']+=1
    if rec['proved']<0:assert not rec['success']
    else:assert rec['images']==rec['cap'] and rec['cap'] in [6,7,8]
    # Actual trajectory prefix, including an exposure at that pose. No new policy.
    cut=25-(8-rec['cap'])
    prefix=fs[:cut+1]
    rec['budget_cut']=cut
    rec['success_cut']=int(any(f['state']['tip'][1]>=310. for f in prefix))
    assert rec['success']>=rec['success_cut']
    if len(fs)<=cut+1:assert rec['success']==rec['success_cut']
    rec['late_win']=rec['success']-rec['success_cut']
    rec['risk_cut']=int(bool(rec['risk']) and len(fs)<=cut)
    return rec

def pair(out,chosen=None):
    v={t:arm(o) for t,o in out.items()}
    root=out['D1'];n=v['D1']['images']
    for t in FACTOR+MORE:
        if t=='Equal7':continue
        i=v[t]['images'];same(root,out[t],min(n,i))
        assert point(root['steps'][min(n,i)])==point(out[t]['steps'][min(n,i)])
        if t!='Cache':
            b={6:'Cap6',7:'Cap7',8:'D1'}[v[t]['cap']]
            # Compare all reached configurations, exposure statistics and
            # commands, including a terminal stop. Parameter annotations differ.
            x=out[t];y=out[b]
            assert len(x['steps'])==len(y['steps']),(t,b)
            same(x,y,len(x['steps']))
            assert without_time(x['summary'])==without_time(y['summary'])
            for a1,b1 in zip(x['steps'],y['steps']):
                assert a1.get('execution')==b1.get('execution')
    assert v['First']['cap']<=v['Third']['cap']<=v['Half']['cap']<=v['TwoThird']['cap']<=8
    assert v['Cache']['first']==v['First']['first']
    assert all(v['Cache'][k]==v['First'][k] for k in ('axis_x','axis_z'))
    if chosen:
        for k in ROUTES:
            a,b=v[chosen],v[k]
            assert a['start']==b['start'] and a['cap']==b['cap']
            count=a['start'] if a['start']>=0 else len(out[chosen]['steps'])
            same(out[chosen],out[k],count)
    return v

# Independent offline geometry oracle. All near gate half-space normals are
# taken from the actual plane primitives, never supplied to dispatch/steer.
V=np.array([[.5*i*np.cos(j*np.pi/36),.5*i*np.sin(j*np.pi/36)] for i in range(29) for j in range(72 if i else 1)])
RAD=30.02+.11*np.linalg.norm(V,axis=1)
assert len(V)==2017
def true_margin(w):
    if w['entrance']<=0:return None
    p=w['ports'][0];gate=w['geom'][5:5+p['facets']]
    q=np.array(p['c'])[[0,2]]
    norm=np.array([r['r'][0] for r in gate])[:,[0,2]]
    assert np.max(abs(np.linalg.norm(norm,axis=1)-1.))<1.e-10
    radii=p['diameter']/2-((V-q)@norm.T).max(axis=1)
    return float((np.maximum(0.,radii)-RAD).max())
def trace(x):
    rows=[]
    for t,f in enumerate(x['steps']):
        z=f.get('plan',{}).get('extra',{})
        if 'dispatch' not in z:break
        if 'upper' in z['dispatch']:rows.append((t,z['surplus'],z['dispatch']['upper']))
    return rows
def brute(o,w):
    from scipy.spatial.distance import cdist
    c=1.1*((2*np.arange(64)+1)/64-1);v=.825*(1-(2*np.arange(48)+1)/48)
    x,z=np.meshgrid(c,v)
    rays=np.stack((x,np.ones_like(x),z),axis=-1).reshape(-1,3)
    rays/=np.linalg.norm(rays,axis=1,keepdims=True)
    points={};out=[];opt=true_margin(w)
    for tick,f in enumerate(o['steps']):
        e=f.get('plan',{}).get('extra',{})
        if 'dispatch' not in e:break
        cam=f['state']['cam'];a,u=np.array(cam['f']),np.array(cam['up'])
        g=np.array([np.cross(a,u),a,u])
        d=np.array(f['range']);mask=d>0
        cloud=cam['p']+(rays[mask]@g)*d[mask,None]
        cells=np.floor(cloud/2.6).astype(int)
        for h,p in zip(cells,cloud):points.setdefault(tuple(h),p)
        q=e['dispatch']
        if not q.get('size'):continue
        near=np.array([w[[0,2]] for w in points.values() if w[1]>6+1e-6 and w[1]<36-1e-6])
        assert len(near)==q['size'],(len(near),q['size'])
        h=cdist(V,near).min(axis=1)-RAD
        assert abs(h[q['grid']]-h.max())<1.e-8 and abs(h.max()-q['upper'])<1.e-8
        if opt is not None:assert e['surplus']<=opt+1.e-6 and opt<=q['upper']+1.e-6
        out.append(dict(tick=tick,points=len(near),grid=q['grid'],upper=q['upper'],oracle=opt,
                        lower=e['surplus'],error=abs(h.max()-q['upper'])))
    return out
def pilot():
    from replays import subset
    files=[EXE,'transit/steer','config/arm.json','baseline/config/comparison.json','baseline/config/p0.json']
    stamp0=[digest(f) for f in files]
    path=Path('review/dispatch_pilot')
    matched=hidden=0;records=[];outer=[]
    old=read('archive/TRN01/transit/design.json')['branches']['D1']['laws']
    opt=spec('Half')
    with Pipe(EXE) as test,Pipe('transit/steer') as prior:
        def ask(w,law,engine=test,**args):
            m=dict(law);j=request(w,m,54087,**m.pop('options'),**args)
            h=sha(encode([stamp0,engine.exe,j]));f=path/(h+'.json.gz')
            if f.exists():
                a=read(f);assert a['id']==h and sha(encode(a['data']))==a['sha']
            else:
                b=engine(j);a=dict(id=h,data=b,sha=sha(encode(b)));dump(f,a)
            validate(a['data']);return a['data']
        for i in range(12):
            identity='elbow_'+str(2000000+i%8)
            w=read('data/dispatch_sample/'+identity+'.json.gz')['scenes'][i]
            out={t:ask(w,z) for t,z in opt.items()}
            if i==11:assert not any(o['summary']['roi_after'] for o in out.values())
            assert drop(out['D1'])==drop(ask(w,old['D1'],prior)),i
            matched+=1
            a=pair(out,'Half')
            for t,x in a.items():records.append(dict(tag=t,id=identity,idx=i,**x))
            full=ask(w,opt['TwoThird'],full=True)
            subset(out['TwoThird'],full)
            for q in brute(full,w):outer.append(dict(id=identity,idx=i,**q))
            print(stamp(),i,len(records),matched,len(outer),flush=True)
        a=read('data/dispatch_sample/elbow_2000000.json.gz')['scenes']
        for method in opt.values():
            x=ask(a[2],method,one=True,full=True)['steps'][0]
            y=ask(a[9],method,one=True,full=True)['steps'][0]
            assert x['range']==y['range'] and without_time(x['plan'])==without_time(y['plan'])
            hidden+=1
    assert hidden==15 and len(records)==180 and matched==12 and len(outer)>=8
    save_csv('analysis/dispatch_sample/check.csv',records);save_csv('analysis/dispatch_sample/outer.csv',outer)
    print('PASS',stamp(),len(records),'pilot trials',matched,'identities',hidden,'blind pairs',len(outer),'brute',max(q['error'] for q in outer))
if __name__=='__main__':os.chdir(root);pilot()
