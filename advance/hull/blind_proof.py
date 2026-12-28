#!/usr/bin/python3
"""Verify full sensor/command prefixes, sweep witnesses, and dense-cone separation."""
from blind_trace import *
from math import fsum
def dot(a,b):return fsum(x*y for x,y in zip(a,b))
def separation(cam,normal,pin):
    o,y,z=[cam[k] for k in ('p','f','up')]
    x=[y[1]*z[2]-z[1]*y[2],y[2]*z[0]-z[2]*y[0],y[0]*z[1]-z[0]*y[1]]
    assert abs(dot(normal,normal)-1.)<1.e-12
    # Every ray lies in the positive cone of the four image-plane corners.
    ex=max(dot(normal,[a+sx*b+sz*c for a,b,c in zip(y,x,z)]) for sx in (-1.10,1.10) for sz in (-.825,.825))
    assert ex<1.e-11
    dist=min(dot(normal,[a-b for a,b in zip(p,o)]) for p in [pin['c'],pin['h']])-pin['radius']
    # Roundoff guard for a slight positive residual multiplied by the 600 mm
    # camera range. This does not change the registered 0.01 mm test.
    assert dist>=.01 and dist-600.*max(ex,0.)>0
    return ex,dist
def reobserve(w,f):
    o,D=depth.rays(f);y=np.array(f['range']);dist=np.full(len(D),np.inf)
    for a in w['geom']:
        (depth.box if a['radius']==0 else depth.pipe)(dist,o,D,a)
    dist[(dist>600)|(dist<=0)]=-1.
    assert np.isfinite(y).all() and np.isfinite(dist).all()
    diff=abs(dist-y)
    m=float(diff.max())
    assert m<1.e-6,m
    return m
def frame_key(f):
    # World audit values are deliberately excluded. They are available to
    # the independent monitor only and may change before a contact.
    g=without_time({k:v for k,v in f.items() if k not in ['execution','dy']})
    g['commands']=[v['command'] for v in f.get('execution',[])]
    return sha(encode(g))
def sensor_row(i,t,b,v):
    return dict(idx=i,tag=t,frame=b,hash=sha(encode(v['range'])),keys=frame_key(v),
                valid=v['observation']['valid'],pixels=len(v['range']))
