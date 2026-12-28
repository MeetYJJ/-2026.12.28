#!/usr/bin/python3
"""Study workbook. Native formulas and charts, data and links, validated on save."""
from spreadsheet import *
import gzip, collections, tempfile, subprocess, sys
from common import dump,atomic
A='08796F'; B='B85034'; C='305C92'; D='95602F'
def table(filename):
    f=Path('analysis',filename+'.csv.gz')
    SOURCE[str(f)]=digest(f)
    with gzip.open(f,'rt',newline='') as stream:yield from csv.DictReader(stream)

def intro(tabs):
    rows=[dict(k=s['name'],n=len(s['rows']),summary=s['title'],desc=s['note']) for s in tabs]
    return add('使用说明','Ø60 mm 绳驱蛇形臂  |  实验数据与可编辑图表',
        '选择左栏链接跳转到数据表。图表位于数据下方。概率以 % 表示，差值以百分点表示。蓝色单元格为可改公式。统计推断须由原程序成组重算。',
        'k|工作表|t|22\nn|数据行|i|10\nsummary|内容|t|44\ndesc|读数须知|t|105',rows,links=[s['name'] for s in tabs])
def rate(r,idx):
    r=r.copy()
    n=float(r['episodes'])
    for v,key,source in [('success','success_n','C'),('risk','risk_n','E')]:
        assert abs(float(r[v])*n-float(r[key]))<1.e-7
        r[v+'_pct']=F('100*%s%d/B%d'%(source,idx,idx),100*float(r[key])/n)
    return r
def ordered(rows,order):
    here={v:i for i,v in enumerate(order.split())}
    return sorted(rows,key=lambda r:(here.get(r['tag'],1000),r['tag']))
def rank_tab(key,label,title,note,plots=True):
    rows=ordered(raw('results/'+key+'/all'),'R2 H0 R1 R3 R4 Masked TBSc Contour Q8 Deep VisualWork Work P3F P0 P0F')
    charts=[('success_pct','无接触抵达率 / %',A),('risk_pct','接触或未认证率 / %',B)] if plots else ()
    return add(label,title,note,"""tag|方法|t|22
episodes|变体|i|10
success_n|抵达数|i|11
success_pct|抵达 %|d|13
risk_n|风险数|i|11
risk_pct|风险 %|d|12
contact_n|接触数|i|12
groups|母场景数|i|13
safe|风险置零的进度|p|18
y|终深 mm|d|14
seen0|初始已见|p|13
gain|后续新增|p|14
actions|动作|d|11
looks|零进给|d|12
feed|进给 mm|d|13
q_motion|总角运动 rad|f|16
sum_abs_spool|绳程总变动 mm|d|20
first_seen_n|有新增数|i|14
mean_first_if_seen|首次新增帧*|d|15
time_mean_decision|每决策 ms|f|15
time_mean_online_frame|每帧在线 ms|f|16
episode_ms|仿真每回合 ms|d|18
peak_max_deg|最大偏折 °|f|16
peak_max_spool|最大绳程 mm|f|17""",[rate(r,j) for j,r in enumerate(rows,4)],charts=charts)
def effect_tab(key,label,title,note,by=False):
    fname='by_family' if by else 'effects'
    rows=raw('results/'+key+'/'+fname)
    rows=sorted(rows,key=lambda x:(x['family'],x.get('confirmatory')!='1',x['ref'],x['other']))
    out=[]
    for i,t in enumerate(rows,4):
        r={**t}
        d=float(r['success_d'])*100
        assert abs(d-(float(r['success_plus'])-float(r['success_minus']))*100/float(r['episodes']))<1.e-8
        r['success_d']=F('100*(G%d-H%d)/F%d'%(i,i,i),d)
        for v in ('success_lo','success_hi','risk_upper95','risk_d','gain_d','gain_lo','gain_hi','risk_lo','risk_hi'):
            r[v]=100*float(r[v])
        out.append(r)
    return add(label,title,note,"""ref|左方法|t|18
other|右方法|t|20
family|场景|t|13
confirmatory|预列检验|i|12
groups|母场景|i|11
episodes|变体|i|11
success_plus|仅左抵达|i|13
success_minus|仅右抵达|i|13
success_d|抵达差|s|13
success_lo|差下限|s|12
success_hi|差上限|s|12
risk_d|风险差|s|13
risk_lo|风险差下限|s|15
risk_hi|风险差上限|s|15
risk_upper95|风险单侧界|s|16
p_sign|换号概率|g|14
p_holm|校正后概率|g|14
passes|达标|i|10
gain_d|观测差|s|13
gain_lo|观测差下限|s|16
gain_hi|观测差上限|s|16
actions_d|平均动作差|s|15
q_motion_d|角运动差 rad|s|17
online_ms_d|每回合在线差 ms|s|21""",out,freeze=2)

