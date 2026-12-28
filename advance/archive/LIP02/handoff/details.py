#!/usr/bin/python3
"""Independent checks on all command edges. Analyze the registered family."""
from plan import *
def audit_group(x,guard):
    i=x['id'];w=family(split,i)
    files={k:path(runID,split,i,k) for k in sorted(law0['methods'])}
    hashes={k:digest(f) for k,f in files.items()}
    for k,f in files.items():assert read(f.with_suffix('.ok'))['hash']==hashes[k]
    key=sha(encode([hashes,x['hash'],digest('manifests/handoff.lock')]))
    dest=Path('data/handoff_check',i+'.json.gz')
    if dest.exists():
        cache=read(dest)
        assert cache['key']==key and cache['hash']==sha(encode(cache['rows']))
        return cache['rows']
    data={k:read(f) for k,f in files.items()}
    rows=[]
    for j,scene in enumerate(w['scenes']):
        episodes={k:v[j] for k,v in data.items()}
        check_input(episodes)
        control=[dict(summary=z['summary'],steps=[dict(state=s['state'],execution=s.get('execution',[]))
                          for s in z['steps']]) for z in episodes.values()]
        checks=guard(dict(geom=scene['geom'],items=control))
        assert len(checks)==len(episodes)
        for (tag,o),c in zip(episodes.items(),checks):
            s=o['summary'];steps=o['steps'];scan=peeks(o)
            risk=int(s['status'] in ('contact','uncertified'))
            assert bool(c['contact']+c['uncertified'])==bool(risk)
            if s['success']:assert c['unproved']==0
            if scene['kind']=='closed':assert not s['success'] and s['roi_after']==0
            if 0<j<10:
                v=data[tag][0]['steps'][0]
                assert steps[0]['observation']==v['observation']
                if tag!='R2':assert steps[0]['plan']==v['plan']
            seq=[]
            for t in scan:
                if 'execution' in t:
                    p=t['execution'][-1]['command']['tip']
                    seq.append(round(np.rad2deg(np.arctan2(p[2],p[0])))%360)
            rec=[(z.get('plan',{}).get('extra') or {}) for z in steps]
            branch=next((h for h in rec if 'at_switch' in h),{})
            rows.append(dict(id=i,idx=j,kind=scene['kind'],width=scene['width'],yaw=scene['angle'],sign=scene['orientation'],
                    tag=tag,stream=o['stream'],witness=int('proof' in scene and scene['proof']['unproved']==0),frames=s['frames'],
                    status=s['status'],success=s['success'],risk=risk,y=s['y'],peeks=len(scan),looks=s['looks'],
                    gain=(s['roi_after']-s['roi_init'])/s['roi_total'],online=s['decision_ms']+s['fusion_ms'],
                    q=s['q_motion'],wire=c['wire'],turn=c['max_deg'],unproved=c['unproved'],
                    layer=max([z.get('layer_points',0) for z in rec]+[0]),branch=branch.get('at_switch',''),
                    uses_r2=int(any(z.get('handoff',False) for z in rec)),angles=' '.join(map(str,seq)),
                    file=files[tag].as_posix(),sha=hashes[tag]))
    dump(dest,dict(key=key,rows=rows,hash=sha(encode(rows))))
    return rows
sections=dict(single=[0,1],W64=[2,3],W72=[4,5],W88=[6,7],W112=[8,9],distant=[10,11],open=[12],closed=[13],slots=list(range(2,10)),all=list(range(14)))
primary=[('slots','E8','Even8'),('slots','E8','Trace8'),('slots','Active6','E6'),('slots','Active6','Phase6'),
         ('slots','Gate','R2'),('distant','Gate','E8'),('distant','Gate','R2')]
