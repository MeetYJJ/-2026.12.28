#!/usr/bin/python3
"""Replay every construction witness through the final reloaded monitor."""
from formal import *
def confirm(subsets=None):
    subsets=subsets or ['test','stress','external','sensor']
    rows=[]
    with Pipe('bin/generate',cwd=verify(V)[0]) as test:
        for split in subsets:
            start=len(rows)
            for x in keys(split):
                f=family(split,x['id']);t=f['type']
                if t=='lattice':
                    assert 'witness' not in f
                    continue
                margin=.10 if t in ('slim','weave') else .4 if t in ('matrix','duct') else .35
                w=f['witness']
                assert len(w)<=26
                for j,s in enumerate(f['scenes']):
                    p=test(dict(confirm=dict(geom=s['geom']),witness=w,margin=margin))
                    assert p['ok'] and p['lower']>margin and p['min_sample']>=p['lower']
                    rows.append(dict(split=split,id=x['id'],idx=j,required=margin,source=x['hash'],
                                type=t,attempts=f['cert']['attempts'],steps=len(w)-1,**p))
            done=rows[start:]
            assert done
            print('PASS',split,len(done),'all support witnesses',min(q['lower'] for q in done),flush=True)
    save_csv('analysis/protocol/certificates.csv.gz',rows)
if __name__=='__main__':
    os.chdir(root);confirm(sys.argv[1:] or None)

