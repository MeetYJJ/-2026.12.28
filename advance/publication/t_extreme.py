#!/usr/bin/python3
from compose import *
def cause(k):
    return dict(success='抵达',contact='接触',uncertified='未认证',no_endpoint='无端点',budget='帧耗尽',
                no_reference='无参考',path_budget='无路径',no_direction='无方向',feed_cap='进给到限')[k]
@register('controls')
def limiting():
    rows=select('limiting/episodes.csv.gz','free straight small edge sealed mislead',field='type',tag='R2')
    c=dict(free='空箱',straight='同轴六板',small='58 mm 方孔',edge='60 mm 方孔',sealed='封板',mislead='诱导小缝')
    return tab(['条件','种子','终止','帧数','纵深 mm','首帧 %','新增点'],rows,
       [lambda r:c[r['type']],'seed',lambda r:cause(r['status']),'frames','y.v2','seen0.p2','gain.p2'])
@register('diameters')
def diameters():
    records=sorted(data('limiting/episodes.csv.gz',type='diameter',tag='R2'),key=lambda r:float(r['width']))
    log=source('logs/formal-foreign.txt')
    z={float(row.split()[1]):row.split()[-2:] for row in log.read_text().splitlines() if row.startswith('diameter ')}
    return tab('内径 理论隙 直线可过 决策结局 纵深 首帧% 新增点',records,
           ['width.v1',lambda r:val(float(r['width'])/2-30),
            lambda r:'是' if z[float(r['width'])][-1]=='True' else '否',
            lambda r:cause(r['status']),'y.v1','seen0.p2','gain.p2'])
@register('stressc')
def stressc():
    zz=select('results/stress/all','P0 P3F Q8 Contour Deep TBSc R2 R3 R4 Masked')
    return tab(['策略','抵达数','风险数','抵达率 %','均深 mm','新增点','运动 rad','均时 ms'],zz,
               'tag success_n risk_n success.p2 y.v1 gain.p2 q_motion.v2 time_mean_decision.v2')
@register('stresseffects')
def effects():
    z=select('results/stress/effects','Q8 Contour Deep TBSc R3 R4',field='other',ref='R2',family='all')
    return tab(['对照','胜 / 负','抵达差','95% 区间','风险差','95% 区间'],z,
         ['other',lambda r:r['success_plus']+' / '+r['success_minus'],'success_d.d2',lambda r:ci(r,'success'),'risk_d.d2',lambda r:ci(r,'risk')])
@register('foreignc')
def foreignc():
    rows=[]
    for label,key in [('斜孔','iris'),('套管','helix'),('假通道','fork'),('格栅','lattice')]:
        for k in ['TBSc','Contour','Q8']:
            z=one('results/foreign/by_family',family=key,ref='R2',other=k)
            rows.append([label,k,z['success_plus']+' / '+z['success_minus'],pp(z['success_d'],0),
               ci(z,'success',100,0),pp(z['risk_d'],0),ci(z,'risk',100,0)])
    return tab('家族 对照 胜/负 抵达差 区间 风险差 区间',rows)
@register('plainc')
def plainc():
    rows=[]
    for tag in ['R2','R3','R4','Masked','TBSc','Contour','Q8','Deep','P3F','P0']:
        c=one('results/barrier/all',tag=tag)
        row=[tag,c['success_n'],c['risk_n'],pct(c['gain'])]
        if tag=='R2':row+=['—']*4
        else:
            z=one('results/barrier/effects',ref='R2',other=tag)
            row+=[pp(z['success_d']),ci(z,'success'),pp(z['risk_d']),ci(z,'risk')]
        rows.append(row)
    return tab('方法 抵达 风险 新增点 抵达差 区间 风险差 区间',rows)
@register('certificatec')
def certificate():
    a=[[k]+[one('space/'+mode+'/summary',n='all',width='all')[field] for field in
                 'total known found blocked unknown reference critical'.split()]
       for mode,k in [('barrier','直管'),('foreign','格栅')]]
    return tab('样本 总数 轨迹 模板 阻塞 未定 抵达 可行未抵达',a)
@register('chamberc')
def chamber():
    z=select('chamber/nominal','small nominal narrow clear62 wider chamber large front straight',field='world',tag='R2')
    return tab(['入口 / 孔','偏心','终止','帧数','纵深','初见格','终见格','新增格'],z,
       [lambda r:r['front']+' / '+r['gate'],'offset',lambda r:cause(r['status']),'frames','y.v2','post0','post','added'])
@register('chambercomp')
def chambercomp():
    rows=[]
    for k in 'P0 P3F Q8 Contour Straight TBSc R2 R4'.split():
        v=select('chamber/nominal','nominal front wider',field='world',tag=k)
        rows.append([k]+[s for r in v for s in (cause(r['status']),r['added'])])
    return tab(['方法','等径','增量','大入口','增量','70 mm','增量'],rows)

