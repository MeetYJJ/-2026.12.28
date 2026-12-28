#!/usr/bin/python3
"""Compatibility for empty extra fields during constant-shape insertion.
Only the presence test for LP counters expects a mapping. Raw records, including
the nulls, are compared as saved by subset(), and never rewritten here."""
from worlds import *
import metrics
native=metrics.primary
def compatible(o):
    if any(v.get('plan',{}).get('extra',{}) is None for v in o['steps']):
        assert o['method']['method']=='Aperture'
        frames=[]
        for v in o['steps']:
            p=v.get('plan')
            if p and p['extra'] is None:
                assert v['state']['feed']>0 and p['trials']==1
                if p['chosen']>=0:assert p['origin']=='through_aperture'
                v=dict(v,plan=dict(p,extra={}))
            frames.append(v)
        o=dict(o,steps=frames)
    return native(o)
def install():
    metrics.primary=compatible
if __name__=='__main__':
    os.chdir(root);install()
    if sys.argv[1]=='invalid':
        process('curve_hull_pilot',1)
        from evaluate import details
        details('curve_hull_pilot')
        print('Recorded only. HG00 excluded due to invalid Rim initial score.')
    elif sys.argv[1]=='recheck':
        from redo import newversion,EXE,corrected
        corrected()
        verify_lock('hull-core')
        name='curve_hull_recheck'
        conf=read('config/'+name+'.json')['batches'][name]
        perform('hull_recheck','hull_recheck',conf['methods'],1,release=newversion,exe=EXE)
        from evaluate import stats
        stats(name)
        import check
        check.replay(name,2,'Hull Even Rim')
    else:raise ValueError('invalid or recheck')