def statistics(data):
    fields='success risk y peeks looks gain online q wire turn layer uses_r2 frames'.split()
    bytag={}
    for k in sorted(law0['methods']):
        sel=[s for s in data if s['tag']==k]
        assert all((a['id'],a['idx'])==('lip_'+str(start+i//14),i%14) for i,a in enumerate(sel))
        bytag[k]=np.asarray([[s[f] for f in fields] for s in sel],float).reshape(N,14,len(fields))
    diff=lambda sec,i,j:(bytag[i][:,sections[sec],:]-bytag[j][:,sections[sec],:])
    counts=np.stack([diff(*v)[:,:,0].sum(1) for v in primary],axis=1)
    assert np.array_equal(np.rint(counts),counts)
    p=dict(zip(primary,permutations(counts)))
    padj=holm(p);exact={}
    for z,k in zip(counts.T,primary):
        a,b=confirmation.signs(list(map(int,z)))
        exact[k]=a/b
    verified=confirmation.adjust(exact)
    assert np.allclose([verified[k] for k in primary],[holm(exact)[k] for k in primary],rtol=0,atol=1e-14)
    W=boot_weights((N,));cells=[];effects=[];pairs=[]
    relevant=list(dict.fromkeys([v[1:] for v in primary]+[('Gate','FixedGate'),('Gate','E8R'),('E8','E6'),('Gate','E8')]))
    for sec,idx in sections.items():
        n=len(idx);m=N*n
        for tag,v in bytag.items():
            q=v[:,idx]
            row=dict(section=sec,tag=tag,mothers=N,episodes=m,success_n=int(q[:,:,0].sum()),risk_n=int(q[:,:,1].sum()))
            row.update(zip(fields,q.mean((0,1))))
            cells.append(row)
        for i,j in relevant:
            key=sec,i,j
            d=diff(*key);mothers=d.mean(axis=1)
            assert mothers.shape==(N,len(fields))
            boots=W@mothers
            row=dict(section=sec,ref=i,other=j,mothers=N,episodes=m,primary=int(key in primary),
                     plus=int((d[:,:,0]>0).sum()),minus=int((d[:,:,0]<0).sum()))
            for t,k in enumerate(fields):
                row[k+'_d']=mothers[:,t].mean()
                row[k+'_lo'],row[k+'_hi']=np.percentile(boots[:,t],[2.5,97.5])
            assert abs(row['success_d']*m-row['plus']+row['minus'])<1e-8
            extra=int((d[:,:,1]>0).any(axis=1).sum())
            upper=max(np.percentile(boots[:,1],95),1-.05**(1/N) if extra==0 else -1)
            row.update(added_risk_groups=extra,risk_upper95=upper,p=p.get(key,''),p_holm=padj.get(key,''),
                       exact=exact.get(key,''),holm_exact=verified.get(key,''),passes='')
            if key in primary:
                row['passes']=int(100*(row['plus']-row['minus'])>=3*m and row['success_lo']>0 and padj[key]<.05 and upper<=.01+1e-12)
                print('paired',key,row['plus'],row['minus'],row['success_d'],row['success_lo'],row['success_hi'],upper,padj[key],row['passes'],flush=True)
                for z in range(N):
                    for l,v in enumerate(idx):
                        obs=dict(section=sec,ref=i,other=j,id='lip_'+str(start+z),idx=v)
                        obs.update(zip(fields,d[z,l]));pairs.append(obs)
            effects.append(row)
    assert sum(v['primary'] for v in effects)==len(primary)
    save_csv(folder/'strata.csv',cells);save_csv(folder/'comparisons.csv',effects);save_csv(folder/'pairs.csv.gz',pairs)
    dump(folder/'study.json',dict(B=B,P=P,seed=BOOT,sign=SIGN,primary=primary,mothers=N,sections=sections,
                    lock=digest('manifests/handoff.lock'),measures=digest(folder/'measures.csv.gz'),summary=checked(runID)))
def allstats():
    cfg,index=check_all(runID);rows=[]
    assert len(index)==N*len(law0['methods'])
    with Pipe('audit/guard') as guard:
        for j,x in enumerate(sorted(keys(split),key=lambda z:z['id'])):
            rows.extend(audit_group(x,guard))
            if j%16==15:print(stamp(),j+1,'audited',len(rows),flush=True)
    assert len(rows)==N*14*len(law0['methods'])
    save_csv(folder/'measures.csv.gz',rows)
    statistics(rows)
    print('PASS',stamp(),runID,len(rows),'rechecked command and data records',flush=True)

