#!/usr/bin/python3
"""Independent projection and visibility audit for selected, arrived zero-gain poses."""
from depth import *
# The discrete coverage denominator uses voxel centres, not arbitrary ray coordinates.
left=lo+step*np.ceil((np.array(roi0)-lo)/step-.5)
right=lo+step*np.ceil((np.array(roi1)-lo)/step-.5)
assert np.prod((right-left)/step)==12500
def diagnose(world,node):
    p,D=rays({'state':node})
    zero=np.abs(D)<1e-12;E=np.where(zero,1,D)
    u,v=(left-p)/E,(right-p)/E
    enter=np.maximum(0,np.where(zero,-np.inf,np.minimum(u,v)).max(1))
    leave=np.minimum(600,np.where(zero,np.inf,np.maximum(u,v)).min(1))
    use=(leave>enter+1.e-8)&~(zero&((p<left)|(p>=right))).any(axis=1)
    a=D[use];dist=np.full(len(a),1.e20)
    for o in world['geom']:(box if o['radius']==0 else pipe)(dist,p,a,o)
    line=fk(node['q'],node['feed'],False)[0]
    selfmask=np.full(len(a),1.e20)
    for i in range(4):pipe(selfmask,p,a,dict(c=line[i],h=line[i+1],radius=30.))
    valid=(dist<=600)&(dist>0)&(dist<selfmask)
    exposed=valid&(dist>=enter[use]+1.e-7)
    # No valid ray may enter the ROI voxel set.
    assert not exposed.any(),(node,exposed.sum(),dist[exposed],enter[use][exposed])
    why='no_ray' if not len(a) else ('blocked' if valid.all() else ('no_return' if not valid.any() else 'mixed'))
    return dict(cause=why,rays_into_box=len(a),hit_before=int(valid.sum()),
        no_return=int((dist>600).sum()),masked=int(((dist<=600)&(dist>=selfmask)).sum()),
        nearest_entry=float(enter[use].min()) if len(a) else '',
        farthest_intercept=float(dist[valid].max()) if valid.any() else '')
def run():
    c=collections.defaultdict(list)
    for t in get_csv('analysis/pose_frames/count.csv.gz'):
        if int(t['arrived']) and not int(t['useful']):c[t['file']].append(t)
    rows=[];by=collections.Counter()
    for i,(f,group) in enumerate(sorted(c.items())):
        assert digest(f)==group[0]['sha']
        x=read(f)['output']
        cache={}
        for t in group:
            member=x['methods'][t['tag']];s=member['options'][member['plan']['chosen']];ch=s['check']
            assert ch['status']=='arrived' and ch['gain']==0
            info=dict(cause='already_known',rays_into_box='',hit_before='',no_return='',masked='',nearest_entry='',farthest_intercept='')
            if not ch['visible']:
                key=sha(encode(s['end']))
                if key not in cache:
                    cache[key]=diagnose(family('poses',t['id'])['scenes'][0],s['end'])
                info=cache[key]
            row={k:t[k] for k in ['family','id','slot','tag','source','choice','selected_trial','file','sha','sees','seen']}
            row.update(info);by[row['tag'],row['cause']]+=1;rows.append(row)
        if i%64==63:print(stamp(),i+1,'states',len(rows),'poses',flush=True)
    save_csv('analysis/pose_frames/unseen.csv',rows)
    out=[]
    for t in get_csv('analysis/pose_frames/funnel.csv'):
        if t['slot']!='all':continue
        r={k:t[k] for k in ('tag','arrived_zero','arrived_not_visible')}
        r.update({k:by[r['tag'],k] for k in ['already_known','blocked','mixed','no_return','no_ray']})
        assert int(t['arrived_zero'])==sum(r[k] for k in ['already_known','blocked','mixed','no_return','no_ray'])
        out.append(r)
    save_csv('analysis/pose_frames/unseen_summary.csv',out)
    print('PASS',len(rows),'arrived with zero gain. Independent box',left,right,flush=True)
if __name__=='__main__':os.chdir(root);run()

