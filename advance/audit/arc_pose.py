#!/usr/bin/python3
"""Recompute a fixed continuous-arm map from the original history and local seed."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'nullspace'))
from runner import *
def stripclock(v):
    if isinstance(v,list):return [stripclock(x) for x in v]
    if isinstance(v,dict):return {k:stripclock(x) for k,x in v.items() if k not in ('ms','prepare')}
    return v
def run(args):
    resume='--resume' in args
    if resume:args.remove('--resume')
    rows=list(get_csv('analysis/null_proof/examples.csv'))
    if not args:
        for r in rows:print(r['case'],r['title'],r['scene'],r['focus'],r['other'])
        return
    for k in ['null-method','null-held','scenes-'+GEO]:verify_lock(k)
    verified={k:verify(k)[1] for k in ['F01','CUR01','WAC01',VER]}
    plan=inputs();assert plan==read('nullspace/spec.json')
    index={(w['id'],w['slot']):w for w in read('data/curve_null/table.json')}
    focus={r['case']:r for r in rows}
    names=[args[0]] if args[0]!='--examples' else list(focus)
    with Pipe(SIM,cwd=root/'archive'/VER) as program,Pipe('workarc/sim',cwd=root/'archive'/'WAC01') as base:
        total,n=0,0
        for key in names:
            c=focus.get(key)
            name=c['scene'] if c else key
            what=args[1:] or ([c['focus'],c['other']] if c else TAGS)
            if what==['--all']:what=TAGS
            if any(k not in TAGS for k in what) or len(set(what))!=len(what):
                raise SystemExit('方法限于不重复的 '+', '.join(TAGS))
            lab,slot=name.rsplit('_',1)
            if (lab,slot) not in index:raise SystemExit('未找到此状态，请用 ./research.sh arc-pose 查看示例名。')
            inp=index[lab,slot]
            assert inp==receipt(lab,slot,digest('manifests/null-held.lock'))
            check=sha(encode([digest(__file__),verified,inp,what,digest(fpath(GEO,lab))]))
            old=Path('review/arc-pose')/(name+'-'+check+'.json')
            if resume and old.exists():
                previous=read(old);assert previous['input']==check and previous['n']==len(what)
                assert previous['stamp']==sha(encode(previous['checks'])) and len(previous['checks'])==len(what)
                n+=previous['n'];total+=previous['options']
                print('VERIFIED',name,previous['stamp'],flush=True)
                continue
            raw=read(inp['file'])
            a=raw['count'];g=family(GEO,lab)
            j,provider=slotid(g['seed']);scene=g['scenes'][j]
            seed=plan['stream']+g['seed']*8161
            prior=base(request(scene,plan['methods'][provider],seed,**plan['settings']))
            seq=history(prior,TICKS[slot],(math.pi/4)*(g['seed']%8))
            assert seq==raw['fields']['history'] and prior['summary']['status']==raw['fields']['prior_status']
            task=op(scene,seq,slot,seed,plan,False)
            task['methods']=[plan['methods'][k] for k in what]
            result=program(task)
            assert all(a[k]==result[k] for k in a if k!='methods')
            print('STATE',name,'variant',j,'history',len(seq),'seen',a['seen'],'source',inp['file'],flush=True)
            checks=[];num=0
            for t in what:
                v=result['methods'][t];z=a['methods'][t]
                assert stripclock(v)==stripclock(z),(name,t)
                n+=1;total+=v['valid']
                i=v['plan']['chosen'];q=v['options'][i] if i>=0 else {};p=q.get('check',{})
                out=dict(tag=t,index=i,order=q.get('order'),ref=q.get('ref'),score=q.get('score'),
                         pose=q.get('end',{}).get('cam'),valid=v['valid'],terms=q.get('values'),
                         status=p.get('status',v['plan']['status']),visible=p.get('visible'),gain=p.get('gain',0),
                         signature=sha(encode(stripclock(v))))
                print('CHECK',encode(out).decode(),flush=True)
                num+=v['valid'];checks.append(out)
            if resume:dump(old,dict(input=check,n=len(what),checks=checks,options=num,stamp=sha(encode(checks))))
    print('PASS',stamp(),len(names),'histories',n,'decisions',total,'options and all non-timing fields')
if __name__=='__main__':os.chdir(root);run(sys.argv[1:])

