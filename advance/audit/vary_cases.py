#!/usr/bin/python3
"""Command-level paired sensitivity. Uses only completed immutable episodes."""
import sys,itertools,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import numpy as np
NAME='variation'
D=Path('analysis')/NAME
def move_key(step):
    return [[x['command']['feed'],x['command']['q']] for x in step.get('execution',[])]
def descriptor(x):
    s=x['summary'];st=s['status'];seen=x['steps']
    return dict(status=st,ok=int(st=='success'),risk=int(st in ['contact','uncertified']),
        initial=s['roi_init']/s['roi_total'],fraction=s['roi_after']/s['roi_total'],frames=len(seen),
        sweep=int(any(len(f.get('execution',[]))>1 for f in seen)),
        peek=next((i for i,f in enumerate(seen) if (f.get('plan',{}).get('extra') or {}).get('peek')),-1))
def diff(a,b): # ordinary setting to changed setting
    assert a['stream']==b['stream']
    aa=descriptor(a);bb=descriptor(b)
    x,y=a['steps'],b['steps']
    n=min(len(x),len(y));div=-1
    for t in range(n):
        assert x[t]['state']==y[t]['state']
        if move_key(x[t])!=move_key(y[t]):
            div=t;break
    if div<0 and len(x)!=len(y):div=n
    return dict(status0=aa['status'],status=bb['status'],success_d=bb['ok']-aa['ok'],risk_d=bb['risk']-aa['risk'],
                seen0=aa['initial'],seen=bb['initial'],cover0=aa['fraction'],cover=bb['fraction'],
                frames0=aa['frames'],frames=bb['frames'],bend0=aa['sweep'],bend=bb['sweep'],
                peek0=aa['peek'],peek=bb['peek'],diverged=int(div>=0),first=div)
def probe(identity,lookup):
    versions=sorted(set(v.split('__')[1] for v in lookup))
    tags=sorted(set(v.split('__')[0] for v in lookup))
    assert len(lookup)==76==len(tags)*len(versions)
    for rec in lookup.values():assert digest(rec['file'])==rec['hash']
    code=sha(encode([digest(__file__),lookup]))
    out=Path('review/vary_commands')/(identity+'.json.gz')
    if out.exists():
        q=read(out);assert q['code']==code and sha(encode(q['items']))==q['hash']
        return q['items']
    bins={};items=[]
    def load(tag,variant):
        p=lookup[tag+'__'+variant]['file']
        data=read(p)
        for x in data:validate(x)
        assert len(data)==16
        return data
    def compare(a,b,tag,kind,k):
        for i,(x,y) in enumerate(zip(a,b)):
            items.append(dict(id=identity,idx=i,stream=x['stream'],profile=k,kind=kind,tag=tag,**diff(x,y)))
    for tag in tags:
        orig=load(tag,'base')
        for k in versions:
            v=orig if k=='base' else load(tag,k)
            compare(orig,v,tag,'base',k)
            if tag=='R2':bins[k]=v
            if tag=='R4':compare(bins[k],v,tag,'R2',k)
    dump(out,dict(code=code,items=items,hash=sha(encode(items))))
    return items
def verify_cases():
    cfg,entries=check_all(NAME)
    assert read(D/'summary.lock.json')['index']==digest('data/variation/index.json')
    lookup=collections.defaultdict(dict)
    for rec in entries:
        assert rec['tag'] not in lookup[rec['id']]
        lookup[rec['id']][rec['tag']]=rec
    assert len(lookup)==128
    groups=collections.defaultdict(list)
    for j,name in enumerate(sorted(lookup)):
        for row in probe(name,lookup[name]):
            groups[row['kind'],row['tag'],row['profile']].append(row)
        if j%8==7:print(stamp(),j+1,'complete mothers',flush=True)
    assert len(groups)==95
    flat=[];cross=[];stats=[]
    for (k,t,p),rows in sorted(groups.items()):
        n=len(rows);assert n==2048
        flat.extend(rows)
        a=dict(ref=k,tag=t,profile=p,n=n)
        v=collections.Counter((e['status0'],e['status']) for e in rows)
        for (old,new),m in sorted(v.items()):cross.append(dict(**a,old=old,new=new,count=m))
        for f in ['success_d','risk_d','diverged','bend0','bend']:a[f]=sum(e[f] for e in rows)
        for f in ['seen0','seen','cover0','cover','frames0','frames']:a[f]=float(np.mean([e[f] for e in rows]))
        for f in ['peek0','peek']:a[f]=sum(e[f]>=0 for e in rows)
        a['first_action']=sum(e['first']==0 for e in rows)
        a['same_prefix_peek']=sum(e['first']==e['peek']>=0 for e in rows)
        a['changed_status']=sum(e['status0']!=e['status'] for e in rows)
        stats.append(a)
    assert sum(a['diverged'] for a in stats if a['ref']==a['profile']=='base')==0
    save_csv(D/'commands.csv.gz',({k:r[k] for k in sorted(r)} for r in flat))
    save_csv(D/'commands_summary.csv',stats)
    save_csv(D/'transitions.csv',cross)
    print('PASS',stamp(),len(flat),'comparisons of logged requests, including identity controls',len(cross),'status cells')
if __name__=='__main__':os.chdir(root);verify_cases()

