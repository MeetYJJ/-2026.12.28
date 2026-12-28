#!/usr/bin/python3
"""Audit both directions of the policy switch before tabulating any outcome."""
from proof import inspect_trial
from compare import *
import collections
def per_group(sim,k,ident,raw,source,first_of_type):
    name=NAMES[k];g=family(name,ident);f=g['type']
    tag=choices()['choice'] if k!='val' else None
    ref=['Serial','Relay'] if k in ('val','test') else [tag]
    checks=pairs(raw,tag)
    branch=[];proof=[];prefix=[]
    for i,w in enumerate(g['scenes']):
        z={t:v[i] for t,v in raw.items()}
        r=dict(id=ident,idx=i,family=f,n=w['n'],width=w['width'],entry=w.get('entrance',''),kind=w.get('kind','passage'))
        x={t:scope(a) for t,a in z.items()}
        if f.startswith('pair') and i>=4 or k=='pin' and i==1:
            a=i-4 if k!='pin' else 0
            for t in z:
                assert image(raw[t][a]['steps'][0])==image(z[t]['steps'][0])
        for t,b in x.items():
            if t.startswith('S') and t!='Serial':
                assert b['released']==x[tag]['released']
            branch.append(dict(**r,tag=t,**b,file=source[t]['file'],sha=source[t]['hash']))
        # A common prefix carries exactly the same optical evidence.
        for t in ref:
            if x[t]['released']:
                c=x[t]['commit'];key=z[t]['steps'][c]['plan']['extra']
                for q in ([p for p in z if p.startswith('S') and p!='Serial'] if t==tag else []):
                    assert key==z[q]['steps'][c]['plan']['extra']
                extra=bool(first_of_type and i in [0,1,4])
                evidence=inspect_trial(sim,w,z[t],True,extra)
                proof.append(dict(**r,tag=t,tick=c,independent=int(extra),**evidence))
        for a,b in checks:
            row=compare(z[a],z[b],a,b)
            prefix.append(dict(**r,**row))
    return branch,prefix,proof
def summarize(base,ref,groups):
    result=[]
    for name,rs in sorted(groups.items()):
        typ,key,label=name
        def m(v):
            y=[float(t[v]) for t in rs if t[v]!='']
            return sum(y)/len(y) if y else ''
        def add(v):return sum(int(t[v]) for t in rs)
        result.append(dict(family=typ,tag=key,entry=label,n=len(rs),issued=sum(t['commit']>=0 for t in rs),
            admissible=add('admissible'),released=add('released'),scans=m('scans'),steers=sum(t['steer']>=0 for t in rs),
            early=sum(t['released'] and 0<t['steer']<14 for t in rs),budget=m('budget'),
            success=add('success'),risk=add('risk'),extra_success=sum(t['success'] for t in rs if t['released']),
            extra_risk=sum(t['risk'] for t in rs if t['released']),q=m('joint'),spool=m('spool')))
    save_csv(base/'switch.csv',result)
def organize(k):
    name=NAMES[k]
    cfg0,items=check_all(name);spec=setup(k)
    for key in spec:assert cfg0[key]==spec[key],(name,key)
    assert checked(name)['n']==sum(x['n'] for x in items)
    base=Path('analysis',name);cache=Path('review/relay_evidence',name)
    packets=collections.defaultdict(dict)
    for x in items:packets[x['id']][x['tag']]=x
    done=set();actions=[];prefix=[];proofs=[];last=0.
    code=[digest(f) for f in ('relay/evidence.py','relay/inspect','relay/proof.py','relay/compare.py','relay/scheme.py','audit/depth.py')]
    with Pipe('relay/inspect') as sim:
        for j,(ident,r) in enumerate(sorted(packets.items())):
            f=ident.split('_')[0]
            assert set(r)==set(cfg0['methods'])
            for q in r.values():assert digest(q['file'])==q['hash']
            file=cache/(ident+'.json.gz')
            digest0=sha(encode([code,r,digest(fpath(name,ident)),f not in done]))
            if file.exists():
                saved=read(file)
                assert saved['source']==digest0 and saved['hash']==sha(encode(saved['body'])),file
                a,b,c=saved['body']
            else:
                raw={t:read(u['file']) for t,u in r.items()}
                a,b,c=per_group(sim,k,ident,raw,r,f not in done)
                dump(file,dict(source=digest0,body=[a,b,c],hash=sha(encode([a,b,c]))))
            done.add(f);actions.extend(a);prefix.extend(b);proofs.extend(c)
            if time.monotonic()-last>60:
                print(stamp(),name,'aligned',j+1,'of',len(packets),len(proofs),'releases',flush=True);last=time.monotonic()
    assert len(actions)==checked(name)['n']
    assert len(proofs)==sum(t['released'] for t in actions if t['tag'] in ('Relay','Serial'))
    def emit(key,rows):
        seq=[{k:v[k] for k in sorted(v)} for v in rows]
        save_csv(base/key,seq)
    emit('actions.csv.gz',actions);emit('matched.csv.gz',prefix)
    if proofs:emit('centered.csv.gz',proofs)
    else:atomic(base/'centered.csv.gz',gzip.compress(b'id,idx,tag,tick\n',mtime=0))
    groups=collections.defaultdict(list);ref=choices()['choice'] if k!='val' else None
    for t in actions:
        gate={'joint':'near','far':'absent','pin':'pin'}.get(t['kind'],'passage')
        for g,h in [('all','all'),('all',gate),(t['family'],gate)]:
            groups[g,t['tag'],h].append(t)
    summarize(base,ref,groups)
    q=collections.defaultdict(list);eff=[]
    for r in prefix:q[r['ref'],r['other']].append(r)
    for (u,v),a in sorted(q.items()):
        eff.append(dict(ref=u,other=v,n=len(a),same=sum(t['same'] for t in a),
            earlier=sum(t['interrupt'] for t in a),released=sum(t['released'] for t in a),
            continued=sum(t['extra_scans']!='' and t['extra_scans']>0 for t in a),
            finished=sum(t['completed']==1 for t in a),extra=sum(t['extra_scans'] or 0 for t in a),
            plus=sum(t['success']==1 for t in a),minus=sum(t['success']==-1 for t in a),
            more=sum(t['risk']==1 for t in a),saved=sum(t['risk']==-1 for t in a)))
    save_csv(base/'contrasts.csv',eff)
    print('PASS',stamp(),name,len(actions),'records',len(prefix),'prefixes',len(proofs),'center certificates',
        sum(t['cells'] for t in proofs),'support tests',max((t['error'] for t in proofs),default=0.),'max error',flush=True)