def run_one(i,spec,items,original,guard):
    w=spec['scenes'][i]
    info=spec['claims'].get(str(i),{})
    rows=[];proofs=[];rays=[];guards=[]
    for t in controls():
        file=entry(data,i,t)
        meta=items[i,t]
        assert read(file.with_suffix('.ok'))==meta and digest(file)==meta['digest']
        o=read(file)
        validate(o);s=o['summary']
        g=guard(dict(geom=w['geom'],items=[trial(o)]))[0]
        assert not g['unproved'] and g['contact']==int(s['status']=='contact') and g['uncertified']==int(s['status']=='uncertified')
        guards.append(dict(idx=i,tag=t,**g))
        a=original[t]['steps']
        b=o['steps']
        diffs=[]
        for j,f in enumerate(b):
            v=sensor_row(i,t,j,f)
            v['error']=reobserve(w,f)
            if j<len(a):
                z=np.array(a[j]['range'])!=f['range']
                diffs.append(int(z.sum()))
                v['different']=diffs[-1]
                v['same_command_and_input']=int(frame_key(a[j])==v['keys'])
            else:
                v['different']='';v['same_command_and_input']=''
            rays.append(v)
        v=b[-1].get('execution') or [{}]
        k=t.replace('Plus','')
        owner=int(k in info)
        cert={}
        if k in A:
            # The shared offline checker calls the cylindrical object 'pin'.
            # This benchmark labels it 'hidden'. Match this label only in a
            # copy for the analytic margin, and cross-check via the end cap.
            subject=dict(w,geom=[dict(h,tag='pin') if h['tag']=='hidden' else h for h in w['geom']])
            cert=proof(subject,o)
            q=b[8]['plan']['extra']
            assert cert['positive']==q['gate_ok']
            if i:
                d=q['certified_d'];point=w['hidden']['c']
                assert len([p for p in w['geom'] if p['tag']=='hidden'])==1
                assert math.hypot(*d)<math.hypot(point[0],point[2])
                expected=math.hypot(d[0]-point[0],d[1]-point[2])-30.02-.11*math.hypot(*d)-w['hidden']['radius']
                assert abs(cert['true_margin']-expected)<1.e-8
        loc=float('inf')
        if owner:
            assert len(b)==10 and len(diffs)==10 and sum(diffs)==0
            assert s['status']=='contact' and v[-1]['obj']==len(w['geom'])-1
            assert s['actions']==10 and s['feed']>=2. and s['feed']<24.
            assert cert['positive'] and cert['true_margin']<0
            for j,r in enumerate(info[k]['separation']):
                aa,bb=a[j],b[j]
                assert frame_key(aa)==frame_key(bb)
                h,u=separation(bb['state']['cam'],r['normal'],w['hidden'])
                assert abs(u-r['slack'])<1.e-8
                loc=min(loc,u)
                proofs.append(dict(idx=i,tag=t,frame=j,slack=u,corner=h,normal=r['normal'],
                   prior=str(entry(data,0,t)),other=str(file),digest=frame_key(bb)))
            if t.endswith('Plus'):
                flag=q['consistency']
                assert not flag['surface'] and not flag['disk'] and not flag['stopped']
        rows.append(dict(idx=i,tag=t,targeted=owner,kind=w['kind'],cert=cert.get('positive',''),
                   asserted=cert.get('margin',''),truth=cert.get('true_margin',''),cone_sep=loc if owner else '',
                   status=s['status'],risk=int(s['status'] in ('contact','uncertified')),contact=int(s['status']=='contact'),
                   success=s['success'],feed=s['feed'],y=s['y'],frames=s['frames'],q=s['q_motion'],motion=s['sum_abs_spool'],
                   first_difference=next((j for j,x in enumerate(diffs) if x),-1),
                   different_first_ten=sum(diffs[:10]),matched_frames=min(10,len(diffs)),object=v[-1].get('obj',''),
                   segment=(1+v[-1]['link'] if 'link' in v[-1] else ''),file=str(file),source=meta['digest']))
        print('CHECK',stamp(),i,t,s['status'],len(rays),flush=True)
    return dict(results=rows,depth=rays,separation=proofs,arc=guards)
def verify_all():
    for q in ('hull-blind-plan','hull-blind','hull-grid','hull-blind-runtime'):verify_lock(q)
    ins=['manifests/'+q+'.lock' for q in ('hull-blind-plan','hull-blind','hull-grid','hull-blind-runtime')]
    ins+=['hull/blind_proof.py','hull/check.py',str(data/'index.json')]
    verified=sha(encode({p:digest(p) for p in ins}))
    spec=read(data/'spec.json');items={(a['idx'],a['tag']):a for a in read(data/'index.json')}
    assert len(items)==65
    for a in items.values():assert digest(a['path'])==a['digest']
    original={t:read(entry(data,0,t)) for t in controls()}
    compiled=collections.defaultdict(list)
    with Pipe('audit/arc_guard') as guard:
        for i,w in enumerate(spec['scenes']):
            dest=out/('checked_%02d.json.gz'%i)
            if dest.exists():
                q=read(dest);assert q['lock']==verified and sha(encode(q['data']))==q['hash']
                parts=q['data']
            else:
                parts=run_one(i,spec,items,original,guard)
                dump(dest,dict(lock=verified,data=parts,hash=sha(encode(parts))))
            for k,values in parts.items():compiled[k]+=values
    for k,values in compiled.items():save_csv(out/(k+'.csv'),values)
    assert len(compiled['separation'])==160 and all(int(x['success'])==1 for x in compiled['results'] if x['idx']==0 and x['tag'].replace('Plus','') in A)
    dump(out/'proof.json',dict(hash=verified,inputs={p:digest(p) for p in ins},episodes=len(compiled['results']),
            paired_roles=len(compiled['separation'])//10,frames=len(compiled['depth']),
            ranges=sum(x['pixels'] for x in compiled['depth']),error=max(x['error'] for x in compiled['depth']),
            edges=sum(x['steps'] for x in compiled['arc']),witnesses=5,
            outputs={k:digest(out/(k+'.csv')) for k in compiled}))
    print('PASS',stamp(),read(out/'proof.json'),flush=True)
if __name__=='__main__':
    os.chdir(root);verify_all()
