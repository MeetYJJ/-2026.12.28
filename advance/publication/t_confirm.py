#!/usr/bin/python3
from compose import *
@register('arc_accept')
def arc_accept():
    d=read(source('analysis/curve_val/selection.json'))
    assert d['chosen']=='R2' and not any(r['passes'] for r in d['chronology']+d['alternatives'])
    assert len(d['primary'])==6
    names='R2 Sight Dual R4 Q8 Contour Deep TBSc FixedStraight FixedAxial Long SameD NoCap'
    items=[]
    for k in names.split():
        a=one('curve_val/overall',tag=k)
        b=one('curve_val/adoption',alternative=k) if k!='R2' else None
        c=one('curve_val/families',tag=k,type='port');f=one('curve_val/families',tag=k,type='coil')
        assert int(c['successes'])+int(f['successes'])==int(a['successes'])
        if b:assert b['prior']=='R2' and b['passes']=='0'
        items.append([k,c['successes'],f['successes'],a['successes'],a['fail_contact'],a['fail_uncertified'],
             val(b['delta_success_pp'],2,1,True) if b else '—',val(b['time_ratio'],3) if b else '1.000'])
    return tab('方法 斜孔 弯管 总抵达 接触 未证 抵达差 时间比',items)
@register('arc_val_moves')
def arc_val_moves():
    ids='Exact Mean FixedR2 FixedQ8 FixedContour FixedDeep FixedTBSc FixedR4 H0 Masked'
    rows=select('curve_val/overall',ids)
    return tab('方法 抵达 接触 未证 无端点 帧耗尽 局部失败 覆盖 角运动',rows,
           'tag successes fail_contact fail_uncertified fail_no_endpoint fail_budget fail_path_budget gain.p2 q_motion.v3')

ARC_MAIN='R2 TBSc Q8 Contour Deep Exact Mean H0'
ARC_MORE='FixedR2 FixedTBSc FixedQ8 FixedContour FixedDeep FixedAxial FixedStraight FixedR4 R4 Masked Sight Dual NoCap SameD Long'
def failures_arc(name,names):
    rows=[]
    for x in select(name+'/overall',names):
        k=x['tag']
        f=one('results/'+name+'/all',tag=k)
        a=[x['successes']]+[x['fail_'+w] for w in ['contact','uncertified','no_endpoint','budget','path_budget']]
        left=int(x['episodes'])-sum(map(int,a))
        assert left>=0 and f['risk_n']==str(int(a[1])+int(a[2]))
        rows.append([k,*a,str(left),pct(f['success'],2)])
    return tab('方法 抵达 接触 未证 无端点 帧限 路径 其余 抵达率',rows)
@register('arc_main')
def main():return failures_arc('curve_test',ARC_MAIN)
@register('arc_more')
def additional():return failures_arc('curve_test',ARC_MORE)
@register('arc_effect')
def ceffect():
    rows=[]
    for tag in 'Exact Mean Q8 Contour Deep TBSc'.split():
        x=one('results/curve_test/effects',other=tag,confirmatory=1)
        y=one('results/curve_test/robust',ref=x['ref'],other=tag)
        assert float(x['p_holm'])<.000061 and float(y['holm_exact'])<.000000112 and int(x['passes'])==1
        rows.append([tag,x['success_plus'],x['success_minus'],pp(x['success_d']),ci(x,'success'),
                     pp(x['risk_d'],3),pp(x['risk_upper95'],3),pp(y['risk_upper'],3)])
    return tab('对照 得 失 抵达差 95%区间 风险差 上界 同时界',rows)
@register('arc_gain')
def cgain():
    items=[]
    for k in 'Exact Mean Q8 Contour Deep TBSc'.split():
        x=one('results/curve_test/effects',other=k,confirmatory=1)
        items.append([k,pp(x['gain_d']),ci(x,'gain'),val(x['q_motion_d'],3,1,True),
                      val(x['sum_abs_spool_d'],1,1,True),val(x['y_d'],1,1,True),pp(x['safe_d'])])
    return tab('对照 覆盖差 95%区间 角运动差 绳程差 纵深差 安全推进差',items)
