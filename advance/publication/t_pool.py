"""Paired synthesis, never conflating distinct sets of eligible trials."""
from compose import *
P='pool/'
def display(k):
    return 'Work' if k=='VisualWork' else k
def pair(r):
    return r['ref']+'−'+display(r['other'])
def repetitions(check=False):
    all0=collections.defaultdict(list)
    for r in data(P+'registry'):all0[r['batch']].append(r)
    assert len(all0)==7 and sum(len(t) for t in all0.values())==34
    groups=n=cases=0
    for name,x in all0.items():
        first=x[0];nr=first['cases']
        assert all(z['cases']==nr and z['mothers']==first['mothers'] for z in x)
        n+=int(first['mothers']);cases+=int(nr);groups+=len(x)*int(nr)
        row=[first['version'],first['mothers'],nr,len(x),len(x)*int(nr)]
        if not check:row.append(' '.join(display(r['law']) for r in x))
        else:
            q=data(P+name+'.csv.gz')
            assert len(q)==len(x)*int(nr)
            row.extend(sum(int(z[k]) for z in q) for k in ['same','full'])
        yield row
    assert (n,cases,groups)==(2720,16320,78720)
@register('pool_source')
def plan():
    return tab('批次 母数 条件 算法 回合 共同配置',repetitions())
@register('pool_match')
def match():
    return tab('批次 母数 条件 算法 回合 物理相同 记录相同',repetitions(True))
@register('pool_gain')
def gains():
    def adjusted(t):
        h=float(t['holm'])
        return '<0.001' if h<.001 else val(h,3)
    return tab('比较 批数 母数 得/失 抵达差 95%区间 Holm',data(P+'effects'),
        [pair,'batches','groups',lambda r:r['success_plus']+'/'+r['success_minus'],'success_d.d',
         lambda r:ci(r,'success'),adjusted])
@register('pool_cost')
def costs():
    return tab('比较 风险增/减 风险差 95%区间 覆盖差 关节差 绳量差',data(P+'effects'),
        [pair,lambda r:r['risk_plus']+'/'+r['risk_minus'],'risk_d.d2',lambda r:ci(r,'risk'),
         'gain_d.d2',lambda r:val(r['q_d'],3,1,True),lambda r:val(r['wire_d'],2,1,True)])
@register('pool_bound')
def nonidentical():
    return tab('比较 条件 抵达差 固定下界 混合下界 风险差 固定上界 混合上界',data(P+'effects'),
         [pair,'n','success_d.d2','lo_fixed.d2','lo_mix.d2','risk_d.d2','hi_fixed.d2','hi_mix.d2'])
@register('pool_stable')
def stable():
    def span(which,r):
        q=data(P+which,ref=r['ref'],other=r['other'])
        v=[float(z['success_d']) for z in q]
        return pct(min(v),2)+' 至 '+pct(max(v),2)
    return tab('比较 分批范围 删一批范围 删一格范围',data(P+'effects'),
               [pair]+[lambda r,key=t:span(key,r) for t in ['batch','leave_batch','leave_cell']])
@register('pool_mass')
def sensitivity():
    q=[]
    for r in data(P+'weights'):
        if r['focus']!=r['ref']:continue
        q.append([pair(r)]+[pct(r[k],2) for k in 'full least best to3 to0 min5 min10'.split()])
    assert len(q)==8
    return tab('比较 平均 最小 最大 降至3 降至0 最差5 最差10',q)
@register('pool_cells')
def cells():
    out=[]
    for t in data(P+'cells',ref='R2',other='TBSc'):
        kw={k:t[k] for k in ('family','count','width')}
        u=[('斜孔' if t['family']=='port' else '旋管'),t['width'],t['count']]
        for a,b in [('R2','TBSc'),('R2','Contour'),('R2','VisualWork'),('R2','Dual'),('R4','Masked')]:
            x=one(P+'cells',ref=a,other=b,**kw)
            u.append(pp(x['success_d'],2))
        out.append(u)
    return tab('族 宽度 数量 触须 轮廓 总功 双尺度 补看',out)

