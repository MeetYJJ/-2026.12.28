#!/usr/bin/python3
"""All frozen decisions. No live computation of candidates in the browser."""
from metrics import *
import math
snap=Path('analysis/pose_frames')
dest=Path('viewer/poses')
column='order ref rank score gap ds angle spool G F P Q health gain visible new error axis full q camera look up'.split()
def reduce_candidate(t,opt):
    s=opt.get('values') or {}
    x=opt['end'];v=x['cam'];res=opt['check']
    m=[opt['order'],opt['ref'],opt['rank'],opt['score'],opt['gap'],opt['ds'],x['max_deg'],x['peak_mm']]
    m.extend(s.get(k) for k in ['G','F','P','Q'])
    m.extend(res[k] for k in ['status','gain','visible','new'])
    m.extend(t.get(k) for k in ['err_mm','err_axis','err_full'])
    m.extend([x['q'],v['p'],v['f'],v['up']])
    assert len(m)==len(column)
    def compact(v):
        if isinstance(v,list):return [compact(k) for k in v]
        if isinstance(v,float):
            x=round(v,8)
            return int(x) if float(int(x))==x else x
        return v
    return compact(m)
def record(row,old=None):
    x=read(row['file']);r=x['output']
    assert digest(row['file'])==row['hash']
    m=old or r;key=row['id']+'_'+row['slot']
    g=family('poses',row['id'])['scenes'][0]
    if old:
        assert str(r['stream'])==old['stream'] and all(r[k]==old[k] for k in ('state','seen','points','tick'))
    d=dict(id=row['id'],slot=row['slot'],tick=r['tick'],source=row.get('source') or x['source']['source'],
           source_end=x.get('source_end'),n=g.get('n'),width=g.get('width'),type=row['id'].split('_')[0],
           stream=str(r['stream']),seen=r['seen'],state=r['state'],points=r['points'],sigma=r['sigma'],
           file=row['file'],hash=row['hash'],field=column,methods={})
    n=0
    for k,v in r['methods'].items():
        tag=k if not old or k not in old['methods'] else k+'_again'
        a=v['plan'];opts=v.get('options',[])
        trials={t['accepted']:t for t in v.get('trials',[]) if t['accepted']>=0}
        if trials:assert list(sorted(trials))==list(range(len(opts)))
        data=[reduce_candidate(trials.get(i,{}),c) for i,c in enumerate(opts)]
        n+=len(data)
        meta=dict(chosen=a['chosen'],status=a['status'],n_path=a['n_path'],attempts=v['attempts'],bypassed=(a['extra'] or {}).get('deferred',0),
             solved=v['solved'],legal=v['valid'],pool=v.get('references',[]),reasons=a['reasons'],time=v['ms'],
             data=data)
        # For R2 and TBSc, unfinished direction bounds are never treated as exact scores.
        if k in ('R2','R4','TBSc'):
            for i,item in enumerate(opts):
                if i!=a['chosen'] and (item['rank']<0 or (item.get('terms') or {}).get('bound_only')):data[i][3]=None
        assert len(data)==v['valid']
        if not old or k not in old['methods']:d['methods'][tag]=meta
    return d,n
def picked(d,tag):
    m=d['methods'][tag]
    return dict(zip(column,m['data'][m['chosen']])) if m['chosen']>=0 else {}
