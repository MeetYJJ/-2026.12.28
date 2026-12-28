#!/usr/bin/python3
"""Paired timing study. All summaries derive from hashed movement prefixes."""
from checks import *
from inference import Paired,checked,holm,permutations,B,P,BOOT,SIGN
import confirmation as exact
from collections import Counter
def paths(split):
    k=name(split)
    return Path('analysis')/k,Path('analysis/results')/k
def detail(split,chosen=None):
    k=name(split);dest,top=paths(split)
    assert checked(k)['n']==PLAN[split][1]*12*len(spec(chosen))
    cfg0,index=check_all(k);tags=sorted(cfg0['methods'])
    assert cfg0['methods']==spec(chosen)
    lookup={(q['id'],q['tag']):q for q in index}
    code=[digest(__file__),digest('dispatch/checks.py'),digest('dispatch/laws.py')]
    lines=[];last=time.monotonic();bounds=[]
    for i,(src,entry) in enumerate(cases(cfg0)):
        assert src==k
        label=entry['id']
        files={s:lookup[label,s] for s in tags}
        assert all(digest(j['file'])==j['hash'] for j in files.values())
        stamp0=sha(encode([code,files,chosen]))
        cache=Path('review/dispatch_details')/k/(label+'.json.gz')
        if cache.exists():
            z=read(cache);a=z['rows'];u=z['bounds']
            assert z['key']==stamp0 and z['sha']==sha(encode([a,u]))
        else:
            a=[];u=[];scene=family(src,label)
            raw={t:read(v['file']) for t,v in files.items()}
            for idx,s in enumerate(scene['scenes']):
                out={t:r[idx] for t,r in raw.items()}
                checks=pair(out,chosen)
                exact0=true_margin(s)
                for t,o in out.items():
                    row=checks[t]
                    if idx==11:assert o['summary']['roi_after']==0
                    hit='none'
                    if row['risk']:
                        j=o['steps'][-1]['execution'][-1]['obj']
                        assert 0<=j<len(s['geom'])
                        hit=s['geom'][j]['tag']
                        if hit=='port':hit='near' if s['entrance']>0 and j<5+s['ports'][0]['facets'] else 'distal'
                    ids=dict(id=label,idx=idx,near=s['entrance'],far=s['width'],plates=s['n'],kind=s['kind'],tag=t)
                    r=dict(**ids,hit=hit,file=files[t]['file'],sha=files[t]['hash'],stream=o['stream'],**row)
                    r['oracle']=exact0 if exact0 is not None else ''
                    a.append(r)
                    for h,lo,hi in trace(o):
                        if exact0 is not None:assert lo<=exact0+1.e-6 and exact0<=hi+1.e-6,(label,t,h,lo,exact0,hi)
                        u.append(dict(**ids,tick=h,lower=lo,upper=hi,oracle=r['oracle'],ratio=lo/hi))
            dump(cache,dict(key=stamp0,rows=a,bounds=u,sha=sha(encode([a,u]))))
        lines.extend(a);bounds.extend(u)
        if time.monotonic()-last>=80:
            print(stamp(),k,i+1,len(lines),'prefixes',len(bounds),'brackets',flush=True);last=time.monotonic()
    save_csv(dest/'branches.csv.gz',({k:r[k] for k in sorted(r)} for r in lines))
    save_csv(dest/'bounds.csv.gz',({k:r[k] for k in sorted(r)} for r in bounds))
    groups={}
    for r in lines:
        group=groups.setdefault(r['tag'],[]);group.append(r)
    def totals():
        for tag,group in sorted(groups.items()):
            for cell in ['joint','near','far','open','closed','6','7','8','C0','C1','C2','C3','C4','C5','C6','C7']:
                if cell in ('6','7','8'):ls=[v for v in group if v['kind']=='joint' and v['cap']==int(cell)]
                elif cell[0]=='C':ls=[v for v in group if v['idx']==int(cell[1])]
                else:ls=[v for v in group if v['kind']==cell]
                if not ls:continue
                counts=Counter(x['status'] for x in ls)
                item=dict(tag=tag,cell=cell,episodes=len(ls),passed=sum(x['proved']==1 for x in ls),
                    withheld=sum(x['stop']=='missing_support' for x in ls),contact=counts['contact'],unresolved=counts['uncertified'],
                    path=counts['path_budget'],endpoint=counts['no_endpoint'],budget=counts['budget'],
                    near_hit=sum(x['hit']=='near' for x in ls),distal_hit=sum(x['hit']=='distal' for x in ls))
                for q in 'success risk success_cut risk_cut late_win exited active'.split():item[q]=sum(x[q] for x in ls)
                for q in 'margin upper oracle cap images shift gain decision_ms fusion_ms q_motion cables_mm feed y looks'.split():
                    vals=[x[q] for x in ls if x[q]!='']
                    item[q]=float(np.mean(vals)) if vals else ''
                assert item['risk']==item['contact']+item['unresolved']
                assert sum(item[t] for t in ['success','risk','path','endpoint','budget','withheld'])==len(ls),(item,counts)
                yield item
    a=list(totals());save_csv(dest/'conditions.csv',a)
    p=Paired([k]);m=np.array([r[3]<8 for r in p.keys])
    assert int(m.sum())==8*PLAN[split][1]
    p.details(top,cells=False);save_csv(top/'primary.csv',p.summary(m))
    main={r['tag']:r for r in a if r['cell']=='joint'}
    for r in p.summary(m):
        assert all(main[r['tag']][f]==r[f+'_n'] for f in ['success','risk'])
    swaps(split,lines)
    print('PASS',stamp(),k,len(lines),'stop timers',len(bounds),'margin witnesses',flush=True)
    return main,p,m
