#!/usr/bin/python3
"""Post-hoc search for trajectories that diverge, then meet at the same state.
Only compare with the actual failed path, at equal frame and geometry."""
from intervene import *
out_folder=where/'matches'
def diff(a,b):
    u,v=a['state'],b['state']
    return abs(u['feed']-v['feed']),max(abs(i-j) for i,j in zip(u['q'],v['q']))
def same(a,b):
    ds,dq=diff(a,b)
    return ds<=1.e-7 and dq<=1.e-8
def command(u):
    v=u['plan']
    return (v['extra'].get('slot',-1),v['status'],v.get('bridges',-1))
def find():
    verified()
    group=[];counts=[];seen=0
    for v in read(loc/'index.json'):
        f=Path(v['file']);assert digest(f)==v['sha']
        t=v['tick'];k=v['key'];part=read(f)
        assert digest(part['origin'])==part['origin_sha']
        base=read(part['origin'])[v['idx']]
        a=base['steps']
        s=dict(key=k,t=t,other=0,leave=0,rejoin=0,recover=0)
        for r in part['items']:
            if r['outcome']['selected']:continue
            s['other']+=1
            b=r['steps']
            assert same(a[t],b[0])
            if t+1>=len(a) or len(b)<2 or same(a[t+1],b[1]):continue
            s['leave']+=1
            for j in range(2,min(len(b),len(a)-t)):
                x,y=a[t+j],b[j]
                if 'plan' not in x or 'plan' not in y or not same(x,y):continue
                ds,dq=diff(x,y)
                s['rejoin']+=1;s['recover']+=r['outcome']['success']
                ea,eb=command(x),command(y)
                group.append(dict(key=k,t=t,order=r['choice']['order'],rank=r['choice']['rank']+1,
                    dof=r['choice']['ds'],join=t+j,lag=j,dq=dq,ds=ds,ok=r['outcome']['success'],
                    original=v['status'],status=r['summary']['status'],slot0=ea[0],slot1=eb[0],
                    via0=ea[2],via1=eb[2],disagree=int(ea!=eb),obs_same=int(x['observation']==y['observation']),
                    seen0=x['seen'],seen1=y['seen'],points0=x['points'],points1=y['points'],source=v['sha']))
                break
        counts.append(s);seen+=v['n']
        if len(counts)%200==0:print(stamp(),len(counts),seen,len(group),flush=True)
    assert seen==42384 and len(counts)==735 and sum(v['other'] for v in counts)==41665
    assert any(v['key']=='duct_520071_12' and v['t']==10 and v['order']==111 and v['join']==12 for v in group)
    save_csv(out_folder/'all.csv',group);save_csv(out_folder/'states.csv',counts)
    totals=[]
    for k in sorted({v['key'] for v in counts}):
        a=[x for x in counts if x['key']==k];b=[x for x in group if x['key']==k]
        totals.append(dict(key=k,**{z:sum(x[z] for x in a) for z in ('other','leave','rejoin','recover')},
                       disagreement=sum(x['disagree'] for x in b),both=sum(x['disagree'] and x['ok'] for x in b)))
    save_csv(out_folder/'cases.csv',totals)
    print('PASS',stamp(),{k:(sum(v[k] for v in totals),sum(v[k]>0 for v in totals)) for k in totals[0] if k!='key'})
if __name__=='__main__':os.chdir(root);find()
