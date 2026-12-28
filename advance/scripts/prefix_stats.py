#!/usr/bin/python3
"""From exact raw trajectories to every fixed frame budget and first-hit costs.
There is no motion after a terminal state. Time counts only mapping + decisions.
"""
from metrics import *
from failures import describe
from compute_budget import BUDGETS,prefix
import numpy as np
import math
from array import array
keys='success risk y safe roi gain spent seen_first decisions movement'.split()
def variable(v):
    return (v['feed'],np.array(v['q']),np.array(v['tip']),np.array(v['cam']['p']))
def one(r,o,stats):
    s=o['summary'];rows=o['steps'];roi=s['roi_init'];den=s['roi_total']
    c0=s['fusion_ms']-sum(t['fusion_ms'] for t in rows)
    assert -1e-6<=c0
    online=max(0,c0);moving=cam=0;prior=rows[0]['state']
    f=-1;cost=mv=fo=-1;progress=0;scan=mask=0;num=0;curve=[];effort=[]
    initial_scale=0
    pk=0
    stopped=0
    for i,t in enumerate(rows):
        x=t['state']
        assert x==prior
        y=x['tip'][1]
        online+=t['fusion_ms']
        if f<0 and i>0 and t['seen']>roi:
            f=i;cost=online;mv=moving;fo=cam
        risk=0;reach=int(y>=310)
        if i and t['new']==0:scan+=1
        else:scan=0
        if t.get('masked'):mask+=1
        pk=max(pk,scan)
        curve.append([reach,risk,y,min(1,max(0,(y+30)/340)),t['seen']/den,(t['seen']-roi)/den,online,int(f>=0),num,moving])
        p=t.get('plan')
        if p:
            num+=1
            tm=t['decision_ms'];online+=tm
            stats['decision'].append(tm)
            stats['cost'].append(tm+t['fusion_ms'])
            if i==0:stats['first'].append(tm)
            else:stats['later'].append(tm)
            extra=p.get('extra') or {}
            if 'slots' in extra:
                stats['slots'].append(extra['slots'])
                stats['calculated'].append(p['trials'])
                stats['deferred'].append(extra['deferred'])
                assert p['trials']+extra['deferred']==extra['slots']
            for k in ['rays','cuts','beams','rounds','fine']:
                if k in extra:stats[k].append(extra[k])
            for e in t.get('execution',[]):
                prior1=e.get('stop',e['command'])
                cam+=math.dist(prior['cam']['p'],prior1['cam']['p'])
                moving+=math.dist(prior['q'],prior1['q'])
                prior=prior1
                stopped=int('stop' in e)
        stats['fusion'].append(t['fusion_ms'])
    assert abs(online-s['decision_ms']-s['fusion_ms'])<1.e-6 and abs(moving-s['q_motion'])<1.e-6
    assert abs(cam-s['cam_motion'])<1.e-6 and f==s['first_roi']
    assert stopped==int(s['status'] in ('contact','uncertified'))
    y=s['y']
    # The last unsuccessful action may end in contact before the next frame.
    end=[s['success'],stopped,y,(1-stopped)*min(1,max(0,(y+30)/340)),s['roi_after']/den,(s['roi_after']-roi)/den,online,int(f>=0),num,moving]
    assert len(curve)<=26
    out=np.array(curve+[end]*(26-len(curve)),dtype=np.float64)
    assert np.allclose(out[-1],end,atol=1.e-7,rtol=0)
    first=dict(**r,status=s['status'],initial=roi,den=den,added=s['roi_after']-roi,seen=int(f>=0),frame=f,
        first_ms=cost,first_joint=mv,first_cam=fo,terminal_ms=online,movement=moving,cam=cam,masked=mask,
        frames=s['frames'],longest_zero=pk,decisions=num,init_ms=c0,
        nohit_charge=cost if f>=0 else online,capped_frame=f if f>=0 else 26)
    return first,out
def additional(name):
    cfg,index=check_all(name)
    folder=Path('analysis')/name;temp=[];first=[];counts=collections.Counter()
    sums=collections.defaultdict(lambda:np.zeros((26,len(keys))));moms=collections.defaultdict(list)
    breakdown=[];tail=[];timings=[];err=[];n=0
    totals=collections.defaultdict(lambda:collections.defaultdict(lambda:array('d')))
    def stream():
        nonlocal n
        for r,o in observations(name,check=True):
            k=r['tag'];z=r['type'];stats=totals[k]
            x,vals=one(r,o,stats);first.append(x)
            for kind in ['all',z]:
                sums[k,kind]+=vals
                counts[k,kind]+=1
            if not o['summary']['success']:err.append(describe(r,o))
            n+=1
            if n%10000==0:print(stamp(),name,n,'trajectory prefixes',flush=True);resource()
            yield x
    save_csv(folder/'first_event.csv.gz',stream())
    assert n==sum(x['n'] for x in index)
    for (k,z),vals in sorted(sums.items()):
        N=counts[k,z]
        for j,row in enumerate(vals/N):
            temp.append(dict(run=name,tag=k,family=z,n=N,frame=j,**dict(zip(keys,row))))
    save_csv(folder/'frames.csv',temp)
    groups=collections.defaultdict(list)
    for r in first:
        for label in ['all',r['type']]:groups[r['tag'],label].append(r)
    for (k,z),v in sorted(groups.items()):
        obs=[x for x in v if x['seen']]
        out=dict(run=name,tag=k,family=z,episodes=len(v),observed=len(obs),missing=len(v)-len(obs),
                first_rate=len(obs)/len(v),added=sum(r['added'] for r in v),
                per_second=1000*sum(r['added']/r['den'] for r in v)/sum(r['terminal_ms'] for r in v),
                voxels_per_second=1000*sum(r['added'] for r in v)/sum(r['terminal_ms'] for r in v))
        for key in ['frame','first_ms','first_joint','first_cam','initial','added','terminal_ms','movement','cam',
                    'masked','frames','longest_zero','decisions','init_ms','nohit_charge','capped_frame']:
            g=obs if key=='frame' or key.startswith('first_') else v
            x=[r[key] for r in g]
            out[key]=sum(x)/len(x) if g else ''
            out[key+'_median']=statistics.median(x) if g else ''
        tail.append(out)
    save_csv(folder/'first_summary.csv',tail)
    for k,b in sorted(totals.items()):
        for fld,lst in sorted(b.items()):
            v=np.asarray(lst)
            t=dict(run=name,tag=k,field=fld,n=len(v),total=float(v.sum()),mean=v.mean(),maximum=v.max())
            t.update(dict(zip(['p05','p50','p90','p95','p99','p999'],np.percentile(v,[5,50,90,95,99,99.9]))))
            timings.append(t)
    save_csv(folder/'decision_times.csv',timings)
    save_csv(folder/'failure_modes.csv',err)
    freq=collections.Counter((r['type'],r['tag'],r['status'],r['classification']) for r in err)
    save_csv(folder/'modes_summary.csv',(dict(type=f,tag=t,status=s,classification=c,count=v) for (f,t,s,c),v in sorted(freq.items())))
    print('PASS',name,n,'terminal costs verified, episodes without new ROI',sum(not t['seen'] for t in first),'failed',len(err),flush=True)
if __name__=='__main__':
    os.chdir(root)
    for key in sys.argv[1:]:additional(key)