def choose(catalog):
    rows=[];used=set()
    def offer(key,title,tag,other,func,reverse=True):
        values=[]
        for u in catalog:
            if u['key'] in used:continue
            res=func(u)
            if res is not None:values.append((res,u['key']))
        if not values:return
        values.sort(key=lambda v:(-v[0] if reverse else v[0],v[1]))
        best=values[0];used.add(best[1])
        rows.append(dict(case=key,title=title,focus=tag,other=other,scene=best[1],eligible=len(values),value=best[0]))
    offer('fk_gain','正解复评增益最大','P0','noFK',lambda u:u['change'] if u['change']>0 else None)
    offer('fk_loss','正解复评损失最大','P0','noFK',lambda u:u['change'] if u['change']<0 else None,False)
    offer('noise','扰动挽救零增益','P0','noNoise',lambda u:u['p'] if u['p']>0 and u['plain']==0 else None)
    offer('noise_lost','无扰动反而更好','noNoise','P0',lambda u:u['plain']-u['p'] if u['plain']>u['p'] else None)
    offer('blocked','严格逆解被排除','P0','A',lambda u:u['p'] if u['exact'] and u['p'] else None)
    offer('occluded','已到达却未看到目标区','P0','H0',lambda u:u['oracle'] if u['blind'] else None)
    offer('collision','隐藏接触与可行替代','P0','H0',lambda u:u['h'] if u['contact'] and u['h'] else None)
    offer('angle','近限位的候选损失','P0','ARflex',lambda u:u['rejected'] if u['slot']=='limit' else None)
    offer('simple','直接朝向目标占优','C','P0',lambda u:u['c']-u['p'] if u['c']>u['p'] else None)
    offer('ik','松弛逆解占优','ARflex','P0',lambda u:u['ik']-u['p'] if u['ik']>u['p'] else None)
    return rows
def build(plus=False):
    dest.mkdir(parents=True,exist_ok=True)
    originals=[t for t in read('data/pose_frames/index.json') if t['mode']=='count']
    addition={(t['id'],t['slot']):t for t in read('data/inverse/index.json') if t['mode']=='count'} if plus else {}
    cat=[];total=0;count=0;extra=0;hashes=[]
    for i,t in enumerate(originals):
        d,n=record(t);total+=n
        if plus:
            z,n=record(addition[t['id'],t['slot']],d)
            d['inverse']=dict(file=z['file'],hash=z['hash'])
            d['methods'].update(z['methods'])
            extra+=sum(len(x['data']) for x in z['methods'].values())
        j=d['id']+'_'+d['slot']
        name=dest/(j+'.js')
        atomic(name,b'window.openChoices('+encode(j)+b','+encode(d)+b');\n')
        hashes.append(dict(key=j,file=str(name),sha=digest(name),raw=d['file'],raw_sha=d['hash'],
                      inverse=d.get('inverse',{}).get('file',''),inverse_sha=d.get('inverse',{}).get('hash','')))
        def gain(tag):return picked(d,tag).get('gain',0)
        opt=d['methods']['P0'];p=picked(d,'P0')
        x=opt['data'];u=d['methods']['noFK']['data']
        assert all(a[19:]==b[19:] for a,b in zip(x,u))
        count+=sum(a[12:16]!=b[12:16] for a,b in zip(x,u))
        y=dict(key=j,id=d['id'],slot=d['slot'],type=d['type'],width=d['width'],n=d['n'],tick=d['tick'],p=gain('P0'),
              plain=gain('noNoise'),change=gain('P0')-gain('noFK'),h=gain('H0'),c=gain('C'),ik=gain('ARflex'),
              contact=p.get('health')=='contact',blind=p.get('health')=='arrived' and p['visible']==0,
              exact=bool(opt['pool']) and all((math.dist([v['p'][k]-118*v['f'][k] for k in range(3)],
                   [0,-470+d['state']['feed']+22,0])>352+2+236*math.sin(math.radians(1))) for v in opt['pool']),
              rejected=opt['reasons']['bend']+opt['reasons']['joint_step'],oracle=max((v[13] for v in x),default=0))
        cat.append(y)
        if i%64==63:print(stamp(),i+1,'states',total,'options',extra,'extra',flush=True)
    assert len(cat)==512 and total==471440
    cards=choose(cat)
    save_csv(snap/'examples.csv',cards);save_csv(snap/'viewer.csv',hashes)
    atomic(dest/'index.js',b'window.choiceIndex='+encode(dict(rows=cat,examples=cards,options=total,more=extra,paired_conflicts=count))+b';\n')
    print('PASS',len(cat),'states',len(cards),'examples','same endpoint different offline path checks',count,flush=True)
if __name__=='__main__':os.chdir(root);build('--inverse' in sys.argv)

