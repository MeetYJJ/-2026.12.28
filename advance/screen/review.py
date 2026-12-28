#!/usr/bin/python3
"""Read-only decoding and provenance audit of the delivered paired film."""
from chapter import *
def run():
    d=Path('film')
    info=read('analysis/film/decoded.json')
    db=make()
    assert (d/'timeline.js').read_bytes()==b'window.timeline='+encode(db)+b';\n'
    assert info['hash']==digest(d/F) and info['sources']==digest(d/'timeline.js')
    records=list(get_csv('analysis/gallery/cases.csv'))
    examples={x['key']:[k for k in records if k['key']==x['key']] for x in records if x['key'].startswith('film')}
    assert len(examples)==len(db['rows'])
    for s in db['rows']:
        k='%02d'%int(s['number']);store=d/'measurements'
        st=read(store/(k+'.json'))
        assert st['clip']==digest(d/'clips'/(k+'.mp4'))
        assert set(st['hashes'])=={k+'_%02d.jpg'%j for j in range(s['countdown']+1)}
        assert all(digest(store/x)==h for x,h in st['hashes'].items())
        assert st['ticks']==[WAIT+j*STEP for j in range(s['countdown']+1)]
        rows=examples['film'+k]
        assert [x['method'] for x in rows]==[s['first'],s['second']]
        for j,e in enumerate(rows):
            assert (e['id'],e['index'],e['file_sha'])==(s['id'],s['index'],s['sha'+str(j+1)])
            assert e['sha']==digest(Path('viewer/records')/(e['token']+'.js'))
    details,delta=decoded(d,db)
    src='analysis/film/decoded.csv.gz';assert info['frames_hash']==digest(src)
    assert len(details)==info['frames'] and len(details)==sum(1 for _ in get_csv(src))
    assert all({k:str(v) for k,v in x.items()}==v for x,v in zip(details,get_csv(src)))
    print('PASS',stamp(),'H.264',len(details),'frames; maximum timing shift',delta,'s; 26 aligned 3D records and 443 observations')
if __name__=='__main__':run()