def stratum_tab(key,table_id,label,title,note):
    where='results/'+key+'/'+table_id
    schema='tag|方法|t|21\nfamily|场景|t|16\n'
    if table_id=='cells':schema+='count|隔板或杆数|i|14\nwidth|宽度 mm|d|13\n'
    return add(label,title,note,schema+"""groups|母场景|i|12
episodes|变体|i|10
success_n|抵达数|i|12
success|抵达率|p|13
risk_n|风险数|i|12
risk|风险率|p|13
contact_n|接触数|i|12
safe|安全推进|p|13
gain|后续新增|p|13
y|终深 mm|d|13
actions|动作|d|11
looks|零进给|d|12
q_motion|总角运动 rad|f|16
sum_abs_spool|总绳程变动 mm|d|20
time_mean_decision|每次决策 ms|f|17""",raw(where),freeze=2)
def factor_tab():
    lookup={'dense_minus_sparse':'最多减最少','interaction':'两因素交互','wide_minus_narrow':'最宽减最窄'}
    targets={'gain':'新增 ROI','risk':'风险','safe':'安全推进','success':'抵达','y':'纵深'}
    rows=[]
    for r in raw('results/main/factor'):
        y=r['endpoint']=='y'
        r.update(change=lookup[r['change']],endpoint=targets[r['endpoint']],unit='mm' if y else '百分点')
        for k in ('delta','lo','hi'):r[k]=float(r[k])*(1 if y else 100)
        rows.append(r)
    return add('两个因素','障碍数、宽度及两者交互','同一母场景 16 个变体作对比。交互项的排列见 scripts/diagnostics.py。95% 区间按母场景重抽样，未作多重比较校正。',"""tag|方法|t|22
family|场景|t|16
endpoint|结果|t|14
change|对比|t|22
n|母场景|i|13
delta|差值|s|14
lo|下限|s|14
hi|上限|s|14
unit|单位|t|14""",rows,freeze=2)
def pose_tabs():
    all_rows=lambda s:[r for r in raw(s) if r['slot']=='all']
    tabs=[add('单步检查','同一批地图  |  每法 512 帧，各 135 个请求槽','前一组列合计所有实际生成的候选。后一组列只计最终执行的选点。H0 是 R2 的全量评分。候选真值只在离线使用。',"""tag|方法|t|19
n|决策状态|i|13
attempts|请求槽|i|14
legal|合规端点|i|15
distinct_pose|去重视点|i|15
n_path|找到路径|i|15
n_arrived|到达|i|14
n_useful|有效|i|13
n_risk|风险|i|13
selected_path|选中执行|i|14
selected_arrived|实际到达|i|14
selected_useful|实际有效|i|14
selected_risk|实际风险|i|14
arrived_zero|已到达零增益|i|18
lost_despite_useful|池内有有效却错过|i|21
total_gain|实得 ROI 之和|i|18
q_ms|累计决策 ms|d|18
useful_per_second|有效决策每秒|d|18""",all_rows('pose_frames/funnel'),charts=[('selected_useful','选中并取得新观测的次数',A),('selected_risk','选中后遇到风险的次数',B)])]
    tabs.append(add('固定候选池','固定 P0 端点复评  |  单改评分项','各方案使用完全相同的候选。增益差为当前方案减 P0 的实得新增 ROI 体素数。风险为全部决策的均值。',"""method|评分设置|t|19
states|状态|i|11
mothers|母场景|i|12
changed|改选|p|12
arrived|到达|p|13
useful|有效|p|13
risk|风险|p|13
gain|实得体素|d|16
gain_d|体素差|s|14
gain_lo|差下限|s|14
gain_hi|差上限|s|14
total|全图新增|d|16""",all_rows('fixed_pool/effects'),charts=[('gain','每次决策真实新增 ROI 体素数',C)]))
    tabs.append(add('单步等时','原决策计时  |  15、40、80 ms','同一状态下的时限分开计算。每个数是 512 帧上的平均值，已计入准备、失败的尝试和路径检查。',"""tag|方法|t|19
budget|时限 ms|i|13
trials|尝试|f|13
legal|合规端点|f|15
path|执行率|p|13
risk|风险率|p|13
arrived|到达率|p|13
useful|有效率|p|13
gain|新增 ROI 个|d|18
new|全图新增|d|16
dy|纵向前进 mm|d|16""",all_rows('pose_frames/time_summary'),freeze=2))
    tabs.append(add('约束逆解','强对照  |  允许有限进给和参考邻域放宽','时限为 0 表示同为 135 个请求槽。其余以毫秒为单位。Bound 档位与误差要求见逆解加强对照说明。',"""tag|方法|t|19
budget|时限 ms|i|13
trials|尝试|f|13
legal|合规端点|f|15
solved|满足约束|f|14
path|执行率|p|13
risk|风险率|p|13
arrived|到达率|p|13
useful|有效率|p|13
gain|新增 ROI 个|d|18
new|全图新增|d|16
dy|纵向前进 mm|d|16""",raw('inverse/summary'),freeze=2))
    files=['primary','strong']
    tabs.append(add('有效观测效率','同计时前缀  |  近似位姿去重后的有效选择数','0 表示 135 槽。按 3 mm 和 2.5° 判邻，分别统计至少新增 1、10、100 和 500 个 ROI 体素的去重有效选项。',"""tag|方法|t|19
run|候选组|t|16
budget|时限 ms|i|13
n|状态|i|12
attempts|尝试|f|13
legal|合规端点|f|15
unique_legal|去重合规|f|15
unique_arrived|去重到达|f|15
unique_d1|至少 1 个|f|15
unique_d1_lo|1 个下限|f|15
unique_d1_hi|1 个上限|f|15
unique_d10|至少 10 个|f|16
unique_d100|至少 100 个|f|16
unique_d500|至少 500 个|f|16
selected_gain|选中增量|d|15
selected_valid|最终有效率|p|16""",[r for name in files if Path('analysis/efficiency/'+name+'_summary.csv').exists() for r in raw('efficiency/'+name+'_summary')],freeze=2))
    return tabs

