#!/usr/bin/python3
"""Paired action histories. Offline endpoint-plane tests use hidden geometry."""
from design_sil import *
import portholes

def attrs(v):
    return (v.get('plan',{}).get('extra') or {})
def state(v):
    return {k:v.get(k) for k in ('state','points','seen','new','observation','masked')}
def moves(z):
    return [x['command'] for x in z.get('execution',())]
def no_time(x):
    if isinstance(x,dict):return {k:no_time(t) for k,t in x.items() if not k.endswith('_ms')}
    if isinstance(x,list):return [no_time(v) for v in x]
    return x
def paired(z,ref):
    a=z['Dual']['steps'][0];p=z['Pair']['steps']
    assert len({o['stream'] for o in z.values()})==1
    for tag,o in z.items():
        v=o['steps']
        assert state(a)==state(v[0])
        data=attrs(v[0])
        if 'advice' in data:assert no_time(data['advice'])==no_time(a['plan'])
        for t,row in enumerate(v):
            if 'plan' not in row:continue
            if o['method']['method']!='Survey':continue
            mode=attrs(row)['phase']
            if mode=='side':
                assert row['state']['feed']==0
                assert row['plan'].get('ds') in (None,0)
                if moves(row):
                    cmd=moves(row)[-1]
                    assert cmd['feed']==0
                    assert attrs(row)['target']==attrs(row)['schedule'][t]
            if mode=='reset':
                if moves(row):
                    cmd=moves(row)[-1]
                    assert cmd['feed']==2 and cmd['q']==[0.]*10
            if mode=='steer':
                assert row['state']['feed']>=2.
        if tag in PHASES:
            assert not o['method'].get('mask_peek')
        if tag in ['Masked','PMute','VMute']:
            rhs=z[{'VMute':'Vertical','PMute':'Pair','Masked':ref}[tag]]['steps']
            for i in range(3):
                if len(rhs)<=i or len(v)<=i:
                    assert len(rhs)==len(v)
                    break
                assert v[i]['state']==rhs[i]['state'] and v[i].get('execution')==rhs[i].get('execution')
                if i==0 or (tag=='Masked' and i==1):assert state(v[i])==state(rhs[i])
                else:
                    assert v[i]['masked'] and not v[i]['observation']['valid'] and not rhs[i].get('masked')
            if len(rhs)>3 and len(v)>3:
                assert v[3]['state']==rhs[3]['state'] and v[3]['observation']==rhs[3]['observation']
                assert not any(r.get('masked') for r in v[3:])
        if tag in ['S'+t for t in CHASE]:
            rhs=z[ref]['steps']
            for i in range(4):
                if len(rhs)<=i or len(v)<=i:
                    assert len(rhs)==len(v)
                    break
                assert state(v[i])==state(rhs[i])
                if i<3:
                    assert v[i].get('execution')==rhs[i].get('execution')
                    assert no_time(v[i]['plan'])==no_time(rhs[i]['plan'])
    c=z['Adjust']['steps']
    assert no_time(p[0]['plan'])==no_time(c[0]['plan'])
    assert p[0].get('execution')==c[0].get('execution')
    if len(p)>1:
        assert state(p[1])==state(c[1])
        assert attrs(c[1])['revised']==(attrs(c[1])['target']!=attrs(p[1])['target'])
        if not attrs(c[1])['revised']:
            assert len(c)==len(p)
            assert all(state(x)==state(y) and x.get('execution')==y.get('execution') for x,y in zip(c,p))
            assert z['Pair']['summary']['status']==z['Adjust']['summary']['status']
def count_valid(b):return b['reasons'].get('ok',0)
def result(o):
    v=o['steps'];s=o['summary'];extra=[attrs(t) for t in v]
    looks=[t['target'] for t in extra if t.get('phase')=='side']
    count=len(looks);consult=[z['advice'] for z in extra if 'advice' in z]
    revised=[int(z['revised']) for z in extra if z.get('revised') is not None]
    marked=next((i for i,z in enumerate(extra) if z.get('phase')=='steer'),-1)
    p=[i for i,t in enumerate(extra) if t.get('phase') in ('side','reset')]
    def add(k):return sum(z.get(k,0) for z in extra)
    gained=[z['gain'] for z in extra if 'gain' in z]
    return dict(success=s['success'],risk=int(s['status'] in ['contact','uncertified']),status=s['status'],frames=s['frames'],
        q=s['q_motion'],spool=s['sum_abs_spool'],feed=s['feed'],actions=s['actions'],y=s['y'],roi=s['roi_after']-s['roi_init'],
        one=looks[0] if count else '',two=looks[1] if count>1 else '',sector=' '.join(map(str,looks)),
        intended=extra[0].get('intended',''),revised=max(revised) if revised else '',scans=count,
        masked=sum(int(bool(t.get('masked'))) for t in v),steer=marked,
        initial=extra[0].get('initial',''),gain0=gained[0] if gained else '',gain=gained[-1] if gained else '',
        sx=extra[0].get('slope',['',''])[0],sz=extra[0].get('slope',['',''])[1],
        final_x=extra[1]['slope'][0] if len(gained)>1 else '',final_z=extra[1]['slope'][1] if len(gained)>1 else '',
        readings=sum(t['observation']['valid'] for t in v[1:count+1]),
        points=v[count]['points']-v[0]['points'] if len(v)>count else '',
        first_point=v[1]['points']-v[0]['points'] if count and len(v)>1 else '',
        second_point=v[2]['points']-v[1]['points'] if count>1 and len(v)>2 else '',
        calls=len(consult),plans=sum(a['n_path'] for a in consult),trials=sum(a['trials'] for a in consult),
        valid=sum(count_valid(a) for a in consult),attempts=s['attempts'],paths=s['paths'],
        side_ms=sum(v[i].get('decision_ms',0.) for i in p),consult_ms=add('advice_ms'),cone_ms=add('cones_ms'),
        online_ms=s['decision_ms']+s['fusion_ms'])
