#!/usr/bin/python3
"""Primary and descriptive comparisons on paired within-passage changes of aperture.
One independent bootstrap block per mother, all eight treatments retained.
"""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('scripts','audit')]
from inference import *
from confirmation import signs
from scipy.stats import beta
ref='Space8'
pri=['R2','Dual','TBSc']
def gates(record,policy):
    r=[]
    last=None
    for t,z in enumerate(record['steps']):
        plan=z.get('plan')
        if not plan:continue
        a=plan['extra']
        if 'anchor' not in a:
            assert plan['status']=='no_endpoint'
            continue
        m=a['space_mm']
        kind=policy['branch'];y=z['state']['tip'][1]
        if kind=='room':mode=m>policy['threshold']
        elif kind=='inverse':mode=m<=policy['threshold']
        elif kind=='early':mode=y<140
        else:
            assert kind=='late';mode=y>=140
        assert a['far_mode']==mode
        if not mode:assert a['long_rays']==0
        r.append(dict(tick=t,y=y,early=int(y<140),space=m,far=int(mode),
                    changed=int(last is not None and last!=mode),anchor=a['anchor'],slot=a['slot'],
                    different=int(a['slot']!=-1 and a['slot']!=a['anchor']),rays=a['long_rays'],decision_ms=z['decision_ms']))
        last=mode
    return r
def phase(j):return 'wide-first' if j%2 else 'tight-first'
def account():
    cfg,index=check_all('shift')
    path=Path('analysis/shift');turns=[];trials=[]
    for row in index:
        tag=row['tag'];policy=cfg['methods'][tag]
        if policy['method']!='Space':continue
        assert digest(row['file'])==row['hash']
        for j,a in enumerate(read(row['file'])):
            common=dict(id=row['id'],idx=j,tag=tag,phase=phase(j),n=6 if j>=4 else 2,width=76 if j%4>=2 else 68,
                        success=a['summary']['success'],status=a['summary']['status'])
            events=gates(a,policy)
            turns.extend([dict(common,**evt) for evt in events])
            u=dict(common,frames=a['summary']['frames'],eligible=len(events),switched=int(any(z['changed'] for z in events)))
            for k in ('far','changed','different','rays'):u[k]=sum(z[k] for z in events)
            for k,t in [('early',1),('late',0)]:
                items=[r for r in events if r['early']==t]
                u[k]=len(items);u[k+'_far']=sum(r['far'] for r in items)
            trials.append(u)
    assert len(trials)==6*2560
    save_csv(path/'gates.csv.gz',turns);save_csv(path/'switches.csv.gz',trials)
    table=[]
    for tag in sorted(set(x['tag'] for x in trials)):
        for p in ['all',phase(0),phase(1)]:
            for n in [0,2,6]:
                v=[r for r in trials if r['tag']==tag and p in ('all',r['phase']) and n in (0,r['n'])]
                total={k:sum(z[k] for z in v) for k in
                       'eligible switched far changed different rays success early late early_far late_far'.split()}
                table.append(dict(tag=tag,phase=p,count=n if n else 'all',n=len(v),**total))
    save_csv(path/'gate_totals.csv',table)
    print('PASS',stamp(),'measured conditions',len(trials),'episodes',len(turns),'decisions',flush=True)
def paired():
    p=Paired(['shift'])
    flat=np.ones(p.N,dtype=bool)
    samples=np.asarray([r[3] for r in p.keys])
    sizes,ids,blocks=p.cluster(flat)
    assert p.N==2560 and sizes==(320,) and blocks.shape==(320,8)
    assert np.array_equal(np.tile(np.arange(8),(320,1)),samples[blocks])
    dest=Path('analysis/results/shift')
    p.details(dest)
    effects=list(p.effects(ref,flat,family='all'))
    x=p.val('success')[:,blocks].sum(axis=2).T
    diffs=np.stack([x[:,p.tags.index(ref)]-x[:,p.tags.index(c)] for c in pri],axis=1)
    ordered=dict(zip(pri,permutations(diffs)))
    exact={c:a/b for c,(a,b) in ((c,signs(list(map(int,z)))) for c,z in zip(pri,diffs.T))}
    adj=holm(ordered);check=holm(exact)
    for r in effects:
        k=r['other'];n=r['risk_plusgroups']
        r['risk_any_U95']=float(beta.ppf(.95,n+1,320-n)) if n<320 else 1.
        r['p_exact']=r['p_exact_holm']=''
        if k in pri:
            r['p_sign']=ordered[k];r['p_holm']=adj[k];r['p_exact']=exact[k];r['p_exact_holm']=check[k]
            r['confirmatory']=1
            r['passes']=int((r['success_plus']-r['success_minus'])*100>=3*p.N and
                         r['success_lo']>0 and adj[k]<.05 and r['risk_upper95']<=.01+1.e-12)
            print('primary',k,'diff',r['success_d'],'risk upper',r['risk_upper95'],'p',adj[k],'pass',r['passes'],flush=True)
    save_csv(dest/'effects.csv',effects)
    save_csv(dest/'paired.csv.gz',(dict(r,phase=phase(r['idx'])) for r in p.traces(ref)))
    cells=[];extra=[]
    for j in [0,1]:
        masks=[('all',samples%2==j)]+[(str(i),samples==i) for i in range(j,8,2)]
        for name,z in masks:
            cells.extend(p.summary(z,phase=phase(j),idx=name))
            extra.extend(p.effects(ref,z,phase=phase(j),idx=name))
    save_csv(dest/'by_phase.csv',cells);save_csv(dest/'by_phase_effects.csv',extra)
    dump(dest/'trace.json',dict(batches={'shift':checked('shift')},n=p.N,groups=320,methods=p.tags,ref=ref,
         B=B,P=P,boot=BOOT,sign=SIGN,primary=pri))
if __name__=='__main__':
    os.chdir(root);paired();account()

