#!/usr/bin/python3
from compose import *
def cget(k,tag,**where):
    n='comparison' if tag in ('P0','P0F','Coverage','P3F_peak') else 'confirm'
    return one(n+'/'+k,tag=tag,**where)
@register('firstinfo')
def first():
    rows=[cget('first_summary',k,family='all') for k in 'P0 P0F P3F Q8 Deep Contour Work TBSc Coverage H0 R1 R2 R4'.split()]
    return tab(['方法','未新增','首次 ms','关节 rad','光心 mm','最长空段','在线 ms','格数/s'],rows,
               'tag missing first_ms.v2 first_joint.v3 first_cam.v2 longest_zero.v2 terminal_ms.v2 voxels_per_second.v0')
@register('qtime')
def times():
    rows=[cget('decision_times',k,field='decision') for k in 'P0 P3F Q8 Contour TBSc H0 R1 R2 R4'.split()]
    return tab('方法 次数 均值 中位数 第95分位 第99分位 最大值',rows,'tag n mean.v3 p50.v3 p95.v3 p99.v3 maximum.v2')
@register('motion')
def motion():
    y=[]
    for k in 'P0 P3F Q8 Contour TBSc R2 R4'.split():
        label='comparison' if k=='P0' else 'confirm'
        t=one('mobility/'+label+'_totals',tag=k)
        def at(axis,n):
            return pct(one('mobility/'+label,tag=k,family='all',axis=axis,limit=n)['reach'])
        y.append([k,val(t['camera_mean'],1),val(t['joint_mean'],3),val(t['clock_mean'],2),at('joint','2.0'),at('joint','3.0'),at('clock',16)])
    return tab(['方法','光心 mm','关节 rad','运动 s','2 rad','3 rad','16 s'],y)

