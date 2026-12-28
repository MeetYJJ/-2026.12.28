#!/usr/bin/python3
"""JCT development only. Recreate all raw measurements and primary decisions
for the two 8-frame modes. Check every non-clock field before analysis."""
from metrics import *
from paired_build import without_time
def run():
    k='curve_junction_dev'
    dest=Path('analysis/transit_review')
    cfg,index=check_all(k);total=[];miss=[]
    fingerprint=[digest(__file__),digest('transit/evidence'),digest('data/'+k+'/index.json')]
    cache=Path('review/transit')/sha(encode(fingerprint))
    with Pipe('transit/evidence') as p:
        for i,it in enumerate(sorted(index,key=lambda r:(r['id'],r['tag']))):
            t=it['tag']
            if t not in ('Hand','UniformHand'):continue
            w=family(k,it['id']);assert it['hash']==digest(it['file'])
            body=read(it['file']);assert len(body)==12
            saved=cache/(it['id']+'_'+t+'.json.gz')
            if saved.exists():
                rec=read(saved);assert rec['lock']==sha(encode(rec['data']))
            else:
                x=[]
                for j,s in enumerate(w['scenes'][:8]):
                    o=body[j]
                    a=p(request(s,o['method'],o['stream'],**cfg['methods'][t]['options']))
                    u=a.pop('measurement')
                    d=a.pop('dead')
                    assert without_time(a)==without_time(o),(it['id'],j,t)
                    b=o['steps'][8]['plan']['extra']
                    assert u['6']['full']==b['surplus'] and u['6']['full_d']==b['certified_d']
                    summary=o['summary']
                    assert not d or not summary['success']
                    line=dict(tag=t,id=it['id'],idx=j,near=s['entrance'],far=s['width'],plates=s['n'],
                           status=summary['status'],feed=summary['feed'],looks=summary['looks'],half=summary['half'])
                    for l in ('6','30','120'):
                        for tip in ('full','short'):
                            line[tip+l]=u[l][tip]
                            line[tip+l+'_x'],line[tip+l+'_z']=u[l][tip+'_d']
                    x.append([line,d])
                rec=dict(lock=sha(encode(x)),data=x)
                dump(saved,rec)
            for r,d in rec['data']:
                total.append(r)
                if d:miss.append({**r,**d})
            if len(total)%32==0:print(stamp(),len(total),len(miss),flush=True)
    assert len(total)==384
    assert {u['id'] for u in total}=={'elbow_'+str(i) for i in range(1821000,1821024)}
    for name,data in [('rays',total),('dead',miss)]:
        save_csv(dest/(name+'.csv'),({k:u[k] for k in sorted(u)} for u in data))
    summary=[]
    for tag in ['Hand','UniformHand']:
        for near in (68,80):
            a=[r for r in total if r['tag']==tag and r['near']==near]
            z=[r for r in miss if r['tag']==tag and r['near']==near]
            b=dict(tag=tag,near=near,n=len(a),budget=sum(r['status']=='budget' for r in a),
                lost=len(z),legal=sum(r['endpoints']>0 for r in z),alternate=sum(r['straight']+r['via']>0 for r in z))
            for l in ('6','30','120'):
                for use in ('full','short'):
                    b[use+l]=sum(r[use+l]>1e-6 for r in a)
            print(b,flush=True);summary.append(b)
    save_csv(dest/'counts.csv',summary)
    print('PASS',stamp(),len(total),'replayed',len(miss),'first infeasible deadlines')
if __name__=='__main__':os.chdir(root);run()

