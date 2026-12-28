#!/usr/bin/python3
"""Check that the initial +Y carriage motion projects to zero at the straight arm."""
from metrics import *
def run():
    cfg,index=check_all('goal')
    pairs=[('Feed','P135'),('FeedEnd','EndF135')]
    files={(item['id'],item['tag']):item for item in index}
    rows=[];focus=Path('review/roi_start')
    for i,label in enumerate(sorted(set(l for l,t in files))):
        specs={t:files[label,t] for pair in pairs for t in pair}
        for r in specs.values():assert r['hash']==digest(r['file'])
        lock=sha(encode([digest(__file__),specs]))
        dest=focus/(label+'.json.gz')
        if dest.exists():
            z=read(dest);assert z['key']==lock and z['sha']==sha(encode(z['rows']))
            a=z['rows']
        else:
            src={t:read(r['file']) for t,r in specs.items()}
            a=[]
            def decisions(u):
                return [[m['command'] for m in x.get('execution',[])] for x in u['steps']]
            for t,b in pairs:
                for idx,(x,y) in enumerate(zip(src[t],src[b])):
                    p=decisions(x);q=decisions(y)
                    assert x['stream']==y['stream'] and p[0]==q[0]
                    diff=next((j for j,(u,v) in enumerate(zip(p,q)) if u!=v),-1)
                    if diff<0:assert len(p)==len(q) and x['summary']['status']==y['summary']['status']
                    a.append(dict(id=label,idx=idx,tag=t,other=b,same_first=int(p[0]==q[0]),first_changed=diff,
                             x=x['summary']['success'],y=y['summary']['success']))
            assert len(a)==32
            dump(dest,dict(key=lock,rows=a,sha=sha(encode(a))))
        rows+=a
        if (i+1)%16==0:print(stamp(),i+1,len(rows),flush=True)
    assert len(rows)==4096
    save_csv('analysis/goal/feed_prefix.csv.gz',({k:r[k] for k in sorted(r)} for r in rows))
    print('PASS',stamp(),len(rows),'identical initial commands',collections.Counter((r['tag'],r['first_changed']<0) for r in rows))
if __name__=='__main__':os.chdir(root);run()