def pairwide(key,labels,label,title,expected):
    names=labels.split()
    keep=set(names);rows={}
    for n in key.split():
        for r in table(n+'/episodes'):
            tag=r['tag']
            if tag not in keep:continue
            k=(r['id'],int(r['idx']))
            stamp={a:r[a] for a in ['id','idx','n','width','stream','roi_init']}
            ent=rows.setdefault(k,stamp.copy())
            assert all(stamp[j]==ent[j] for j in stamp) and tag not in ent
            ent[tag]=int(r['success'])-int(r['risk'])
            assert ent[tag] in (-1,0,1) and int(r['success'])+int(r['risk'])<=1
            if tag==names[0]:
                ent.update(tag=tag,status=r['status'],file=r['file'],depth=r['y'],extra=int(r['roi_after'])-int(r['roi_init']))
                assert abs(float(r['gain'])-ent['extra']/int(r['roi_total']))<1e-8
    assert len(rows)==expected
    first="""id|母场景|t|22
idx|变体|i|9
n|障碍数|i|11
width|宽度 mm|d|12
roi_init|初始 ROI|i|12"""
    last="""status|首法终止|t|18
depth|首法纵深 mm|d|16
extra|首法 ROI 增量|i|19
file|首法源文件|t|69
stream|配对随机流|t|25"""
    return add(label,title,'1 表示抵达，−1 表示接触或未认证，0 表示其余失败。首法为 '+names[0]+'，源数据文件内索引从 0 开始。各列须按整行共同排序。',first+'\n'+'\n'.join(k+'|'+k+'|i|'+str(max(11,len(k)+3)) for k in names)+'\n'+last,[rows[k] for k in sorted(rows)],freeze=2)
