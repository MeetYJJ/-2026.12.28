#!/usr/bin/python3
"""Check the first different command, certify optical claims and sample paths."""
import collections,statistics,time
from profiles import *
from relay.compare import phase,first,image,same,exact_actions
from relay.proof import recheck

def info(row):
    return (row.get('plan') or {}).get('extra') or {}
def describe(o):
    cmd=o['method'];sx=cmd.get('swing',{})
    entry='swing' in cmd or 'relay' in cmd
    u=o['summary'];r=o['steps']
    c,k=first(o,'commit'),first(o,'steer')
    i=0;total=0;flight=False;deny=0;check=0;cells=0;caps=0;last=-1;steps=0;maxd=0
    releases=forced=0;fan=cen='';directions=[];examples=[]
    for t,z in enumerate(r):
        ex=info(z)
        if entry and phase(z) in ('scan','commit'):
            assert t==i and z['state']['feed']==0.
            total+=ex['near_pixels']
            assert total==ex['near_total']
            fan=ex.get('fan_slack','');cen=ex['center_slack']
            good=not total or sx.get('revoke',False) or (sx.get('fan',False) and fan>1.e-6)
            assert ex['eligible']==(t>0 and cen>1.e-6 and good)
            assert (phase(z)=='commit')==(t==8 or ex['eligible'])
            if t==c:
                releases=int(ex['released'])
                assert releases==ex['eligible']
                if releases:assert ex['axis']==[0.,0.]
                forced=int(not releases and ex['found'])
                if not releases and not ex['found']:
                    assert u['status']=='stuck' and ex['stop']=='missing_support'
            else:
                stagger=cmd.get('relay',sx)['stagger']
                assert ex['scheduled']==([0,2,4,6,7,5,3,1][i] if stagger else i)
                directions.append(str(z['plan'].get('terms',{}).get('sector',-1)))
            i+=1
        if z['state']['tip'][1]>=66.:flight=True
        active=bool(phase(z)=='steer' and total and sx.get('slide') and not sx.get('open') and not flight)
        assert active==('envelope' in ex)
        if active:
            steps+=1
            y=ex['envelope'];p=z['plan']
            assert y['tests']==y['denials']+int(p['chosen']>=0)
            assert y['tests']<=p['n_path'] and y['denials']>=y['limits']
            if p['chosen']>=0:assert p['terms']['room_ok'] and z['execution']
            cells+=y['cells'];caps+=y['limits'];check+=y['tests'];deny+=y['denials']
            maxd=max(maxd,y['max_depth'])
            if y['denials']:
                if last<0:last=t
                assert y['order']>=0 and y['reason'] in ['support','depth','count']
                examples.append(dict(tick=t,chosen=p['chosen'],status=p['status'],**y))
    if k>=0 and entry:
        assert c>=0 and k==c+(1 if releases or sx.get('slide') else 6)
    return dict(status=u['status'],success=u['success'],risk=int(u['status'] in ['contact','uncertified']),
        commit=c,steer=k,scans=len(directions),sectors=' '.join(directions),near=total,
        release=releases,forced=forced,slack=cen,fan=fan,envelopes=steps,tests=check,denied=deny,
        cells=cells,limits=caps,max_depth=maxd,first_block=last,frames=u['frames'],q=u['q_motion'],
        spool=u['sum_abs_spool'],seen=u['roi_after'],y=u['y'],attempts=u['attempts']),examples
