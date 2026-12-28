#!/usr/bin/python3
"""Deterministic gallery. Include all F01 failures, counterfactual rescues and rare successes."""
from special_replays import *
from twin_replays import generate_twin
import add_gallery
import rod_replay
import pixel_replay
output=Path('analysis/gallery')
def load_data(run,methods):
    summary=read(Path('analysis')/run/'summary.lock.json')
    assert summary['episodes']==digest(rows_file(run))
    pairs=collections.defaultdict(dict);keys=set(methods.split())
    columns='status success frames actions gain y risk n width looks hit_link hit_tag used_bridge'.split()
    # Cache just this projection. The raw table is rehashed before each
    # read. Per-trial binary, stream and raw digest checks still run below.
    key=sha(encode([run,summary,sorted(keys),columns,'v1']))
    rec=Path('review/shortlist')/(key+'.json.gz')
    if rec.exists():
        compact=read(rec)
        assert compact['key']==key and sha(encode(compact['rows']))==compact['sha']
        for k,v in compact['rows']:
            pairs[tuple(k)]={t:dict(zip(columns,x)) for t,x in v.items()}
    else:
        for u in get_csv(rows_file(run)):
            if u['tag'] in keys:pairs[(u['set'],u['id'],int(u['idx']))][u['tag']]={k:u.get(k,'') for k in columns}
        rows=[[list(k),{t:[x[c] for c in columns] for t,x in v.items()}] for k,v in pairs.items()]
        dump(rec,dict(key=key,rows=rows,sha=sha(encode(rows))))
    assert pairs and all(set(v)==keys for v in pairs.values()),(run,methods)
    return dict(sorted(pairs.items()))
def success(a,k):
    return bool(int(a[k]['success']))
def fail(a,k):
    return not success(a,k)
def contact(a,k):
    return bool(int(a[k]['risk']))
def matching(pairs,cond):
    return [k for k,a in pairs.items() if cond(a)]
def slot(pairs,name,title,section,cond,runs,tag='R2',tick=None,optional=False):
    subset=matching(pairs,cond)
    if optional and not subset:return None
    assert subset,(name,title)
    key=subset[0];f=pairs[key][tag]
    start=max(0,int(f['frames'])-(1 if f['status']=='stuck' else 2)) if tick is None else tick
    return (section,name,title,*key,start,tag,runs,len(subset))