def swaps(split,lines):
    """Swap planned lengths within fixed adjacent mother pairs, same variant."""
    root=paths(split)[0]
    start,size=PLAN[split];assert size%2==0
    v={(int(r['id'].split('_')[-1]),r['idx'],r['tag']):r for r in lines if r['idx']<8}
    out=[];actual=[];se=np.random.default_rng(713048)
    indices=se.integers(0,size//2,(20000,size//2))
    for tag in FACTOR:
        cuts={6:'Cap6',7:'Cap7',8:'D1'};a=[]
        for i in range(size):
            for j in range(8):
                ident=start+i;other=start+(i^1)
                ref=v[ident,j,tag];duration=v[other,j,tag]['cap']
                arm=v[ident,j,cuts[duration]]
                a.append(dict(tag=tag,mother=ident,idx=j,partner=other,cap=ref['cap'],other_cap=duration,
                    images=ref['images'],other_images=arm['images'],source=ref['file'],swapped=arm['file'],
                    success=ref['success'],risk=ref['risk'],other_success=arm['success'],other_risk=arm['risk']))
        assert Counter(r['cap'] for r in a)==Counter(r['other_cap'] for r in a)
        out.extend(a)
        stats=dict(tag=tag,pairs=size//2,n=len(a),changes=sum(r['cap']!=r['other_cap'] for r in a))
        for k in ['success','risk','cap','images']:
            val0=np.array([r[k] for r in a]);alt=np.array([r['other_'+k] for r in a])
            delta=val0-alt;pair=delta.reshape(-1,16).mean(axis=1)
            lo,hi=np.quantile(pair[indices].mean(axis=1),[.025,.975])
            stats.update({k:int(val0.sum()),k+'_other':int(alt.sum()),k+'_d':float(delta.mean()),k+'_lo':float(lo),k+'_hi':float(hi)})
        actual.append(stats)
    save_csv(root/'assigned.csv.gz',out);save_csv(root/'swaps.csv',actual)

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
    extra='manifests/dispatch-held.lock' if full else 'manifests/dispatch.lock'
    k=top.name
    dump(top/'trace.json',dict(batches={k:checked(k)},n=p.N,primary_n=int(mask.sum()),groups=len(groups),methods=p.tags,refs=refs,
                               primary=tests,B=B,P=P,boot=BOOT,sign=SIGN,inputs={t:digest(t) for t in
                                  [extra,'dispatch/results.py','scripts/inference.py','audit/confirmation.py']}))
def analysis(split):
    dest,top=paths(split)
    chosen=None if split!='test' else read(paths('val')[0]/'choice.json')['selection']
    values,p,m=detail(split,chosen)
    if split=='val':
        rule=select_path(values);chosen=rule['selection']
        fixed(dest/'choice.json',encode(rule)+b'\n')
        print('CHOICE',stamp(),rule,flush=True)
    estimate(p,m,chosen or 'D1',top,split=='test')
    print('PASS',stamp(),split,'analysis and comparisons',chosen,flush=True)
if __name__=='__main__':os.chdir(root);analysis(sys.argv[1])

