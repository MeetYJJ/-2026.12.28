#!/usr/bin/python3
"""One confirmatory family, two diagnostic worlds, complete prefix checks."""
from checks import *
from inference import Paired,checked,holm,permutations,B,P,BOOT,SIGN
import confirmation as exact
from collections import Counter
OUT=Path('analysis',NAME)
TOP=Path('analysis/results',NAME)
def branches(chosen):
    table=checked(NAME)
    cfg0,index=check_all(NAME)
    assert cfg0['methods']==laws(chosen) and table['n']==35200
    tags=sorted(cfg0['methods']);lookup={(q['id'],q['tag']):q for q in index}
    code=[digest('external/'+p+'.py') for p in ('report','checks','geometry')]
    lines=[]
    for i,(source,entry) in enumerate(cases(cfg0)):
        assert source==NAME
        label=entry['id']
        files={s:lookup[label,s] for s in tags}
        assert all(digest(j['file'])==j['hash'] for j in files.values())
        h=sha(encode([code,files,chosen,entry]))
        cache=Path('review/external_details',label+'.json.gz')
        if cache.exists():
            z=read(cache);a=z['rows'];assert z['key']==h and z['sha']==sha(encode(a))
        else:
            a=[];scene=family(source,label)
            raw={t:read(v['file']) for t,v in files.items()}
            for idx,w in enumerate(scene['scenes']):
                out={t:r[idx] for t,r in raw.items()}
                for tag,r in inspect(out,chosen,w).items():
                    a.append(dict(id=label,idx=idx,near=w['entrance'],far=w['width'],qty=w['n'],kind=w['kind'],family=scene['type'],
                                  tag=tag,file=files[tag]['file'],sha=files[tag]['hash'],stream=out[tag]['stream'],**r))
            dump(cache,dict(rows=a,key=h,sha=sha(encode(a))))
        lines.extend(a)
        if i%32==31:print(stamp(),NAME,i+1,'of 320 checked',len(lines),flush=True)
    assert len(lines)==table['n']
    save_csv(OUT/'branches.csv.gz',({col:r[col] for col in sorted(r)} for r in lines))
    return lines
def marginals(lines):
    # Retain all failures, also accounting for missing evidence before insertion.
    groups=collections.defaultdict(list)
    for r in lines:
        cells=[r['kind'],'v'+str(r['idx'])]
        if r['kind']=='joint':cells+=['gate'+str(r['near']),'gap'+str(r['far']),'n'+str(r['qty'])]
        for f in ('all',r['family']):
            for c in cells:groups[f,c,r['tag']].append(r)
    out=[]
    for (f,c,t),a in sorted(groups.items()):
        counter=Counter(r['status'] for r in a);hit=Counter(r['hit'] for r in a)
        z=dict(family=f,cell=c,tag=t,episodes=len(a))
        for state in ('success','contact','uncertified','stuck','no_endpoint','path_budget','budget','feed_cap','lp_failure','no_direction','timeout','no_reference'):
            z[state]=counter[state]
        assert sum(z[k] for k in counter)==len(a)
        for k in ('risk','missing','false_claim','conflict','matched'):
            s=[r[k] for r in a if r[k]!='']
            z[k]=sum(s) if s else ''
        for k in ('entry','pin','rail','slot','wall','end'):z['hit_'+k]=hit[k]
        assert z['risk']==z['contact']+z['uncertified']==len(a)-hit['none']
        z.update(cert=sum(r['used']==1 for r in a),commit=sum(r['used']>=0 for r in a),handoff=sum(r['start']>=0 for r in a))
        for j in (6,7,8):z['leave'+str(j)]=sum(r['scans']==j and r['used']==1 for r in a)
        for k in ('scans','masked','gain','q_motion','cables','feed','frames','looks','y','decision_ms','fusion_ms'):
            z[k]=float(np.mean([r[k] for r in a]))
        out.append(z)
    return out
def infer(p,sel,top,m):
    sizes,groups,blocks=p.cluster(m)
    assert blocks.shape==(320,8) and sizes==(160,160)
    counts=p.val('success')[:,blocks].sum(axis=2)
    pairs=tests(sel);assert len(set(pairs))==len(pairs) in (6,7)
    delta=np.stack([counts[p.tags.index(a)]-counts[p.tags.index(b)] for a,b in pairs],axis=1)
    raw=dict(zip(pairs,map(float,permutations(delta))));adj=holm(raw)
    ex={}
    for key,d in zip(pairs,delta.T):
        a,b=exact.signs([int(i) for i in d]);ex[key]=a/b
    eh=exact.adjust(ex)
    refs=list(dict.fromkeys([sel,*CHOICES,'FixedTry']));rows=[]
    for ref in refs:
        for r in p.effects(ref,m,family='joint'):
            pair=ref,r['other']
            r.update(p_exact='',p_exact_holm='')
            if pair in raw:
                ok=(r['success_plus']-r['success_minus'])*100>=3*r['episodes'] and r['success_lo']>0 and r['risk_upper95']<=.01+1.e-12 and adj[pair]<.05
                r.update(p_sign=raw[pair],p_holm=adj[pair],p_exact=ex[pair],p_exact_holm=eh[pair],confirmatory=1,passes=int(ok))
                print(stamp(),pair,r['success_d'],r['success_lo'],r['success_hi'],r['risk_upper95'],adj[pair],ok,flush=True)
            rows.append(r)
    assert sum(r['confirmatory'] for r in rows)==len(pairs)
    save_csv(top/'effects.csv',rows)
    save_csv(top/'paired.csv.gz',(dict(**r,main=int(r['idx']<8)) for a in refs for r in p.traces(a)))
    save_csv(top/'by_family.csv',(r for f in p.families for a in [sel,'FixedTry'] for r in p.effects(a,m&(p.types==f),family=f)))
    return dict(primary=pairs,refs=refs,groups=len(groups),primary_n=int(m.sum()),B=B,P=P,boot=BOOT,sign=SIGN)
def main(chosen):
    a=marginals(branches(chosen));save_csv(OUT/'conditions.csv',a)
    p=Paired([NAME]);idx=np.asarray([v[3] for v in p.keys]);m=idx<8
    assert p.N==3200 and sum(m)==2560
    p.details(TOP,cells=False)
    b=list(p.summary(m))
    save_csv(TOP/'primary.csv',b)
    save_csv(TOP/'indexed.csv',(v for f in p.families for i in range(10) for v in p.summary((p.types==f)&(idx==i),family=f,idx=i)))
    saved={r['tag']:r for r in a if r['cell']=='joint' and r['family']=='all'}
    for v in b:
        for u in ['risk','success','contact']:assert saved[v['tag']][u]==v[u+'_n']
    note=infer(p,chosen,TOP,m)
    dump(TOP/'trace.json',dict(batches={NAME:checked(NAME)},methods=p.tags,n=p.N,selected=chosen,
         inputs={s:digest(s) for s in ('manifests/external-held.lock','external/report.py','scripts/inference.py','audit/confirmation.py')},**note))
    print('PASS',stamp(),NAME,'totals, reports and contrasts',flush=True)

