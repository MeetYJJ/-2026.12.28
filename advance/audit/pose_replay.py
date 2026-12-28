#!/usr/bin/python3
"""Replay one counterfactual state and verify the chosen and all other candidates."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('inverse','snapshot','scripts')]
from run import *
def reproduce(key,labels):
    records=list(get_csv('analysis/pose_frames/examples.csv'))
    for t in records:
        if key==t['case']:
            if not labels:labels=[t['focus'],t['other']]
            key=t['scene'];break
    id_,slot=key.rsplit('_',1)
    if not labels:labels=['P0','noFK','A','ARflex','B','R2']
    source=read('snapshot/plan.json')
    cases=read('data/pose_frames/index.json')
    v=next(k for k in cases if k['id']==id_ and k['slot']==slot and k['mode']=='count')
    active=any(t in new for t in labels)
    if active:
        validate_inputs()
        add=next(k for k in read('data/inverse/index.json') if k['id']==id_ and k['slot']==slot and k['mode']=='count')
        assert digest(add['file'])==add['hash']
        comparison=read(add['file'])
    checklock()
    assert digest(v['file'])==v['hash']
    previous=read(v['file'])
    f=read(fpath('poses',id_));seed=stream(source['stream'],id_,0)
    print('FROZEN MAP',key,'geometry',digest(fpath('poses',id_)),'source',v['source'],'history',len(previous['history']))
    with Pipe(cwd=verify(ver)[0]) as raw:
        h,reason=history(raw,f,source,slot,v['source'],seed)
        assert h==previous['history'] and reason==previous['source_end']
    task=inputs(f,source,v['source'],slot,h,seed,False)
    task['methods']=[dict(method=t) if t in new else source['selectors'][t] for t in labels]
    with Pipe(program if active else cc) as worker:
        o=worker(task)
    for k,vv in previous['output'].items():
        if k!='methods':assert vv==o[k],k
    print('joint angles rad',o['state']['q'],'carriage mm',o['state']['feed'])
    print('Jacobian singular values',o['sigma'],'known target cells',o['seen'])
    results={}
    for tag in labels:
        ref=(comparison if tag in new else previous)['output']['methods'][tag]
        method=o['methods'][tag];current=strip(method)
        assert current==strip(ref)
        i=method['plan']['chosen']
        s=method.get('options',[]);item=s[i] if i>=0 else {}
        verdict=item.get('check',{})
        results[tag]=dict(status=verdict.get('status',method['plan']['status']),index=i,
             score=item.get('score'),roi=verdict.get('gain',0),eligible=len(s),
             alternatives=sum(e['check']['valid'] for e in s),best=max((e['check']['gain'] for e in s),default=0),
             cam=item.get('end',{}).get('cam'),reference=item.get('ref',-1),
             terms=item.get('values',{}),hash=sha(encode(current)))
        print(tag,json.dumps(results[tag],ensure_ascii=False))
    print('PASS all non-timing fields',len(labels),'methods',sum(t['eligible'] for t in results.values()),'options')
if __name__=='__main__':
    os.chdir(root)
    if len(sys.argv)==1:
        for x in get_csv('analysis/pose_frames/examples.csv'):print(x['case'],x['title'],x['scene'])
    else:reproduce(sys.argv[1],sys.argv[2:])

