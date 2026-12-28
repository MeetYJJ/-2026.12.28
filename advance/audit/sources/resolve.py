#!/usr/bin/python3
"""Score the same measured prefix with four point representations. Offline only."""
from pathlib import Path
import sys,copy,csv,statistics as stat
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from metrics import Pipe,read,digest,save_csv,sha,encode,dump,stamp,root,time,os,request
os.chdir(root)
X='audit/sources/resolve';OUT=Path('analysis/memory_points')
RULES=read('config/curve_retain.json')['batches']['curve_retain']['methods']
PAIRS=[(a+'11',a+t) for a in 'UD' for t in ('01','10','00')]
def lock(k):
    for row in Path('manifests/'+k+'.lock').read_text().splitlines():
        h,p=row.strip().split(None,1)
        assert h==digest(p),p
def commands(f):
    return [u['command'] for u in f.get('execution',[])]
def reproduce(p,q):
    x,y=p['steps'],q['steps']
    assert p['stream']==q['stream']
    for t,(a,b) in enumerate(zip(x,y)):
        assert all(a[u]==b[u] for u in ('state','points','observation','new','seen'))
        if commands(a)!=commands(b):
            assert t>=14
            return t
        assert a.get('execution')==b.get('execution')
    assert len(x)==len(y)
    return -1
def verify_one(scene,tag,p,q,t,api):
    law=RULES[tag]
    assert t>=14 and q['method']['controller']==p['method']['controller']==law['controller']
    r=request(scene,law['controller'],q['stream'],**law['options'])
    r.update(views=law['views'],insert=law['insert'],controller=r.pop('policy'),prefix=[])
    for a,b in zip(p['steps'][:t+1],q['steps'][:t+1]):
        assert a['state']==b['state'] and a['points']==a['scoring']==b['points']
        r['prefix'].append(dict(q=a['state']['q'],feed=a['state']['feed'],observation=a['observation'],
                               seen=a['seen'],all=a['points'],kept=b['scoring']))
    z=api(r)
    for i,episode in [(0,p),(3,q)]:
        h=episode['steps'][t];res=z['runs'][i];act=commands(h)
        # If the actuator stopped on a bridge, the rest of the requested
        # path was never issued. Compare every available command strictly.
        assert res['path'][:len(act)]==act
        if not any('stop' in e for e in h.get('execution',[])):assert res['path']==act
        y=copy.deepcopy(h['plan'])
        for k in ('phase','expired'):y['extra'].pop(k,None)
        assert y==res['plan'],(tag,t,[(k,y.get(k),res['plan'].get(k)) for k in set(y)|set(res['plan']) if y.get(k)!=res['plan'].get(k)])
    # Classify by the route issued before physical monitoring. This avoids
    # simulating a collision on either of the artificial scoring histories.
    paths=[v['path'] for v in z['runs']]
    assert paths[0]!=paths[3] or commands(p['steps'][t])==commands(q['steps'][t])
    def cls(u):
        return 'F' if u==paths[0] else ('M' if u==paths[-1] else 'T')
    for key,v in zip('FORM',z.pop('runs')):
        plan=v['plan'];d=v.get('score',[])
        z.update({key+'_'+k:b for k,b in dict(cmd=sha(encode(v['path'])),stage=cls(v['path']),status=plan['status'],
            slot=plan['extra']['slot'],ds=plan.get('ds',''),ux=plan.get('u',['',''])[0],uz=plan.get('u',['',''])[1],
            **{letter:(d[j] if d else '') for j,letter in enumerate('FORM')}).items()})
    return z
def sanity():
    lock('memory-points-plan');hist=[]
    with Pipe('memstudy/retain') as kit,Pipe(X) as run:
        for k in range(12):
            name='elbow_'+str(1900000+k%6)
            w=read('data/transit_sample/'+name+'.json.gz')['scenes'][k]
            out={}
            for key,opt in RULES.items():
                law=copy.deepcopy(opt);job=request(w,law,1153,**law.pop('options'))
                out[key]=kit(job)
            for a,b in PAIRS:
                p=out[a];q=out[b]
                at=reproduce(p,q)
                if len(p['steps'])<=14:continue
                for t in sorted({14,at} - {-1}):
                    z=verify_one(w,b,p,q,t,run)
                    hist.append(dict(id=name,idx=k,tag=b,tick=t,diff=int(t==at),**z))
            print(stamp(),k,len(hist),'checks',flush=True)
    assert len(hist)>=24 and sum(t['diff'] for t in hist)>0
    save_csv(OUT/'pilot.csv',hist)
    print('PASS',stamp(),len(hist),'histories',sum(t['diff'] for t in hist),'changes',
          max(r['max_error'] for r in hist),'worst score error',max(r['max_mm'] for r in hist),'mm')
if __name__=='__main__' and sys.argv[1]=='check':sanity()


