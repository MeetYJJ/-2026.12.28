#!/usr/bin/python3
"""All episode summaries incl. deadline certificates and equal-prefix checks.
No result is used to modify the controllers."""
from checks import *
from inference import Paired,checked,holm,permutations,B,P,BOOT,SIGN
import confirmation as exact
from collections import Counter
def paths(split):
    t=name(split)
    return Path('analysis')/t,Path('analysis/results')/t
def detail(split,chosen=None):
    k=name(split);dest,top=paths(split)
    state=checked(k);cfg0,index=check_all(k)
    tags=sorted(cfg0['methods'])
    lookup={(q['id'],q['tag']):q for q in index}
    code=[digest(__file__),digest('transit/checks.py'),digest('transit/laws.py')]
    lines=[];last=time.monotonic()
    for i,(source,entry) in enumerate(cases(cfg0)):
        assert source==k
        label=entry['id']
        files={s:lookup[label,s] for s in tags}
        assert all(digest(j['file'])==j['hash'] for j in files.values())
        stamp0=sha(encode([code,files,chosen]))
        cache=Path('review/transit_details')/k/(label+'.json.gz')
        if cache.exists():
            z=read(cache);a=z['rows'];assert z['key']==stamp0 and z['sha']==sha(encode(a))
        else:
            a=[]
            scene=family(source,label)
            raw={t:read(v['file']) for t,v in files.items()}
            for idx,s in enumerate(scene['scenes']):
                out={t:r[idx] for t,r in raw.items()}
                checks=pair(out,chosen)
                for t,u in out.items():
                    row=checks[t]
                    if idx==11:assert u['summary']['roi_after']==0
                    hit='none'
                    if row['risk']:
                        w=u['steps'][-1]['execution'][-1]
                        j=w['obj']
                        assert 0<=j<len(s['geom'])
                        obj=s['geom'][j]['tag']
                        if obj=='port':obj='near' if s['entrance']>0 and j<5+s['ports'][0]['facets'] else 'distal'
                        hit=obj
                    first=row['first_late']
                    r=dict(id=label,idx=idx,near=s['entrance'],far=s['width'],plates=s['n'],kind=s['kind'],tag=t,
                        file=files[t]['file'],sha=files[t]['hash'],hit=hit,
                        changed=int(first>=0),saved=int(first>=0 and row['success']),prior_risk=0,
                        time_decision=u['summary']['decision_ms'],time_fusion=u['summary']['fusion_ms'],stream=u['stream'])
                    r.update(mask_match='',risk_new='',risk_avoided='',new_cert='',lost_cert='')
                    r.update(row)
                    if t in FACTOR and t.endswith('B'):
                        old=checks[t[:-1]]
                        r.update(prior_risk=old['risk'],risk_new=int(row['risk']>old['risk']),risk_avoided=int(row['risk']<old['risk']))
                    if t in FACTOR and t[1]=='1':
                        old=checks[t.replace('1','5')]
                        r.update(new_cert=int(row['gate']>old['gate']),lost_cert=int(row['gate']<old['gate']))
                    a.append(r)
            dump(cache,dict(rows=a,key=stamp0,sha=sha(encode(a))))
        lines.extend(a)
        if time.monotonic()-last>60:
            print(stamp(),k,i+1,'of',PLAN[split][1],'checked',len(lines),flush=True);last=time.monotonic()
    assert len(lines)==state['n']
    save_csv(dest/'branches.csv.gz',({col:r[col] for col in sorted(r)} for r in lines))
    def totals():
        for tag in tags:
            methods=[r for r in lines if r['tag']==tag]
            for cell in ['joint','near','far','open','closed','low','high','narrow','wide']+list(range(8)):
                if isinstance(cell,int):test=[r for r in methods if r['idx']==cell]
                elif cell in ('low','high'):test=[r for r in methods if r['kind']=='joint' and r['plates']==(1 if cell=='low' else 4)]
                elif cell in ('narrow','wide'):test=[r for r in methods if r['kind']=='joint' and r['near']==(68 if cell=='narrow' else 80)]
                else:test=[r for r in methods if r['kind']==cell]
                assert len(test)==PLAN[split][1]*(8 if cell=='joint' else 4 if cell in ('low','high','narrow','wide') else 1)
                def means(k):
                    a=[r[k] for r in test if r[k]!='']
                    return float(np.mean(a)) if a else ''
                def num(k):
                    a=[r[k] for r in test if r[k]!='']
                    return int(sum(a)) if a else ''
                counter=Counter(r['status'] for r in test)
                state=Counter(r['stop'] for r in test);hits=Counter(r['hit'] for r in test)
                key=dict(tag=tag,cell=cell,episodes=len(test),positive=sum(r['gate']==1 for r in test),
                      missing=state['missing_support'],deadline=state['deadline'],budget=counter['budget'],
                      endpoint=counter['no_endpoint'],path=counter['path_budget'],contact=counter['contact'],
                      unresolved=counter['uncertified'],near_hit=hits['near'],distal_hit=hits['distal'],
                      entry_hit=sum(r['risk'] and not r['hands'] for r in test))
                for v in 'success risk hands changed expired saved risk_new risk_avoided new_cert lost_cert mask_match'.split():key[v]=num(v)
                for v in 'gain q_motion spool elapsed shift feed half slack first_slack time_decision time_fusion'.split():key[v]=means(v)
                assert key['risk']==key['contact']+key['unresolved']
                assert sum(key[s] for s in 'success risk missing deadline endpoint path budget'.split())==key['episodes'],(tag,cell,counter,state)
                yield key
    a=list(totals())
    save_csv(dest/'conditions.csv',a)
    p=Paired([k]);m=np.array([row[3]<8 for row in p.keys])
    assert int(m.sum())==PLAN[split][1]*8
    p.details(top,cells=False)
    save_csv(top/'primary.csv',p.summary(m))
    saved={r['tag']:r for r in a if r['cell']=='joint'}
    for v in p.summary(m):
        for u in ['risk','success']:assert saved[v['tag']][u]==v[u+'_n']
    print('PASS',stamp(),k,len(lines),'raw to table',len(saved),'matched methods',flush=True)
    return saved,p,m

