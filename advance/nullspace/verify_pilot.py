#!/usr/bin/python3
"""A separately rebuilt summary on two old design checks, not a measured run."""
from report import *
def selftest():
    app=inputs()
    with Pipe(SIM) as single,Pipe('workarc/sim') as W,Pipe('curve/generator') as G:
        for kind in design(0,2):
            g=G(dict(type=kind['type'],seed=kind['start']+1,counts=kind['counts'],widths=kind['widths']))
            i=0 if g['type']=='port' else 4
            scene=g['scenes'][i]
            provider='Q8' if not i else 'TBSc'
            stream=18782+g['seed']
            prior=W(request(scene,app['methods'][provider],stream,**app['settings']))
            h=history(prior,5,0);slot='first'
            data=dict(fields=dict(id=g['type']+'_'+str(g['seed']),slot=slot,provider=provider,type=g['type'],
                idx=i,n=scene['n'],width=scene['width'],file='pilot',prior_status=prior['summary']['status']))
            for timed in [False,True]:
                a=op(scene,h,slot,stream,app,timed)
                r=single(a)
                inspect_record(r,slot,len(h),timed)
                if not timed:
                    prior_at=prior['steps'][len(h)-1]
                    if prior_at.get('plan'):
                        nxt=prior['steps'][len(h)]['new'] if len(prior['steps'])>len(h) else 0
                        assert_equal(r['methods'][provider],prior_at['plan'],slot,nxt)
                data['timed' if timed else 'count']=r
            c,t,p=analysis(data,'test')
            assert len(c)==len(TAGS) and len(t)==3*len(c) and len(p) in (0,5)
            assert all(len(row)==len(c[0]) for row in c)
            assert len(collect(c,['tag'],['risk','gain','rho']))==2*len(TAGS)
            print(stamp(),provider,len(c),len(t),len(p),'OK',flush=True)
    print(stamp(),'PASS processed two pilots',flush=True)
if __name__=='__main__':
    os.chdir(root);selftest()

