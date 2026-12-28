#!/usr/bin/python3
"""Split the first command change and all later controls, in the original paired trials."""
from check import *
from inference import checked
import prove_arcs
BIN=Path('audit/proximity')
DIR=Path('data/proximity')
NAMES=('curve_area','curve_slots')
def freeze_switch():
    verify_lock('proximity-plan')
    for k in ['proximity-validate','proximity-control']:
        assert Path('logs/'+k+'.txt').read_text().splitlines()[-1].startswith('PASS')
    files=[BIN/p for p in ['build.sh','choose.cpp','measure.cpp','check.py','run.py','choose','measure']]
    for q in ('choose','measure'):fixed(BIN/q,(binaries/q).read_bytes());(BIN/q).chmod(0o755)
    files+=['analysis/proximity/check.csv','audit/prove_arcs.py','manifests/proximity-plan.lock','manifests/area.lock','scripts/inference.py','curve/check_fit.py']
    files+=['logs/'+x+'.txt' for x in ['proximity-validate','proximity-control','proximity-build']]
    locks('proximity',files)
def first_change(pair):
    a,b=pair;assert a['stream']==b['stream']
    for i,(x,y) in enumerate(zip(a['steps'],b['steps'])):
        for k in ('state','seen','observation','new','points'):assert x[k]==y[k]
        def commands(row):return [v['command'] for v in row.get('execution',[])]
        if commands(x)!=commands(y):return i
        assert x.get('execution')==y.get('execution')
    assert len(a['steps'])==len(b['steps'])
    for k in ('status','success','feed','sum_abs_spool','y','q_motion','roi_after'):
        assert a['summary'][k]==b['summary'][k]
    return -1
def interpose(pair,w,opt,t,selector,guard,measure):
    old,alt=pair
    out=dict(tick=t)
    if t<0:return out
    turns=[o['steps'][t] for o in pair]
    report=[z.get('plan',{}) for z in turns]
    commands=[]
    for x,b in zip(turns,report):
        # If an intermediate waypoint terminated before the last command,
        # there is no observed command for the full requested endpoint.
        moves=x.get('execution',[])
        if moves and len(moves)==1+int(b.get('bridges',0)>0) and abs(moves[-1]['command']['feed']-x['state']['feed']-b['ds'])<1.e-8:
            commands.append(moves[-1]['command'])
    if len(commands)==2:
        res=measure(dict(geom=w['geom'],items=commands))
        assert len(res)==2
        for k,q in enumerate(res):
            assert 0<=q['ub']-q['lb']<=.00010001
            if all('stop' not in j for j in turns[k]['execution']):assert q['ub']>0
            q['object_type']=w['geom'][q['obj']].get('tag','')
        out['endpoints']=res
    p,q=report
    x=p.get('extra',{});z=q.get('extra',{})
    out['anchor']=bool(x.get('slot',-1)>=0 and x['slot']==z.get('anchor') and
                   abs(p['score']-z['score0'])<1.e-8 and abs(p['ds']-z['step0'])<1.e-8)
    branches=[]
    for i,j in [(1,0),(0,1)]:
        policy=makepolicy(old['method'],alt['method'],t,i,j)
        src=request(w,policy,old['stream'],**opt)
        q=selector(src);validate(q)
        assert q['stream']==old['stream'] and q['method']==policy
        assert untime(q['steps'][:t])==untime(old['steps'][:t])
        assert untime(q['steps'][t])==untime(turns[i])
        branches.append(q)
    out['branches']=branches
    out['audit']=guard(dict(geom=w['geom'],items=[prove_arcs.trial(q) for q in branches]))
    assert len(out['audit'])==2
    for q,h in zip(branches,out['audit']):
        assert h['unproved']==0
        assert h['contact']==int(q['summary']['status']=='contact')
        assert h['uncertified']==int(q['summary']['status']=='uncertified')
    return out
def take(n,partial=False):
    assert n in NAMES
    if not partial:verify_lock('proximity')
    verify_lock('proximity-plan');verify_lock('area');verify_lock('area-held')
    cfg,files=check_all(n)
    assert checked(n)['n']==26400
    alt,old=[cfg['methods'][k].copy() for k in ['Area','R2']]
    opt=old.pop('options');assert opt==alt.pop('options')
    assert alt==dict(old,method='Area',family='disk',scale=6)
    result=Path('analysis')/n/'outcomes.csv.gz'
    expected={(r['id'],int(r['idx'])):int(r['tick']) for r in get_csv(result) if r['tag']=='Area'}
    assert len(expected)==2400
    record={(r['id'],r['tag']):r for r in files}
    base=Path('review/proximity-check') if partial else DIR/n
    exe=binaries if partial else BIN
    token=sha(encode([digest(p) for p in [exe/'choose',exe/'measure','audit/arc_guard',__file__,result,'manifests/proximity-plan.lock']]))
    clock=time.monotonic();start=clock;heads=[];hits=0;total=0;unequal=0
    with Pipe(exe/'choose') as plan,Pipe(exe/'measure') as measure,Pipe('audit/arc_guard') as guard:
        for key,x in cases(cfg):
            name=x['id']
            if partial and int(name.rsplit('_',1)[1])%1000>1:continue
            f=family(key,name)
            raws=[record[name,k] for k in ('R2','Area')]
            for a in raws:assert digest(a['file'])==a['hash']
            h=sha(encode([x,raws,token]));file=base/(name+'.json.gz')
            if file.exists():
                info=read(file)
                assert info['lock']==h and sha(encode(info['rows']))==info['hash'],str(file)
                rows=info['rows']
            else:
                resource()
                seeds=[read(r['file']) for r in raws];rows=[]
                for i,w in enumerate(f['scenes']):
                    runs=[v[i] for v in seeds]
                    assert [z['method'] for z in runs]==[old,alt]
                    t=first_change(runs);assert t==expected[name,i]
                    item=interpose(runs,w,opt,t,plan,guard,measure)
                    rows.append(dict(idx=i,**item))
                dump(file,dict(lock=h,index=raws,meta=x,rows=rows,hash=sha(encode(rows))))
            assert len(rows)==6
            for i,r in enumerate(rows):assert r['idx']==i and r['tick']==expected[name,i]
            count=sum(v['tick']>=0 for v in rows)
            unequal+=sum(not v['anchor'] for v in rows if v['tick']>=0)
            total+=6;hits+=count
            heads.append(dict(id=name,file=str(file),hash=digest(file),n=count))
            if time.monotonic()-clock>45:
                print(stamp(),n,total,'trials',2*hits,'substitutions',unequal,'anchor mismatches',round(time.monotonic()-start,2),'s',flush=True)
                clock=time.monotonic()
    assert total==(24 if partial else 2400)
    dump(base/'index.json',dict(origin=n,version=token,records=heads,hash=sha(encode(heads))))
    print('PASS',stamp(),n,total,'trials',2*hits,'substitutions',unequal,'anchor mismatches',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':freeze_switch()
    elif sys.argv[1]=='sample':take(NAMES[0],True)
    else:take(sys.argv[1])