def additional():
    tabs=[add('接触分类','上一次观测与执行时接触部位的关系','只列有接触的策略。先按视野，再按可见性分解。视野内且未遮挡仍可能因离散像素漏测。末段接触可与其他列交叉。',"""tag|方法|t|22
n|接触数|i|13
outside|视野外|i|14
occluded|遮挡|i|12
visible_between_samples|采样间隙|i|14
hits_link5|末段接触|i|15
masked|屏蔽图像|i|15
raw_gap_mm_median|原测点间隙中位 mm|f|23
mapped_body_gap_mm_median|保留点间隙中位 mm|f|23
residual_max|残差上界|g|15""",raw('confirm/impact_summary')+raw('comparison/impact_summary'))]
    tabs.append(add('运动预算','前缀复核  |  相同累计运动量预算','R2 减右方法。reach、gain 等为比例。逐点区间外另对同一轴和同一对方法的全部预算构造同时带。跨指标、跨方法未再校正。',"""ref|左方法|t|17
other|右方法|t|19
axis|预算轴|t|17
limit|额度|d|13
metric|结果|t|14
groups|母场景|i|11
episodes|变体|i|11
d|差|g|14
lo|逐点下限|g|14
hi|逐点上限|g|14
sim_lo|同时下限|g|14
sim_hi|同时上限|g|14""",raw('mobility/effects'),freeze=2))
    tabs.append(add('圆孔剖面','三腔圆孔  |  标称像素分辨率','同一基本形状的确定性变化，不能当成独立重复。后腔列只统计隔板之后。ROI 列包括任务盒全部体素。',"""world|工况|t|17
tag|方法|t|19
front|入口 mm|d|12
gate|隔板 mm|d|12
offset|偏心 mm|d|12
frames|图像帧|i|11
status|终止原因|t|18
y|纵深 mm|d|13
roi0|首帧 ROI|i|14
roi|最终 ROI|i|14
den|ROI 分母|i|14
post0|首帧后腔|i|15
post|最终后腔|i|15
added|后腔新增|i|15
post_total|后腔分母|i|14
file|原始文件|t|70""",raw('chamber/nominal'),freeze=2))
    tabs.append(add('直管通行证据','未筛选直管  |  可行、封堵、未定','单格 80 例，all 表示合计。见证来自任一成功方法或预先固定的姿态模板。封堵由独立几何证明。未取得见证或阻断证明一律留在未定组。',"""family|族|t|16
n|突出物数|t|14
width|宽度 mm|t|13
total|总数|i|10
positive|可行|i|11
blocked|必堵|i|11
unknown|未定|i|11
reference|R2 抵达|i|13
ref_blocked_contact|必堵中 R2 接触|i|20
ref_positive_contact|可行中 R2 接触|i|20""",raw('space/barrier/summary')))
    return tabs

