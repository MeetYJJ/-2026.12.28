#!/usr/bin/python3
from record import *
import depth

def logic():
    base={k:dict(episodes=576,success=455,risk=21) for k in profiles('val')}
    z=decide_sil(base)
    assert z['choice']=='Vertical' and not z['qualified']
    base['Pair']['success']+=17
    assert decide_sil(base)['choice']=='Vertical'
    base['Pair']['success']+=1
    assert decide_sil(base)['choice']=='Pair' and not decide_sil(base)['qualified']
    base['Adjust'].update(success=468,risk=15)
    assert decide_sil(base)['choice']=='Adjust' and decide_sil(base)['qualified']
    base['Adjust']['success']-=1
    assert decide_sil(base)['choice']=='Pair'
    assert len(ledger()['final'])==3
    assert len(contrasts('Vertical'))==8 and len(contrasts('Adjust'))==9
def prism(p,h):
    return dict(c=p,h=h,r=np.eye(3).tolist(),tag='box',radius=0.)
def main():
    logic()
    verify_lock('sil-plan')
    assert Path('logs/sil-grid.txt').read_text().splitlines()[-1].startswith('PASS')
    counts=collections.Counter();rows=[];rays=[]
    geometry=['slot_2802000','rail_2803000','frame_2800000','barred_2801000']
    with Pipe(PROGRAM) as sim,Pipe('workarc/sim',cwd='archive/WAC01') as arch,Pipe('audit/arc_guard') as guard:
        for i,ref in enumerate(PHASES):
            bank=profiles('test',ref)
            def run_one(tag,w,idx=0,full=False,one=False,old=False):
                req=task_request({'methods':bank},tag,'sample',dict(id='sil_check'),idx,w)
                exe=arch if old else sim
                return exe(dict(req,one=one,full=full))
            if i==0:
                # Hidden solid changes completely behind a common opaque screen.
                cover=prism([0.,95.,0.],[240.,1.,240.])
                staged=[dict(geom=[cover,prism([e*18.,125.,37.],[14.,10.,20.])]) for e in (0.,1.)]
                for tag in bank:
                    x,y=[run_one(tag,w,one=True,full=True)['steps'][0] for w in staged]
                    assert x['range']==y['range'] and state(x)==state(y) and max(x['range'])<180.
                    assert no_time(x['plan'])==no_time(y['plan'])
                    counts['hidden']+=1
            for key in geometry:
                g=read('data/sil_sample/'+key+'.json.gz')
                for j in (0,len(g['scenes'])-1):
                    w=g['scenes'][j]
                    raw={t:run_one(t,w,j) for t in bank}
                    paired(raw,ref)
                    if i==0:
                        for tag in STOCK:
                            assert no_time(raw[tag])==no_time(run_one(tag,w,j,old=True)),(key,j,tag)
                            counts['legacy']+=1
                        snap=run_one('Adjust',w,j,full=True)
                        for k,s in enumerate(snap['steps'][:4]):
                            e=depth.audit(w,s)
                            assert e['changed']==0 and e['diff_free']==e['diff_hit']==0,(key,j,k,e)
                            rays.append(dict(id=key,idx=j,tick=k,**e))
                            counts['independent']+=e['pixels']
                        assert snap['summary']['status']==raw['Adjust']['summary']['status']
                        assert len(snap['steps'])==len(raw['Adjust']['steps'])
                        def slim(o):return {k:d for k,d in o.items() if k not in ('arc','line','cable')}
                        for x,y in zip(snap['steps'],raw['Adjust']['steps']):
                            assert dict(state(x),state=slim(x['state']))==state(y)
                            assert [slim(c) for c in moves(x)]==moves(y)
                    def prepared(o):
                        return dict(summary=o['summary'],steps=[dict(state=v['state'],execution=v.get('execution',[])) for v in o['steps']])
                    checked0=guard(dict(geom=w['geom'],items=[prepared(a) for a in raw.values()]))
                    for (tag,o),check in zip(raw.items(),checked0):
                        validate(o)
                        assert check['unproved']==0 and check['contact']==int(o['summary']['status']=='contact')
                        metrics=result(o)
                        through,lines=passages(o,w,g['type'])
                        counts['events']+=1;counts['cuts']+=len(lines)
                        if tag=='Adjust':assert metrics['calls']==2
                        if tag=='Masked':assert metrics['masked']==1
                        if tag in ['PMute','VMute']:assert metrics['masked']==2
                        rows.append(dict(id=key,idx=j,reference=ref,tag=tag,**metrics,**through))
                print(stamp(),ref,key,dict(counts),flush=True)
    assert counts['legacy']==48 and counts['hidden']==22 and counts['events']==528 and counts['independent']==98304
    save_csv('analysis/sil_debug/controls.csv',rows)
    save_csv('analysis/sil_debug/images.csv',rays)
    print('PASS',stamp(),dict(counts),'closed-loop, shared entry, full and masked rays',flush=True)
if __name__=='__main__':main()

