#!/usr/bin/python3
from driver import *
import numpy as np
from scipy.stats import rankdata
outdir=Path('analysis/pose_frames')
def distinct(v):
    if not v:return 0
    p=np.array([k['end']['cam']['p'] for k in v])
    f=np.array([k['end']['cam']['f'] for k in v])
    u=np.array([k['end']['cam']['up'] for k in v])
    # Frobenius inner product equals trace(R_i^T R_j).
    R=np.column_stack([np.cross(f,u),f,u])
    dif=p[:,None,:]-p[None,:,:]
    conflict=(np.einsum('ijk,ijk->ij',dif,dif)<=9)&(R@R.T>=1+2*math.cos(math.radians(2.5)))
    taken=np.zeros(len(p),dtype=bool)
    for i,a in enumerate(conflict):
        if not (taken&a).any():taken[i]=True
    return int(taken.sum())
def rho(v):
    if len(v)<5:return ''
    x=[k['score'] for k in v];y=[k['check']['gain'] for k in v]
    if len(set(x))==1 or len(set(y))==1:return ''
    return np.corrcoef(rankdata(x),rankdata(y))[0,1]
def summarize_check(j):
    return dict(path=int(j.get('path',False)),risk=j.get('risk',0),arrived=int(j.get('status')=='arrived'),
                new=j.get('new',0),gain=j.get('gain',0),useful=j.get('valid',0),dy=j.get('dy',0),
                sees=j.get('visible',0))
def details(o):
    d=o['plan'];v=o.get('options',[]);i=d['chosen'];u=o.get('trials',[])
    j=v[i] if i>=0 else {};c=j.get('check',{})
    z=[t for t in v if t['check']['status']=='arrived']
    def cnt(what):return sum(x['check'][what] for x in v)
    def is_near(t,mm=20,angle=15):
        return t.get('err_mm',1e6)<=mm+1e-8 and t.get('err_full',1e6)<=angle+1e-8
    def impossible(t,mm=2,angle=2):
        return t.get('stretch',0)>mm+236*math.sin(math.radians(angle/2))
    s=next((t for t in u if i>=0 and t['accepted']==i),{})
    info=summarize_check(c)
    info.update(attempts=o['attempts'],slots=d['extra'].get('slots',o['attempts']) if d['extra'] else o['attempts'],
                legal=o['valid'],solved=o['solved'],iterations=o['iterations'],status=c.get('status',d['status']),
                n_duplicates=d['reasons']['duplicate'],n_end_map=d['reasons']['known_end'],n_change=d['reasons']['joint_step'],
                n_angle=d['reasons']['bend'],n_cable=sum(d['reasons'][k] for k in ('spool','spool_step','cable_path','guide')),
                deferred=(d['extra'] or {}).get('deferred',0),
                distinct_pose=distinct(v),n_path=cnt('path'),n_risk=cnt('risk'),n_arrived=len(z),n_useful=cnt('valid'),
                n_exact=sum(t['accepted']>=0 and is_near(t,2,2) for t in u),
                n_relax=sum(t['accepted']>=0 and is_near(t) for t in u),
                has_relax=int(any(t['accepted']>=0 and is_near(t) for t in u)),
                all_exact_blocked=int(bool(u) and all(impossible(t) for t in u)),
                all_relax_blocked=int(bool(u) and all(impossible(t,20,15) for t in u)),
                n_reference=len(o.get('references',[])),
                n_trials_blocked=sum(impossible(t) for t in u),
                had_useful=int(cnt('valid')>0),
                best_gain=max((t['check']['gain'] for t in v),default=0),first=d['first'],choice=i,
                rank=d.get('rank',-1),selected_trial=j.get('order',-1),sel_ref=j.get('ref',-1),
                sel_exact=int(is_near(s,2,2)),sel_relax=int(is_near(s)),err_mm=s.get('err_mm',''),
                err_axis=s.get('err_axis',''),err_so3=s.get('err_full',''),linear_error=s.get('linear_error',''),
                reference_changed=int(bool(s) and s.get('ref',-1)>0),
                rho=rho(v),rho_arrived=rho(z),ms=o['ms'],prep=o['prepare'],q_norm=0,
                moved=0,ds=j.get('ds',0),score=j.get('score',''))
    info['regret']=info['best_gain']-info['gain']
    return info
