#!/usr/bin/python3
"""Compute command agreement among equal-action trajectories after one lost frame."""
import sys,statistics,collections
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/v) for v in ('fov','scripts')]
from common_fov import *
def main():
    verify_lock('fov-next')
    checked(NAME)
    base=Path('analysis')/NAME
    rows=list(get_csv(base/'actions.csv.gz'))
    grouped=collections.defaultdict(dict)
    for r in rows:
        if r['tag'] in ('R2','R4','Masked','Drop') and int(r['at'])>=0:
            grouped[(r['id'],r['sensor'])][r['tag'],int(r['idx'])]=r
    out=[];start=time.monotonic()
    for (label,cond),slot in sorted(grouped.items()):
        lock=sha(encode([digest('manifests/fov-next.lock'),list(slot.values())]))
        cache=Path('review/fov_next',label,cond+'.json.gz')
        if cache.exists():
            record=read(cache)
            assert record['lock']==lock and sha(encode(record['rows']))==record['digest']
            out+=record['rows'];continue
        raw={};batch=[]
        for s in slot.values():
            if s['tag'] in raw:continue
            assert digest(s['file'])==s['sha']
            raw[s['tag']]=read(s['file'])
        for j in sorted({i for m,i in slot}):
            for kept,masked in [('R2','Drop'),('R4','Masked')]:
                u=slot[kept,j];v=slot[masked,j]
                a,b=raw[kept][j]['steps'],raw[masked][j]['steps']
                k=int(u['at']);assert k==int(v['at'])
                assert a[k]['execution']==b[k]['execution']
                t=k+1
                assert (t<len(a))==(t<len(b))==bool(int(v['masked']))
                body=dict(id=label,family=u['family'],sensor=cond,idx=j,tag=kept,other=masked,tick=k,
                    arrived=int(t<len(a)),vox='',same='',commands='',real_equal='',still='',lost_trial='',different='')
                if t<len(a):
                    assert a[t]['state']==b[t]['state'] and b[t]['masked'] and b[t]['new']==0
                    added=a[t]['new'];assert added==int(u['new_roi'])
                    ca=cmd(a[t]);cb=cmd(b[t]);same=int(ca==cb)
                    if kept=='R4':assert same==int(v['next_same'])
                    body.update(vox=added,same=same,commands=int(bool(ca and cb)),real_equal=int(bool(same and ca)),
                        still=int(not ca and not cb),lost_trial=int(bool(ca)!=bool(cb)),different=int(bool(ca and cb and ca!=cb)))
                batch.append(body)
        out+=batch
        dump(cache,dict(lock=lock,rows=batch,digest=sha(encode(batch))))
        if time.monotonic()-start>60:
            print(stamp(),label,len(out),'equal first action pairs',flush=True);start=time.monotonic()
    assert len(out)==sum(1 for r in rows if r['tag'] in ('R2','R4') and int(r['at'])>=0)
    save_csv(base/'command_pairs.csv.gz',out)
    group=[]
    for sensor in SENSORS:
        for tag in ('R2','R4'):
            x=[r for r in out if r['tag']==tag and r['sensor']==sensor]
            t=[z for z in x if z['arrived']]
            res=dict(sensor=sensor,tag=tag,n=len(x),arrived=len(t),mean=statistics.mean(z['vox'] for z in t))
            for f in ('same','commands','real_equal','still','lost_trial','different'):res[f]=sum(z[f] for z in t)
            assert res['same']+res['lost_trial']+res['different']==len(t)
            assert res['commands']==res['real_equal']+res['different']
            group.append(res)
    save_csv(base/'command_effect.csv',group)
    print('PASS',stamp(),len(out),'matched commands',sum(r['arrived'] for r in out),'acquired images')
if __name__=='__main__':
    os.chdir(root);main()

