#!/usr/bin/python3
"""A frozen, supplementary experiment on the information available at insertion."""
from geometry import *
from inference import *
from paired_build import without_time
from replays import subset
import geometry
name='entrance'
release='LIP01'
folder=Path('analysis/entrance')
frozen='P0 P3F Q8 Contour Deep Work VisualWork H0 R2 R4 TBSc'.split()
def spec():
    m=methods()
    labels={k:m[k] for k in frozen}
    labels.update(RampP=dict(method='Ramp',active=True,side=1),RampN=dict(method='Ramp',active=True,side=-1))
    for tag in ['E0','E1','E3','E6','E6M','E6R','E8','E8R']:
        labels[tag]=dict(method='Entrance',count=int(tag[1]),mask_peek=tag.endswith('M'),adapt=tag.startswith('E8'),delegate=tag.endswith('R'),next=m['R2'])
    return dict(version=release,set='lip',methods=labels,stream=92431)
def smoke():
    # Debug uses existing analytical controls and a distinct construction seed only.
    plan=spec()['methods']
    with Pipe('audit/guard') as g,Pipe('audit/entry') as e,Pipe('bin/sim') as nominal,Pipe('entrance/sim') as sim:
        ex=geometry.audit(geometry.family0(7775),g,e)
        assert len(ex['scenes'])==14
        controls=[read('data/twins/tilt_peek_pos/'+s+'.json.gz')['input']['scene'] for s in ('left','right')]
        controls.append(family('dev','matrix_210002')['scenes'][4])
        for ix,w in enumerate(controls):
            q=850421
            data={k:sim(request(w,v,q)) for k,v in plan.items()}
            for k,t in data.items():
                validate(t)
                if k in frozen:assert without_time(t)==without_time(nominal(request(w,plan[k],q)))
                if k in ['RampP','RampN'] and ix<2:
                    b=read('data/twin_follow/peek_'+('pos' if k=='RampP' else 'neg')+'/'+('left' if ix==0 else 'right')+'.json.gz')
                    subset(t['steps'],b['episode']['steps'])
            checked=common_checks(data)
            print('PASS shared prefix',ix,len(data),'methods',checked,flush=True)
        w=family('control','sealed_690002')['scenes'][0]
        import copy
        alt=copy.deepcopy(w);alt['geom'].append(geometry.box([9,312,0],[4,30,16],'hidden'))
        for k,v in plan.items():
            u,w2=(sim(request(obj,v,79586)) for obj in [w,alt])
            assert without_time(u)==without_time(w2) and u['summary']['roi_after']==0
        print('PASS hidden interventions and sealed region for',len(plan),'policies',flush=True)
def scans(o):return [s for s in o['steps'] if (s.get('plan',{}).get('extra') or {}).get('peek')]
def common_checks(data):
    assert len({v['steps'][0]['seen'] for v in data.values()})==1
    for primary,other in [('E6','E6R'),('E6','E6M'),('E8','E8R')]:
        a=scans(data[primary]);b=scans(data[other])
        assert len(a)==len(b)<=8,(primary,other,len(a),len(b))
        for i,(x,y) in enumerate(zip(a,b)):
            assert x['state']==y['state']
            assert x.get('execution')==y.get('execution')
            if other=='E6M' and i:assert y['observation']['valid']==0 and y.get('masked')
    assert len(scans(data['E6']))==6
    assert data['E6M']['steps'][6].get('masked') and data['E6M']['steps'][6]['observation']['valid']==0
    return len(scans(data['E8']))
def lock(p,items):
    fixed('manifests/'+p+'.lock',''.join(digest(k)+'  '+str(k)+'\n' for k in items).encode())
def check(p):
    subprocess.run(['sha256sum','--quiet','-c','manifests/'+p+'.lock'],check=True)
