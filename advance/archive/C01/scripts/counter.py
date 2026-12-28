#!/usr/bin/python3
"""Controlled off-policy intervention. An oracle index is never sent to an online method."""
from metrics import *
def experiment(cwd,id0,ss,ident,method,idx,ticks=None,dest='pilot_switch'):
    folder=Path('data')/dest
    base=read(path(id0,ss,ident,method))[idx]
    w=family(ss,ident)['scenes'][idx]
    option=read(Path('data')/id0/'run.json').get('options',{})
    if option:raise ValueError('only nominal probes here')
    hash0=digest(cwd/'bin/counter')
    loc=folder/'origin.json.gz';ask=request(w,base['method'],base['stream'],tick=-1,index=-1)
    fixed(folder/'plan.json',encode(dict(sha=hash0,run=id0,set=ss,id=ident,tag=method,idx=idx,ticks=ticks))+b'\n')
    with Pipe('bin/counter',cwd=cwd) as sim:
        if not loc.exists():dump(loc,sim(dict(ask,full=True)))
        ref=read(loc)
        assert [t['state']['q'] for t in ref['steps']]==[t['state']['q'] for t in base['steps']]
        assert ref['summary']['status']==base['summary']['status'] and ref['summary']['y']==base['summary']['y']
        result=[];agg=[]
        for i,t in enumerate(ref['steps']):
            if ticks is not None and i not in ticks:continue
            plan=t.get('plan',{})
            if plan.get('chosen',-1)<0:continue
            start=len(result)
            for k,item in enumerate(plan['candidates']):
                out=folder/('%02d'%i)/('%03d.json.gz'%k)
                if not out.exists():
                    v=sim(dict(ask,tick=i,index=k))
                    dump(out,v)
                else:v=read(out)
                validate(v)
                t0=v['steps'][i]
                assert t0['state']['q']==t['state']['q'] and t0['seen']==t['seen']
                if t0['plan']['chosen']==k:
                    assert t0['execution'][-1]['command']['q']==item['end']['q']
                else:assert v['summary']['status']=='path_budget'
                s=v['summary'];origin=int(plan['chosen']==k)
                if origin:
                    assert s['y']==ref['summary']['y'] and s['status']==ref['summary']['status']
                result.append(dict(step=i,index=k,rank=item['rank'],selected=origin,score=item['score'],gap=item['gap'],
                    from_y=t['state']['tip'][1],dx=item['u'][0],dz=item['u'][1],ds=item['ds'],
                    status=s['status'],y=s['y'],success=s['success'],new=v['steps'][i+1]['new'] if len(v['steps'])>i+1 else 0,
                    gain=s['roi_after']-t['seen'],path=str(out),sha=digest(out)))
            group=result[start:];safe=[v for v in group if v['success']]
            best=min(safe,key=lambda s:s['rank']) if safe else {}
            agg.append(dict(step=i,total=len(group),success=len(safe),risk=sum(h['status'] in ['contact','uncertified'] for h in group),
                   highest=best.get('index',-1),rank=best.get('rank',-1),y=t['state']['tip'][1]))
            print(stamp(),agg[-1],flush=True)
    save_csv('analysis/'+dest+'/interventions.csv',result);save_csv('analysis/'+dest+'/by_step.csv',agg)
    return result
if __name__=='__main__':
    os.chdir(root)
    experiment(root/'archive'/'C01','pilot','trial','matrix_8000','H0',4,list(range(4,14)))