def trialbook(mode):
    allroles=mode in ('complete','pending')
    expanded=allroles or mode in ('main','gallery')
    keep=[]
    batch='confirm'
    main=load_data('confirm','R2 R4 Masked TBSc Contour Q8')
    folders=[(batch,'R2 R4 Masked H0 TBSc Contour Q8 P3F')]
    if expanded:folders+=[('comparison','P0 P3 P0F LPax Coverage')]
    if allroles:folders+=[('removal','NoGap NoTrail')]
    normal='独立检验'
    def primarykey(cls,heading,label,n,width,tag='R2'):
        sub={k:items for k,items in main.items() if k[1].startswith(cls+'_')}
        cond=lambda a:int(a['R2']['n'])==n and float(a['R2']['width'])==width and success(a,'R2') and fail(a,'Contour')
        keep.append(slot(sub,label,heading,normal,cond,folders,tag,7))
    primarykey('matrix','六道错位隔板 · 70 mm','constricted',6,70)
    primarykey('duct','窄弯道与十根横管 · 86 mm','ribs',10,86)
    for key,title,a,b in [('win','仅余量法抵达 · 对照触须','R2','TBSc'),('loss','仅触须法抵达 · 对照余量','TBSc','R2')]:
        keep.append(slot(main,key,title,normal,lambda v:success(v,a) and fail(v,b),folders,b))
    keep.append(slot(main,'shaft','臂身与隔板接触',normal,lambda v:contact(v,'R2') and int(v['R2']['hit_link'])<4,folders))
    keep.append(slot(main,'detour','局部直连失败后的绕行',normal,lambda v:int(v['R2']['used_bridge'])>0 and success(v,'R2'),folders,optional=True))
    conds=[('kept','补看后避免接触',lambda a:a['direct_risk']=='1' and a['aimed_ok']=='1'),
           ('harm','补看后未能抵达',lambda a:a['direct_ok']=='1' and a['aimed_ok']=='0'),
           ('information','同一侧移 · 有图像和无图像',lambda a:a['aimed_ok']=='1' and a['masked_ok']=='0')]
    for key,title,fn in conds:
        data=[q for q in get_csv('analysis/confirm/rim_probe.csv') if fn(q)]
        data.sort(key=lambda q:(q['id'],int(q['index'])))
        row=data[0]
        keep.append((normal,key,title,'test',row['id'],int(row['index']),int(row['tick']),'R4',folders,len(data)))
    for key,title,ss,ident,index,tick,tag,groups in starter():
        keep.append(('先导与对照',key,title,ss,ident,index,tick,tag,groups,1))
    for key,label,i,name in [('free','开阔环境',0,'R2'),('straight','直通正对照',1,'Straight'),
             ('edge','入口旁盲区',4,'R2'),('mislead','诱导性小孔',5,'R2')]:
        keep.append(('先导与对照','ctrl_'+key,label,'control',key+'_'+str(690000+i),0,2,name,[('limiting','Straight P0 R2 Contour TBSc')],1))
    for key,title,tick in [('nominal','同径孔 · 没有正间隙',1),('front','入口扩大 · 隔板仍为 60 mm',15),
         ('narrow','微小间隙 · 60.1 mm',14),('wider','错位孔 · 70 mm',12),('straight','同轴孔 · 70 mm',11)]:
        keep.append(('三腔圆孔','bore_'+key,title,'engineering','aperture_'+key,0,tick,'R2',[('chamber','R2 Contour P0 Straight TBSc')],1))
    for wall,side in [('right','右'),('left','左')]:
        keep.append(('镜像入口','mirror_'+wall,side+'侧挡片 · 初始视野相同','paired','twin_'+wall,0,1,
            'RampProbe',[('twin','RampProbe RampOther RampMask RampFixed Fast Tilt BlindTilt R2 R4 TBSc Contour P0')],1))
    if expanded:
        extra=load_data('comparison','P0 P3 P0F')
        for k in main:main[k].update(extra[k])
        keep.append(slot(main,'original','原始评分能抵达的工况',normal,lambda v:success(v,'P0'),folders,'P0',3,optional=True))
        keep.append(slot(main,'p0contact','原始构型采样遇到隐蔽接触',normal,lambda v:contact(v,'P0') and success(v,'R2'),folders,'P0'))
    rescues={}
    if allroles:
        rescues={k['key']:k for k in get_csv('analysis/redirect/failures.csv')}
        assert len(rescues)==43
        for run,entries in [('foreign',[('iris','倾斜光阑'),('fork','岔孔'),('helix','旋转套筒'),('lattice','混合障碍')]),
                          ('stress',[('slim','极窄隔板'),('weave','交替绕行')]),
                          ('barrier',[('plain','无筛选通道')])]:
            m=load_data(run,'R2 R4 TBSc Contour')
            for typ,lbl in entries:
                family0={k:v for k,v in m.items() if k[1].startswith(typ+'_')}
                assert family0
                for label,ok in [('抵达',True),('未抵达',False)]:
                    where=[(run,'R2 R4 Masked Q8 Contour TBSc P0 Straight')]
                    keep.append(slot(family0,typ+str(int(ok)),lbl+' · '+label,'外推与压力',lambda a:success(a,'R2')==ok,where,tick=7 if ok else None,optional=True))
        compare=load_data('flex_arc','R2 R2_avg Contour_avg TBSc_avg')
        plans=[('flex_arc','R2 R2_avg R4 R4_avg H0_avg TBSc_avg Q8_avg Contour_avg')]
        for key,lbl,fn,tag in [
             ('smooth','平滑几何跟随恢复',lambda a:fail(a,'R2') and success(a,'R2_avg'),'R2_avg'),
             ('exact','平滑跟随后失败',lambda a:success(a,'R2') and fail(a,'R2_avg'),'R2_avg'),
             ('arc','连续体模型抵达',lambda a:success(a,'R2_avg') and success(a,'R2'),'R2'),
             ('arcfail','连续体模型未抵达',lambda a:fail(a,'R2') and fail(a,'R2_avg'),'R2')]:
            keep.append(slot(compare,key,lbl,'连续体复核',fn,plans,tag,9,optional=True))
        cm=load_data('matched','R2 R4 PS Align Masked Drop')
        for key,title,fn in [
            ('choose','观察方向的独立贡献',lambda v:success(v,'R4') and fail(v,'PS') and fail(v,'Align')),
            ('reverse','按观测评分补看更有利',lambda v:fail(v,'R4') and success(v,'PS')),
            ('occlude','侧移丢帧与前进丢帧',lambda v:fail(v,'Masked') and success(v,'R4') and success(v,'Drop'))]:
            opt=slot(cm,key,title,'补看反事实',fn,[('matched','R4 Masked R2 Drop PS PF Small Align Draw1 Draw2 Draw3')],'R4',0,True)
            if opt:
                a=list(opt);z=read(path('matched',a[3],a[4],'R4'))[a[5]]
                a[6]=next(i for i,r in enumerate(z['steps']) if (r.get('plan',{}).get('extra') or {}).get('peek'))
                keep.append(tuple(a))
    if allroles or mode=='gallery':
        add_gallery.append(keep,slot,load_data,success,fail,contact,mode)
        rod_replay.add(keep)
        pixel_replay.add(keep)
    modes={'contact':'接触','no_endpoint':'无合规端点','path_budget':'路径受阻','budget':'帧数耗尽'}
    for i,(key,v) in enumerate((k,v) for k,v in main.items() if fail(v,'R2')):
        ss,ident,k=key;label=('%s_%02d'%(ident,k))
        fix=rescues.get(label,{});did=fix.get('recoverable')=='1'
        end=int(fix['last']) if did else max(0,int(v['R2']['frames'])-2)
        title='%02d · %s · %s / %02d'%(i+1,modes[v['R2']['status']],ident,k)
        if did:title+=' · 可替换'
        link=[('confirm','R2 R4 TBSc')]+([('redirect','Switch')] if did else [])
        keep.append(('全部未抵达回合','err_'+label,title,ss,ident,k,end,'R2',link,1))
    keep=[x for x in keep if x]
    assert len({v[1] for v in keep})==len(keep)
    assert sum(v[0]=='全部未抵达回合' for v in keep)==43
    return keep,rescues