def overview():
    tabs=[
      rank_tab('main','主检验','同一模型与预算  |  33 个版本','400 个独立母场景，各 16 变体。风险包括接触与未认证。首帧记 0，首次新增帧只对有新增者求平均。两表合并，非 33 项确认检验。'),
      effect_tab('main','主配对','R2 相对各对照  |  全分母差值与 95% 区间','左减右，抵达、风险和观测为百分点。预列 7 项做 Holm 校正。单侧风险上限包括零新增组保护界。达标判据见预注册方案。'),
      effect_tab('main','分族配对','错孔与弯管  |  母场景内配对','每族 200 个母场景，左右方向和单位同主配对。所有子组为探索性。',True),
      stratum_tab('main','cells','障碍与宽度','主检验  |  每格 200 例','matrix 为旋转隔板数量及短边，duct 为横杆数及通道边长。每个母场景有 16 个关联数据。禁止视为 16 个独立样本。'),
      factor_tab(),
      rank_tab('stress','窄缝','极限试验  |  1200 个新变体','65–69 mm 窄孔及 84–92 mm 带横杆管道。每族 100 个新母场景。首次新增帧为有事件者的平均。'),
      stratum_tab('stress','cells','极限分格','窄缝及多横杆弯管  |  各格 100 例','slim 的短边为 65、67、69 mm，weave 的通道边长为 84、88、92 mm。保留所有结果。'),
      stratum_tab('foreign','group','外推','异形几何  |  4 族各 100 个独立场景','fork 含伪孔，iris 为倾斜多边孔，helix 为旋转套管，lattice 为未按可行性筛选的格栅。'),
      rank_tab('barrier','无条件直管','未筛选直管  |  1280 个变体','包含可行、必堵与未定场景。不能把全体未通过都归咎于选向器。首次新增帧仅在取得新增者中统计。'),
      stratum_tab('barrier','cells','直管分格','未筛选直管  |  同一母场景 16 个变体','每格 80 例。幅度和数量与主检验不同，场景难度以本表为准。')]
    return tabs+additional()+pose_tabs()
def cases():
    return [pairwide('confirm comparison','R2 P0 P0F P3F Q8 Contour Deep Work VisualWork H0 TBSc R3 R4 Masked','逐例主检验','14 个关键版本  |  对齐的 6400 行成败记录',6400)]
def whole():
    import suppbook as ext
    tabs=overview()+ext.mid(rank_tab,effect_tab,stratum_tab)
    tabs+=ext.stop_tables([('test','无筛选')],rank_tab)+cases()
    tabs.append(ext.arc_checks(['flex_arc','plain_arc','stop_test_arc']))
    return tabs
def write(tabs,out):
    refs=[dict(path=f,h=h) for f,h in sorted(SOURCE.items())]
    tabs=tabs+[add('数据来源','工作簿输入清单','路径相对 advance 目录。完整复核命令见 README。更改输入后应以程序重新导出，图中区间不会由单元格自动推断。','path|数据集|t|62\nh|SHA-256|t|87',refs)]
    assert len(tabs)==len(set(t['name'] for t in tabs))
    save([intro(tabs)]+tabs,out)
    dump(out.with_suffix('.sources.json'),dict(hash=digest(out),inputs=SOURCE,tables=[dict(sheet=t['name'],n=len(t['rows'])) for t in tabs]))
def validate_office(out):
    # Re-import locally and confirm worksheets, formulas and editable graphs survived conversion.
    import xml.etree.ElementTree as tree
    with tempfile.TemporaryDirectory(prefix='nbv60-ods-') as td:
        path=Path(td)/'export.ods'
        subprocess.run([sys.executable,str(Path(__file__).with_name('liboffice_pdf.py')),str(out),str(path),str(Path(td)/'user')],check=True,timeout=480)
        with zipfile.ZipFile(path) as z:
            xml=z.read('content.xml')
            seen=xml.count(b'<table:table table:name=')
            records=xml.count(b'table:formula="')
            assert b'office:value-type="error"' not in xml and b'#DIV/0!' not in xml
            with zipfile.ZipFile(out) as source:
                charts=sum(f.startswith('xl/charts/chart') for f in source.namelist())
                graphs=sum(1 for f in z.namelist() if f.endswith('/content.xml') and b'chart:chart ' in z.read(f))
                sheets=sum(f.startswith('xl/worksheets/sheet') for f in source.namelist())
                formulas=sum(source.read(f).count(b'<f>') for f in source.namelist() if f.startswith('xl/worksheets/sheet'))
                assert (seen,records,graphs)==(sheets,formulas,charts),((seen,records,graphs),(sheets,formulas,charts))
            print('PASS LibreOffice Calc',seen,'sheets',records,'formulas',graphs,'charts',flush=True)
if __name__=='__main__':
    os.chdir(ROOT)
    dest=OUT if '--preview' not in sys.argv else Path('review/workbook/draft.xlsx')
    write(whole(),dest)
    if '--office' in sys.argv:validate_office(dest)

