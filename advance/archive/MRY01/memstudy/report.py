#!/usr/bin/python3
"""Paired statistics and command history diagnostics for MRY01."""
from check import *
import confirmation as exact
from inference import checked,Paired,B,P,BOOT,SIGN,permutations,holm,boot_weights
from collections import Counter,defaultdict
OUT=Path('analysis',RUN);TOP=Path('analysis/results',RUN)
def collect_all(original=False):
    spec,entries=check_all(RUN)
    assert all(spec[k]==v for k,v in study().items())
    folder=Path('review')/('retain_orig' if original else 'retain_details')
    stream={(q['id'],q['tag']):q for q in entries}
    labels=sorted(spec['methods'])
    if original:
        verify_lock('transit-test-done')
        base,roster=check_all(SPLIT)
        old={(q['id'],q['tag']):q for q in roster}
    code=[digest(k) for k in ['memstudy/check.py','memstudy/report.py','scripts/paired_build.py']]
    rows=[]
    for i,(name,mother) in enumerate(cases(spec)):
        identity=mother['id'];assert name==SPLIT
        files={t:stream[identity,t] for t in (['U11','D11'] if original else labels)}
        if original:files.update({t:old[identity,t] for t in ['U1','D1']})
        assert all(digest(s['file'])==s['hash'] for s in files.values())
        sig=sha(encode([code,mother,files]))
        p=folder/(identity+'.json.gz')
        if p.is_file():
            bucket=read(p);assert bucket['id']==sig and bucket['sha']==sha(encode(bucket['rows'])),p
            rt=bucket['rows']
        else:
            logs={t:read(f['file']) for t,f in files.items()};rt=[]
            for j,w in enumerate(family(name,identity)['scenes']):
                out={k:v[j] for k,v in logs.items()}
                if original:
                    for t in ['U','D']:
                        same(out[t+'1'],out[t+'11'])
                        rt.append(dict(id=identity,idx=j,full=t+'11',original=t+'1',
                                       old=files[t+'1']['hash'],replayed=files[t+'11']['hash'],same=1))
                    continue
                z=inspect(out)
                for tag in labels:
                    c=files[tag]
                    rt.append(dict(id=identity,idx=j,tag=tag,near=w['entrance'],qty=w['n'],width=w['width'],kind=w['kind'],
                        file=c['file'],sha=c['hash'],stream=out[tag]['stream'],**z[tag]))
            dump(p,dict(id=sig,rows=rt,sha=sha(encode(rt))))
        rows+=rt
        if (i+1)%32==0:print(stamp(),'originals' if original else 'commands',i+1,len(rows),flush=True)
    assert len(rows)==(7680 if original else 30720)
    save_csv(OUT/('original.csv.gz' if original else 'commands.csv.gz'),({k:r[k] for k in sorted(r)} for r in rows))
    return rows
def conditions(rows):
    pools=defaultdict(list)
    for r in rows:
        names=[r['kind']]
        if r['kind']=='joint':names+=['n'+str(r['qty']),'v'+str(r['idx'])]
        for name in names:pools[r['tag'],name].append(r)
    for (t,k),a in sorted(pools.items()):
        z=Counter(r['status'] for r in a)
        head=dict(tag=t,cell=k,n=len(a))
        for f in ('stage','success','risk','at14','changed','changed_scale'):
            head[f]=int(sum(x[f] for x in a))
        for f in ('n14','all14','final','final_all','frames','feed','q_motion','spool','gain'):
            v=[r[f] for r in a if r[f]!='']
            head[f]=float(np.mean(v)) if v else ''
        assert head['risk']==z['contact']+z['uncertified']
        for state in ['stuck','contact','uncertified','budget','path_budget','no_endpoint','feed_cap','no_direction','timeout','lp_failure']:
            head[state]=z[state]
        yield head