def cached(name,ss,ident,index,method,rescues):
    if name in ('hidden_rod','pixel_loss') and method.endswith('Open'):index=0
    tag='%s_%s_%02d_%s'%(name,ident,index,method)
    store=output/'parts'/(tag+'.json')
    code='scripts/special_replays.py' if name in ('chamber','redirect','twin') or alternate(name) else 'scripts/replays.py'
    record=digest(code)
    if name=='twin':record+=digest('scripts/twin_replays.py')
    if name=='pixel_loss':record=digest('scripts/special_replays.py')+digest('scripts/pixel_replay.py')+digest('manifests/retreat-optics.lock')
    if name=='hidden_rod':record=digest('scripts/special_replays.py')+digest('scripts/rod_replay.py')+digest('analysis/hidden_rod/proof.json')
    if store.exists():
        meta=read(store);v=meta['summary']
        if record==meta['code'] and digest(v['file'])==v['file_sha'] and digest(viewroot/'records'/(v['token']+'.js'))==v['sha']:
            return v
    if name=='hidden_rod':trial=rod_replay.rod(index,method)
    elif name=='pixel_loss':trial=pixel_replay.obtain(index,method)
    elif name=='twin':trial=generate_twin(ident.split('_')[1],method)
    elif name=='chamber':trial=analytic(ident.split('_')[1],method)
    elif name=='redirect':trial=rescue(rescues['%s_%02d'%(ident,index)])
    else:trial=pack(name,ss,ident,index,method)
    dump(store,dict(code=record,summary=trial))
    print('PASS',stamp(),name,ident,index,method,trial['status'],trial['states'],flush=True)
    return trial
