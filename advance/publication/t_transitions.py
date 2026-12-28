"""Scoring and actuation follow-ups on the 60 mm model."""
from compose import *
def comparison(keys):
    lines=[]
    for name in keys.split():
        v=one('results/goal/all',tag=name)
        d=one('goal/decomposition',tag=name)
        assert int(v['episodes'])==int(d['n'])==2048
        assert all(abs(float(v[k])-float(d[k]))<1e-8 for k in ('success','risk'))
        lines.append([name,v['success_n'],v['risk_n'],count(float(d['early_contact'])*2048),
            pct(d['changed'],1),val(d['first'],1),val(d['next'],1),pct(v['gain']),val(v['time_mean_decision'])])
    return tab('方法 抵达 风险 初碰 改指令 首步 其后 全增 决策',lines)
@register('roi_first')
def goalfirst():
    return comparison('P0 EndF BothF NoG P135 EndF135 BothF135 NoG135 Feed FeedEnd P3F P3End')
@register('roi_second')
def goalsecond():
    return comparison('Coverage OnlyF H0 Mix1 Mix10 Mix100 R2')
@register('roi_gaps')
def gaps():
    labels=['仅复评 72','改参考 72','去几何 72','扩预算','扩预算后只复评','仅复评 135',
            '改参考 135','去几何 135','仅补偿','复评加补偿','补偿后改复评','补偿交互','预算交互','改 P3F']
    u=data('goal/components')[:len(labels)]
    assert [r['test'] for r in u]==['final72','both72','drop72','more','more_end','final135','both135','drop135','feed','feed_end','final_shift','cross','proposals','fast']
    lines=[]
    for k,r in zip(labels,u):
        lines.append([k,val(r['first_d'],1,1,True),pp(r['gain_d']),ci(r,'gain'),pp(r['success_d']),ci(r,'success'),pp(r['risk_d'])])
    return tab('设置 首步差 新增差 95%区间 抵达差 95%区间 风险差',lines)
@register('roi_h')
def roih():
    u=data('goal/components')[14:]
    assert [r['x'] for r in u]==['Coverage','OnlyF','Mix1','Mix10','Mix100']
    return tab('替代法 首步差 新增差 95%区间 抵达差 95%区间 风险差',
                u,['x',lambda x:val(x['first_d'],1,1,True),'gain_d.d2',lambda x:ci(x,'gain'),
                   'success_d.d2',lambda x:ci(x,'success'),'risk_d.d2'])

