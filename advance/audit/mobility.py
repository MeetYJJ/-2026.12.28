#!/usr/bin/python3
"""Cost-limited prefixes of already executed actions. No policy updates."""
from pathlib import Path
import sys,math,bisect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
from compute_budget import BUDGETS
import numpy as np
LIMS=dict(camera=list(range(0,601,25)),joint=[.25*i for i in range(25)],feed=list(range(0,394,22))+[394],
          clock=list(range(33)),decision=[0,1,2,5,10,15,20,30,50,75,100,125,150,200,250,300,400,500,600],
          online=list(BUDGETS))
FIELDS=['add','reach','risk','y','act','frames']
def one(o):
    s=o['summary'];seq=o['steps']
    cp=max(0,s['fusion_ms']-sum(t['fusion_ms'] for t in seq))
    q=cam=feed=clk=dec=0.
    count=acts=0
    prev=seq[0]['state']
    risk=0
    gain=0
    y=-30.
    v=[[0.]*6]
    state=[[0,0,0,-30.,0,0]]
    def record():
        v.append([cam,q,feed,clk,dec,cp])
        state.append([gain,int(y>=310 and not risk),risk,y,acts,count])
    for t in seq:
        assert prev==t['state']
        cp+=t['fusion_ms']
        count+=1;gain=t['seen']-s['roi_init']
        record()
        if 'plan' not in t:continue
        dec+=t['decision_ms'];cp+=t['decision_ms']
        if 'execution' in t:
            acts+=1
            for a in t['execution']:
                end=a.get('stop',a['command'])
                dq=max(abs(u-w) for u,w in zip(prev['q'],end['q']))
                ds=end['feed']-prev['feed']
                assert ds>=-1.e-7
                feed+=ds;cam+=math.dist(end['cam']['p'],prev['cam']['p'])
                q+=math.dist(end['q'],prev['q'])
                cv=max(dq/.60,abs(ds)/40.)
                ca=max(dq/1.40,abs(ds)/100.)
                clk+=(2.*math.sqrt(ca) if cv*cv<=ca else cv+ca/cv)
                y=end['tip'][1];prev=end;risk=int('stop' in a)
        record()
    for actual,expect in zip(v[-1],[s['cam_motion'],s['q_motion'],s['feed'],clk,s['decision_ms'],s['fusion_ms']+s['decision_ms']]):
        assert abs(actual-expect)<1e-6,(actual,expect)
    assert state[-1]==[s['roi_after']-s['roi_init'],s['success'],int(s['status'] in ('contact','uncertified')),s['y'],s['actions'],s['frames']]
    assert s['roi_total']==12500
    # Every cumulative prefix is monotone, allowing any number of zero-cost moves.
    costs=list(zip(*v))
    pref=[]
    for col,u in zip(costs,LIMS.values()):
        assert list(col)==sorted(col)
        pref.extend(state[bisect.bisect_right(col,lim+1.e-10)-1] for lim in u)
    return pref+[state[-1]],v[-1]
def verify_times(name,table):
    ref=list(get_csv('analysis/'+name+'/time_summary.csv'))
    ours={(r['tag'],r['family'],r['limit']):r for r in table if r['axis'] in ('online','all')}
    assert len(ours)==len(ref)
    for v in ref:
        z=ours[v['tag'],v['family'],int(v['ms'])]
        for s,d in [('gain','gain'),('success','reach'),('new','add'),('risk','risk'),('y','y'),('frames','frames'),('steps','act')]:
            assert abs(float(v[s])-z[d])<=1.e-7,(name,s,v,z)
    print(stamp(),name,'checked',len(ref),'online horizons and endpoints',flush=True)
def run(name,smoke=False):
    cfg,index=check_all(name)
    arm=read('config/arm.json')['arm']
    assert arm['joint_speed']==.6 and arm['joint_acc']==1.4
    assert not cfg.get('options')
    source=digest('audit/mobility.py')
    inp=Path('data')/'mobility'/name
    cond=[(k,lim) for k in LIMS for lim in LIMS[k]]+[('all',-1)]
    aggregate=collections.defaultdict(lambda:np.zeros((len(cond),len(FIELDS))))
    counts=collections.Counter()
    summary=[]
    total=0;t0=time.monotonic();start=t0;new=0
    seq=sorted(index,key=lambda z:(z['id'],z['tag']))
    if smoke:seq=seq[:len(cfg['methods'])]+seq[-len(cfg['methods']):]
    for row in seq:
        tag,k=row['tag'],row['id'];fam=k.rsplit('_',1)[0]
        p=Path(row['file'])
        assert digest(p)==row['hash'] and read(p.with_suffix('.ok'))==row
        out=inp/k/(tag+'.json.gz')
        lock=sha(encode([row,source]))
        if out.exists() and not smoke:
            r=read(out)
            assert r['lock']==lock and sha(encode(r['data']))==r['hash']
            v=r['data']['costs'];a=r['data']['sum']
        else:
            a=np.zeros_like(aggregate[tag,fam]);v=[]
            for o in read(p):
                y,w=one(o)
                a+=np.asarray(y)
                v.append(w);new+=1
            blob=dict(costs=v,sum=a.tolist())
            if not smoke:dump(out,dict(lock=lock,hash=sha(encode(blob)),data=blob))
        assert len(v)==row['n']
        for j,c in enumerate(v):
            summary.append(dict(run=name,tag=tag,id=k,idx=j,sha=row['hash'],**dict(zip(LIMS,c))))
        for group in [fam,'all']:
            aggregate[tag,group]+=a;counts[tag,group]+=len(v)
        total+=len(v)
        if time.monotonic()-t0>=60:
            resource()
            print(stamp(),name,total,'done',new,'new',round(time.monotonic()-start,1),'sec',flush=True)
            t0=time.monotonic()
    table=[]
    for key,matrix in sorted(aggregate.items()):
        N=counts[key]
        for (axis,lim),vals in zip(cond,matrix/N):
            table.append(dict(run=name,tag=key[0],family=key[1],episodes=N,axis=axis,limit=lim,
                              gain=vals[0]/12500,**dict(zip(FIELDS,vals))))
    if not smoke:
        assert total==sum(x['n'] for x in index)
        verify_times(name,table)
        d=Path('analysis/mobility')
        save_csv(d/(name+'.csv'),table)
        save_csv(d/(name+'_episodes.csv.gz'),summary)
        x=[]
        for tag in cfg['methods']:
            tags=[s for s in summary if s['tag']==tag]
            r=dict(tag=tag,n=len(tags))
            for field in LIMS:
                values=np.array([t[field] for t in tags])
                r[field+'_mean']=float(values.mean())
                for a,b in zip(['q05','q50','q95'],np.percentile(values,[5,50,95])):r[field+'_'+a]=float(b)
            x.append(r)
        save_csv(d/(name+'_totals.csv'),x)
    print(stamp(),'PASS',name,total,'rows,',len(cond),'prefixes per trial,',new,'new',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for name in sys.argv[1:] or ['smoke']:
        if name=='smoke':run('confirm',True)
        else:run(name)

