#!/usr/bin/python3
"""Hold the sparse run's public random stream fixed in the denser geometry."""
from added import *
from prove_arcs import trial
def may_use(o):
    # All candidate laws deterministic except Draw. A draw in the public
    # connector requires at least a third midpoint attempt. Conservatively
    # rerun even cases with only one midpoint or any second connector call.
    if o['method'].get('scan')=='Draw':return True
    def bridge(p):
        if int(p.get('bridges',0)) or int(p['n_path'])>1 or p['reasons']['known_path']:return True
        if p.get('extra') and p['extra'].get('advice'):return bridge(p['extra']['advice'])
        return False
    return any(bridge(z['plan']) for z in o['steps'] if 'plan' in z)
def pure(x):
    if isinstance(x,list):return [pure(u) for u in x]
    if isinstance(x,dict):return {k:pure(u) for k,u in x.items() if k!='stream' and not k.endswith('_ms')}
    return x
def action(o):
    return [[v['command'] for v in r.get('execution',[])] for r in o['steps']]
def aligned(name,fit,g,solver,guard,src):
    batch=[];proofs=[]
    data={}
    for row in src:
        a=int(row['idx_a']);b=int(row['idx_b']);tag=row['tag']
        assert g['seed']==int(row['seed'])
        if tag not in data:
            assert digest(row['path'])==row['digest']
            data[tag]=read(row['path'])
        old,dense=data[tag][a],data[tag][b]
        assert old['stream']==int(row['stream_a'])!=int(row['stream_b'])==dense['stream']
        assert old['method']==dense['method']
        possible=may_use(dense);rerun=possible or g['seed']%20==0
        obj=dense;datum=-1
        if rerun:
            scene=g['scenes'][b]
            req=task_request(fit,tag,name,dict(id=row['id']),a,scene)
            assert req['stream']==old['stream'] and req['policy']==dense['method']
            obj=solver(req);validate(obj)
            assert obj['stream']==old['stream']
            chk=guard(dict(geom=scene['geom'],items=[trial(obj)]))[0]
            assert not chk['unproved'] and chk['contact']==int(obj['summary']['status']=='contact')
            assert chk['uncertified']==int(obj['summary']['status']=='uncertified') and chk['lower_mm']>0
            if not possible:assert pure(dense)==pure(obj),(row['id'],tag,a,b)
            datum=len(proofs)
            proofs.append(dict(algorithm=tag,idx_a=a,idx_b=b,request=sha(encode(req)),audit=chk,trial=obj))
        f=obj['summary'];s=int(row['sparse']);c=int(row['unmodified']);d=f['success']
        result=dict(row);result.update(group_flags(s,d,c))
        result.update(dense=d,original_d=int(row['dense']),change=d-int(row['dense']),
            status_d0=row['outcome_b'],status_d1=f['status'],moving=int(action(dense)!=action(obj)),
            eligible=int(possible),explicit=int(rerun),entry=datum,stream_used=old['stream'])
        for k in ['end','start','uncertain','unmodified','sparse']:result[k]=int(result[k])
        batch.append(result)
    return batch,proofs
def run_stream(name):
    assert name in RUNS;verify_lock('nesting');verify_lock('nesting-stream')
    folder=Path('analysis/nesting')/name
    mark=read(folder/'trace.json')
    assert mark['input']==checked(name) and mark['version']==digest('manifests/nesting.lock')
    assert mark['table']['pairs.csv.gz']==digest(folder/'pairs.csv.gz')
    fit,index=check_all(name);archive,code=verify(fit['version'])
    assert code==fit['lock']
    raw=collections.defaultdict(list)
    for t in get_csv(folder/'pairs.csv.gz'):raw[t['id']].append(t)
    results=[];start=time.monotonic()
    with Pipe(fit['program'],cwd=archive) as solver,Pipe(GUARD) as guard:
        for _,rec in cases(fit):
            ident=rec['id'];g=family(name,ident)
            dst=Path('data/nesting_stream')/name/(ident+'.json.gz')
            hash0=sha(encode([mark,rec,raw[ident],code]))
            if dst.exists():
                item=read(dst)
                assert item['key']==hash0 and item['digest']==sha(encode(item['items']))
                y,p=item['items']
            else:
                y,p=aligned(name,fit,g,solver,guard,raw[ident])
                dump(dst,dict(key=hash0,digest=sha(encode([y,p])),items=[y,p]))
            assert len(y)==len(raw[ident]) and len(p)==sum(t['explicit'] for t in y)
            results+=y
            if time.monotonic()-start>60:
                print(stamp(),name,ident,len(results),'cases',sum(t['explicit'] for t in results),'replays',flush=True);start=time.monotonic()
    assert len(results)==mark['n']
    save_csv(folder/'aligned.csv.gz',results)
    report(folder,results,'matched_')
    checks=[]
    for tag in sorted(fit['methods']):
        z=[t for t in results if t['tag']==tag]
        checks.append(dict(tag=tag,n=len(z),control=sum(t['explicit']-t['eligible'] for t in z),changed=int(sum(t['change']!=0 for t in z)),
             **{k:sum(t[k] for t in z) for k in ['explicit','eligible','moving','original_d','dense','change']}))
    save_csv(folder/'streams.csv',checks)
    f=['aligned.csv.gz','matched_totals.csv','matched_bounds.csv','streams.csv','trace.json']
    dump(folder/'stream.json',dict(version=code,study=digest('manifests/nesting.lock'),n=len(results),inputs={x:digest(folder/x) for x in f}))
    print('PASS',stamp(),name,len(results),'cases',sum(t['explicit'] for t in results),'replays',sum(t['moving'] for t in results),'changed trajectories')
def test():
    fit,_=check_all('curve_slots')
    archive,_=verify(fit['version'])
    with Pipe(fit['program'],cwd=archive) as solver,Pipe(CROSS) as cross,Pipe(GUARD) as guard:
        ident='slot_1700000';g=family('curve_slots',ident)
        a=[p for p in check_all('curve_slots')[1] if p['id']==ident]
        records=gather('curve_slots',g,{p['tag']:p for p in a},cross,guard)
        y,p=aligned('curve_slots',fit,g,solver,guard,records)
        assert len(p)==len(y)==33
        dest=Path('review/nesting-match')
        report(dest,y)
        print('PASS',stamp(),len(p),'stream-aligned dense variants and counterfactuals',sum(t['eligible'] for t in y),'possible random uses',flush=True)
if __name__=='__main__':
    if sys.argv[1]=='test':test()
    else:run_stream(sys.argv[1])