def freeze_inputs():
    check('entrance-plan')
    base=Path('archive')/release
    fixed('entrance/spec.json',encode(spec())+b'\n')
    prior,_=verify('F01')
    assets=['entrance/sim.cpp','entrance/strategy.hpp','entrance/geometry.py','entrance/Makefile',
            'audit/twin_follow.cpp','entrance/run.py','entrance/spec.json']
    items={k:Path(k) for k in assets}
    items['bin/sim']=Path('entrance/sim')
    for k in ['config/arm.json','baseline/config/p0.json','baseline/config/comparison.json']:items[k]=prior/k
    for s in ['baseline','src']:
        for p in (prior/s).glob('*.hpp'):items[p.relative_to(prior).as_posix()]=p
    for k,p in items.items():
        fixed(base/k,p.read_bytes())
        if k=='bin/sim':(base/k).chmod(0o755)
    fixed(base/'code.lock',''.join(digest(base/k)+'  '+k+'\n' for k in sorted(items)).encode())
    if not (base/'release.json').exists():
        dump(base/'release.json',dict(release=release,lock=digest(base/'code.lock'),created=stamp(),files=len(items)))
    verify(release)
    extra=['manifests/entrance-plan.lock','archive/F01/code.lock',str(base/'code.lock'),'entrance/sim',
           'audit/guard','audit/entry','scripts/batch.py','scripts/metrics.py','scripts/inference.py','scripts/formal.py']
    lock('entrance-settings',assets+extra)
    print('PASS',stamp(),release,digest(base/'code.lock'))
def generate():
    check('entrance-settings')
    geometry.build()
    lock('entrance',['manifests/entrance-settings.lock','data/scenes/lip/worlds.json'])
def execute(n):
    check('entrance-settings');check('entrance')
    assert spec()==read('entrance/spec.json')
    run(name,spec(),workers=max(1,min(int(n),4)))


def effects(table):
    # Axes are complete mother × variant × measured variable.
    W=boot_weights((128,))
    keys=['success','risk','y','looks','gain','time','turn']
    order=sorted(set(x['tag'] for x in table))
    data={k:np.array([[x[f] for f in keys] for x in table if x['tag']==k],float).reshape(128,14,len(keys)) for k in order}
    blocks=[('single',[0,1]),('W64',[2,3]),('W72',[4,5]),('W88',[6,7]),('W112',[8,9]),
            ('distant',[10,11]),('open',[12]),('closed',[13]),('slots',list(range(2,10)))]
    report=[];paired=[]
    contrasts=[('E6','E6M'),('E8','E6'),('E6','E6R'),('E8','E8R'),('E8','R2'),('E8','TBSc')]
    for key,idx in blocks:
        for k,v in data.items():
            Y=v[:,idx]
            st=Y.mean(axis=(0,1))
            cell=dict(section=key,tag=k,mothers=128,episodes=128*len(idx),success_n=int(Y[:,:,0].sum()),risk_n=int(Y[:,:,1].sum()))
            cell.update(zip(keys,st))
            if len(idx)%2==0:
                cell.update(both_n=int(np.sum(Y[:,:,0].reshape(-1,2).sum(1)==2)),pairs=64*len(idx))
            else:cell.update(both_n='',pairs='')
            assert cell['episodes']==len(Y.reshape(-1,len(keys)))
            report.append(cell)
        if key=='slots':
            counts=np.stack([(data[u][:,idx,0]-data[v][:,idx,0]).sum(axis=1) for u,v in contrasts],axis=1)
            pv=dict(zip(contrasts,permutations(counts)));padj=holm(pv)
        for u,v in contrasts:
            d=data[u][:,idx,:]-data[v][:,idx,:]
            vals=d.mean(axis=1)
            boots=W@vals
            r=dict(section=key,ref=u,other=v,mothers=128,episodes=128*len(idx),
                   plus=int((d[:,:,0]>0).sum()),minus=int((d[:,:,0]<0).sum()))
            for j,k in enumerate(keys):
                r[k+'_d']=vals[:,j].mean()
                r[k+'_lo'],r[k+'_hi']=np.percentile(boots[:,j],[2.5,97.5])
            extra=int(np.any(d[:,:,1]>0,axis=1).sum())
            r['added_risk_groups']=extra
            r['risk_upper95']=max(np.percentile(boots[:,1],95),1-.05**(1/128) if extra==0 else -1)
            r['p']=pv[(u,v)] if key=='slots' else ''
            r['p_holm']=padj[(u,v)] if key=='slots' else ''
            paired.append(r)
    save_csv(folder/'strata.csv',report)
    save_csv(folder/'comparisons.csv',paired)
    for r in paired:
        if r['section']=='slots':print(r['ref'],r['other'],r['success_d'],r['risk_d'],r['p_holm'],flush=True)
