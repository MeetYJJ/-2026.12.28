#!/usr/bin/python3
"""Causal prefixes of online fusion plus decision costs, no look-ahead."""
from metrics import *
BUDGETS=(50,100,150,200,250,300,400,600,1000)
def prefix(o):
    s=o['summary'];v=o['steps']
    total=s['fusion_ms']-sum(t['fusion_ms'] for t in v)
    assert total>=-1e-7
    total=max(total,0)
    frames=steps=0;reach=0;risk=0;y=-30.;gain=0
    times=[0];states=[(0,0,0,0.,0,0,-30.,0)]
    def update():
        times.append(total)
        states.append((reach,risk,gain,gain/s['roi_total'],frames,steps,y,(1-risk)*max(0.,min(1.,(y+30)/340))))
    for t in v:
        total+=t['fusion_ms'];frames+=1;gain=t['seen']-s['roi_init']
        update()
        if 'plan' in t:
            total+=t['decision_ms']
            if 'execution' in t:
                steps+=1
                end=t['execution'][-1]
                risk=int('stop' in end)
                y=end.get('stop',end['command'])['tip'][1]
                reach=int(y>=310 and not risk)
            update()
    assert (abs(total-s['decision_ms']-s['fusion_ms'])<1e-6 and risk==int(s['status'] in ('contact','uncertified'))
            and reach==s['success'] and y==s['y'] and frames==s['frames'] and steps==s['actions'])
    import bisect
    return [states[bisect.bisect_right(times,k)-1] for k in BUDGETS]+[states[-1]]
def run(name):
    import numpy as np
    cfg,index=check_all(name)
    headers='success risk new gain frames steps y safe'.split()
    by=collections.defaultdict(list)
    def raw():
        for k,o in observations(name,check=True):
            row=prefix(o);by[k['tag'],k['type']].append(row)
            for b,values in zip(BUDGETS+(-1,),row):
                yield dict(tag=k['tag'],family=k['type'],id=k['id'],idx=k['idx'],ms=b,
                           **dict(zip(headers,values)))
    d=Path('analysis')/name
    save_csv(d/'time_budget.csv.gz',raw())
    out=[]
    for tag in sorted(cfg['methods']):
        grouped={t:v for (a,t),v in by.items() if a==tag}
        grouped['all']=sum(grouped.values(),[])
        for t,v in grouped.items():
            mean=np.array(v).mean(axis=0)
            for b,values in zip(BUDGETS+(-1,),mean):
                out.append(dict(tag=tag,family=t,episodes=len(v),ms=b,**dict(zip(headers,values))))
    save_csv(d/'time_summary.csv',out)
    print('PASS reconstructed terminal rows for',name,len(cfg['methods']),flush=True)
if __name__=='__main__':
    os.chdir(root)
    for arg in sys.argv[1:]:run(arg)

