#!/usr/bin/python3
from compose import *

ORDER='R2 Diag Ray50 NoGap Ray20 Unlimited Now NoTrail NoFeed NoGoal NoTurn Positive Full Near40 Far140 Sparse6 Dense24'.split()
@register('remove_all')
def remove_all():
    a=[]
    for k in ORDER:
        r=one('removal/overall',tag=k)
        miss=[int(r['fail_'+j]) for j in 'no_endpoint path_budget budget'.split()]
        risk=int(r['fail_uncertified'])+int(r['fail_contact'])
        assert sum(miss)+int(r['successes'])+risk==6400
        a.append([k,r['successes'],risk]+miss+[pct(r['gain'],2),val(r['q_motion'],3),val(r['sum_abs_spool'],1)])
    return tab('方法 抵达 风险 无端点 无路径 耗尽 覆盖 角运动 绳程',a)
@register('remove_pairs')
def remove_pairs():
    a=[]
    for k in ORDER[1:]:
        r=one('results/removal/effects',other=k)
        assert int(r['episodes'])==6400
        a.append([k,r['success_plus'],r['success_minus'],pp(r['success_d']),ci(r,'success'),pp(r['risk_d']),ci(r,'risk')])
    return tab('扣除 独成 独败 抵达差 95%区间 风险差 95%区间',a)
@register('remove_focus')
def remove_focus():
    a=[]
    for k in ('NoGap','Now','NoTrail','Far140','Near40'):
        for family in ('matrix','duct'):
            r=one('results/removal/by_family',other=k,family=family)
            assert int(r['episodes'])==3200
            a.append([k,'错孔' if family=='matrix' else '弯管',pp(r['success_d']),ci(r,'success'),pp(r['gain_d']),ci(r,'gain')])
    return tab('扣除 环境 抵达差 95%区间 覆盖差 95%区间',a)
@register('remove_equal')
def remove_equal():
    a=[]
    for k in ('Diag','Ray50'):
        s=data('removal/equal_'+k+'_R2')
        assert len(s)==6400
        m=[sum(int(z[j]) for z in s) for j in ('decisions','deferred','evaluated')]
        assert 135*m[0]==sum(m[1:])
        a.append([k]+m+[val(max(float(z['max_error']) for z in s),0),
                         val(sum(float(z[k+'_ms']) for z in s)/m[0],3),val(sum(float(z['R2_ms']) for z in s)/m[0],3)])
    return tab('对照 决策 延期 计算 分差 全量耗时 按需耗时',a)

