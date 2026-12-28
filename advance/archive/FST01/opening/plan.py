#!/usr/bin/python3
"""Opening-frame diagnostic. Data beyond the first image cannot choose the trial."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/d) for d in ('curve','scripts','audit')]
from base import *
from paired_build import without_time
from inference import Paired,checked
from replays import subset
import prove_arcs,check_guard
release='FST01'
groups={'rigid':('opening','confirm','R2','test'),'arc':('curve_first','curve_test','FixedR2','curve_test')}
def config(kind):
    name,ref,tag,ss=groups[kind]
    r=cfg('confirm')
    assert r['R2']==dict(r['H0'],method='R2')
    d=task(dict(method='Swap',r2=r['R2'],h0=r['H0'],swap=True),fitting() if kind=='arc' else None)
    if kind=='arc':assert task(r['R2'],fitting())==read('look/validation.json')['FixedR2']
    return experiment({'Swap':d},vers=release,split=ss,program='opening/'+kind)
def same(a,b):
    assert a['stream']==b['stream']
    for k in ['frames','actions','looks','status','y','max_deg','max_spool','roi_after','success','min_sample']:
        assert a['summary'][k]==b['summary'][k],(k,a['summary'][k],b['summary'][k])
    for t,u in zip(a['steps'],b['steps']):
        for k in ['observation','state','execution','new','seen','points']:
            assert without_time(t.get(k))==without_time(u.get(k))
def rank_test(x):
    p=x['steps'][0]['plan']
    a=p['extra'].get('before',[])
    cand=p.get('candidates') or []
    legal=[i for i in cand if 'score' in i]
    preferred=sorted(legal,key=lambda z:(-z['score'],z['order']))
    assert [x['order'] for x in a]==[z['order'] for z in preferred[:2]]
    assert [x['score'] for x in a]==[z['score'] for z in preferred[:2]]
    for k,t in enumerate(preferred):assert t['rank']==(1-k if k<2 and len(a)>1 else k)
    if p['chosen']>=0:assert p['extra']['slot']==cand[p['chosen']]['order']
def smoke():
    verify_lock('opening-plan')
    for kind,old in [('rigid','val'),('arc','curve_dev')]:
        conf=config(kind);base=read('data/'+old+'/run.json')
        cert=read('data/'+old+'/index.json')
        pool=[x for x in cert if x['tag']=='R2']
        n=cnt=0
        with Pipe(conf['program']) as sim:
            for x in (pool[0],pool[-1]):
                assert digest(x['file'])==x['hash']
                a=read(x['file'])
                f=family(x['set'],x['id'])
                for i,w in enumerate(f['scenes']):
                    job=task_request(conf,'Swap',x['set'],x,i,w)
                    v=sim(dict(job,policy=dict(job['policy'],swap=False)))
                    validate(v);same(a[i],v);n+=1
                    s=sim(dict(job,full=True))
                    validate(s);rank_test(s);cnt+=1
                    # The full trace also contains all disk frames, unlike the compact control.
                    subset(v['steps'][0]['state'],s['steps'][0]['state'])
                    assert s['steps'][0]['observation']==v['steps'][0]['observation']
            w=family('control','sealed_690002')['scenes'][0]
            j=task_request(conf,'Swap','control',dict(id='sealed_690002'),0,w)
            a=sim(dict(j,full=True,one=True))
            j['scene']['geom']=j['scene']['geom']+[dict(c=[11,300,0],h=[11,5,32],r=[[1,0,0],[0,1,0],[0,0,1]],tag='unseen',radius=0)]
            b=sim(dict(j,full=True,one=True))
            assert a['steps'][0]['range']==b['steps'][0]['range'] and a['steps'][0]['seen']==0
            assert without_time(a['steps'][0]['plan'])==without_time(b['steps'][0]['plan'])
        print('PASS',stamp(),kind,n,'controls',cnt,'rankings and hidden intervention',flush=True)
def freeze():
    verify_lock('opening-plan')
    assert 'rankings and hidden intervention' in Path('logs/opening-test.txt').read_text().splitlines()[-1]
    for kind,(name,*_) in groups.items():fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:config(kind)}))+b'\n')
    files=['opening/'+k for k in 'rigid arc first.cpp Makefile plan.py'.split()]
    files+=['scripts/'+k+'.py' for k in 'common batch freeze metrics design inference formal paired_build replays'.split()]
    files+='config/arm.json config/opening.json config/curve_first.json config/confirm.json look/validation.json baseline/config/p0.json baseline/config/comparison.json audit/check_guard.py audit/guard audit/prove_arcs.py audit/arc_guard curve/base.py manifests/opening-plan.lock archive/F01/code.lock archive/CUR01/code.lock'.split()
    snapshot(release,files)
    locks('opening',files+['archive/'+release+'/code.lock'])
def stage(kind,workers):
    verify_lock('opening')
    name,ref,tag,ss=groups[kind]
    if kind=='arc':
        verify_lock('curve-held')
        assert read('analysis/results/curve_test/trace.json')['batches'][ref]==checked(ref)
    else:verify_lock('selection')
    spec=config(kind)
    assert spec==cfg0(name)
    if not Path('analysis',name,'summary.lock.json').exists():
        run(name,spec,workers)
        process(name,workers)
    checked(name)
def cfg0(name):return read('config/'+name+'.json')['batches'][name]
def act(info):
    return info['steps'][0]['plan']
def outcome(s):return int(s['status'] in ('uncertified','contact'))
def diagnose(kind):
    verify_lock('opening')
    name,ref,tag,ss=groups[kind]
    _,idx=check_all(name);_,orig=check_all(ref)
    orig={(x['id'],x['tag']):x for x in orig}
    assert all(digest(z['file'])==z['hash'] for z in idx)
    prior={(r['id'],int(r['idx'])):r for r in get_csv('analysis/redirect/states.csv') if int(r['tick'])==0} if kind=='rigid' else {}
    cases=[];checks=0
    for z in idx:
        ident=z['id'];r0=orig[ident,tag]
        assert r0['hash']==digest(r0['file'])
        old=read(r0['file']);cur=read(z['file'])
        assert len(old)==len(cur)==z['n']
        for i,(x,y) in enumerate(zip(old,cur)):
            assert x['stream']==y['stream']
            for col in ['observation','state','seen','new','points']:assert x['steps'][0][col]==y['steps'][0][col]
            p=act(y);a=act(x);top=p['extra'].get('before',[])
            start=a['extra'].get('slot',-1);end=p['extra'].get('slot',-1)
            if start==end:same(x,y)
            if p['chosen']>=0 and p['rank']==0:assert top[min(1,len(top)-1)]['order']==end
            if a['chosen']>=0 and a['rank']==0:assert top[0]['order']==start
            if (ident,i) in prior:
                u=prior[ident,i];assert digest(u['file'])==u['sha']
                if start!=end and p['rank']==0:
                    v=next(b for b in read(u['file'])['items'] if b['choice']['order']==end)
                    same(dict(stream=y['stream'],steps=v['steps'],summary=v['summary']),y)
                    checks+=1
            diff=top[0]['score']-top[1]['score'] if len(top)>1 else -1.
            stratum='short' if diff<0 else 'same' if diff==0 else 'small' if diff<=.1 else 'large'
            A=x['summary'];B=y['summary']
            cases.append(dict(id=ident,idx=i,tag=tag,original=start,alternative=end,switched=int(start!=end),
                      margin=diff,stratum=stratum,first=top[0]['order'] if top else -1,second=top[1]['order'] if len(top)>1 else -1,
                      fallback=int(p.get('rank',-1)>0),s_a=A['success'],s_b=B['success'],r_a=outcome(A),r_b=outcome(B),
                      a=A['status'],b=B['status'],a_hash=r0['hash'],b_hash=z['hash']))
    target=Path('analysis',name)
    save_csv(target/'cases.csv',cases)
    stats=[]
    for g in ['all','same','small','large','short']:
        t=[a for a in cases if g in ('all',a['stratum'])]
        stats.append(dict(group=g,n=len(t),mothers=len({x['id'] for x in t}),
                switched=sum(c['switched'] for c in t),fallback=sum(c['fallback'] for c in t),
                only_a=sum(c['s_a']>c['s_b'] for c in t),only_b=sum(c['s_a']<c['s_b'] for c in t),
                **{k:sum(x[k] for x in t) for k in ('s_a','s_b','r_a','r_b')}))
    save_csv(target/'strata.csv',stats)
    order=[tag,'Swap'];p=Paired([ref,name]);p.x=p.x[[p.tags.index(t) for t in order]]
    p.tags=order;p.prefix={k:p.prefix[k] for k in order}
    dest=Path('analysis/results',name);p.infer(dest,tag)
    assert len(cases)==p.N
    results=next(get_csv(dest/'effects.csv'))
    assert int(results['success_plus'])==stats[0]['only_a'] and int(results['success_minus'])==stats[0]['only_b']
    print('PASS',stamp(),kind,checks,'matches in failure set',stats,flush=True)
def guard(kind):
    name=groups[kind][0]
    if kind=='arc':prove_arcs.verify_arcs(name)
    else:
        def rigid(k,labels):
            spec,_=check_all(k)
            assert k=='opening' and spec['program']=='opening/rigid' and not cfg0(k)['methods']['Swap'].get('options')
            return spec,['Swap']
        check_guard.selected=rigid
        check_guard.validate_run(name,'all')
if __name__=='__main__':
    os.chdir(root)
    op=sys.argv[1]
    if op=='freeze':freeze()
    elif op=='smoke':smoke()
    elif op=='run':stage(sys.argv[2],int(sys.argv[3]))
    elif op=='stats':diagnose(sys.argv[2])
    elif op=='guard':guard(sys.argv[2])
    else:raise ValueError(op)
