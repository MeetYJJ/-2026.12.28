#!/usr/bin/python3
"""Reproduce the first certified finite-pixel loss from the subdivided ring."""
from world import *
from prove_arcs import trial
from depth import rays
import numpy as np
import gzip
def make():
    records=list(get_csv('analysis/retreat_pilot/lost.csv'))
    ang=float(records[0]['angle'])
    assert abs(math.degrees(ang)-109.85625)<1.e-9
    def point(r):return [r*cos(ang),28.75,r*sin(ang)]
    def target(r):
        return dict(box(point(30.),point(r),'point' if r==30 else 'radial'),radius=.75)
    src=read('data/hidden_rod/spec.json')['scenes'][0]['geom']
    assert len(src)==5
    return dict(number=1,angle=ang,open=src,ball=src+[target(30.)],rod=src+[target(255.)],
                witness=pathway([-4*cos(ang),-4*sin(ang)]))
def main():
    verify_lock('retreat')
    study=make();folder=Path('data/pixel_loss')
    fixed(folder/'spec.json',encode(study)+b'\n')
    output=[];details=[]
    with Pipe(EXE) as simulate,Pipe('audit/arc_guard') as guard:
        for k in ['open','ball','rod']:
            obs=study[k]
            witness=guard(dict(geom=obs,items=[dict(path=study['witness'])]))[0]
            assert not witness['contact'] and not witness['unproved']
            saved={}
            for kind in ['Flat','Lift']:
                mode=picker(kind,study['number'])
                req=task_request(dict(methods={kind:mode}),kind,'',dict(id='hull_982040'),6,dict(geom=obs))
                o=simulate(dict(req,full=True))
                validate(o);saved[kind]=o
                s=o['summary']
                record=folder/(k+'_'+kind+'.json.gz')
                if record.exists():assert without_time(read(record))==without_time(o)
                else:fixed(record,gzip.compress(encode(o),compresslevel=4,mtime=0))
                v=guard(dict(geom=obs,items=[trial(o)]))[0]
                assert v['contact']==int(s['status']=='contact') and not v['unproved']
                g=o['steps'][:9]
                assert len(g)==9
                near=sum(t['plan']['extra']['near_frame'] for t in g)
                axis=g[-1]['plan']['extra'].get('axis')
                frame=[];all_index=[]
                p=np.array(study['ball'][-1]['c'])
                for j,r in enumerate(g):
                    pos,D=rays(r);dis=p-pos
                    t=np.clip(D@dis,0,600)
                    d=np.linalg.norm(t[:,None]*D-dis,axis=1)
                    mask=d<=.75
                    if k=='ball':
                        values=np.array(r['range'])
                        pilot=t[mask]-np.sqrt(.75**2-d[mask]**2)
                        assert np.allclose(values[mask],pilot,atol=1.e-8,rtol=1.e-9)
                        correct=int(r['plan']['extra']['near_frame'])
                        assert correct==int(mask.sum())
                        all_index.extend((j,int(i%64),int(i//64)) for i in np.flatnonzero(mask))
                    h=np.argmin(d)
                    details.append(dict(world=k,tag=kind,tick=j,ball_count=int(mask.sum()),gap=d[h]-.75,
                         pixel_x=h%64,pixel_z=h//64,near=r['plan']['extra']['near_frame']))
                    frame.append(d[h]-.75)
                row=dict(world=k,tag=kind,status=s['status'],feed=s['feed'],end_y=s['y'],recursion_depth=v['depth'],
                     axis_x=axis[0],axis_z=axis[1],near=near,ball_min=min(frame),hits=str(all_index) if k=='ball' else '',
                     witness=witness['lower_mm'],unresolved=v['unproved'],steps=v['steps'],path=record.as_posix(),hash=digest(record))
                output.append(row);print(stamp(),row,flush=True)
            for j,(a,b) in enumerate(zip(saved['Flat']['steps'][:9],saved['Lift']['steps'][:9])):
                for name in ['f','up']:assert np.linalg.norm(np.array(a['state']['cam'][name])-b['state']['cam'][name])<1e-8
    clear,blind=[read(folder/(k+'_Lift.json.gz')) for k in ('open','ball')]
    assert blind['summary']['status']=='contact' and len(blind['steps'])==12
    centre=np.asarray(study['ball'][-1]['c'])
    snaps=[]
    for j,(a,b) in enumerate(zip(clear['steps'],blind['steps'])):
        assert all(a[x]==b[x] for x in ('state','observation','range','seen','points','plan'))
        assert [x['command'] for x in a['execution']]==[x['command'] for x in b['execution']]
        pos,D=rays(b);u=centre-pos
        t=np.clip(D@u,0,600)
        g=np.linalg.norm(np.cross(D,u),axis=1)
        i=np.argmin(np.linalg.norm(u-D*t[:,None],axis=1))
        closest=np.linalg.norm(u-D[i]*t[i])-.75
        assert closest>0
        if 0<t[i]<600:assert abs(g[i]-.75-closest)<1e-10
        snaps.append(dict(tick=j,minimum_gap=closest,x=i%64,z=i//64,same=len(a['range']),
                        position_y=pos[1],image_sha=sha(encode(a['range'])),plan_sha=sha(encode(a['plan']))))
    grazing=28.75+30-math.sqrt(30.75**2-30.**2)
    assert grazing==52 and 0<=grazing-blind['summary']['feed']<.001
    assert blind['steps'][-1]['execution'][-1]['link']==4
    folder=Path('analysis/pixel_loss')
    save_csv(folder/'prefix.csv',snaps)
    save_csv(folder/'result.csv',output);save_csv(folder/'optical.csv',details)
    print('PASS',stamp(),'sphere example',len(output),flush=True)
if __name__=='__main__':
    os.chdir(root);main()

