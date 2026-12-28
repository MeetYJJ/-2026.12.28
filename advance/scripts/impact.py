#!/usr/bin/python3
from metrics import *
def hits(name,groups=None):
    out=[];count=collections.defaultdict(collections.Counter)
    cfg=read('data/'+name+'/run.json')
    events=list(get_csv(Path('analysis')/name/'events.csv.gz'))
    with Pipe('bin/impact') as probe:
        for e in events:
            if e['status']!='contact' or (groups and e['tag'] not in groups):continue
            k=int(e['idx']);o=read(e['file'])[k]
            w=family(e['set'],e['id'])['scenes'][k]
            if e['file_sha']!=digest(e['file']):raise RuntimeError('raw changed')
            opt=cfg.get('options',{}).get('override',{})
            conf=cfg['methods'][e['tag']]
            if isinstance(conf,dict):opt=conf.get('options',{}).get('override',opt)
            row=probe(dict(scene={'geom':w['geom']},steps=o['steps'],override=opt))
            p=row.pop('point')
            row.update({j:e[j] for j in ['run','set','type','id','idx','n','width','risk','file']})
            row['hit_item']=row['tag'];row['tag']=e['tag']
            row['x'],row['y'],row['z']=p
            count[row['tag']][row['class']]+=1
            out.append(row)
    suffix='' if not groups else '__'+'_'.join(sorted(groups))
    f=Path('analysis')/name/('impact'+suffix+'.csv')
    save_csv(f,out)
    for tag,freq in sorted(count.items()):
        aligned=[t['mapped_body_gap_mm'] for t in out if t['tag']==tag]
        print(tag,len(aligned),dict(freq),'mapped residual median %.4f mm'%statistics.median(aligned),flush=True)
    print(name,'total',len(out),'max localization error',max((x['residual'] for x in out),default=0),flush=True)
if __name__=='__main__':
    os.chdir(root);hits(sys.argv[1],sys.argv[2:] or None)

