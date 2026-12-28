#!/usr/bin/python3
"""Tables for frozen stopping trials and their positive and negative controls."""
from compose import *
STOP_MAIN='Late CoverFixed Cover RayFixed MaxRay'
STOP_MORE='CoverContour CoverR4 CoverTBSc ArcCover ArcMaxRay'
def paired_stop(run,k):
    if k.startswith('Arc'):run0=run+'_arc'
    else:run0=run
    part=one(run0+'/truncations',family='all',tag=k)
    base=part['base']
    r=one(run0+'/overall',tag=k)
    old=one(run0+'/overall',tag=base)
    assert part['n']==r['episodes']==old['episodes']
    assert int(part['lost'])==int(old['successes'])-int(r['successes'])
    def risks(x):return int(x['fail_contact'])+int(x['fail_uncertified'])
    assert int(part['remaining'])==risks(r)
    assert int(part['avoided'])==risks(old)-risks(r)
    assert sum(int(part[x]) for x in ['lost','avoided','unused'])==int(part['stop'])
    return part,r,old
@register('stopval')
def stopval():
    row=[]
    for k in STOP_MAIN.split():
        p,x,y=paired_stop('stop_val',k)
        score=one('stop_val/adoption',tag=k)
        row.append([k,p['stop'],p['lost'],p['avoided'],p['unused'],x['successes'],p['remaining'],score['score']])
    return tab('规则 停止 损失抵达 避免风险 其他停止 抵达 剩余风险 得分',row)
def stopall(run,names):
    rows=[]
    for k in names.split():
        p,x,y=paired_stop(run,k)
        rows.append([k,p['base'],p['stop'],p['lost'],p['avoided'],p['unused'],p['remaining'],
                     x['successes'],val(p['per_call_ms'],3)])
    return tab('判停组 对应组 停止 损失 避免 其他 余险 抵达 检查耗时',rows)
@register('stoptotal')
def total():return stopall('stop_test',STOP_MAIN+' '+STOP_MORE)
@register('stopeffects')
def effects():
    q=data('results/stop_test/effects',confirmatory=1)
    assert len(q)==3 and all(float(a['p_holm'])<.001 for a in q)
    return tab('判停组 参照组 风险差 95%区间 损失上限 校正p 达标',q,
              ['ref','other','risk_d.d3',lambda r:ci(r,'risk',100,3),'loss_U95.p3','p_holm.v5',
               lambda r:'是' if int(r['passes']) else '否'])
@register('stopcost')
def stopcost():
    o=[]
    for k in (STOP_MAIN+' ArcCover ArcMaxRay').split():
        p,x,y=paired_stop('stop_test',k)
        a=one('results/stop_test/effects',ref=k,other=p['base'])
        o.append([k,val(a['y_d']),ci(a,'y',1,2),pp(a['safe_d']),pp(a['gain_d']),val(a['q_motion_d'],3),
                  val(a['sum_abs_spool_d'],2)])
    return tab('方法 纵深差 纵深差95%区间 安全推进 新增覆盖 角运动 绳程',o)
def strata(run):
    k='results/'+run+'/by_proof'
    tags='R2 Late Cover MaxRay RayFixed ArcR2 ArcCover ArcMaxRay'.split()
    rows=[]
    for tag in tags:
        q=[]
        for f in (1,0):
            r=one(k,tag=tag,blocked=f)
            n=int(r['episodes'])
            assert n==(1745 if f else 4655)
            q.extend([count(n*float(r['risk'])),val(r['y'],1),pct(r['gain'],2)])
        rows.append([tag]+q)
    return tab('方法 堵塞风险 堵塞纵深 堵塞新增 其余风险 其余纵深 其余新增',rows)
@register('stopproof')
def proof():return strata('stop_test')


@register('stopknown')
def known():return stopall('stop_free',STOP_MAIN+' '+STOP_MORE)
@register('stopgrate')
def grate():return stopall('stop_out',STOP_MAIN+' '+STOP_MORE)
@register('stoploss')
def extra_cost():
    rows=[]
    for run,lab in [('stop_free','有见证'),('stop_out','格栅')]:
        for m in ['MaxRay','RayFixed','ArcMaxRay','Cover']:
            x=one('results/'+run+'/effects',ref=m,other='ArcR2' if m.startswith('Arc') else 'R2')
            rows.append([lab,m,pp(x['risk_d']),ci(x,'risk'),pp(x['success_d']),pct(x['loss_U95'],3),pp(x['gain_d']),val(x['y_d'],2)])
    return tab('分区 方法 风险差 95%区间 抵达差 损失上界 覆盖差 纵深差',rows)


@register('cover_full')
def cover_full():
    rows=[]
    for k,title in [('stop_free','有见证'),('stop_out','格栅')]:
        for s,arm in [('', '万向节'),('_arc','三点弧')]:
            cases=data('stop_transfer_detail/'+k+s)
            rows.append([title,arm,len(cases),sum(int(r['returns']) for r in cases),
                sum(int(r['visited']) for r in cases),max(int(r['levels']) for r in cases),
                val(min(float(r['margin']) for r in cases),6)])
    return tab('分组 本体 停止次数 回波数 方格数 最深层 最小余量',rows)