def summarize(e,scope,tag,subset):
    alts=[r for r in e if r['changed']]
    O=[j['O_stage'] for j in alts];R=[j['R_stage'] for j in alts]
    count=Counter(a+b for a,b in zip(O,R))
    assert not count['FF'] or all(x['O_cmd']==x['R_cmd']==x['F_cmd'] for x in alts if x['O_stage']==x['R_stage']=='F')
    diff=lambda g:sum(int(j['change_success'])==g for j in e)
    z=dict(scope=scope,tag=tag,subset=subset,n=len(e),changed=len(alts),
           earlier=sum(j['t']==14 for j in alts),win=diff(1),loss=diff(-1),
           safer=sum(j['change_risk']==-1 for j in e),riskier=sum(j['change_risk']==1 for j in e))
    for a,v in [('O',O),('R',R)]:
        for t in 'FMT':z[a+'_'+t]=v.count(t)
    for o in 'FMT':
        for r in 'FMT':z[o+r]=count[o+r]
    for f in ['full','kept','moved','max_mm','max_score','max_error','selected']:
        u=[j[f] for j in alts]
        z[f+'_avg']=stat.mean(u) if u else ''
        z[f+'_max']=max(u) if u else ''
    return z
def total(all_pairs):
    select=defaultdict(list)
    for e in all_pairs:
        sub=['all']
        for k,label in [('change_success','goal'),('change_risk','risk')]:
            sub+=[label+str(e[k])]
        for s in sub:
            for scope in ['all','n'+str(e['qty'])]:
                for tag in [e['tag'],e['tag'][0],'any']:select[scope,tag,s].append(e)
    return [summarize(q,*k) for k,q in sorted(select.items())]
def replay():
    for k in ('retain-done','memory-points','retain'):lock(k)
    src=Path('analysis/curve_retain/commands.csv.gz')
    import gzip
    with gzip.open(src,'rt') as f:v=[x for x in csv.DictReader(f) if x['kind']=='joint']
    assert len(v)==2560*8
    book=defaultdict(dict)
    for x in v:
        key=(int(x['idx']),x['tag']);assert key not in book[x['id']]
        book[x['id']][key]=x
    assert len(book)==320
    code=digest('manifests/memory-points.lock');orig=digest(src)
    hist=[];t0=time.monotonic()
    with Pipe(X) as api:
        for j,(name,e) in enumerate(sorted(book.items())):
            file='data/scenes/curve_transit_test/'+name+'.json.gz'
            old={e[0,a]['file']:e[0,a]['sha'] for a in RULES}
            assert len(old)==8 and len(e)==64
            assert all(digest(k)==h for k,h in old.items())
            dest=Path('data/point_study',name+'.json.gz')
            sig=sha(encode([old,code,orig,digest(file)]))
            if dest.exists():
                z=read(dest);a=z['rows']
                assert sig==z['sig'] and sha(encode(a))==z['sha']
            else:
                a=[];geom=read(file)['scenes']
                need={t:read(e[0,t]['file']) for t in RULES}
                for idx in range(8):
                    for fa,mb in PAIRS:
                        u=e[idx,fa];v=e[idx,mb]
                        p=need[fa][idx];q=need[mb][idx]
                        t=reproduce(p,q)
                        assert t==int(v['first_move']) and u['stream']==v['stream']==str(p['stream'])
                        line=dict(id=name,idx=idx,qty=int(v['qty']),tag=mb,ref=fa,stream=p['stream'],near=v['near'],width=v['width'],
                            changed=int(t>=0),t=t,status=u['status'],status_m=v['status'],change_success=int(u['success'])-int(v['success']),
                            change_risk=int(u['risk'])-int(v['risk']),origin=u['sha'],deletion=v['sha'])
                        if t>=0:
                            line.update(verify_one(geom[idx],mb,p,q,t,api))
                        else:
                            assert line['change_success']==line['change_risk']==0
                        a.append(line)
                dump(dest,dict(sig=sig,sha=sha(encode(a)),rows=a))
            assert len(a)==48;hist+=a
            if time.monotonic()-t0>=60:
                print(stamp(),j+1,'/ 320',len(hist),'pairs,',sum(o['changed'] for o in hist),'interventions',flush=True)
                t0=time.monotonic()
    assert len(hist)==15360
    variants=[e for e in hist if e['changed']]
    assert variants
    cols=sorted(variants[0])
    save_csv(OUT/'prefixes.csv.gz',({k:o.get(k,'') for k in cols} for o in hist))
    report=total(hist)
    save_csv(OUT/'cross.csv',report)
    prov=dict(inputs={str(src):orig,'manifests/memory-points.lock':code,'manifests/retain-done.lock':digest('manifests/retain-done.lock')},
              n=len(hist),interventions=len(variants),checked=sum(r['selected'] for r in variants)*4,
              largest_error=max(v['max_error'] for v in variants),largest_move=max(v['max_mm'] for v in variants),
              outputs={str(OUT/name):digest(OUT/name) for name in ['prefixes.csv.gz','cross.csv']})
    dump(OUT/'evidence.json',prov)
    print('PASS',stamp(),prov,flush=True)
if __name__=='__main__' and sys.argv[1]=='run':replay()