def build(stage):
    keep,rescues=trialbook(stage)
    options=[];links=[];lookup={}
    for section,key,title,ss,ident,index,tick,tag,groups,eligible in keep:
        if not key.startswith('err_'):print(stamp(),'scene',key,ident,index,flush=True)
        if ss=='hidden_rod':
            w=read('data/hidden_rod/spec.json')['scenes'][index]
        elif ss=='pixel_loss':
            w=dict(n=1,width=-1)
        elif ss=='paired':
            w=dict(n=-1,width=-1)
        elif ss=='engineering':
            g=read('chamber/config.json')['worlds'][ident.split('_')[1]]['bores']
            w=dict(n=3,width=g[1]['diameter'])
        else:w=family(ss,ident)['scenes'][index]
        entries=[]
        for name,methods in groups:
            for k in methods.split():
                v=cached(name,ss,ident,index,k,rescues);entries.append(v)
                extra=dict(section=section,key=key,title=title,set=ss,id=ident,index=index,tick=tick,first=tag,eligible=eligible)
                links.append(dict(**extra,**v,link='viewer/index.html?scene='+key+'&method='+k+'&tick='+str(min(tick,v['count']-1))))
                lookup[v['token']]=v
        assert len(set(v['method'] for v in entries))==len(entries) and tag in [v['method'] for v in entries]
        options.append(dict(group=section,key=key,title=title,set=ss,id=ident,index=index,tick=tick,start=tag,
                    n=w.get('n',-1),width=w.get('width',-1),options=entries))
    dump(viewroot/'catalog.json',options);atomic(viewroot/'catalog.js',b'window.trials='+encode(options)+b';\n')
    save_csv(output/'cases.csv',links);save_csv(output/'traces.csv',list(lookup.values()))
    summary=dict(stage=stage,cases=len(options),records=len(lookup),entries=len(links),
         frames=sum(v['count'] for v in lookup.values()),states=sum(v['states'] for v in lookup.values()),
         attempts=sum(v['trials'] for v in lookup.values()),hash=digest(viewroot/'catalog.json'))
    dump(output/'manifest.json',summary);print('PASS',summary)
def single(name,ss,ident,index,tag):
    for text in (name,ss,ident,tag):safe(text)
    index=int(index);w=family(ss,ident)['scenes'][index]
    t=pack(name,ss,ident,index,tag)
    data=dict(group='临时复算',key='custom',title=ident+' / '+str(index)+' · '+tag,set=ss,id=ident,
              index=index,tick=0,start=tag,n=w.get('n',-1),width=w.get('width',-1),options=[t])
    atomic(viewroot/'adhoc.js',b'window.extraTrial='+encode(data)+b';\n')
    print(t)
    print((root/'viewer/index.html').as_uri()+'?scene=custom')
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='one':single(*sys.argv[2:])
    elif sys.argv[1]=='list':
        entries,_=trialbook(sys.argv[2]);print('selections',len(entries))
        for r in entries:
            if not r[1].startswith('err_'):print(r[:7],r[-1])
    elif sys.argv[1] in ['initial','main','gallery','pending','complete']:build(sys.argv[1])
    else:raise ValueError('list, one, initial, main, complete')

