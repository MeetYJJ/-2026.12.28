#!/usr/bin/python3
"""Additional stop vs reference commands. Repeat once on an independent held-out set."""
from worlds import *
from paired_build import without_time
from consume import install
from inference import checked
import numpy as np
def compare(a,b):
    validate(a);validate(b)
    a=without_time(a);b=without_time(b)
    assert b['method'].pop('consistency')
    assert a['method']==b['method'] and a['stream']==b['stream']
    sa=a['summary'];sb=b['summary']
    A=a['steps'];B=b['steps'];flag={}
    for i,t in enumerate(B):
        p=t.get('plan',{}).get('extra') or {}
        if not 'consistency' in p:continue
        assert not flag and p['gate_ok'] and i==8
        flag=p.pop('consistency')
        assert flag['former']==A[i]['plan']['chosen']
    if flag.get('stopped'):
        assert i==len(B)-1==8 and A[:i]==B[:i]
        assert flag['former']>=0 and flag['surface']>0
        assert B[i]['plan']['extra'].pop('stop')=='convexity_contradiction'
        prior=copy.deepcopy(A[i]);q=prior['plan']
        assert 'execution' in prior and 'execution' not in B[i]
        for key in ('execution','dy'):prior.pop(key)
        for key in ('rank','score','u','ds','origin','bridges','ref','terms','straight_failed'):q.pop(key)
        q.update(chosen=-1,status='stuck')
        assert prior==B[i]
        assert sb['feed']==0 and sb['actions']==8 and sb['status']=='stuck'
    else:assert a==b
    def risk(s):return int(s['status'] in ('uncertified','contact'))
    q=next((t['plan']['extra'] for t in A if 'gate_ok' in (t.get('plan',{}).get('extra') or {})),{})
    ok=int(q.get('gate_ok',False));assert ok==int(bool(flag))
    x=int(flag.get('stopped',False));disk=int(flag.get('disk',0)>0)
    assert flag.get('surface',0)>=flag.get('disk',0)
    return dict(positive=ok,disk=disk,surface=int(flag.get('surface',0)>0),stops=x,
            disk_stops=disk*int(flag.get('former',-1)>=0),hits=flag.get('hits',''),
            witnesses=flag.get('surface',''),margin=flag.get('margin',''),
            slab=flag.get('slab',''),frame=flag.get('frame',''),pixel=flag.get('pixel',''),
            status=sa['status'],outcome=sb['status'],same=int(not x),success=sa['success'],
            lost=sa['success']-sb['success'],arrive=sb['success'],risk=risk(sa),avoided=risk(sa)-risk(sb),
            leftover=risk(sb),avoid_disk=disk*risk(sa),lost_disk=disk*sa['success'],
            q_prior=sa['q_motion'],q_post=sb['q_motion'])
def emit(records,name):
    out=Path('analysis')/name
    save_csv(out/'contradictions.csv.gz',records)
    rows=[]
    for part in ('convex','open','closed','pin'):
        a=[r for r in records if r['kind']==part]
        sums='positive disk surface stops disk_stops same success lost arrive risk avoided leftover avoid_disk lost_disk'.split()
        if part!='pin':assert not any(r['surface'] for r in a)
        t=dict(kind=part,n=len(a),**{k:sum(r[k] for r in a) for k in sums})
        print(stamp(),name,t,flush=True)
        rows.append(t)
    save_csv(out/'summary_veto.csv',rows)
def example(program):
    verify_lock('hull-veto-plan')
    n='curve_hull_recheck'
    cfg,items=check_all(n)
    rows=[]
    with Pipe(program) as sim:
        for item in items:
            if item['tag']!='Hull':continue
            assert item['hash']==digest(item['file'])
            v=read(item['file']);w=family(item['set'],item['id'])['scenes']
            for i,o in enumerate(v):
                request=task_request(cfg,'Hull',n,item,i,w[i])
                request['policy']['consistency']=True
                filt=sim(request)
                result=compare(o,filt)
                if item['id']=='hull_982042' and i==8:
                    print('HIDDEN PIN',result,flush=True)
                    dump('analysis/veto_pilot/pin.json.gz',filt)
                rows.append(dict(id=item['id'],idx=i,kind=w[i]['kind'],**result))
    emit(rows,'veto_pilot')
    print('PASS',stamp(),program,len(rows),'prefix checks with the original HG01 pilot',flush=True)
def compute(tag):
    baseline='curve_hull_test';name='curve_hull_veto'
    pre,base=check_all(baseline)
    cfg,run=check_all(name)
    assert pre['set']==cfg['set']==baseline
    assert cfg['methods']=={tag:pre['methods'][tag],'Veto':dict(pre['methods'][tag],consistency=True)}
    group={(t['id'],t['tag']):t for t in run}
    rows=[]
    def raw(item):
        assert digest(item['file'])==item['hash']
        return read(item['file'])
    for item in base:
        if item['tag']!=tag:continue
        ident=item['id']
        a,b=raw(group.pop((ident,tag))),raw(group.pop((ident,'Veto')))
        assert without_time(raw(item))==without_time(a)
        scene=family(baseline,ident)['scenes']
        assert len(a)==len(b)==len(scene)==9
        for i,(src,tgt,w) in enumerate(zip(a,b,scene)):
            rows.append(dict(id=ident,idx=i,kind=w['kind'],**compare(src,tgt)))
    assert len(group)==0 and len(rows)==2880 and checked(name)['n']==5760
    emit(rows,name)
    print('PASS',stamp(),name,len(rows),'paired trajectories vs independent locked originals and identical prefixes',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='pilot':example(sys.argv[2] if len(sys.argv)>2 else 'hull/mock')
    else:compute(sys.argv[1])