def proofs(probe,w,z,group,optic=None):
    # A pose list may be common to different order/threshold interventions.
    # A single re-observation audits all such branches. The commands must
    # still be submitted separately even if several are equal.
    requests=collections.defaultdict(list);traces=[]
    for t,o in z.items():
        if 'relay' in o['method'] or 'swing' in o['method']:
            poses=tuple(tuple(a['state']['q']) for a in o['steps'] if phase(a) in ('scan','commit'))
            assert poses
            requests[poses].append(t)
    for poses,tags in requests.items():
        paths=[]
        for t in tags:
            for st in z[t]['steps']:
                if 'envelope' in info(st) and st.get('execution'):
                    path=[st['state']]+[q['command'] for q in st['execution']]
                    paths.append([dict(q=a['q'],feed=a['feed']) for a in path])
        data=dict(scene=dict(geom=w['geom']),poses=poses)
        s=probe(dict(data,paths=paths))
        assert s['paths']==len(paths) and s['edges']==sum(len(path)-1 for path in paths)
        assert s['centers']==s['edges']*385 and len(s['steps'])==len(poses)
        for t in tags:
            assert group[t]['near']==s['near']
            for row,v in zip(z[t]['steps'],s['steps']):
                x=info(row)
                assert x['near_pixels']==v['near']
                assert abs(x['center_slack']-v['center'])<1.e-8
                if 'fan_slack' in x:assert abs(x['fan_slack']-v['fan'])<1.e-8
        pixels=0
        if optic:
            d=recheck(optic(data),w['geom'])
            assert d['near']==s['near'] and d['cells']==s['support']
            pixels=d['pixels']
        traces.append(dict(methods=' '.join(sorted(tags)),scans=len(poses),rays=pixels,
              min_sample=s.get('min_sample',''),**{k:v for k,v in s.items() if k not in ['steps','min_sample']}))
    return traces
def pairwise(raw,x,ref=None):
    # The first unequal command identifies the intervention. Fixed
    # entry prefixes and steering prefixes are checked independently.
    comparisons=[]
    for i,t in enumerate(GATES):
        for j,b in [(1,'order'),(2,'fan'),(4,'slide')]:
            if not i&j:continue
            other=GATES[i-j]
            if t in x and other in x:comparisons.append((t,other,b))
    if ref is not None:
        comparisons.extend([(ref,t,'rear') for t in ['S'+g for g in CHASE]])
        comparisons.extend([(ref,'Revoke','revoke'),(ref,'Open','open')])
    rows=[]
    for t,v,b in comparisons:
        a,c=raw[t],raw[v];u,w=x[t],x[v]
        n=0
        for h,l in zip(a['steps'],c['steps']):
            if h.get('execution')!=l.get('execution'):break
            n+=1
        equal=int(n==len(a['steps'])==len(c['steps']) and u['status']==w['status'])
        if equal:exact_actions(a,c)
        else:same(a,c,min(n,len(a['steps'])-1,len(c['steps'])-1))
        if b=='rear':
            assert (u['commit'],u['steer'],u['release'])==(w['commit'],w['steer'],w['release'])
            assert equal or 0<=u['steer']<=n
        elif b in ('slide','open'):
            assert (u['commit'],u['release'])==(w['commit'],w['release'])
            assert equal or 0<=u['commit']<n
            if not equal and b=='open' and 'swing' in a['method'] and a['method']['swing']['slide']:
                assert 0<=u['first_block']<=n
        elif b in ('fan','revoke'):
            diff=[i for i in (w['commit'],u['commit']) if i>=0]
            assert equal or (diff and min(diff)<=n)
            if u['release']==w['release'] and u['commit']==w['commit']:assert equal
        rows.append(dict(ref=t,other=v,change=b,same=equal,first=-1 if equal else n,actual=u['first_block'],
           success=u['success']-w['success'],risk=u['risk']-w['risk'],scans=u['scans']-w['scans']))
    return rows

def group_raw(name,k,ident,source,ref,probe,optic=None):
    g=family(name,ident);f=g['type']
    out=[[],[],[],[]]
    raw={t:read(o['file']) for t,o in source.items()}
    for i,w in enumerate(g['scenes']):
        desc=dict(id=ident,idx=i,family=f,n=w['n'],width=w['width'],entry=w.get('entrance',''),kind=w.get('kind','passage'))
        z={t:u[i] for t,u in raw.items()}
        x={}
        base=4 if f.startswith('pair') else (1 if k=='pin' else (8 if k=='twin' else 0))
        for t,o in z.items():
            if base and i>=base:
                assert image(o['steps'][0])==image(raw[t][i-base]['steps'][0])
            x[t],cases=describe(o)
            out[0].append(dict(**desc,tag=t,**x[t],file=source[t]['file'],sha=source[t]['hash']))
            for d in cases:out[3].append(dict(**desc,tag=t,**d))
        for r in pairwise(z,x,ref):out[1].append(dict(**desc,**r))
        for a in proofs(probe,w,z,x,optic if i in (0,1,4,8) else None):out[2].append(dict(**desc,**a))
    return out