def audit_part(x,cfg,guard):
    ident=x['id'];where=Path('data/entrance_check')/(ident+'.json.gz')
    seeds=family('lip',ident)
    files={k:path(name,'lip',ident,k) for k in sorted(cfg['methods'])}
    meta={k:digest(f) for k,f in files.items()}
    for k,h in meta.items():assert read(files[k].with_suffix('.ok'))['hash']==h
    seal=sha(encode([x['hash'],meta,digest('manifests/entrance-settings.lock')]))
    if where.exists():
        saved=read(where);assert saved['key']==seal
        return saved['rows']
    trace={k:read(f) for k,f in files.items()}
    records=[]
    for i,w in enumerate(seeds['scenes']):
        out={k:values[i] for k,values in trace.items()}
        common_checks(out)
        # Check that each control implementation obeys the same hidden geometry.
        original=[dict(summary=ep['summary'],steps=[dict(state=a['state'],execution=a.get('execution',[])) for a in ep['steps']]) for ep in out.values()]
        checked=guard(dict(geom=w['geom'],items=original))
        assert len(checked)==len(out)
        for (tag,o),c in zip(out.items(),checked):
            s=o['summary'];pre=scans(o);sts=o['steps'];npeeks=len(pre);extra=[]
            for a in sts:extra.append(a.get('plan',{}).get('extra') or {})
            status=s['status'];risk=int(status in ('contact','uncertified'))
            assert bool(c['contact']+c['uncertified'])==bool(risk)
            if status=='success':assert c['unproved']==0
            if w['kind']=='closed':assert s['roi_after']==0 and status!='success'
            if tag.startswith('E') and i<10 and i>0:
                ref=trace[tag][0]['steps'][0]
                assert ref['plan']==sts[0]['plan'] and ref['observation']==sts[0]['observation']
            y=float(s['y']);dd=next((v['target'] for v in extra if 'target' in v),None)
            nominal_target=dd if dd else next((v['offset'] for v in extra[::-1] if 'offset' in v),None)
            if tag.startswith('E') and tag[-1].isdigit() and dd:
                assert max(np.linalg.norm(np.array(z['target'])-dd) for z in extra if 'target' in z)<1e-8
            d=dict(id=ident,idx=i,tag=tag,kind=w['kind'],width=w['width'],sign=w['orientation'],yaw=w['angle'],near=w['near'],
                   depth=w['depth'],incompatible=w['incompatible'],witness=int('proof' in w and w['proof']['unproved']==0),
                   frames=s['frames'],looks=s['looks'],peeks=npeeks,y=y,success=s['success'],risk=risk,
                   gain=(s['roi_after']-s['roi_init'])/s['roi_total'],time=s['decision_ms']+s['fusion_ms'],
                   turn=c['max_deg'],wire=c['wire'],unproved=c['unproved'],status=status,
                   no_offset=sum(v.get('no_offset',False) for v in extra),
                   layer=max([v.get('layer_points',0) for v in extra]+[0]),
                   commands=s['attempts']+sum(v.get('skipped_requests',0) for v in extra),
                   ox=nominal_target[0] if nominal_target else '',oz=nominal_target[1] if nominal_target else '',
                   file=files[tag].as_posix(),sha=meta[tag])
            records.append(d)
    dump(where,dict(rows=records,key=seal));return records
def stats(n):
    check('entrance-settings');check('entrance')
    process(name,int(n))
    cfg,_=check_all(name);rows=[]
    with Pipe('audit/guard') as g:
        for j,x in enumerate(keys('lip')):
            rows.extend(audit_part(x,cfg,g))
            if j%8==7:print(stamp(),'audited',j+1,len(rows),flush=True)
    assert len(rows)==37632
    save_csv(folder/'measures.csv.gz',rows)
    effects(rows)
    print('PASS',stamp(),'updated all supplementary entrance tables',flush=True)
if __name__=='__main__':
    os.chdir(root)
    arg=sys.argv[1]
    if arg=='smoke':smoke()
    elif arg=='freeze':freeze_inputs();generate()
    elif arg=='run':execute(sys.argv[2])
    elif arg=='stats':stats(sys.argv[2])
    else:raise ValueError('smoke | freeze | run n | stats n')

