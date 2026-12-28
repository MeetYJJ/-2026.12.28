#!/usr/bin/python3
"""Supplemental tables. The principal comparison always follows the contents."""
from spreadsheet import *
def grid_tabs():
    tabs=[]
    for title,key,fields in [
       ('逐格校正','all_cells','''count|障碍数|i|10
width|净宽 mm|i|13
plus|左多|i|11
minus|右多|i|11'''),
       ('宽度数量交互','crossed','''contrast|比较|t|27
den|每组分母|i|13
positive|正号组|i|11
negative|负号组|i|11''')]:
        rows=raw('grid_audit/'+key)
        assert len(rows)==int(rows[0]['family_size'])
        tabs.append(add(title,'主检验  |  '+title,'统一以 R2 减对照。差值和区间用比例，正的风险差为有害。'+'同表 '+str(len(rows))+' 项做 Holm 校正。',
        '''family|族|t|12
other|对照|t|18
outcome|指标|t|13
n|母场景|i|12
'''+fields+'''
estimate|差值|f|14
lo|下限|f|14
hi|上限|f|14
p|原始概率|g|17
holm|校正概率|g|17
below05|通过检验|i|12
family_size|检验数|i|12''',rows,freeze=3))
    return tabs
def entrance_tab():
    return add('入口探视','入口结构先验  |  分层和镜像配对','给定危险层。双侧完成比较用完整镜像对，母场景是独立单位。','''section|场景|t|20
tag|方法|t|16
mothers|母场景|i|13
episodes|变体|i|13
success_n|抵达数|i|12
risk_n|风险数|i|12
success|抵达率|p|13
risk|风险率|p|13
y|终深 mm|d|15
looks|原地观测|d|14
gain|目标区新增|p|15
time|在线耗时 ms|d|16
turn|最大偏角 °|f|16
both_n|成对通过数|i|16
pairs|对数|i|12''',raw('entrance/strata'),freeze=2)
def arc_checks(names):
    items=[]
    for k in names:
        for v in raw('arc_guard/'+k+'/totals'):
            items.append(dict(run=k,**v))
    return add('连续弧核验','离线复算  |  曲线位置、绳程和连续动作','未认证不改判，最大误差为记录与独立重建之间的数值偏差。',
     '''run|批次|t|24
tag|方法|t|18
n|回合数|i|12
steps|执行边|i|13
unproved|未证条数|i|14
via|中继|i|10
contact|接触|i|10
uncertified|未认证|i|12
unresolved_good|成功疑点|i|14
center_error|球心差 mm|g|17
eye_error|光心差 mm|g|17
bend_error|角度差 °|g|16
wire_error|绳程差 mm|g|17
bend_deg|最大偏角 °|f|15
wire|最大绳程 mm|f|17
probes|细检次数|i|15''',items,freeze=2)
def mid(rank,effects,grid):
    tabs=grid_tabs()
    for k,title,desc in (
      ('removal','消融','万向节主检验几何，独立重跑。R2 为固定版本，Ray50 的饱和位置配平。'),
      ('pcc','本体迁移','各法使用相同 2048 个环境。PCC 前缀为连续弧，avg 后缀为三点平均。'),
      ('pcc_plain','未筛选迁移','不通过见证筛选的侧壁环境。368 个通道存在阻断臂头的截面。'),
      ('opening','首步换序','仅对首步候选排序作干预。同一方法使用完全相同的随机流，保留所有回合。'),
      ('matched','换视信息','是否补看、补看方向及观测内容的干预。分母包括未触发的回合。')):
        tabs.append(rank(k,title,'方法比较  |  '+title,desc))
        tabs.append(effects(k,title+'配对','抵达、风险及覆盖差  |  '+title,'单位为百分点。各行区间按母场景重抽样。这些对照全部作探索性报告。'))
    tabs.append(entrance_tab())
    return tabs

def stop_tables(sets,rank):
    tabs=[];facts=[];intervals=[]
    for key,label in sets:
        tab='stop_'+key
        for suffix in ('','_arc'):
            rows=raw(tab+suffix+'/truncations')
            for x in rows:
                if x['family']!='all':continue
                r=dict(phase=label,**x)
                assert int(x['stop'])==sum(int(x[v]) for v in ('lost','avoided','unused'))
                for k,h in [('lost','loss_pct'),('avoided','avoided_pct'),('remaining','residual_pct')]:
                    pos=4+len(facts);c={'lost':'F','avoided':'G','remaining':'I'}[k]
                    r[h]=F('100*%s%d/D%d'%(c,pos,pos),100*int(x[k])/int(x['n']))
                facts.append(r)
        for x in raw('results/'+tab+'/effects'):
            if x['family']!='all':continue
            r=dict(phase=label,**x)
            for k in 'success_d risk_d risk_lo risk_hi loss_U95 safe_d gain_d any_loss_group_U95'.split():r[k]=float(r[k])*100
            intervals.append(r)
        if key=='test':
            tabs.append(rank(tab,'停与进','未筛选直管  |  选向与提前停止','每种方法 6400 个变体。Arc 前缀为三点平均连续弧。提前停止一律计入失败。'))
    tabs.append(add('截断归因','判停去向  |  与各自未截断的策略配对','损失、避免和其他之和应等于触发数。其余有风险的回合仍然留在统计中。费用按实际检查次数平均。','''phase|范围|t|13
tag|规则|t|19
base|原方案|t|15
n|变体|i|11
stop|触发|i|10
lost|损失抵达|i|12
avoided|避免风险|i|12
unused|其他停止|i|13
remaining|剩余风险|i|12
loss_pct|损失 %|f|12
avoided_pct|避免 %|f|13
residual_pct|余险 %|f|13
late|已来不及|i|14
early_risk|非晚停避免|i|15
steps|判停次数|i|13
per_call_ms|检查 ms|f|14
per_episode_change_ms|在线差 ms|s|15''',facts,freeze=3))
    tabs.append(add('判停检验','风险变化与成功损失的单侧界','差值用百分点。预列检验共三项，仅在直管未筛选组。触发时仅允许截断原有策略，规则之间的直接比较不要求相互从属。','''phase|范围|t|13
ref|左方法|t|18
other|右方法|t|18
groups|母场景|i|12
episodes|变体|i|11
confirmatory|预列|i|11
success_d|抵达差|s|13
loss_U95|损失上限|f|14
lost_groups|损失母场景|i|14
any_loss_group_U95|任一损失上界|f|17
risk_d|风险差|s|12
risk_lo|差下限|s|12
risk_hi|差上限|s|12
p_sign|换号概率|g|14
p_holm|校正后概率|g|15
passes|达标|i|11
safe_d|安全推进差|s|14
gain_d|覆盖差|s|13
y_d|终深差 mm|s|16
q_motion_d|角运动差 rad|s|17
sum_abs_spool_d|绳程差 mm|s|16
online_ms_d|在线差 ms|s|15''',intervals,freeze=3))
    return tabs

