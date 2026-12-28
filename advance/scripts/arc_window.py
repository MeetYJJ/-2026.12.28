#!/usr/bin/python3
"""Export all counted NUL01 options and high precision input for offline optical checks.
Secrets are lazy-loaded by a read-only page, never by a strategy.
"""
import sys,math,statistics,os
from pathlib import Path
from snapshot_view import *
from replays import fk
EX=Path('viewer/exposures')
REPORT=Path('analysis/null_proof')
F=['delta_mm','delta_deg','delta_body','linear_delta']
def render(y,d):
    for k,m in y['methods'].items():
        a=m['plan'];opts=m.get('options',[])
        trials={t['accepted']:t for t in m.get('trials',[]) if t['accepted']>=0}
        if trials:assert set(trials)==set(range(len(opts)))
        data=[]
        for j,c in enumerate(opts):
            t=trials.get(j,{})
            v=reduce_candidate(t,c)
            # Preserve unrounded angles and lens geometry for ray reconstruction.
            s=c['end'];cam=s['cam']
            v[19:]=[s['q'],cam['p'],cam['f'],cam['up']]
            v.extend(t.get(attr) for attr in F)
            v.append(math.sqrt(sum(z*z for z in t['eps'])) if 'delta_mm' in t else None)
            if k in ('R2','R4','TBSc') and j!=a['chosen'] and (c['rank']<0 or (c.get('terms') or {}).get('bound_only')):
                v[3]=None
            assert len(v)==len(d['field'])
            data.append(v)
        assert len(data)==m['valid']
        d['methods'][k]=dict(chosen=a['chosen'],status=a['status'],n_path=a['n_path'],attempts=m['attempts'],
                 bypassed=(a['extra'] or {}).get('deferred',0),solved=m['solved'],legal=m['valid'],
                 pool=m.get('references',[]),reasons=a['reasons'],time=m['ms'],data=data)
def make(r,isarc,base):
    ident=r['id'];slot=r['slot'];lab=ident+'_'+slot
    cls='curve_null' if isarc else 'poses'
    source=fpath(cls,ident)
    pin=EX/(lab+'.js')
    view=dest/(lab+'.js')
    ck=Path('review/window')/(lab+'.json')
    add=base.get((ident,slot))
    assert digest(r['file'])==r['hash']
    if not isarc:assert digest(add['file'])==add['hash']
    gh=digest(source)
    key=sha(encode([r,add,digest(__file__),digest('scripts/snapshot_view.py'),gh]))
    if ck.is_file():
        q=read(ck)
        if q.get('key')==key and pin.is_file() and view.is_file() and q['sha']==digest(pin) and q['view_sha']==digest(view):
            return q
    raw=read(r['file'])
    y=raw['count' if isarc else 'output']
    f=raw['fields'] if isarc else r
    h=f['history'] if isarc else raw['history']
    m=f['idx'] if isarc else 0
    world=read(source)['scenes'][m]
    assert len(h)==y['tick']+1
    history=[]
    for i,u in enumerate(h):
        x,curve,p,front,up,cable=fk(u['q'],u['feed'],isarc)
        history.append(dict(cam=dict(p=p.tolist(),f=front.tolist(),up=up.tolist()),q=u['q'],feed=u['feed'],seen=u.get('seen')))
    c=y['state']['cam']
    assert max(math.dist(c[k],history[-1]['cam'][k]) for k in ['p','up','f'])<=1.e-8
    history[-1]['cam']=c
    lens={}
    entry=dict(state=lab,source=str(source),source_sha=gh,idx=m,pcc=isarc,geom=world['geom'],
               history=history,seen=y['seen'],methods=lens)
    if isarc:
        d=dict(id=ident,slot=slot,tick=y['tick'],source=f['provider'],source_end=f['prior_status'],
               n=f['n'],width=f['width'],type=f['type'],stream=str(y['stream']),seen=y['seen'],
               state=y['state'],points=y['points'],sigma=y['sigma'],file=r['file'],hash=r['hash'],
               field=column+F+['eps_norm'],methods={},pcc=True,idx=m)
        assert len(y['methods'])==24
        render(y,d)
        assert sum(len(q['data']) for q in d['methods'].values())==r['options']
        atomic(view,b'window.openChoices('+encode(lab)+b','+encode(d)+b');\n')
    else:
        # The earlier interactive file stores 8 decimal places, so provide
        # its original high-precision camera poses separately.
        a=read(add['file'])['output'];assert a['state']==y['state'] and a['seen']==y['seen']
        for group in (y,a):
            for k,s in group['methods'].items():
                if k in lens:continue
                lens[k]=[[o['end']['cam'][v] for v in ('p','f','up')] for o in s.get('options',[])]
        assert view.is_file()
    atomic(pin,b'window.recastInput('+encode(lab)+b','+encode(entry)+b');\n')
    q=dict(key=key,state=lab,source=str(source),source_sha=gh,idx=m,file=str(pin),sha=digest(pin),view=str(view),
           view_sha=digest(view),raw=r['file'],raw_sha=r['hash'],extra=add['file'] if add else '',extra_sha=add['hash'] if add else '')
    dump(ck,q)
    return q
