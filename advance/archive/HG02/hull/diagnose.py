#!/usr/bin/python3
"""Re-render zero-feed depths to track closure of support deficits.
No execution is altered. Contradictory returns are a post-hoc diagnostic.
Do not use truth, success or gate results as a predictor of the next view."""
from worlds import *
from check import shadow
import numpy as np

def gap(sectors):
    u=sorted(set(sectors))
    return max((b-a)*15 for a,b in zip(u,u[1:]+[u[0]+24])) if u else 360

def inspect(child,w,o,keep):
    frames=[];sectors=[];last=None;z=None
    for x in o['steps']:
        a=x['state'];p=x.get('plan',{});u=p.get('extra') or {}
        if a['feed']>0 or 'predicted' not in u:break
        f=dict(q=a['q'],eye=a['cam']['p'],axis=a['cam']['f'],cross=u['crossed'],
               masked=x.get('masked',False),center=last['extra']['predicted'] if last else [0.,0.])
        if last:
            assert last['origin']=='entry_look' and last['chosen']>=0
            sectors.append(last['terms']['sector'])
            if o['method']['picker']=='Hull':f['score']=last['score']
        if 'gate_ok' in u:
            f.update(solution=u['certified_d'],bound=u['surplus'])
            z=u
        frames.append(f)
        last=p
    assert frames
    v=child(dict(scene=dict(geom=w['geom']),frames=frames,details=keep))
    assert len(v['profile'])==len(frames)
    positive=int(bool(z and z['gate_ok']))
    if z is not None:
        assert len(frames)==o['method']['scans']+1
        assert positive==int(v['first']>=0)==int(v['missing']==0)
    false=int(positive and shadow(w,np.array(z['certified_d']))<=0.)
    if false:assert w['kind']=='pin'
    conflict=int(v.get('conflict',0)>0)
    if positive and conflict:assert false
    s=o['summary']
    risk=int(s['status'] in ('contact','uncertified'))
    if positive and w['kind']!='pin':assert not risk
    before=0;after=0;fail=0;over=0
    for j,t in enumerate(v['profile'][1:]):
        y=t['realized'];x=t['forecast']
        assert x>=-1.e-6 and y>=-1.e-6
        before+=x;after+=y
        fail+=int(y<1.e-6)
        over+=int(x+1.e-6<y)
        t.update(sector=sectors[j],gap=gap(sectors[:j+1]))
    r=dict(looks=len(sectors),sequence=' '.join(map(str,sectors)),unique=len(set(sectors)),
           gap=gap(sectors),early=v['first'],forecast=before,realized=after,zero=fail,under=over,
           finished=int(z is not None),positive=positive,missing=v.get('missing',''),
           **{'miss'+str(k):x for k,x in enumerate(v.get('by_depth',['']*6))},
           false_disk=false,conflict=conflict,first_conflict=v.get('first_conflict',''),
           conflict_count=v.get('conflict',''),points=v.get('visible_return',''),nearest=v.get('closest_gap',''),
           contradicted=positive*conflict,unsignaled=false*(1-conflict),risk_preempted=positive*conflict*risk,
           blocked_success=positive*conflict*int(s['success']),
           risk=risk,status=s['status'],success=s['success'])
    return r,v,frames

def run(name):
    dest=Path('analysis')/name;cfg,items=check_all(name)
    rows=[];ticks=[];details=[]
    with Pipe('hull/measure') as child:
        for item in items:
            tag=item['tag'];method=cfg['methods'][tag]
            if method['method']!='Aperture':continue
            ident=item['id'];assert item['hash']==digest(item['file'])
            env=family(item['set'],ident)
            a=read(item['file']);assert len(a)==len(env['scenes'])==9
            for i,o in enumerate(a):
                w=env['scenes'][i];s=o['summary']
                keep=(name.endswith('recheck') and tag in ('Hull','Rim','Even') and
                      ((ident=='hull_982040' and i in (1,3)) or (i==8 and ident=='hull_982042')))
                key=dict(tag=tag,id=ident,idx=i,kind=w['kind'],width=w['width'],n=w['n'])
                r,v,frames=inspect(child,w,o,keep)
                rows.append({**key,**r})
                for t in v['profile']:
                    ticks.append(dict(**key,tick=t['tick'],sector=t.get('sector',''),gap=t.get('gap',360),
                            slack=t['slack'],forecast=t.get('forecast',''),realized=t.get('realized',''),
                            s0=t['d'][0],s1=t['d'][1],positive=r['positive'],risk=r['risk'],status=s['status']))
                if keep:
                    record=dest/'details'/(ident+'_'+str(i)+'_'+tag+'.json.gz')
                    dump(record,dict(**key,frames=frames,obs=v,summary=r,
                              original=item['file'],digest=item['hash']))
                    details.append(str(record))
        print(stamp(),name,'re-rendered',len(rows),len(ticks),'frames',flush=True)
    save_csv(dest/'support_rays.csv.gz',rows);save_csv(dest/'support_steps.csv.gz',ticks)
    def totals():
        for t in sorted(set(r['tag'] for r in rows)):
            b=[r for r in rows if r['tag']==t]
            for k in ['convex','open','closed','pin','convex passed','convex missed']:
                a=[r for r in b if r['kind']==k.split()[0] and
                       (' ' not in k or bool(r['positive'])==k.endswith('passed'))]
                if not a:continue
                stat='looks finished positive false_disk conflict contradicted unsignaled risk risk_preempted success blocked_success'.split()
                means='unique gap forecast realized zero under missing miss0 miss1 miss2 miss3 miss4 miss5'.split()
                def avg(l):
                    y=[r[l] for r in a if r[l]!='']
                    return statistics.mean(y) if y else ''
                yield dict(tag=t,kind=k,episodes=len(a),**{v:sum(int(r[v]) for r in a) for v in stat},
                      **{v:avg(v) for v in means})
    save_csv(dest/'support_patterns.csv',totals())
    ins=['hull/measure.cpp','hull/diagnose.py','hull/measure','hull/inspect.mk','hull/support.hpp',
         'hull/check.py','data/'+name+'/index.json','analysis/'+name+'/summary.lock.json']
    dump(dest/'support_rays.json',dict(name=name,traces=len(rows),frames=len(ticks),
          inputs={k:digest(k) for k in ins},outputs={str(k):digest(k) for k in
             details+[dest/p for p in ['support_rays.csv.gz','support_steps.csv.gz','support_patterns.csv']]}))
    print('PASS',stamp(),name,'support forecasts, observed gain, contradictory returns',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:run(k)

