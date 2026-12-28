#!/usr/bin/python3
"""Partition errors without editing the primary success denominator."""
from metrics import *
def describe(row,o):
    s=o['summary'];t=o['steps'][-1];p=t.get('plan',{});counts=p.get('reasons',{})
    risk=s['status'] in ('contact','uncertified')
    reasons={
        'bend':counts.get('bend',0),
        'cable':sum(counts.get(k,0) for k in ['spool','spool_step','cable_path','guide']),
        'move':sum(counts.get(k,0) for k in ['feed','joint_step','self']),
        'map':counts.get('known_end',0),
        'dup':counts.get('duplicate',0),
        'no_value':counts.get('invalid',0)}
    typical=max(reasons,key=reasons.get)
    status=s['status'];kind=status
    if status=='no_endpoint':kind+='_'+typical
    got='none';link=-1
    if risk:
        hit=t['execution'][-1][-1] if isinstance(t['execution'][-1],list) else t['execution'][-1]
        got=family(row['set'],row['id'])['scenes'][row['idx']]['geom'][hit['obj']]['tag']
        link=hit['link']
        kind+=('_distal_' if link==4 else '_shaft_')+got
    elif status=='budget':
        if s['looks']>6:kind+='_look'
        elif s['half']>9:kind+='_short'
        else:kind+='_other'
    return dict(**row,status=status,classification=kind,x=t['state']['tip'][0],y=s['y'],z=t['state']['tip'][2],
        hit_tag=got,link=link,peak_deg=s['max_deg'],peak_cord=s['max_spool'],frames=s['frames'],
        in_place=s['looks'],half=s['half'],map_gap=p.get('map_gap',0),last_free=p.get('reasons',{}).get('ok',0),
        last_u=' '.join('%.4f'%u for u in p.get('u',[])),**{'last_'+k:v for k,v in reasons.items()})
def summarize(name,groups=None):
    table=[];freq=collections.defaultdict(collections.Counter)
    for k,o in observations(name,select=groups):
        r=describe(k,o)
        freq[(k['tag'],k['type'])][r['classification']]+=1
        if not o['summary']['success']:table.append(r)
    suffix='' if not groups else '__'+'_'.join(sorted(groups))
    d=Path('analysis')/name
    for k,v in sorted(freq.items()):print(k,'n',sum(v.values()),dict(v))
    save_csv(d/('failure_modes'+suffix+'.csv'),table)
    return table
def episode(run,ss,identity,tag,idx):
    return read(path(run,ss,identity,tag))[idx]
def display(t):
    s=t['summary']
    print(t['method'],t['stream'],s['status'],'ROI',s['roi_init'],s['roi_after'])
    print('step    feed    x      y      z      angle  spool  cmd   ux     uz     known candidates  bend  cord  map   ROI   mintrue')
    for i,r in enumerate(t['steps']):
        x=r['state'];p=r.get('plan',{});n=p.get('reasons',{})
        print('%4d %6.1f %6.1f %6.1f %6.1f %6.1f %6.2f %5.1f %6.2f %6.2f %6.1f %7d %6d %6d %6d %5d %8.2f'%(
            i,x['feed'],*x['tip'],x['max_deg'],x['peak_mm'],p.get('ds',-1),*p.get('u',[-1,-1]),p.get('map_gap',-1),
            n.get('ok',0),n.get('bend',0),n.get('cable_path',0)+n.get('spool_step',0)+n.get('spool',0),n.get('known_end',0),
            r['new'],min((e['sample'] for e in r.get('execution',[])),default=-1)))
    if 'execution' in t['steps'][-1]:
        h=t['steps'][-1]['execution'][-1]
        if 'stop' in h:print('hit link',h['link'],'object',h['obj'],'at',h['stop']['tip'])
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='case':display(episode(*sys.argv[2:6],int(sys.argv[6])))
    else:summarize(sys.argv[1],sys.argv[2:] or None)