def overview(rows):
    values={(r['id']+'_'+r['slot'],r['tag']):r for r in get_csv('analysis/curve_null/count.csv.gz')}
    catalog=[]
    for s in rows:
        k=s['id']+'_'+s['slot']
        t=values[k,'P0']
        catalog.append(dict(key=k,id=t['id'],slot=t['slot'],type=t['type'],idx=int(t['idx']),n=int(t['n']),
                    width=float(t['width']),tick=int(t['tick']),pcc=True))
    cards=[]
    def case(tag,title,a,b,filter_=lambda x,y:True,field='gain',pick='median'):
        opt=[]
        for o in catalog:
            k=o['key']
            x,y=values[k,a],values[k,b]
            if not filter_(x,y):continue
            diff=float(x[field])-float(y[field])
            if diff>0:opt.append((diff,k))
        if not opt:raise ValueError(tag)
        mid=statistics.median(d for d,k in opt) if pick=='median' else max(d for d,k in opt)
        diff,k=min(opt,key=lambda p:(abs(p[0]-mid),p[1]))
        cards.append(dict(case=tag,title='连续弧 · '+title,focus=a,other=b,scene=k,eligible=len(opt),value=diff,
                          field=field,rule=pick,target=mid))
    case('arc_fk','正解复评增加','P0','noFK')
    case('arc_no_fk','参考代评分反而更好','noFK','P0')
    case('arc_rescue','扰动挽回无效候选库','P0','noNoise',lambda x,y:y['had_useful']=='0')
    case('arc_cost','扰动多动且无新增优势','P0','noNoise',lambda x,y:x['arrived']==y['arrived']=='1' and int(x['gain'])<=int(y['gain']) and float(x['dy'])<=float(y['dy'])+1.e-8,'q_norm')
    case('arc_view','行空间多得','RowEq','NullEq')
    case('arc_shape','零空间多得','NullEq','RowEq')
    case('arc_lim','临界角处去引导占优','noGuide','P0',lambda x,y:y['slot']=='limit')
    case('arc_inv','松弛逆解占优','ARflex','P0')
    case('arc_roll','自由滚转占优','ARaxis','AR')
    case('arc_empty','没有前沿参考','R2','P0',lambda x,y:y['status']=='no_reference')
    case('arc_bump','原方法接触、方向法有新格','R2','P0',lambda x,y:y['status']=='contact')
    case('arc_aim','仅改终评分多得','EndF','P0')
    case('arc_ablate','仅改终评分少得','P0','EndF')
    case('arc_far','偏离参考仍有新增','P0','ARflex',lambda x,y:float(x['err_mm'] or 0)>60 and int(x['useful']))
    case('arc_blind','已到达却看不到目标','H0','P0',lambda x,y:y['status']=='arrived' and not int(y['sees']))
    assert len(catalog)==768 and len(set(r['key'] for r in catalog))==768
    save_csv(REPORT/'examples.csv',cards)
    return {'examples':cards,'rows':catalog,'options':sum(r['options'] for r in rows)}
def main():
    EX.mkdir(parents=True,exist_ok=True)
    (root/'review/window').mkdir(exist_ok=True,parents=True)
    rows=read('data/curve_null/table.json')
    idx=overview(rows)
    assert idx['options']==891497
    original=[r for r in read('data/pose_frames/index.json') if r['mode']=='count']
    plus={(r['id'],r['slot']):r for r in read('data/inverse/index.json') if r['mode']=='count'}
    smoke='--smoke' in sys.argv
    if smoke:
        ids=set(r['scene'] for r in idx['examples'])
        rows=[r for r in rows if r['id']+'_'+r['slot'] in ids or r['id'].endswith('000')]
        original=[r for r in original if r['id'].endswith('000')]
    all1=[]
    for arc,rows in [(True,rows),(False,original)]:
        for x in rows:
            all1.append(make(x,arc,plus))
            if len(all1)%40==0:print(stamp(),len(all1),'states',flush=True)
    if not smoke:
        assert len(all1)==len(set(r['state'] for r in all1))==1280
        save_csv(REPORT/'viewer.csv',all1)
    atomic(dest/'arcs.js',b'window.arcIndex='+encode(idx)+b';\n')
    print('PASS',stamp(),len(all1),'states',len(idx['examples']),'arc cases','smoke' if smoke else 'full',flush=True)
if __name__=='__main__':os.chdir(root);main()

