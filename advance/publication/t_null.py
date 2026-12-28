"""NUL01. Time and fixed-attempt results never share a denominator."""
from compose import *
TAGS='P0 B C randomDir noGuide noNoise noFK Row Null RowEq NullEq A AR ARaxis ARflex Feed EndF FeedEnd R2 H0 R4 Q8 TBSc Contour'
BASE='curve_null/'
@register('nul_count')
def nc():
    d=select(BASE+'count_summary',TAGS,slot='all')
    assert len(d)==24 and all(r['n']=='768' for r in d)
    rows=[]
    for v in d:
        s=one('null_proof/strata',tag=v['tag'],slot='all')
        assert abs(float(s['gain'])-float(v['gain']))<1e-10
        rows.append([v['tag'],*[val(v[k],1) for k in ['legal','n_path','n_useful']],s['decided_n'],s['useful_n'],
                     s['risk_n'],val(v['gain'],1),val(v['dy'],1),val(v['ms'],1)])
    return tab('方法 合规 路径 有效 选出 实得 风险 新格 纵增 时间',rows)
@register('nul_effect')
def ne():
    d=data(BASE+'effects',primary='1')
    assert len(d)==4
    return tab('比较 增/减 新格差 95%区间 有效差 风险差 校正值',d,[
        lambda r:r['ref']+'−'+r['other'],lambda r:r['gain_more']+'/'+r['gain_less'],'gain_d.v',
        lambda r:ci(r,'gain',1,1),'useful_d.d','risk_d.d','p_holm.v5'])
@register('nul_ik')
def nik():
    d=select(BASE+'count_summary','A AR ARaxis ARflex P0 RowEq NullEq FeedEnd',slot='all')
    out=[]
    for r in d:
        v=one('null_proof/strata',slot='all',tag=r['tag'])
        out.append([r['tag'],v['n_relax_n'],v['sel_relax_n'],v['decided_n'],
                    pct(v['near_fraction'],2),val(r['err_mm_median'],1),val(r['err_so3_median'],1),v['valid200_n']])
    return tab('方法 近候选 近首选 选出 格占比/% 距离 转角 达200',out)
@register('nul_states')
def nstates():
    a=[]
    for s,name in [('entry','直臂'),('first','第5步'),('middle','第11步'),('limit','近限位')]:
        r=select('null_proof/strata','P0 noGuide noFK ARflex B RowEq NullEq R2',slot=s)
        a.append([name]+[val(v['gain'],1) for v in r])
    return tab('状态 P0 noGuide noFK ARflex B RowEq NullEq R2',a)
@register('nul_noise')
def nn():
    q=select(BASE+'noise_summary','P0 Row Null RowEq NullEq',slot='all')
    assert all(v['n']=='738' and float(v['trials'])==135. and not float(v['zero']) for v in q)
    return tab('版本 扰动模 一阶量 光心 转角 段端 独有 失去 多得 少得',q,
        'tag eps.v3 linear_delta.v4 delta_mm.v3 delta_deg.v3 delta_body.v2 only_this.v1 only_without.v1 better.v1 worse.v1')
@register('nul_time')
def nt():
    out=[]
    for t in TAGS.split():
        a=select(BASE+'time_summary','15 40 80',field='budget',slot='all',tag=t)
        assert all(r['n']=='768' for r in a)
        out.append([t]+[val(float(v['useful'])*768,0)+' / '+val(v['gain'],1) for v in a]+[val(768*float(a[-1]['risk']),0),val(a[-1]['trials'],1)])
    return tab(['方法','15 ms','40 ms','80 ms','风险','尝试数'],out)
@register('nul_order')
def no():
    a=select('null_proof/totals','entry first middle limit all',field='slot')
    return tab('状态 状态数 合规 首名变 执行变 参考变 增 减 回退',a,
        [lambda r:dict(entry='直臂',first='第5步',middle='第11步',limit='近限位',all='合计')[r['slot']],
         'n','candidates','rank','changed','ref_changed','plus','minus','fallback'])


@register('nul_cost')
def nd():
    a=select('null_proof/noise_endpoints_summary','entry first middle limit all',field='slot',tag='P0')
    b=select('null_proof/noise_endpoints_summary','Row Null RowEq NullEq',slot='all')
    return tab('组 新得 失去 原空 双达 多动 无增 双无增 少动多得',a+b,
          [lambda r:dict(entry='直臂',first='第5步',middle='第11步',limit='近限位').get(r['slot'],r['tag']),
           'new_obs','lose_obs','had_none','arrived_both','extra','futile','dominated','frugal'])
@register('nul_steps')
def ns():
    a=select(BASE+'count_summary','P0 noGuide noNoise ARflex B RowEq NullEq R2 H0',slot='all')
    return tab('方法 尝试 重复 合规 异姿 有效姿 曾有/% 入选/%',a,
          'tag attempts.v1 n_duplicates.v1 legal.v1 distinct_pose.v1 distinct_useful.v1 had_useful.p1 useful.p1')