def interactions(p,mask):
    for cell,cond in [('joint',mask),('n1',mask&(p.count==1)),('n4',mask&(p.count==4))]:
        sizes,groups,blocks=p.cluster(cond);W=boot_weights(sizes)
        assert sizes==(320,) and blocks.shape==(320,8 if cell=='joint' else 4)
        contrasts=[('D','U',a,b) for a,b in [('11','01'),('11','10'),('11','00'),('01','00'),('10','00')]]
        combos=[(a+i,b+i,a+j,b+j) for a,b,i,j in contrasts]+[(a+'11',a+'01',a+'10',a+'00') for a in RULES]
        for a,b,c,d in combos:
            x=[p.tags.index(k) for k in [a,b,c,d]]
            r=dict(cell=cell,a=a,b=b,c=c,d=d,episodes=int(cond.sum()))
            for f in ('success','risk','gain','q_motion','sum_abs_spool'):
                vals=p.val(f)[x][:,blocks].mean(axis=2)
                h=vals[0]-vals[1]-vals[2]+vals[3]
                lo,hi=np.percentile(W@h,[2.5,97.5])
                r.update({f+'_d':float(h.mean()),f+'_lo':lo,f+'_hi':hi})
            yield r
def estimate(p,mask):
    sizes,ids,ix=p.cluster(mask)
    assert ix.shape==(320,8)
    count=p.val('success')[:,ix].sum(axis=2)
    deltas=np.column_stack([count[p.tags.index(a)]-count[p.tags.index(b)] for a,b in PRIMARY])
    raw=dict(zip(PRIMARY,map(float,permutations(deltas))));adj=holm(raw)
    exact0={}
    for k,d in zip(PRIMARY,deltas.T):
        c,y=exact.signs(list(map(int,d)));exact0[k]=c/y
    precise=exact.adjust(exact0);effects=[];refs=['U11','D11']
    for a in refs:
        for r in p.effects(a,mask,family='joint'):
            i=a,r['other']
            r.update(p_exact='',p_exact_holm='')
            if i in raw:
                ok=((r['success_plus']-r['success_minus'])*100>=3*r['episodes'] and r['success_lo']>0 and
                    r['risk_upper95']<=.01+1.e-12 and adj[i]<.05)
                r.update(confirmatory=1,passes=int(ok),p_sign=raw[i],p_holm=adj[i],p_exact=exact0[i],p_exact_holm=precise[i])
                print(i,r['success_d'],r['success_lo'],r['success_hi'],r['risk_upper95'],r['p_holm'],ok,flush=True)
            effects.append(r)
    assert sum(r['confirmatory'] for r in effects)==4
    save_csv(TOP/'effects.csv',effects)
    save_csv(TOP/'paired.csv.gz',(dict(**v,main=int(v['idx']<8)) for k in refs for v in p.traces(k)))
    save_csv(OUT/'interactions.csv',interactions(p,mask))
    save_csv(OUT/'density.csv',(r for g in [1,4] for a in refs for r in p.effects(a,mask&(p.count==g),family='n'+str(g))))
    dump(TOP/'trace.json',dict(batches={RUN:checked(RUN)},methods=p.tags,n=p.N,groups=len(ids),primary_n=int(mask.sum()),
         primary=PRIMARY,refs=refs,B=B,P=P,boot=BOOT,sign=SIGN,inputs={k:digest(k) for k in [
             'manifests/retain.lock','memstudy/report.py','scripts/inference.py','audit/confirmation.py']}))
def summarize():
    checked(RUN)
    rows=list(conditions(collect_all()))
    save_csv(OUT/'conditions.csv',rows)
    p=Paired([RUN]);idx=np.array([k[3] for k in p.keys]);mask=idx<8
    assert p.N==3840 and mask.sum()==2560
    p.details(TOP,cells=False)
    pri=list(p.summary(mask))
    save_csv(TOP/'primary.csv',pri)
    tab={v['tag']:v for v in rows if v['cell']=='joint'}
    for r in pri:
        for s in ['success','risk','contact']:
            assert int(r[s+'_n'])==tab[r['tag']][s]
    estimate(p,mask)
    print('PASS',stamp(),RUN,len(pri),'methods',len(rows),'conditions',flush=True)
def verify_originals():
    verify_lock('retain-done')
    a=collect_all(True)
    locks('retain-match',['manifests/retain-done.lock','manifests/transit-test-done.lock',OUT/'original.csv.gz'])
    print('PASS',stamp(),len(a),'identical intact histories',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='match':verify_originals()
    elif sys.argv[1]=='report':summarize()
    else:raise ValueError(sys.argv)