def estimate(p,m,selected,top,full):
    ref=selected
    tests=primary(selected) if full else []
    mask=m.astype(bool)
    sizes,groups,blocks=p.cluster(mask)
    assert blocks.shape==(len(groups),8)
    prob={};adjust={};exact0={}
    deltas=[]
    for k in tests:
        ix,jx=p.tags.index(ref),p.tags.index(k)
        counts=p.val('success')[:,blocks].sum(axis=2)
        d=counts[ix]-counts[jx];assert np.array_equal(np.rint(d),d)
        deltas.append(d)
        a,b=exact.signs([int(x) for x in d])
        exact0[k]=a/b
    if tests:
        prob=dict(zip(tests,map(float,permutations(np.stack(deltas,axis=1)))))
        adjust=holm(prob)
        ex=exact.adjust(exact0)
        save_csv(top/'robust.csv',[dict(ref=ref,other=k,sign_exact=exact0[k],holm_exact=ex[k],sign_sim=prob[k],holm_sim=adjust[k]) for k in tests])
    refs=list(dict.fromkeys([ref,*FACTOR]))
    estimates=[]
    for a in refs:
        for r in p.effects(a,mask,family='joint'):
            b=r['other']
            assert r['episodes']==len(groups)*8
            if a==ref and b in tests:
                ok=(r['success_plus']-r['success_minus'])*100>=3*r['episodes'] and r['success_lo']>0 and r['risk_upper95']<=.01+1.e-12 and adjust[b]<.05
                r.update(p_sign=prob[b],p_holm=adjust[b],confirmatory=1,passes=int(ok))
                print(stamp(),a,b,r['success_d'],r['success_lo'],r['success_hi'],r['risk_upper95'],adjust[b],ok,flush=True)
            estimates.append(r)
    assert sum(x['confirmatory'] for x in estimates)==len(tests)
    save_csv(top/'effects.csv',estimates)
    save_csv(top/'paired.csv.gz',(dict(**r,main=int(r['idx']<8)) for a in refs for r in p.traces(a)))
    extra='manifests/transit-held.lock' if full else 'manifests/transit.lock'
    k=top.name
    dump(top/'trace.json',dict(batches={k:checked(k)},n=p.N,primary_n=int(mask.sum()),groups=len(groups),methods=p.tags,refs=refs,
                               primary=tests,B=B,P=P,boot=BOOT,sign=SIGN,inputs={t:digest(t) for t in
                                  [extra,'transit/results.py','scripts/inference.py','audit/confirmation.py']}))
def analysis(split):
    dest,top=paths(split)
    chosen=None if split!='test' else read(paths('val')[0]/'choice.json')['selection']
    values,p,m=detail(split,chosen)
    if split=='val':
        rule=select_path(values);chosen=rule['selection']
        fixed(dest/'choice.json',encode(rule)+b'\n')
        print('CHOICE',stamp(),rule,flush=True)
    estimate(p,m,chosen or 'U5',top,split=='test')
    print('PASS',stamp(),split,'analysis and comparisons',chosen,flush=True)
if __name__=='__main__':os.chdir(root);analysis(sys.argv[1])

