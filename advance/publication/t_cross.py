from compose import *
B='results/curve_cross/'
def cross_main():
    d=data(B+'effects',confirmatory='1');assert len(d)==6
    return d
@register('cross_all')
def allv():
    d=select(B+'all','RG TG FG RV TV FV RU TU FU Active TBSc VisualWork')
    assert all(x['episodes']=='2400' for x in d)
    return tab('方法 抵达 风险 接触 新增 角运动 绳量 决策',d,
          'tag success_n risk_n contact_n gain.p2 q_motion.v3 sum_abs_spool.v1 time_mean_decision.v2')
@register('cross_fx')
def fx():
    d=cross_main()
    return tab('比较 得/失 抵达差 95%区间 风险差 上界 通过',d,
        [lambda r:r['ref']+'−'+r['other'],lambda r:r['success_plus']+'/'+r['success_minus'],
          'success_d.d',lambda r:ci(r,'success',100,2),'risk_d.d','risk_upper95.d',
          lambda r:'是' if r['passes']=='1' else '否'])
@register('cross_split')
def split():
    a=[]
    for x in cross_main():
        kw=dict(ref=x['ref'],other=x['other'])
        v=one(B+'robust',**kw)
        p,b=[one(B+'by_family',family=k,**kw) for k in ('port','coil')]
        a.append([x['ref']+'−'+x['other'],pp(p['success_d']),pp(b['success_d']),pp(p['risk_d']),
                  pp(b['risk_d']),pp(v['success_lower']),pp(v['risk_upper'])])
    return tab('比较 斜孔 旋管 斜孔险 旋管险 抵达下界 风险上界',a)
@register('cross_banks')
def banks():
    d=data('curve_cross/totals')
    assert len(d)==9 and all(t['n']=='2400' for t in d)
    return tab('同库 配对决策 首帧异 全程同 方向异 请求数 合规数',d,
        [lambda r:r['ref']+'与'+r['other'],'decisions','first','same','different_target','attempts','endpoints'])
@register('cross_cells')
def cells():
    grid=data(B+'cells')
    q=[]
    for family,label in [('port','斜孔'),('coil','旋管')]:
        loc=sorted(set((float(v['width']),int(v['count'])) for v in grid if v['family']==family))
        for w,n in loc:
            order=[k+t for t in 'GVU' for k in 'RTF']
            d=select(B+'cells',' '.join(order),family=family,count=n,width=w)
            assert all(x['episodes']=='200' for x in d)
            q.append([label,str(n),str(int(w))]+[r['success_n'] for r in d])
    return tab('环境 数 宽 RG TG FG RV TV FV RU TU FU',q)
@register('cross_weight')
def weights():
    rows=[]
    for m in data('cross_mix/radius'):
        e=one('cross_mix/leave',ref=m['ref'],other=m['other'],family='port',count=5,width=68)
        assert len(data('cross_mix/leave',ref=m['ref'],other=m['other']))==12
        rows.append([m['ref']+'−'+m['other'],m['best'].split('_')[2]+'×'+m['best'].split('_')[1],e['net'],
                     e['rem_net'],pp(e['remaining']),'［'+val(e['rem_lo'],2,100)+'，'+val(e['rem_hi'],2,100)+'］'])
    return tab('比较 最大格 五板差 其余差 重算差 95%区间',rows)
@register('cross_tv')
def tv():
    d=data('cross_mix/radius')
    return tab('比较 最小 最大 降至3 降至0 移5 移10',d,
              [lambda r:r['ref']+'−'+r['other'],'min.d','max.d','radius3.p','radius0.p','rad5.d','rad10.d'])