def assemble(k):
    name=NAMES[k];d=Path('analysis')/name
    cfg0,index=check_all(name);job=setup(k)
    assert all(job[x]==cfg0[x] for x in job)
    ref=choices()['choice'] if k not in ['dev','val'] else None
    group=collections.defaultdict(dict)
    for x in index:group[x['id']][x['tag']]=x
    folder=Path('review/swing_samples')/name
    sources=[digest(f) for f in ('swing/record.py','swing/profiles.py','swing/verify','relay/inspect','relay/proof.py','relay/compare.py','audit/depth.py')]
    types=set();out=[[],[],[],[]];last=0.
    with Pipe('swing/verify') as probe,Pipe('relay/inspect') as optic:
        for j,(ident,source) in enumerate(sorted(group.items())):
            f=ident.split('_')[0];extra=f not in types
            assert set(source)==set(job['methods'])
            assert all(digest(v['file'])==v['hash'] for v in source.values())
            file=folder/(ident+'.json.gz');types.add(f)
            key=sha(encode([sources,source,extra,digest(fpath(name,ident)),ref]))
            if file.is_file():
                a=read(file);assert key==a['key'] and sha(encode(a['body']))==a['hash']
                val=a['body']
            else:
                val=group_raw(name,k,ident,source,ref,probe,optic if extra else None)
                dump(file,dict(body=val,key=key,hash=sha(encode(val))))
            for x,y in zip(out,val):x.extend(y)
            if time.monotonic()-last>58:
                print(stamp(),name,'optics',j+1,'/',len(group),'paths',len(out[2]),'rejecting steps',len(out[3]),flush=True)
                last=time.monotonic()
    assert len(out[0])==checked(name)['n']
    for label,rows in zip(['actions','matched','support','rejections'],out):
        if rows:save_csv(d/(label+'.csv.gz'),({k:r[k] for k in sorted(r)} for r in rows))
        else:atomic(d/(label+'.csv.gz'),gzip.compress(b'id,idx,tag,tick\n',mtime=0))
    a=collections.defaultdict(list)
    for r in out[0]:
        s={'far':'absent','joint':'near'}.get(r['kind'],r['kind'])
        for g in [('all','all'),(r['family'],'all'),('all',s),(r['family'],s)]:a[g+(r['tag'],)].append(r)
    totals=[]
    for (fam,entry,t),v in sorted(a.items()):
        row=dict(family=fam,entry=entry,tag=t,n=len(v),turns=sum(w['steer']>=0 for w in v),
              commit=sum(w['commit']>=0 for w in v),prevented=sum(w['denied']>0 for w in v),
              guarded=sum(w['envelopes']>0 for w in v),contact=sum(w['status']=='contact' for w in v))
        row.update({key:sum(w[key] for w in v) for key in 'release forced tests denied limits success risk cells'.split()})
        row.update({key:statistics.mean(w[key] for w in v) for key in 'frames scans q spool seen attempts'.split()})
        totals.append(row)
    save_csv(d/'switch.csv',totals)
    groups=collections.defaultdict(list)
    for r in out[1]:
        for f in ('all',r['family']):groups[r['ref'],r['other'],f].append(r)
    rows=[]
    for (t,v,f),rs in sorted(groups.items()):
        row=dict(ref=t,other=v,family=f,n=len(rs),same=sum(r['same'] for r in rs),change=rs[0]['change'])
        for y in ['success','risk']:
            row[y+'_plus']=sum(r[y]>0 for r in rs);row[y+'_minus']=sum(r[y]<0 for r in rs)
        rows.append(row)
    save_csv(d/'contrasts.csv',rows)
    cert={key:sum(w[key] for w in out[2]) for key in ['paths','edges','centers','valid','rays','support']}
    cert.update(traces=len(out[0]),agreements=len(out[1]),worst=max(x['error'] for x in out[2]),
                spare=min((r['min_sample'] for r in out[2] if r['valid']),default=None))
    assert sum(r['denied'] for r in out[0])==sum(r['denials'] for r in out[3])
    dump(d/'credit.json',cert)
    print('PASS',stamp(),name,cert,flush=True)

