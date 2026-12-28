#!/usr/bin/python3
"""Exhaust one-decision changes for ALL confirmatory failures of R2."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
from paired_build import without_time
from replays import subset
group='confirm'
loc=Path('data/redirect')
where=Path('analysis/redirect')
exe='audit/intervene'
def failures():
    rows=list(get_csv('analysis/confirm/events.csv.gz'))
    items=sorted([r for r in rows if r['tag']=='R2'],key=lambda r:(r['id'],int(r['idx'])))
    full=[r for r in rows if r['tag']=='H0']
    assert len(items)==len(full)==43
    assert sum(int(r['valid']) for r in full)==42384
    return items
def sources(x):
    cfg=read('data/confirm/run.json')
    name=x['id'];k=int(x['idx']);key=name+'_%02d'%k
    raw=Path(x['file']);assert digest(raw)==x['file_sha']
    item=read(raw)[k]
    w=family('test',name)['scenes'][k]
    j=task_request(cfg,'R2','test',x,k,w)
    assert j['stream']==item['stream']
    full=path(group,'test',name,'H0')
    assert digest(full)==read(full.with_suffix('.ok'))['hash']
    ref=read(full)[k]
    j['exhaustive']=cfg['methods']['H0']
    return key,item,ref,j
def check_trajectory(stored,test):
    a,b=(without_time(r['summary']) for r in (stored,test))
    if stored['method']['method']=='R2':
        # H0 materializes all slots. These counts describe computation.
        for name in ('attempts','valid'):assert a.pop(name)<=b.pop(name)
    assert a==b
    for a,b in zip(stored['steps'],test['steps']):
        for name in ['state','seen','new','observation','execution','points']:
            assert a.get(name)==b.get(name),name
def entry(sim,x):
    key,ref,h,j=sources(x);v=sim(dict(j,list=True))
    validate(v);check_trajectory(h,v);check_trajectory(ref,v)
    n=0
    for i,t in enumerate(v['steps']):
        if 'plan' not in t:continue
        p=t['plan'];z=p['extra'];items=z.get('alternatives',[])
        assert z['chosen_order']==ref['steps'][i]['plan']['extra']['slot']
        assert len(items)==len(set(c['order'] for c in items))==p['reasons']['ok']
        assert sorted([c['rank'] for c in items])==list(range(len(items)))
        assert len(items)==h['steps'][i]['plan']['reasons']['ok']
        n+=len(items)
    assert n==h['summary']['valid']
    return key,ref,v,j
def one(sim,j,ref,step,c,selected,full=False):
    orig=c['order']==selected
    if orig:v=ref
    else:
        v=sim(dict(j,at=step,order=c['order'],full=full));validate(v)
        prefix=ref['steps'][:step];subset(prefix,v['steps'][:step])
        a=ref['steps'][step];b=v['steps'][step]
        for k in ['state','seen','new','points','observation']:
            subset(a[k],b[k])
        assert b['plan']['extra']['forced']==c['order']
    t=v['steps'][step];p=t['plan'];s=v['summary'];m=t.get('execution')
    if m:
        assert m[-1]['command']['q']==c['q'] and p['u']==c['u']
    else:
        assert s['status']=='path_budget' and not orig
    tail=v['steps'][step:]
    routesum=dict(selected=int(orig),forced_status=p['status'],bridges=p.get('bridges',-1),
                  executed=int(bool(m)),arrived=int(len(tail)>1),status=s['status'],success=s['success'],
                  risk=int(s['status'] in ['contact','uncertified']),y=s['y'],frames=s['frames'],
                  next_gain=tail[1]['new'] if len(tail)>1 else 0,net_gain=s['roi_after']-t['seen'],
                  max_angle=s['max_deg'],max_spool=s['max_spool'])
    return dict(outcome=routesum,steps=tail,summary=s)
def smoke():
    candidates=failures();seen=set();m=0
    with Pipe(exe) as sim:
        for x in candidates:
            if x['status'] in seen:continue
            seen.add(x['status'])
            key,ref,v,j=entry(sim,x)
            n=0
            for i,t in enumerate(v['steps']):
                if 'plan' not in t:continue
                z=t['plan']['extra']
                if i not in (0,6,len(v['steps'])-1):continue
                for c in z.get('alternatives',[])[:2]:
                    a=one(sim,j,ref,i,c,z['chosen_order']);n+=1
                    if not a['outcome']['selected'] and i==6:
                        b=one(sim,j,ref,i,c,z['chosen_order'],True)
                        subset(a,b)
            print('PASS',key,x['status'],n,'forcing/control comparisons',flush=True);m+=n
    assert m and len(seen)==4
def freeze():
    sources0=['manifests/final-inputs.lock','archive/F01/code.lock',exe,exe+'.cpp','audit/intervene.py',
              'analysis/confirm/events.csv.gz','data/confirm/index.json','docs/失效与单次转向复核.md',
              'scripts/metrics.py','scripts/batch.py','scripts/replays.py','scripts/paired_build.py']
    fixed('manifests/redirect.lock',''.join(digest(f)+'  '+f+'\n' for f in sources0).encode())
def verified():
    f=Path('manifests/redirect.lock')
    for s in f.read_text().splitlines():
        h,p=s.split('  ',1);assert h==digest(p),p
    return digest(f)
def run():
    loc.mkdir(parents=True,exist_ok=True)
    handle=(loc/'guard.lck').open('w')
    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
    code=verified()
    records=[];n=0;new=0;timer=0
    with Pipe(exe) as sim,(loc/'events.jsonl').open('a',buffering=1) as logs:
        for x in failures():
            key,ref,v,j=entry(sim,x)
            source=sha(encode([j,x['file_sha'],code]))
            base=loc/'parts'/key
            for i,t in enumerate(v['steps']):
                if 'plan' not in t:continue
                pl=t['plan']['extra']
                bank=pl.get('alternatives',[])
                mark=base/('%02d.ok'%i);dest=base/('%02d.json.gz'%i)
                idx=dict(key=key,id=x['id'],idx=int(x['idx']),status=x['status'],source=source,tick=i,file=str(dest),
                         selected=pl['chosen_order'],n=len(bank))
                if mark.exists():
                    stored=read(mark);assert all(stored[k]==z for k,z in idx.items())
                    assert stored['sha']==digest(dest)
                else:
                    samples=[]
                    for c in bank:
                        r=one(sim,j,ref,i,c,pl['chosen_order'])
                        samples.append(dict(choice=c,**r))
                    dump(dest,dict(origin=x['file'],origin_sha=x['file_sha'],meta=idx,items=samples))
                    stored=dict(idx,sha=digest(dest))
                    fixed(mark,encode(stored)+b'\n')
                    new+=len(bank)
                    logs.write(encode(dict(stored,utc=stamp())).decode()+'\n')
                records.append(stored);n+=len(bank)
                if time.monotonic()-timer>=60:
                    print(stamp(),key,i,n,'/ 42384 resumed and new',new,'new',flush=True)
                    timer=time.monotonic();resource()
    assert n==42384 and len(records)==735
    fixed(loc/'index.json',encode(records)+b'\n')
    print('PASS',stamp(),n,len(records),flush=True)
def report():
    verified();rows=[];states=[];groups=collections.defaultdict(list)
    for x in read(loc/'index.json'):
        p=Path(x['file']);assert digest(p)==x['sha']
        el=read(p);assert len(el['items'])==x['n']
        assert digest(el['origin'])==el['origin_sha']
        key=x['key'];tick=x['tick'];a=el['items']
        place={k:x[k] for k in ['key','id','idx','tick']}
        r0=dict(place,original=x['status'],file=str(p),sha=x['sha'])
        found=0
        for i,v in enumerate(a):
            c=v['choice'];o=v['outcome']
            assert 0<=c['order']<135 and len(v['steps'])>=1
            if not o['selected']:assert v['steps'][0]['plan']['extra']['forced']==c['order']
            assert o['selected']==(c['order']==x['selected'])
            assert v['summary']['success']==o['success']
            if o['selected']:
                found+=1;assert not o['success'] and o['status']==x['status']
            w=dict(r0,item=i,slot=c['order'],dx=c['u'][0],dz=c['u'][1],
                   **{k:c[k] for k in ['rank','ds','origin','score','gap']},**o)
            rows.append(w);groups[key].append(w)
        assert found==int(x['selected']>=0)
        good=sorted([v['choice'] for v in a if v['outcome']['success']],key=lambda c:c['rank'])
        states.append(dict(r0,legal=len(a),alternatives=len(a)-found,rescued=len(good),
                         best_rank=good[0]['rank'] if good else -1,best_slot=good[0]['order'] if good else -1))
    assert len(rows)==42384 and len(states)==735 and len(groups)==43
    cases=[]
    for k,items in sorted(groups.items()):
        ident=items[0];original=ident['original']
        keep=[v for v in items if not v['selected']]
        good=[v for v in keep if v['success']]
        late=sorted(good,key=lambda v:(-v['tick'],v['rank']))
        successes=set(v['tick'] for v in good)
        cases.append(dict(key=k,id=ident['id'],idx=ident['idx'],original=original,
                      slots=len(items),other=len(keep),successes=len(good),recoverable=int(len(good)>0),
                      direct_successes=sum(v['bridges']==0 for v in good),
                      path_fails=sum(not v['executed'] for v in keep),immediate_risks=sum(v['executed'] and not v['arrived'] for v in keep),
                      ticks=len(successes),last=max(successes,default=-1),earliest=min(successes,default=-1),
                      late_rank=late[0]['rank'] if late else -1,late_slot=late[0]['slot'] if late else -1))
    save_csv(where/'actions.csv.gz',rows);save_csv(where/'states.csv',states);save_csv(where/'failures.csv',cases)
    summary=[]
    for label in ['all']+sorted(set(v['original'] for v in cases)):
        ts=[u for u in cases if label in ('all',u['original'])]
        summary.append(dict(original=label,n=len(ts),**{k:sum(r[k] for r in ts) for k in
            'slots other successes recoverable direct_successes path_fails immediate_risks'.split()},
            feasible_straight=sum(bool(r['direct_successes']) for r in ts)))
        print(summary[-1])
    save_csv(where/'summary.csv',summary)
def replay(key,tick,slot):
    verified();tick,slot=int(tick),int(slot)
    target=next(v for v in read(loc/'index.json') if v['key']==key and v['tick']==tick)
    assert digest(target['file'])==target['sha']
    trial=next(j for j in read(target['file'])['items'] if j['choice']['order']==slot)
    x=next(v for v in failures() if v['id']==target['id'] and int(v['idx'])==target['idx'])
    with Pipe(exe) as sim:
        _,ref,v,j=entry(sim,x)
        z=one(sim,j,ref,tick,trial['choice'],target['selected'])
        subset(z,trial);subset({k:trial[k] for k in z},z)
        print('PASS repeated',key,tick,slot,z['outcome'])
if __name__=='__main__':
    os.chdir(root)
    {'smoke':smoke,'freeze':freeze,'run':run,'stats':report,'replay':replay}[sys.argv[1]](*sys.argv[2:])

