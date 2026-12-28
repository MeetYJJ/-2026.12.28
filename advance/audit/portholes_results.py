#!/usr/bin/python3
"""Use a distinct name for loading a mother, independent of the group key."""
import inspect,portholes
from portholes import *
from portholes import family as read_world
def stats():
    name='curve_slots'
    checked(name)
    plan,cfg=check_all(name);assert len(plan['methods'])==11 and len(cfg)==4400
    for k in ('portholes-plan','portholes'):
        for s in Path('manifests/'+k+'.lock').read_text().splitlines():
            h,f=s.split('  ',1);assert digest(f)==h
    root0=Path('data/portholes')
    allrows=[];cuts=[];points=[]
    origin=digest('manifests/portholes.lock')
    clock=time.monotonic()
    for entry in cfg:
        tag=entry['tag'];ident=entry['id'];src=entry['file']
        assert digest(src)==entry['hash']
        record=root0/ident/(tag+'.json.gz')
        lock=sha(encode([origin,entry]))
        if record.exists():
            v=read(record)
            assert lock==v['lock'] and sha(encode(v['records']))==v['hash']
            a,b,c=v['records']
        else:
            a=[];b=[];c=[]
            f=read_world(name,ident);kind=f['type']
            for i,(world,o) in enumerate(zip(f['scenes'],read(src))):
                s=int(o['summary']['success']);k=world['n']
                key=dict(id=ident,idx=i,tag=tag,family=kind,n=k,width=world['width'])
                detail=dict(**key,success=s,status=o['summary']['status'],source=src,source_hash=entry['hash'])
                gates=[]
                if s:
                    t=o['steps'][-1]['state'];arcs,xyz=shape(t)
                    assert t['tip'][1]>=310.
                    for g in world['gates']:
                        row,pts=classify(arcs,xyz,g,kind=='slot')
                        gates.append(row);b.append(dict(**key,**row))
                        c.extend(dict(**key,plane=g['index'],**x) for x in pts)
                assert len(gates)==s*k
                a.append(dict(**detail,complete=int(s and all(y['proper'] for y in gates)),
                    missing=int(any(not u['span'] for u in gates)),**{t:int(any(u[t] for u in gates)) for t in ('repeat','ambiguous','end_out','side_out')}))
            dump(record,dict(lock=lock,hash=sha(encode([a,b,c])),records=[a,b,c]))
        allrows+=a;cuts+=b;points+=c
        if time.monotonic()-clock>=60:
            print(stamp(),len(allrows),'episodes',len(cuts),'planes',flush=True);clock=time.monotonic()
    dest=Path('analysis/portholes')
    assert len(allrows)==26400
    for key,v in [('episodes.csv.gz',allrows),('gates.csv.gz',cuts),('points.csv.gz',points)]:save_csv(dest/key,v)
    groups=collections.defaultdict(list)
    for r in allrows:
        for family,n,w in [('all',0,0),(r['family'],0,0),(r['family'],r['n'],r['width'])]:
            groups[(r['tag'],family,n,w)].append(r)
    out=[]
    for (tag,family,n,w),vals in sorted(groups.items()):
        row=dict(tag=tag,family=family,n=n,width=w,episodes=len(vals))
        row.update({k:sum(r[k] for r in vals) for k in ('success','complete','missing','ambiguous','repeat','end_out','side_out')})
        if family=='all':
            assert row['success']==int(next(r for r in get_csv('analysis/curve_slots/overall.csv') if r['tag']==tag)['successes'])
            print(tag,row['success'],row['complete'],row['end_out'],row['side_out'],row['missing'],flush=True)
        out.append(row)
    save_csv(dest/'report.csv',out)
    print('PASS',stamp(),len(allrows),'runs',len(cuts),'gate checks',len(points),'isolated roots',flush=True)

if __name__=='__main__':
    os.chdir(root)
    assert inspect.getsource(stats)==inspect.getsource(portholes.stats).replace(
       'f=family(name,ident)','f=read_world(name,ident)')
    unit()
    stats()