@register('arc_cost')
def cost():
    tags='R2 H0 Exact Mean Contour Q8 Deep TBSc R4 Masked Sight Dual NoCap SameD'
    return tab('方法 新增 纵深 角运动 绳程 决策 在线 峰值角 峰值绳程',select('results/curve_test/all',tags),
        'tag gain.p2 y.v1 q_motion.v3 sum_abs_spool.v1 time_mean_decision.v2 online_ms.v1 peak_max_deg.v2 peak_max_spool.v2')
@register('arc_rows')
def arc_rows():
    table=[]
    for g,f in [('斜孔','port'),('弯管','coil')]:
        for n in ([2,5] if g=='斜孔' else [2,8]):
            for w in ([68,76,94] if g=='斜孔' else [82,92,110]):
                row=[g,str(n),str(w)]
                for t in 'R2 TBSc Dual R4 Q8 Contour'.split():
                    x=one('results/curve_test/cells',tag=t,family=f,count=n,width=float(w))
                    assert int(x['episodes'])==200
                    row.append(x['success_n']+' / '+x['risk_n'])
                table.append(row)
    return tab('族 数目 宽度 R2 TBSc Dual R4 Q8 Contour',table)
@register('arc_mod')
def dens():
    out=[]
    for t,g,f in [('Dual','R2','all'),('Dual','R2','port'),('Dual','R2','coil'),
                   ('SameD','R2','all'),('NoCap','R2','all'),('Dual','SameD','all'),
                   ('R2','TBSc','all'),('R2','TBSc','port'),('R2','TBSc','coil')]:
        d=one('mechanisms/density_test/interaction',ref=t,other=g,family=f)
        out.append([t+'−'+g,dict(all='全部',port='斜孔',coil='弯管')[f],pp(d['sparse_d']),pp(d['dense_d']),
                   pp(d['success_d']),ci(d,'success'),pp(d['risk_d'])])
    return tab('比较 族 稀疏 密集 差中差 95%区间 风险交互',out)


@register('arc_transfer')
def moved():
    out=[]
    for t in (ARC_MAIN+' '+ARC_MORE).split():
        z=one('results/curve_transfer/all',tag=t)
        j=one('results/curve_transfer/group',tag=t,family='matrix')
        c=one('results/curve_transfer/group',tag=t,family='duct')
        num=lambda k:k['success_n']+'/'+k['risk_n']
        assert int(j['episodes'])==int(c['episodes'])==1024 and int(z['success_n'])==int(j['success_n'])+int(c['success_n'])
        out.append([t,num(j),num(c),num(z),pct(z['gain']),val(z['q_motion']),val(z['sum_abs_spool'],1),val(z['time_mean_decision'])])
    return tab('规则 错孔 弯道 合计 新增 关节 绳程 决策',out)
@register('arc_transfer_fx')
def moved_fx():
    labels='Exact Mean Contour Q8 Deep TBSc FixedContour FixedDeep Dual NoCap SameD R4 Masked'
    a=select('results/curve_transfer/effects',labels,field='other',ref='R2')
    return tab('对照 独赢 独负 抵达差 95%区间 风险差 覆盖差 上界',a,
        ['other','success_plus','success_minus','success_d.d',lambda x:ci(x,'success'),'risk_d.d','gain_d.d','risk_upper95.d'])
@register('arc_transfer_cells')
def moved_cells():
    a=[]
    for f in ['matrix','duct']:
        vals=data('results/curve_transfer/cells',family=f)
        widths=sorted(set(float(x['width']) for x in vals))
        counts=sorted(set(int(x['count']) for x in vals))
        assert len(counts)==len(widths)==4
        for w in widths:
            name='错孔' if f=='matrix' else '弯道'
            row=[name,int(w)]
            for t in ('R2','TBSc','R4','Masked'):
                sample=[]
                for c in counts:
                    group=[x for x in vals if x['tag']==t and int(x['count'])==c and float(x['width'])==w]
                    assert len(group)==1 and int(group[0]['episodes'])==64
                    sample.append(str(64-int(group[0]['success_n'])))
                row.append(' / '.join(sample))
            a.append(row)
    return tab('环境 净宽 R2 TBSc R4 Masked',a)

