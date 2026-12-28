#!/usr/bin/python3
"""Reproducible contrasts. Pick lowest family seed and variant, show reversals too."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'scripts')]
from inference import *
from replays import subset,validate_state
def source(name,first,second):
    checked(name)
    pairs={}
    for r in get_csv(rows_file(name)):
        if r['tag'] in (first,second):
            pairs.setdefault((r['id'],int(r['idx'])),{})[r['tag']]=r
    runs=[]
    for key in sorted(pairs):
        a,b=(pairs[key][m] for m in [first,second])
        assert a['stream']==b['stream']
        runs.append(dict(run=name,id=key[0],index=key[1],kind=a['type'],count=int(a['n']),width=float(a['width']),
                first=first,second=second,outcome=a['status'],reference=b['status'],set=a['set'],
                left=a['file'],right=b['file'],sha1=a['file_sha'],sha2=b['file_sha'],frames1=int(a['frames']),frames2=int(b['frames'])))
    return runs
controls=[('workarc_test','Active','P0'),('workarc_test','Active','VisualWork'),('curve_test','R2','TBSc'),
    ('curve_test','R2','Dual'),('workarc_test','Active','Ray'),('workarc_plain','Active','Ray'),
    ('curve_transit_val','D1','U5'),('curve_area','Area','R2')]
def census(k):
    groups=source(*k)
    rows=[]
    for f in sorted(set(r['kind'] for r in groups)):
        by=[r for r in groups if r['kind']==f]
        diff=lambda t:[q for q in by if q['outcome']!=q['reference'] and q[t]=='success']
        plus,minus=map(diff,('outcome','reference'))
        compact=lambda q:str(q['id'])+'['+str(q['index'])+'] '+str(q['outcome'])+' / '+str(q['reference'])
        print(k[0],k[1],k[2],f,len(plus),len(minus),compact(plus[0]) if plus else '-',compact(minus[0]) if minus else '-',flush=True)
        for key in sorted(set((r['count'],r['width']) for r in by)):
            filt=lambda a:[q for q in a if (q['count'],q['width'])==key]
            a,b=filt(plus),filt(minus)
            rows.append(dict(run=k[0],first=k[1],second=k[2],kind=f,n=key[0],width=key[1],
               total=len(filt(by)),gained=len(a),lost=len(b),first_win=compact(a[0]) if a else '',first_loss=compact(b[0]) if b else ''))
    return rows
if __name__=='__main__':
    os.chdir(root)
    save_csv('analysis/film/census.csv',[r for k in controls for r in census(k)])
