"""Small tables in the short chapter. Every number reloaded from checked summaries."""
from compose import *
@register('shortmain')
def score():
    tags='P0 P0F P3F Q8 Contour Deep Work VisualWork TBSc H0 R1 R2 R3 R4'
    a=select('results/main/all',tags)
    assert all(t['episodes']=='6400' for t in a)
    return tab('方法 抵达 风险 抵达率 新增 角运动 绳程 决策',
            a,'tag success_n risk_n success.p2 gain.p2 q_motion.v2 sum_abs_spool.v1 time_mean_decision.v2')
@register('shortremove')
def shortremove():
    s='R2 NoGap NoTrail Now NoFeed Near40 Far140 Ray50 Ray20'
    d=select('results/removal/all',s)
    assert all(z['episodes']=='6400' for z in d)
    rows=[]
    desc=['原设置','取消测点间隙','改最小范数逆解','只用本帧测点评分','取消进给项','前视缩为40 mm','前视改为140 mm','等价截顶','截顶20 mm']
    for q,label in zip(d,desc):
        rows.append([label,q['success_n'],q['risk_n'],pct(q['gain']),val(q['q_motion']),val(q['sum_abs_spool'],1)])
    return tab('设置 抵达 风险 新增 角运动 总绳程',rows)

