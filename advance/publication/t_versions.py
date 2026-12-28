#!/usr/bin/python3
from compose import *
def faults(r):
    return int(r['fail_contact'])+int(r['fail_uncertified'])
@register('development')
def development():
    rows=select('originals/overall','P0 P3 Coverage Push H0 Q8 Contour')
    later=select('devbase/overall','P3F H0 Q8 Contour')
    a=[]
    for i,r in enumerate(rows+later):
        t='初始' if i<len(rows) else '选参后'
        if r['tag'] in ['P0','P3']:t='直接移植'
        a.append([r['tag'],t,r['successes'],faults(r),r['fail_budget'],pct(r['gain']),val(r['time_mean_decision'])])
    return tab('方法 配置 抵达 风险 耗尽 新增点 决策ms',a)
@register('direction_swap')
def direction_swap():
    rows=data('pilot_switch/by_step')
    assert sum(int(r['total']) for r in rows)==793 and sum(int(r['success']) for r in rows)==31
    return tab('决策帧 球心纵深 备选数 恢复抵达 风险数 最高恢复名次',rows,
           ['step','y.v2','total','success','risk',lambda r:str(int(r['rank'])+1) if int(r['rank'])>=0 else '—'])
@register('rounds')
def rounds():
    a=[]
    for step,first,second in [('r1dev','H0','R1'),('r2dev','R1','R2'),('r3dev','R2','R3'),
                              ('r4dev','R2','R4'),('tcdev','TBS','TBSc')]:
        v,w=select(step+'/overall',first+' '+second)
        x,y=[float(z['time_mean_decision']) for z in (v,w)]
        if step in ['r1dev','r2dev','tcdev']:
            equal=data(step+'/equivalence')
            assert max(float(r['max_error']) for r in equal)<1e-7
        pair=lambda l,r:str(l)+' / '+str(r)
        a.append([pair(first,second),pair(v['successes'],w['successes']),pair(faults(v),faults(w)),
                val(x,3),val(y,3),pp(y/x-1)])
    return tab(['前 / 后','抵达数','风险数','前 ms','后 ms','耗时变化 %'],a)
@register('rimdev')
def rimdev():
    a=[]
    for name,word in [('r4dev','常规'),('r4tight','临界')]:
        z=data(name+'/rim_probe')
        src=one(name+'/overall',tag='R4')
        a.append([word,src['episodes'],len(z)]+[sum(int(r[k]) for r in z)
                  for k in ['unique','base','peek','direct_ok','aimed_ok','masked_ok']])
    return tab(['样本组','总数','触发','待看格','直看','侧看','R2','R4','屏蔽'],a)
@register('chosen')
def chosen():
    z=read(source('analysis/val/final.json'));assert z['selected']=='R2'
    rows=select('val/overall','H0 R1 R2 R3 R4 Straight Axial Deep Q8 Contour TBSc')
    a=[]
    for r in rows:
        t=r['tag'];p=data('val/adoption',alternative=t)
        note='起点' if not p else ('通过' if int(p[0]['passes']) else '未通过')
        a.append([t,r['successes'],faults(r),pct(r['success']),pct(r['gain']),val(r['time_mean_decision'],3),note])
    return tab(['方法','抵达数','风险数','抵达率 %','新增点','决策 ms','门槛'],a)

