#!/usr/bin/python3
"""Geometric difficulty, visible contrast and blocked-axis strata, post hoc."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import numpy as np
folder=Path('analysis/entry')
def trajectories(name):
    cfg,_=check_all(name)
    selected=['matrix_510011','duct_520025','matrix_510005','duct_520071']
    base=Path('data/entry')/name
    info=[];pairs=[]
    code=digest('audit/entry')
    end=time.monotonic()
    with Pipe('audit/entry') as vis:
        for t,(key,f) in enumerate(cases(cfg)):
            ident=f['id'];g=family(key,ident);sc=g['scenes']
            p=path(name,key,ident,'R2');h=digest(p)
            assert h==read(p.with_suffix('.ok'))['hash']
            token=sha(encode([f['hash'],h,code]))
            here=base/(ident+'.json.gz')
            if here.exists():
                raw=read(here);assert raw['token']==token;z=raw['rows']
            else:
                z=vis(dict(worlds=[dict(geom=w['geom']) for w in sc],raw=ident in selected))
                dump(here,dict(token=token,rows=z))
            seq=read(p)
            assert len(z)==len(sc)==len(seq)
            choices=[]
            for j,(w,d,r) in enumerate(zip(sc,z,seq)):
                a=r['steps'][0]
                assert d['valid']==int(a['observation']['valid'])
                plan=a['plan']
                c=(plan.get('u'),plan.get('ds'),plan['chosen'],plan.get('score'))
                # The random streams are not required to agree. This checks
                # the actual implications of equal images, including any search.
                for k in range(j):
                    if sc[k].get('width')==w.get('width') and sc[k].get('n')!=w.get('n'):factor='count'
                    elif sc[k].get('width')!=w.get('width') and sc[k].get('n')==w.get('n'):factor='width'
                    else:continue
                    pairs.append(dict(id=ident,family=g['type'],i=k,j=j,factor=factor,
                        changed=d['changed'][k],different=d['different'][k],
                        same=int(c==choices[k]),same_cover=int(a['new']==seq[k]['steps'][0]['new']),
                        success_changed=int(r['summary']['success']!=seq[k]['summary']['success'])))
                choices.append(c)
                info.append(dict(run=name,family=g['type'],split=key,id=ident,idx=j,n=w.get('n',''),width=w.get('width',''),
                     mm=d['gap'],obstructed=int(d['gap']<=0),objects=d['objects'],nearest=d['closest'],
                     deep=d['deep'],valid=d['valid'],median=d.get('median',''),far=d.get('max',''),
                     initial=a['new'],success=int(r['summary']['success']),status=r['summary']['status'],
                     file=p.as_posix(),sha=h,geometry=f['hash'],entry=here.as_posix()))
            if time.monotonic()-end>60:print(stamp(),name,t+1,'scenes',len(info),flush=True);end=time.monotonic()
    d=folder/name
    save_csv(d/'axis.csv',info);save_csv(d/'pairs.csv.gz',pairs)
    groups=sorted(set(a['family'] for a in info));equiv=[]
    for group in groups:
        row0=[z for z in info if z['family']==group]
        print(group,len(row0),sum(z['obstructed'] for z in row0),'require a turn or different approach')
        for k in ['count','width']:
            a=[z for z in pairs if z['family']==group and z['factor']==k]
            if not a:continue
            b=[z for z in a if z['changed']==0]
            v=dict(family=group,factor=k,n=len(a),equal=len(b),close=sum(z['different']==0 for z in a),same=sum(z['same'] for z in b),
                   same_roi=sum(z['same_cover'] for z in b),changes=sum(z['success_changed'] for z in b),
                   median=float(np.median([z['different'] for z in a])))
            assert v['equal']==v['same_roi']
            print(v,flush=True);equiv.append(v)
    if equiv:save_csv(d/'equality.csv',equiv)
    entries={(z['id'],z['idx']):z for z in info}
    table=collections.defaultdict(list)
    for item in get_csv('analysis/'+name+'/episodes.csv.gz'):
        z=entries[(item['id'],int(item['idx']))]
        assert int(item['roi_init'])==z['initial']
        table[item['tag']].append((z,item))
    cells=[];within=[]
    for tag,items in sorted(table.items()):
        for family_name in groups:
            a=[(z,r) for z,r in items if z['family']==family_name]
            levels=sorted(set((z['n'],z['width']) for z,r in a))
            for n,width in levels:
                arms=[(z,r) for z,r in a if z['n']==n and z['width']==width]
                if len(arms)<2:continue
                m=len(arms)
                cells.append(dict(tag=tag,family=family_name,n=n,width=width,episodes=m,
                    obstructed=sum(z['obstructed'] for z,r in arms),min_mm=min(z['mm'] for z,r in arms),
                    median_mm=float(np.median([z['mm'] for z,r in arms])),initial=sum(z['initial'] for z,r in arms)/m,
                    deep=sum(z['deep'] for z,r in arms)/m,direct_ok=sum(int(r['success']) for z,r in arms if not z['obstructed']),
                    other_ok=sum(int(r['success']) for z,r in arms if z['obstructed'])))
            for blocked in [0,1]:
                subset=[(z,r) for z,r in a if z['obstructed']==blocked]
                if not subset:continue
                # Paired comparison within the observed subset. Bootstrap all
                # mothers in the family, including those with zero selected cases.
                moms=sorted(set(z['id'] for z,r in a))
                arr=np.zeros((len(moms),2))
                for z,r in subset:
                    i=moms.index(z['id']);arr[i,0]+=1;arr[i,1]+=z['success']-int(r['success'])
                live=arr[:,0]>0
                low=high=''
                if sum(live)>=30:
                    w=np.random.RandomState(87401).multinomial(len(moms),[1./len(moms)]*len(moms),10000)
                    v=w@arr
                    assert np.min(v[:,0])>0
                    low,high=np.percentile(v[:,1]/v[:,0],[2.5,97.5])
                win=sum(z['success']==1 and int(r['success'])==0 for z,r in subset)
                lose=sum(z['success']==0 and int(r['success'])==1 for z,r in subset)
                within.append(dict(tag=tag,family=family_name,blocked=blocked,episodes=len(subset),groups=sum(live),
                     ours=sum(z['success'] for z,r in subset),ok=sum(int(r['success']) for z,r in subset),
                     risk=sum(int(r['risk']) for z,r in subset),plus=win,minus=lose,delta=(win-lose)/len(subset),lo=low,hi=high))
    save_csv(d/'subgroups.csv',within);save_csv(d/'cells.csv',cells)
    print('PASS',stamp(),name,len(info),len(within),len(cells),flush=True)
if __name__=='__main__':
    os.chdir(root)
    for name in sys.argv[1:]:trajectories(name)