def passages(o,w,kind):
    if kind in ('port','coil'):return {},[]
    gates=[]
    if o['summary']['success']:
        arm,xyz=portholes.shape(o['steps'][-1]['state'])
        for g in w['gates']:
            val,pts=portholes.classify(arm,xyz,g,kind!='rail')
            assert len(pts)==val['crossings']
            gates.append(val)
        assert len(gates)==w['n']
    return dict(through=int(bool(gates) and all(z['proper'] for z in gates)),
            ambiguity=int(any(z['ambiguous'] for z in gates)),out=int(any(z['side_out'] or z['end_out'] for z in gates))),gates
def group(name,label,files,ref):
    w=family(name,label);kind=w['type']
    raw={tag:read(x['file']) for tag,x in files.items()}
    main=[];cuts=[]
    for j,b in enumerate(w['scenes']):
        z={tag:vv[j] for tag,vv in raw.items()}
        paired(z,ref)
        for tag,o in z.items():
            validate(o)
            h=dict(id=label,idx=j,stream=o['stream'],tag=tag,family=kind,n=b['n'],width=b['width'])
            check0,parts=passages(o,b,kind)
            main.append(dict(**h,**result(o),**check0,file=files[tag]['file'],sha=files[tag]['hash']))
            for g in parts:cuts.append(dict(**h,**g))
    return main,cuts
def assemble(k):
    name=NAME[k]
    cfg0,records=check_all(name)
    ref=selected()['choice'] if k not in ('val','dev') else 'Vertical'
    roster={(v['id'],v['tag']):v for v in records}
    rows=[];planes=[];start=time.monotonic()
    codes=[digest(p) for p in ('sil/record.py','audit/portholes.py','manifests/sil.lock')]
    for _,t in cases(cfg0):
        f=t['id'];files={k:roster[f,k] for k in sorted(cfg0['methods'])}
        for d in files.values():assert digest(d['file'])==d['hash']
        shared=sha(encode([t,codes,files,ref]))
        dst=Path('data/sil_checks')/name/(f+'.json.gz')
        if dst.exists():
            it=read(dst);assert it['lock']==shared and it['digest']==sha(encode(it['obj']))
            a,b=it['obj']
        else:
            a,b=group(name,f,files,ref)
            dump(dst,dict(lock=shared,obj=[a,b],digest=sha(encode([a,b]))))
        rows+=a;planes+=b
        if time.monotonic()-start>60:
            print(stamp(),name,f,len(rows),'paired',len(planes),'planes',flush=True)
            start=time.monotonic()
    assert len(rows)==checked(name)['n']
    out=Path('analysis')/name
    save_csv(out/'actions.csv.gz',rows)
    if planes:save_csv(out/'crossings.csv.gz',planes)
    totals=[]
    for tag in sorted(cfg0['methods']):
        part=[x for x in rows if x['tag']==tag]
        for slot in ['all']+sorted({x['family'] for x in part}):
            matched=[x for x in part if slot=='all' or x['family']==slot]
            z=dict(tag=tag,family=slot,n=len(matched))
            for field in 'success risk through ambiguity out revised calls trials valid plans scans masked'.split():
                v=[t[field] for t in matched if t.get(field,'')!='']
                z[field]=sum(v) if v else ''
            for field in ('initial gain0 gain first_point second_point readings points q spool roi frames attempts paths '
                          'consult_ms cone_ms side_ms online_ms').split():
                v=[t[field] for t in matched if t.get(field,'')!='']
                z[field]=statistics.mean(v) if v else ''
            totals.append(z)
    save_csv(out/'scope.csv',totals)
    print('PASS',stamp(),name,len(rows),'matched action records',len(planes),'planes',flush=True)

