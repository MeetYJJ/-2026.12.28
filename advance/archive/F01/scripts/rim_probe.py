#!/usr/bin/python3
from metrics import *
def summarize(run,peek='R4',masked='Masked',base='R2'):
    selected=[];total=0;same=0
    def post(o,i):return o['steps'][i+1]['state'] if len(o['steps'])>i+1 else None
    cfg,index=check_all(run)
    with Pipe('bin/rim_probe') as probe:
        for x in index:
            if x['tag']!=peek:continue
            ss=x['set'];identity=x['id']
            a,b,c=[read(path(run,ss,identity,tag)) for tag in (base,peek,masked)]
            for idx,(u,v,m) in enumerate(zip(a,b,c)):
                total+=1
                keys=[i for i,s in enumerate(v['steps']) if (s.get('plan',{}).get('extra') or {}).get('peek')]
                if not keys:
                    assert u['summary']['status']==v['summary']['status']==m['summary']['status']
                    assert [s['state'] for s in u['steps']]==[s['state'] for s in v['steps']]==[s['state'] for s in m['steps']]
                    same+=1;continue
                assert len(keys)==1
                k=keys[0];s=v['steps'][k];pl=s['plan'];ex=pl['extra']
                assert [t['state'] for t in v['steps'][:k+1]]==[t['state'] for t in u['steps'][:k+1]]
                assert [t['state'] for t in v['steps'][:k+2]]==[t['state'] for t in m['steps'][:k+2]]
                assert ex['old_u']==u['steps'][k]['plan']['u']
                assert pl['ds']==0 and ex['missing']==len(ex['rim'])
                if k+1<len(m['steps']):assert m['steps'][k+1].get('masked',False)
                world=family(ss,identity)['scenes'][idx]
                res=probe(dict(scene=dict(geom=world['geom']),base=post(u,k),peek=post(v,k),rim=ex['rim']))
                z=dict(run=run,world=ss,id=identity,type=identity.split('_')[0],index=idx,tick=k,
                       suggested_base=ex['ordinary'],suggested_peek=pl['terms']['visible_rim'],
                       seen_change=res['peek']-res['base'],**res)
                for tag,o in zip(['direct','aimed','masked'],[u,v,m]):
                    s=o['summary']
                    z[tag+'_ok']=s['success'];z[tag+'_risk']=int(s['status'] in ('contact','uncertified'))
                    z[tag+'_status']=s['status'];z[tag+'_y']=s['y'];z[tag+'_seen']=s['roi_after']
                selected.append(z)
    save_csv('analysis/'+run+'/rim_probe.csv',selected)
    assert len(selected)+same==total
    print(run,'episodes',total,'peek',len(selected),'exact no-peek matches',same)
    print({k:sum(r[k] for r in selected) for k in ['unique','base','peek','seen_change','direct_ok','aimed_ok','masked_ok','direct_risk','aimed_risk','masked_risk']})
if __name__=='__main__':
    os.chdir(root);summarize(*sys.argv[1:])