def vs(a,b,ref,other,name):
    return dict(contrast=name,changed=int(a['choice']!=b['choice']),
                changed_trial=int(a['selected_trial']!=b['selected_trial']),
                changed_ref=int(a['sel_ref']!=b['sel_ref']),
                delta_gain=a['gain']-b['gain'],delta_useful=a['useful']-b['useful'],
                delta_joint=a['q_norm']-b['q_norm'],gain_more=int(a['gain']>b['gain']),
                gain_less=int(a['gain']<b['gain']),delta_risk=a['risk']-b['risk'],
                delta_ms=a['ms']-b['ms'],reference=ref,other=other)
def flatten(r):
    assert digest(r['file'])==r['hash'] and r==read(Path(r['file']).with_suffix('.ok'))
    raw=read(r['file']);x=raw['output'];kind=r['mode']
    meta=dict(family=r['id'].split('_')[0],id=r['id'],slot=r['slot'],tick=r['tick'],source=r['source'],
              source_end=raw['source_end'],key=r['key'],file=r['file'],sha=r['hash'],seen=x['seen'],
              sigma_min=x['sigma'][-1],rankJ=sum(s>1e-6 for s in x['sigma']),bend=x['state']['max_deg'])
    rows=[];comparisons=[]
    if kind=='timed':
        for k,v in x['methods'].items():
            for a in v['timed']:
                rows.append(dict(**meta,tag=k,budget=a['budget'],trials=a['trials'],completed=a['finished_ms'],
                        paths=a['path_calls'],limit=int(v['cap']),chosen=a['chosen'],legal=a['legal'],
                        solved=a['solved'],**summarize_check(a.get('check',{}))))
    else:
        data={}
        for k,v in x['methods'].items():
            d=details(v)
            if d['choice']>=0:
                end=v['options'][d['choice']]['end']
                d['q_norm']=np.linalg.norm(np.subtract(end['q'],x['state']['q']))
                d['moved']=np.linalg.norm(np.subtract(end['cam']['p'],x['state']['cam']['p']))
            t=dict(**meta,tag=k,**d);rows.append(t);data[k]=t
        assert [t['end'] for t in x['methods']['P0'].get('options',[])]==[t['end'] for t in x['methods']['noFK'].get('options',[])]
        for ref,other in [('P0',k) for k in ('noFK','noF','noQ','noGuide','noNoise','randomDir','B','A','AR','ARflex')]+[('R2','P0'),('R4','R2')]:
            comparisons.append(dict(**meta,**vs(data[ref],data[other],ref,other,ref+'-'+other)))
    return rows,comparisons
def collect(rows,group,fields):
    x=collections.defaultdict(list)
    for row in rows:
        for key in ('all',row['slot']):x[(key,)+tuple(row[k] for k in group)].append(row)
    out=[]
    for key,q in sorted(x.items()):
        item=dict(zip(['slot']+group,key));item['n']=len(q)
        for k in fields:
            values=[v[k] for v in q if v[k]!='']
            item[k]=float(np.mean(values)) if values else ''
            if k in ('err_mm','linear_error','err_axis','err_so3','rho','rho_arrived','ms'):
                item[k+'_n']=len(values)
                item[k+'_median']=float(np.median(values)) if values else ''
                item[k+'_p95']=float(np.percentile(values,95)) if values else ''
        out.append(item)
    return out
def analyse(entries,procs=2):
    c=[];t=[];paired=[]
    with cf.ProcessPoolExecutor(max_workers=procs) as pool:
        for r,(v,m) in zip(entries,pool.map(flatten,entries,chunksize=3)):
            if r['mode']=='timed':t.extend(v)
            else:c.extend(v);paired.extend(m)
    assert len(c)*3==len(t)
    save_csv(outdir/'count.csv.gz',c);save_csv(outdir/'timed.csv.gz',t)
    save_csv(outdir/'paired.csv.gz',paired)
    cfields=[k for k in list(c[0])[list(c[0]).index('path'):] if k not in ('status','choice','first','selected_trial','sel_ref','score','rank')]
    save_csv(outdir/'count_summary.csv',collect(c,['tag'],cfields))
    save_csv(outdir/'time_summary.csv',collect(t,['tag','budget'],[k for k in list(t[0])[list(t[0]).index('trials'):] if k!='chosen']))
    save_csv(outdir/'paired_summary.csv',collect(paired,['contrast'],list(paired[0])[list(paired[0]).index('changed'):-2]))
    status=collections.Counter((r['tag'],r['status']) for r in c)
    save_csv(outdir/'failure.csv',[dict(tag=k[0],status=k[1],n=v) for k,v in sorted(status.items())])
    print('PASS',len(c),'counterfactual groups',len(t),'timed decisions',sum(q['legal'] for q in c),'evaluated options')
if __name__=='__main__':
    os.chdir(root);checklock()
    entries=read(dir0/'index.json')
    assert len(entries)==1024
    analyse(entries)

