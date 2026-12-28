#!/usr/bin/python3
"""FOV01. Primary inference on risk. Grouping and timing as in F01."""
from common_fov import *
import confirmation as exact
from collections import Counter
DEST=Path('analysis')/NAME
TOP=Path('analysis/results')/NAME
def verify_actions():
    cfg,idx=check_all(NAME)
    assert cfg['methods']==config()['batches'][NAME]['methods']
    checked(NAME)
    tagset=sorted(cfg['methods'])
    mapping={(v['id'],v['tag']):v for v in idx}
    codes=[digest(Path('fov',z)) for z in ['common_fov.py','report.py','run']]
    all_rows=[];t0=time.monotonic()
    for i,(s,e) in enumerate(cases(cfg)):
        label=e['id'];assert s==NAME
        files={k:mapping[label,k] for k in tagset}
        for z in files.values():assert z['hash']==digest(z['file'])
        stamp0=sha(encode([codes,files]))
        file=Path('review/fov_prefix',label+'.json.gz')
        if file.exists():
            q=read(file);assert q['input']==stamp0 and sha(encode(q['records']))==q['hash']
            result=q['records']
        else:
            group=family(s,label);result=[]
            for cond in SENSORS:
                raw={k:read(files[cond+'__'+k]['file']) for k in ALL}
                for j,w in enumerate(group['scenes']):
                    g={k:o[j] for k,o in raw.items()}
                    assert len({o['stream'] for o in g.values()})==1
                    for z in paired(g):
                        d=files[cond+'__'+z['tag']]
                        result.append(dict(id=label,family=group['type'],idx=j,count=w['n'],width=w['width'],sensor=cond,
                              file=d['file'],sha=d['hash'],stream=g[z['tag']]['stream'],**z))
            assert len(result)==240
            dump(file,dict(input=stamp0,records=result,hash=sha(encode(result))))
        all_rows.extend(result)
        if time.monotonic()-t0>=90:
            print(stamp(),i+1,'mothers',len(all_rows),'FOV prefixes',flush=True);t0=time.monotonic()
    assert len(all_rows)==76800
    save_csv(DEST/'actions.csv.gz',({k:x[k] for k in sorted(x)} for x in all_rows))
    totals=[]
    for s in SENSORS:
        for tag in ALL:
            data=[r for r in all_rows if r['sensor']==s and r['tag']==tag]
            assert len(data)==1920
            for group,fun in [('all',lambda x:True),('port',lambda x:x['family']=='port'),
                ('coil',lambda x:x['family']=='coil'),('trigger',lambda x:x['at']>=0),('no_trigger',lambda x:x['at']<0)]:
                sel=[r for r in data if fun(r)]
                if not sel:continue
                u=dict(sensor=s,tag=tag,group=group,n=len(sel))
                for k in 'success contact risk acted masked same exposure next_same'.split():
                    vals=[r[k] for r in sel if r[k]!='']
                    u[k]=int(sum(vals)) if vals else '';u[k+'_n']=len(vals)
                for k in 'q_motion spool looks gain online new_roi'.split():
                    vals=[r[k] for r in sel if r[k]!='']
                    u[k]=float(np.mean(vals)) if vals else ''
                totals.append(u)
    save_csv(DEST/'changes.csv',totals)
    print('PASS',stamp(),len(all_rows),'full controls and aligned histories')
def deltas(z,blocks,weights):
    d=z[blocks].mean(axis=1);vals=weights@d
    lo,hi=np.percentile(vals,[2.5,97.5])
    return dict(value=float(z.mean()),lo=lo,hi=hi)
def interaction(p,b,w):
    series=['risk','success','gain','q_motion']
    rows=[];differences=[]
    lookup={k:p.val(k) for k in series}
    def v(cond,method,key):return lookup[key][p.tags.index(cond+'__'+method)]
    for k in series:
        def diff(z,tag):
            return v(z,'R4',k)-v(z,tag,k)
        for s in SENSORS:
            vals=diff(s,'Masked')-v(s,'R2',k)+v(s,'Drop',k)
            for tag in ['Masked','Align','R2','TBSc','Contour','Drop','Small','Draw','Dual']:
                rows.append(dict(condition=s,motion='R4-'+tag,outcome=k,**deltas(diff(s,tag),b,w)))
            rows.append(dict(condition=s,motion='R2-Drop',outcome=k,**deltas(v(s,'R2',k)-v(s,'Drop',k),b,w)))
            rows.append(dict(condition=s,motion='(R4-Masked)-(R2-Drop)',outcome=k,**deltas(vals,b,w)))
        for s,ref in [('N40','W64'),('N40','N64'),('W40','W64'),('N64','W64'),('N40','W40')]:
            for t in ALL:
                rows.append(dict(condition=s+'-'+ref,motion=t,outcome=k,**deltas(v(s,t,k)-v(ref,t,k),b,w)))
            gap=diff(s,'R2')-diff(ref,'R2')
            rows.append(dict(condition=s+'-'+ref,motion='R4-R2',outcome=k,**deltas(gap,b,w)))
            if k in ['risk','success']:
                for value,(split,f,m,j,stream,count,width) in zip(gap,p.keys):
                    differences.append(dict(family=f,id=m,idx=j,stream=stream,count=count,width=width,profile=s,other=ref,
                        outcome=k,difference=int(value)))
    save_csv(DEST/'interactions.csv',rows);save_csv(DEST/'interactions_paired.csv.gz',differences)
