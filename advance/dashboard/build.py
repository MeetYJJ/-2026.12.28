#!/usr/bin/python3
"""Offline, auditable per-trial explorer. Only reads committed analyses."""
import argparse,sys,csv,collections,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *
from inference import checked,Paired
os.chdir(root)
OUT=Path('dashboard')
studies={
 'main':('万向节 · 独立检验','R2','TBSc','错位隔板和弯管有可行性见证。R2 为验证保留者，TBSc 为移动平台触须评分适配。'),
 'curve_test':('连续弧 · 独立检验','@','TBSc','连续弧见证。FixedR2 与 Exact、Mean 共用同一选向参数，仅切换跟随方式。'),
 'curve_transfer':('连续弧 · 新族迁移','@','TBSc','重新生成的错孔与弯管仅有万向节见证。连续弧可行性未筛选。'),
 'workarc_test':('连续弧 · 点云总功','Active','VisualWork','五种绳驱臂点云总功适配同台比较。Active 为本体匹配后的已选策略。'),
 'workarc_plain':('连续弧 · 自然封堵','Ray','Active','含必堵与未确定情形。Ray 在 Active 的动作前判断是否提前停止。'),
 'curve_plane':('连续弧 · 截面排斥','R2','Plane','公开的截面排斥原则适配。相同候选中比较位姿跟踪、方向跟随与局部间隙。'),
 'curve_hull_test':('连续弧 · 凸入口','$','Even','仅含凸入口六格。已知入口范围，同臂形移轴。凸性破坏和开闭口对照另见报告。'),
 'shift':('连续弧 · 收缩次序','Space8','R2','横轴为最小开口内切直径，每格包含先窄与后窄两个方向。'),
 'stop_test':('万向节 · 提前停止','MaxRay','R2','未按可行性筛选。提前停止仍算未抵达。'),
 'stop_free':('停止规则 · 有通路','MaxRay','R2','万向节有通路见证，Arc 前缀为相同几何下的三点平均连续弧。'),
 'eco_test':('万向节 · 限制总角运动','%','%','整条指令开始前检查累计角运动不超过 2 rad。包含未使用预算。'),
 'eco_open':('万向节 · 取消总量限制','%','%','相同选向权重与相同几何，取消累计上限。单次与沿程关节约束仍生效。'),
 'opening':('万向节 · 交换首步','R2','Swap','仅交换第一步的首选和次选，之后恢复同一 R2。'),
 'curve_first':('连续弧 · 交换首步','FixedR2','Swap','连续体独立检验的首步换序，不反馈到选版。'),
 'barrier':('万向节 · 自然封堵','R2','Contour','未按可行性筛选，完全封堵的回合留在分母中。'),
 'stress':('万向节 · 极窄通道','R2','TBSc','独立高难度几何。对比孔板和连续绕行，检查对空间余量的依赖。'),
 'removal':('万向节 · 消融','R2','NoGap','与万向节独立检验使用相同几何。未重新选参。'),
 'pcc':('两种本体 · 迁移对照','PCC_R2','R2','同一组错孔与弯管。PCC 前缀为连续圆弧，avg 后缀为三点平均。'),
 'pcc_plain':('两种本体 · 未筛选','PCC_R2','R2','同一批直接生成通道。PCC 前缀为连续圆弧，avg 后缀为三点平均。'),
 'matched':('补看方向 · 配对试验','R4','Masked','含未触发补看的完整总体。另见论文对发生补看的配对比较。'),
 'goal':('万向节 · 开题评分','P0','EndF','在独立几何上拆分最终复评、观测收益与进给的影响。'),
 'nav':('万向节 · 相机居中','R2','Servo','相同成像。居中加进给联合评分与选向对照。'),
 'curve_nav':('连续弧 · 相机居中','@','Servo','连续体独立检验几何。相机居中原则适配与已选控制器比较。'),
}
studies.update({
 'curve_cross':('连续弧 · 共用候选库','RG','TG','R、T、F 分别采用前视余量、三维触须与点云总功。方向库 G 加入公共目标，V 加入视觉方向，U 同时加入两者。'),
 'curve_area':('连续弧 · 全身余量','Area','R2','对沿脊柱的一段低余量扣分。两侧在已测点上进行相同的硬约束检查。'),
 'curve_room':('连续弧 · 余量切换','Space8','R2','Space8 在原选方向的 80 mm 前视净距超过 8 mm 时启用第二尺度。每个母场景保留六个配对条件。'),
 'curve_slots':('连续弧 · 斜缝和杆对','Area','R2','转动狭缝和成对横杆，不能排除从杆端绕过。另见论文对末端通过位置的专项复核。'),
 'curve_fov':('连续弧 · 保留中央视野','N40__R4','N40__R2','W 为宽视场，N 为窄视场。数字为图像列数。N40 原样保留 W64 的中央测线。主检验针对 N40 的风险。'),
 'curve_retreat_test':('连续弧 · 轴向缩短','Flat','Lift','只含直径和障碍量交叉的九格，空室和封闭对照另报。'),
 'curve_junction_test':('连续弧 · 入口到弯道','Hand','UniformHand','仅统计八个近远组合。入口直径单列，格内宽度为后段孔径。'),
 'curve_transit_test':('连续弧 · 分层与转向','D1','U5','近门取证厚度 1 或 5 mm，后段 80 或 80 与 128 mm。只含八个近远组合。'),
 'curve_dispatch_test':('连续弧 · 何时出发','D1','First','D1 观察八次。First 首次取得证据即可出发，最早在六次后。仅统计八个近远组合。'),
 'curve_external':('连续弧 · 矩形盲口','D1','VisualWork','入口改为矩形，后段为斜缝与杆对。四种同入口对照只改变转交后的选向。另两类诊断不计入。'),
 'curve_retain':('连续弧 · 早期观测','D11','D01','复用分层试验的八种近远组合。只在选向评分中删除探视或送进的测点，所有测量始终参与可行性检查。'),
 'curve_corridor_test':('连续弧 · 有见证时停步','Dense','Ray','G 前缀表示把同一停止规则加到对应控制器上。按所有含见证的斜孔和旋管统计。'),
 'curve_direct_test':('连续弧 · 无通路保证','Dense','R2','直接生成直管，按未筛选的十六种工况分别比较。停止仍计为未抵达。'),
})
joint=['curve_'+q for q in ('junction_test','transit_test','dispatch_test','external','retain')]
def near_label(name,kind,index):
    short=(66,78) if name=='curve_external' else (68,80)
    return kind+'_'+str(short[index//4])
def filtered_cells(name):
    import numpy as np
    p=Paired([name])
    idx=np.array([r[3] for r in p.keys])
    for t in p.families:
        for j in range(8):
            m=(p.types==t)&(idx==j)
            assert m.sum()==(160 if name=='curve_external' else 320)
            assert len(set(p.count[m]))==len(set(p.width[m]))==1
            yield from p.summary(m,family=near_label(name,t,j),count=p.count[m][0],width=p.width[m][0])
reruns={
 'main':[('confirm',''),('comparison','')],
 'pcc':[('flex_rigid',''),('flex_arc','PCC_')],
 'pcc_plain':[('barrier',''),('plain_arc','PCC_')],
 'nav':[('nav','')], # checked against published tables below
 'stop_test':[('stop_test',''),('stop_test_arc','')],
 'stop_free':[('stop_free',''),('stop_free_arc','')],
 'opening':[('confirm',''),('opening','')],
 'curve_first':[('curve_test',''),('curve_first','')],
 'curve_nav':[('curve_test',''),('curve_nav','')]
}
states='success contact uncertified budget no_endpoint path_budget stuck feed_cap no_reference no_direction timeout lp_failure'.split()
metrics='success risk gain y q_motion sum_abs_spool time_mean_decision online_ms safe'.split()
def rows(p):
    with (gzip.open if str(p).endswith('.gz') else open)(p,'rt') as f:yield from csv.DictReader(f)
def compact(t,keys=metrics):return {k:float(t[k]) for k in keys if t.get(k,'')!=''}
def generate(name,force=False):
    folder=Path('analysis/results')/name
    title,ref,other,desc=studies[name]
    names=reruns.get(name,[(name,'')])
    split=name in joint
    overall=folder/('primary.csv' if split else 'all.csv')
    inputs=[Path(__file__),overall,folder/'effects.csv',Path('scripts/inference.py') if split else folder/'cells.csv']
    if ref=='@':
        q=Path('analysis/curve_val/selection.json')
        inputs+=[q];ref=read(q)['chosen']
    if ref=='$':
        q=folder/'trace.json'
        inputs+=[q];ref=read(q)['ref']
    if ref=='%':
        q=Path('analysis/eco_val/chosen.json')
        inputs+=[q];val=read(q)['selected'];ref,other=val['R2'],val['TBSc']
    for k,_ in names:inputs.extend([Path('data')/k/'run.json',Path('analysis')/k/'episodes.csv.gz',Path('analysis')/k/'summary.lock.json'])
    hashes={str(Path(p).relative_to(root) if Path(p).is_absolute() else p):digest(p) for p in inputs}
    dest=OUT/'studies'/(name+'.js')
    index=dest.with_suffix('.json')
    if index.exists() and dest.exists() and not force:
        prev=read(index)
        if prev['sources']==hashes and digest(dest)==prev['sha256']:
            print(name,'confirmed',flush=True);return prev
    tally={r['tag']:dict(compact(r),n=int(r['episodes']),s=int(r['success_n']),r=int(r['risk_n'])) for r in rows(overall)}
    assert ref in tally and other in tally,(name,ref,other,list(tally))
    pairs={}
    for r in rows(folder/'effects.csv'):
        if r.get('family','all')!=('joint' if split else 'retreat' if name=='curve_retreat_test' else 'all'):continue
        key=r['ref']+'|'+r['other']
        assert key not in pairs
        val=compact(r,'success_d success_lo success_hi success_plus success_minus risk_d risk_lo risk_hi risk_upper95 loss_U95 gain_lo gain_hi confirmatory passes p_holm groups'.split())
        if r.get('risk_main')=='1':val.update(confirmatory=1,passes=int(r['risk_pass']),risk_main=1)
        pairs[key]=val
    bucket=collections.defaultdict(dict)
    for r in (filtered_cells(name) if split else rows(folder/'cells.csv')):
        family=r['family'];n=int(float(r['count']));w=float(r['width'])
        key=(family,n,w);a=r['tag'];assert a not in bucket[key]
        bucket[key][a]=dict(compact(r),n=int(r['episodes']),s=int(r['success_n']),r=int(r['risk_n']))
    deliveries={};tables=collections.defaultdict(lambda:collections.defaultdict(dict))
    for source,prefix in names:
        checked(source);cfg=read('data/'+source+'/run.json')
        for tag in cfg['methods']:
            alias=prefix+tag
            if alias not in tally:continue
            assert alias not in deliveries,(name,alias)
            deliveries[alias]=[source,tag,cfg['set']]
        path=Path('analysis')/source/'episodes.csv.gz'
        with gzip.open(path,'rt') as f:
            reader=csv.reader(f);header=next(reader)
            columns=[header.index(k) for k in 'type n width tag id idx status set file'.split()]
            for row in reader:
                typ,count,width,tag,ident,ix,st,ss,p=(row[i] for i in columns)
                if name=='curve_hull_test' and int(ix)>=6:continue
                if name=='curve_retreat_test' and int(ix)>=9:continue
                if split:
                    if int(ix)>=8:continue
                    typ=near_label(name,typ,int(ix))
                key=typ,int(float(count)),float(width)
                alias=prefix+tag
                if alias not in tally:continue
                assert p==f'data/{source}/parts/{ss}/{ident}/{tag}.json.gz' and ss==cfg['set']
                group=tables[key][alias];num=(ident,int(ix))
                assert num not in group
                group[num]=chr(65+states.index(st))
    assert set(bucket)==set(tables),(set(bucket)-set(tables),set(tables)-set(bucket))
    cells=[]
    for key in sorted(bucket):
        family,n,w=key;z=bucket[key];trial=tables[key]
        assert set(z)==set(trial)==set(tally)
        order=sorted(trial[ref])
        for tag in z:
            assert len(trial[tag])==len(order)==z[tag]['n']
            status=''.join(trial[tag][a] for a in order)
            assert status.count('A')==z[tag]['s'] and (status.count('B')+status.count('C'))==z[tag]['r']
            z[tag]['out']=status
        cells.append(dict(family=family,count=n,width=w,values=z,ids=order))
    for t in tally:
        for k in 'nsr':
            assert sum(c['values'][t][k] for c in cells)==tally[t][k]
    for pair,diff in pairs.items():
        a,b=pair.split('|')
        assert abs((tally[a]['success']-tally[b]['success'])-diff['success_d'])<1.e-8
        if 'success_plus' in diff:
            wins=losses=0
            for c in cells:
                a0=c['values'][a]['out'];b0=c['values'][b]['out']
                wins+=sum(u=='A' and v!='A' for u,v in zip(a0,b0))
                losses+=sum(u!='A' and v=='A' for u,v in zip(a0,b0))
            assert diff['success_plus']==wins and diff['success_minus']==losses
    info=dict(name=name,title=title,desc=desc,ref=ref,other=other,groups=len(set(x[0] for c in cells for x in c['ids'])),
              n=tally[ref]['n'],tags=len(tally),cells=len(cells))
    obj=dict(**info,total=tally,metrics=metrics,effects=pairs,outcomes=states,paths=deliveries,records=cells)
    atomic(dest,b'window.tables['+encode(name)+b']='+encode(obj)+b';\n')
    saved=dict(**info,sha256=digest(dest),sources=hashes)
    dump(index,saved)
    print(stamp(),info,dest.stat().st_size,flush=True)
    return saved
def build(names,force):
    saved=[generate(n,force) for n in (names or studies)]
    meta=[{k:v for k,v in t.items() if k not in ('sha256','sources')} for t in saved]
    atomic(OUT/'index.js',b'window.studies='+encode(meta)+b';\n')
    dump(OUT/'sources.json',saved)
    print('PASS',stamp(),len(meta),'batches',sum(int(a['n'])*int(a['tags']) for a in meta),'including repeated controls',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--force',action='store_true')
    p.add_argument('--ready',action='store_true')
    p.add_argument('names',nargs='*')
    opt=p.parse_args()
    names=opt.names or list(studies)
    if opt.ready:
        names=[k for k in names if all((Path('analysis/results')/k/f).is_file() for f in
               ['effects.csv','primary.csv' if k in joint else 'cells.csv','all.csv'])]
        assert names
    build(names,opt.force)

