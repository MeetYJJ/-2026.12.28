#!/usr/bin/python3
"""Prefix identities and choices for the order and early-release interventions."""
from scheme import *
def phase(st):
    return ((st.get('plan') or {}).get('extra') or {}).get('phase','')
def first(o,p):
    return next((j for j,z in enumerate(o['steps']) if phase(z)==p),-1)
def image(row):
    return tuple(row.get(k) for k in ('state','observation','points','new','seen','masked'))
def same(a,b,through):
    # The last state must be identical; the next command may differ.
    assert a['stream']==b['stream']
    assert min(len(z['steps']) for z in (a,b))>=through+1
    for i in range(through+1):
        x,y=a['steps'][i],b['steps'][i]
        assert image(x)==image(y),('measurement',i)
        if i<through:assert x.get('execution')==y.get('execution'),('command',i)
def exact_actions(a,b):
    assert len(a['steps'])==len(b['steps'])
    same(a,b,len(a['steps'])-1)
    assert a['steps'][-1].get('execution')==b['steps'][-1].get('execution')
    assert a['summary']['status']==b['summary']['status']
def scope(o):
    c=first(o,'commit');k=first(o,'steer')
    y=[r['plan']['extra'] for r in o['steps'] if phase(r) in ['scan','commit']]
    q=y[-1] if y else {}
    z=[r for r in o['steps'] if phase(r)=='scan']
    choices=' '.join(str(t['plan'].get('terms',{}).get('sector',-1)) for t in z)
    assert len(y)==len(z)+int(c>=0)
    if c>=0:assert c==len(z)
    release=q.get('released',False)
    if k>=0:assert k==c+(1 if release else 6)
    if release:
        assert q.get('forced') or (q['eligible'] and q['near_total']==0 and q['center_slack']>1.e-6)
        assert q['axis']==[0.,0.]
    if 'relay' in o['method']:
        model=o['method']['relay']
        cnt=0
        for i,r in enumerate(y):
            cnt+=r['near_pixels']
            assert cnt==r['near_total'] and r['eligible']==(i>0 and r['center_slack']>1.e-6 and cnt==0)
            expect=(i==4) if model['four'] else (model['auto'] and r['eligible'])
            assert bool(r.get('released'))==expect
            if r['phase']=='scan':
                assert i<8
                assert r['scheduled']==([0,2,4,6,7,5,3,1][i] if model['stagger'] else i)
    summary=o['summary']
    return dict(status=summary['status'],success=summary['success'],risk=int(summary['status'] in ['contact','uncertified']),
            scans=len(z),sectors=choices,commit=c,steer=k,budget=25-k if k>=0 else 0,
            released=int(release),near=q.get('near_total',''),slack=q.get('center_slack',''),
            positive=int(q.get('found',False)),admissible=int(q.get('eligible',False)),
            frames=summary['frames'],attempts=summary['attempts'],seen=summary['roi_after'],y=summary['y'],
            joint=summary['q_motion'],spool=summary['sum_abs_spool'])
def compare(a,b,left,right):
    x=scope(a);y=scope(b)
    info=dict(ref=left,other=right,released=x['released'],latest=x['commit'],from_steer=x['steer'],
        next_steer=y['steer'],remaining=x['budget'],kept=y['budget'],success=x['success']-y['success'],
        risk=x['risk']-y['risk'],same=0,interrupt=0,completed='',extra_scans='')
    if left.endswith('Dense'):
        last=a['steps'][-1]
        if ((last.get('plan') or {}).get('extra') or {}).get('stop')=='dense':
            assert x['status']=='stuck' and x['commit']==y['commit']
            if left=='SDense':assert phase(last)=='steer'
            stop=len(a['steps'])-1
            assert 'execution' not in last
            assert info['success']<=0 and info['risk']<=0
            same(a,b,stop);info.update(through=stop,interrupt=1)
        else:
            exact_actions(a,b);info.update(through=len(a['steps'])-1,same=1)
    elif left.startswith('S') and left!='Serial':
        assert x['commit']==y['commit'] and x['steer']==y['steer'] and x['released']==y['released']
        if x['steer']>=0:
            same(a,b,x['steer']);info.update(through=x['steer'])
        else:
            exact_actions(a,b);info.update(through=len(a['steps'])-1,same=1)
    elif (left,right) in [('Serial','D1'),('Relay','Order')]:
        if not x['released']:
            exact_actions(a,b);info.update(through=len(a['steps'])-1,same=1)
        else:
            c=x['commit'];assert 0<c<=8
            same(a,b,c)
            info.update(through=c,completed=int(y['commit']==8),
                        extra_scans=sum(int(phase(t)=='scan' and 'execution' in t and 'stop' not in t['execution'][-1]) for t in b['steps'][c:]))
            if y['commit']==8:assert info['extra_scans']==8-c
    else:raise ValueError((left,right))
    return info
def pairs(tags,ref):
    seq=[('Serial','D1'),('Relay','Order'),('Dense','R2')]
    if ref:seq+=[('S'+k,ref) for k in CHASE+['Dense']]
    return [(s,t) for s,t in seq if s in tags and t in tags]

