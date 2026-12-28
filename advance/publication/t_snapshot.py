#!/usr/bin/python3
from compose import *
@register('funnel')
def funnel():
    x=select('pose_frames/funnel','A AR ARflex B C P0 noGuide noNoise H0 R2 R4 TBSc',slot='all')
    assert sum(int(r['legal']) for r in data('pose_frames/funnel',slot='all'))==471440
    return tab('方法 尝试 合规 不同 路径 抵达 有效 首选有效',x,
               'tag attempts legal distinct_pose n_path n_arrived n_useful selected_useful')
@register('guide')
def guide():
    x=select('pose_frames/count_effects','B C noGuide randomDir noNoise noFK noF noQ R2',field='other',section='all',budget=0,ref='P0')
    def diff(k):return lambda r:val(r[k+'_d'],2,1,True)
    return tab(['对照','有效率差','有效率差区间','新增差','新增差区间'],x,
         ['other','useful_d.d2',lambda r:ci(r,'useful'),diff('gain'),lambda r:ci(r,'gain',1)])
@register('production')
def production():
    d='efficiency/primary_summary'
    x=select(d,'A ARflex B C noGuide P0 H0 R2 R4',budget=0)
    def b(n):return lambda r:val(one(d,budget=n,tag=r['tag'])['unique_d1'])
    return tab(['方法','135 次','15 ms','40 ms','80 ms','≥100 格','≥500 格'],x,
        ['tag','unique_d1.v2',b(15),b(40),b(80),'unique_d100.v2','unique_d500.v2'])
@register('strong')
def strong():
    a=select('inverse/summary','Bound2 Bound20 Bound20F Axis20 Bound80 Comp P0 R2',budget=0)
    return tab(['方法','平均尝试','逆解数','合规数','有效率 %','风险率 %','新增格'],a,
        ['tag','trials.v1',lambda r:'—' if r['tag'] in ('Comp','P0','R2') else val(r['solved'],1),'legal.v1','useful.p2','risk.p2','gain.v1'])
@register('sections')
def sections():
    h=[]
    for q in ['matrix_560000_entry','matrix_560006_first','matrix_560003_middle']:
        best=[one('dense/cases',side=n,scene=q)['best'] for n in (11,21,41)]
        vals=select('dense/choices','P0 noFK H0 R2',field='method',scene=q)
        assert vals[2]['gain']==vals[3]['gain']
        h.append([q.split('_')[1]+' / '+vals[0]['tick']]+best+[x['gain'] for x in vals[:2]]+[vals[2]['best'],vals[3]['gain']])
    return tab(['编号 / 步','11²','21²','41²','P0','去复评','库内最多','R2'],h)

@register('disturbance')
def disturbance():
    slot=dict(entry='入口',first='第 5 步',middle='第 11 步',limit='近限位',all='合计')
    r=select('disturb/summary','entry first middle limit all',field='slot',method='noNoise',stage='choice')
    return tab('历史 由零转正 由正转零 平均新增差 双直达 多动无增',r,
               [lambda x:slot[x['slot']],'rescues','losses','gain.v2','both','vain'])
@register('rates')
def rates():
    t='efficiency/primary_summary'
    rows=select(t,'P0 B C noGuide ARflex H0 R2',budget=15)
    def method(time,key,n=1):
        return lambda r:val(one(t,budget=time,tag=r['tag'])[key],n)
    def e(time):return method(time,'per_second',0)
    return tab(['方法','15 ms','40 ms','80 ms','尝试 15','尝试 40','尝试 80'],rows,
               ['tag',e(15),e(40),e(80)]+[method(t,'attempts') for t in [15,40,80]])

@register('strongtime')
def strongtime():
    label='efficiency/strong_effects'
    x=select(label,'0 15 40 80',field='budget',ref='P0',other='Bound80')
    def agg(k):return lambda r:val(one('efficiency/strong_summary',budget=r['budget'],tag=k)['unique_d1'])
    return tab(['预算','P0','Bound80','数量差区间','首选差','首选差区间'],x,
        [lambda r:'135 次' if r['budget']=='0' else r['budget']+' ms',agg('P0'),agg('Bound80'),
         lambda r:ci(r,'unique_d1',1),lambda r:val(r['selected_gain_d'],2,1,True),lambda r:ci(r,'selected_gain',1)])

