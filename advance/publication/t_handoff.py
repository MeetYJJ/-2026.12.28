"""Equal scan budgets, matched phase and hand-off of the insertion task."""
from compose import *
order='R2 E6 Phase6 Active6 E8 Even8 Trace8 E8R Gate FixedGate'.split()
@register('pass8')
def trial():
    info=read(source('handoff/spec.json'))['methods']
    rows=[]
    for k,m in zip(order,['立即推进','均匀扫描','反向错开','主动观察','主动观察','均匀扫描','固定常见顺序','主动观察','主动观察','均匀扫描']):
        policy=info[k]
        degs='自适应'
        if k in ('Phase6','Even8','Trace8','FixedGate'):degs='、'.join(str(v) for v in policy['degrees'])
        elif k=='E6':degs='0、60、120、180、240、300'
        elif k=='R2':degs='—'
        rows.append([k,m,str(policy.get('count',0)),degs,
                     '测点判定' if k in ('Gate','FixedGate') else '始终 R2' if k in ('R2','E8R') else '插入'])
    return tab('方法 观察规律 上限 预定方位序列/度 观察后',rows)
@register('pass8main')
def compare():
    sel=data('handoff/comparisons',primary=1)
    assert len(sel)==7
    return tab('组别 方法 对照 得 失 抵达差 95%区间 风险界 校正p',sel,
        [lambda r:dict(slots='近缝',distant='远移')[r['section']],'ref','other','plus','minus','success_d.d2',
         lambda r:ci(r,'success'),'risk_upper95.d2','p_holm.v5'])
@register('pass8side')
def cells():
    items=[]
    for k in order:
        values=[]
        for sec in 'W64 W72 W88 W112 distant open closed'.split():
            q=one('handoff/strata',section=sec,tag=k)
            assert int(q['episodes']) in (400,800)
            values.append(q['success_n']+' / '+q['risk_n'])
        items.append([k]+values)
    return tab('方法 64 72 88 112 远移 开放 封闭',items)
@register('pass8transfer')
def effects():
    it=[]
    for m,k in [('近缝','slots'),('远移','distant'),('单板','single'),('开放','open'),('封闭','closed')]:
        for t in ('Gate','FixedGate'):
            q=one('handoff/strata',tag=t,section=k)
            it.append([m,t,val(q['peeks'],2),val(q['layer'],1),pct(q['uses_r2']),pct(q['success']),
                     pct(q['risk']),val(q['q'],2),pct(q['gain'])])
    return tab('组别 规则 补看 近测点 转交率 抵达率 风险率 角运动 新增',it)