def inference():
    verify_lock('fov-held')
    p=Paired([NAME]);mask=np.ones(p.N,dtype=bool)
    assert p.N==1920 and len(p.tags)==40 and checked(NAME)['n']==76800
    sizes,ids,b=p.cluster(mask);assert sizes==(160,160) and b.shape==(320,6)
    w=boot_weights(sizes);p.details(TOP)
    target='N40__R4';ix=p.tags.index(target);controls=['N40__'+a for a in MAIN]
    tests={};raw={};adj={};exact0={};exact_adj={}
    for key in ('risk','success'):
        counts=p.val(key)[:,b].sum(axis=2)
        d=np.stack([counts[ix]-counts[p.tags.index(t)] for t in controls],axis=1)
        assert np.array_equal(d,np.rint(d))
        raw[key]=dict(zip(controls,map(float,permutations(d))))
        adj[key]=holm(raw[key])
        exact0[key]={}
        for t,g in zip(controls,d.T):
            u,r=exact.signs(list(map(int,g)));exact0[key][t]=u/r
        exact_adj[key]=exact.adjust(exact0[key])
    rows=[];primary=[]
    for s in SENSORS:
        ref=s+'__R4';M=p.tags.index(ref)
        for r in p.effects(ref,mask,family='all'):
            k=r['other']
            if not k.startswith(s+'__'):continue
            a,q=p.val('success')[[M,p.tags.index(k)]]
            diff=(a-q)[b]
            boot=float(np.percentile(w@diff.mean(axis=1),5))
            zero=-(1.-.05**(1/len(ids))) if not (diff<0).any() else 1.
            low=min(boot,zero)
            r.update(risk_main=0,success_lower95=low,success_boot_L95=boot,zero_loss_floor=zero if zero!=1 else '',
                     risk_sign='',risk_holm='',risk_exact='',risk_exact_holm='',risk_pass='',
                     alt_success_sign='',alt_success_holm='',alt_success_exact_holm='',alt_success_pass='')
            if ref==target and k in controls:
                win=(r['risk_minus']-r['risk_plus'])*100>=p.N and r['risk_hi']<0 and adj['risk'][k]<.05 and low>=-.01-1e-12
                alt=(r['success_plus']-r['success_minus'])*100>=3*p.N and r['success_lo']>0 and adj['success'][k]<.05 and r['risk_upper95']<=.01+1e-12
                r.update(risk_main=1,risk_sign=raw['risk'][k],risk_holm=adj['risk'][k],risk_exact=exact0['risk'][k],
                       risk_exact_holm=exact_adj['risk'][k],risk_pass=int(win),alt_success_sign=raw['success'][k],
                       alt_success_holm=adj['success'][k],alt_success_exact_holm=exact_adj['success'][k],alt_success_pass=int(alt))
                primary.append(r)
                print(stamp(),ref,k,'risk_d',r['risk_d'],'success_L95',low,'risk_pass',int(win),flush=True)
            rows.append(r)
    assert len(primary)==4 and len(rows)==36
    save_csv(TOP/'effects.csv',rows)
    save_csv(TOP/'risk_primary.csv',primary)
    save_csv(TOP/'paired.csv.gz',(r for s in SENSORS for r in p.traces(s+'__R4') if r['other'].startswith(s+'__')))
    # Keep the common schema for release_check. In this experiment only
    # risk_main identifies primary tests, the success-only selector is zero.
    interaction(p,b,w)
    dump(TOP/'trace.json',dict(batches={NAME:checked(NAME)},n=p.N,groups=len(ids),methods=p.tags,ref=target,
         primary_risk=controls,primary_field='risk_main',B=B,P=P,boot=BOOT,sign=SIGN,inputs={f:digest(f) for f in [
            'manifests/fov-held.lock','fov/common_fov.py','fov/report.py','audit/confirmation.py','scripts/inference.py']}))
    print('PASS',stamp(),NAME,len(primary),'risk hypotheses',len(rows),'paired effects')
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='stats':inference()
    elif sys.argv[1]=='pairs':verify_actions()
    else:raise ValueError('stats or pairs')
