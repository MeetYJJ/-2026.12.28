"""CLR01 and one-time policy interchanges."""
from compose import *
def clrplan():
    r=[]
    for case,key,label in [('area','port','斜孔'),('area','coil','弯管'),('slots','slot','长缝'),('slots','rail','杆对')]:
        a=data('curve_geometry/curve_'+case,family=key)
        def seq(k):return '、'.join(map(str,sorted(set(int(q[k]) for q in a))))
        n=len({q['seed'] for q in a});assert n==200 and len(a)==1200
        r.append([label,n,seq('n'),seq('width'),sum(int(q['blocked']) for q in a),
             val(min(float(q['support_mm']) for q in a),3),val(max(float(q['bend_deg']) for q in a),2),
             val(max(float(q['spool']) for q in a),2)])
    return tab('族 母数 数量 净宽 直行受阻 下界 角度 绳程',r)
register('clrfam')(clrplan)
clr_names='R2 Area Light Heavy Linear Tip Coarse Dual TBSc Contour VisualWork'
def summary(batch):
    r=[]
    for z in select('results/curve_'+batch+'/all',clr_names):
        q=one('curve_'+batch+'/timing',tag=z['tag'],family='all')
        t=one('curve_'+batch+'/overall',tag=z['tag'])
        r.append([z['tag'],z['success_n'],z['contact_n'],t['fail_uncertified'],q['diff'],
            q['gain'],q['loss'],val(z['q_motion'],3),val(q['ms'])])
    return tab('方法 抵达 接触 未证 分歧 得 失 运动量 选向',r)
def main(batch):
    r=[]
    for k in ['R2','TBSc','Dual']:
        z=one('results/curve_'+batch+'/effects',ref='Area',other=k)
        t=one('results/curve_'+batch+'/robust',ref='Area',other=k)
        assert z['confirmatory']=='1'
        r.append([k,pp(z['success_d'],3),ci(z,'success',n=3),val(z['p_holm'],5),
            '<0.00001' if float(t['holm_exact'])<.00001 else val(t['holm_exact'],5),
            pp(z['risk_d'],3),pp(z['risk_upper95'],3),'是' if z['passes']=='1' else '否'])
    return tab('参照 抵达差 区间 校正值 精确值 风险差 上限 通过',r)
for batch in ['area','slots']:
    register('clr'+batch)(lambda b=batch:summary(b))
    register('clr_'+batch)(lambda b=batch:main(b))

effects_order=[('first_base','只改分歧帧'),('later_base','只改后续'),('later_given_first','改首步后加后续'),('first_given_later','改后续后加首步'),
     ('intro','首步平均贡献'),('after','后续平均贡献'),('interaction','两部分交互'),('total','全程合计')]
def switches(batch):
    r=[]
    for key,label in effects_order:
        u,v=[one('proximity/curve_'+batch+'/effects',family='all',outcome=t,contrast=key) for t in ['success','risk']]
        r.append([label,pp(u['d'],3),'［'+val(u['lo'],3,100)+'，'+val(u['hi'],3,100)+'］',
                  pp(v['d'],3),'［'+val(v['lo'],3,100)+'，'+val(v['hi'],3,100)+'］'])
    return tab('切换对比 抵达差 抵达区间 风险差 风险区间',r)
def changes(batch):
    def valrow(f,g,label):
        u=one('proximity/curve_'+batch+'/summary',family=f,group=g)
        return [label,u['n'],u['increased'],u['decreased'],u['overlap'],val(u['mean_true'],3),
                u['s00'],u['s10'],u['s01'],u['s11']]
    if batch=='area':pairs=[('port','斜孔'),('coil','弯管')]
    else:pairs=[('slot','板缝'),('rail','杆对')]
    r=[valrow(f,'changed',t) for f,t in pairs]
    r+=[valrow('all',g,t) for g,t in [('equal_step','等进给'),('step_change','异进给'),('gain','挽回'),('loss','丢失'),('changed','全部分歧')]]
    return tab('分组 回合 增 减 未分 均差 00 10 01 11',r)
for x in ['area','slots']:
    register('clr_swap_'+x)(lambda b=x:switches(b))
    register('clr_step_'+x)(lambda b=x:changes(b))

key_order='R2 Area Light Heavy Linear Tip Coarse Dual TBSc Contour VisualWork'.split()
@register('clr_porthole')
def passage_table():
    out=[]
    for t in key_order:
        x=[one('portholes/report',tag=t,family=f,n=0,width=0) for f in ('slot','rail','all')]
        for a in x:assert all(int(a[k])==0 for k in ('ambiguous','missing','repeat'))
        a,b,c=x
        assert a['success']==a['complete'] and int(c['complete'])==int(a['complete'])+int(b['complete'])
        assert c['success']==one('results/curve_slots/all',tag=t)['success_n']
        out.append([t,a['complete'],b['success'],b['complete'],b['side_out'],b['end_out'],c['complete'],pct(int(c['complete'])/2400)])
    return tab('方法 长缝内 杆抵达 杆内 侧方 端外 均穿过 占比/%',out)
@register('clr_throat')
def witness_table():
    out=[]
    for tag in key_order:
        v=one('throat/summary',tag=tag,family='all')
        assert v['ncase']==one('results/curve_slots/all',tag=tag)['risk_n']
        assert v['outside']==one('throat/projection-summary',tag=tag,phase='until')['out']
        assert int(v['occluded'])==0 and int(v['ncase'])==int(v['outside'])+int(v['line'])
        out.append(v)
    return tab('方法 风险 末段 较早 无回波 锥外 中途 入余量 中位数',out,'tag ncase last_link early unseen outside span within mr.v2')
@register('clr_exposure')
def points_table():
    out=[]
    for tag in ['Dual','R2','Area','TBSc','Contour','VisualWork']:
        a=one('throat/summary',tag=tag,family='all')
        b=one('throat/projection-summary',tag=tag,phase='until')
        assert int(b['changed'])==0 and int(a['lost'])==int(a['within'])
        out.append([tag,b['short'],b['wide'],b['frame0'],a['raw0'],a['raw08'],a['raw26'],a['ret26'],a['foot26']])
    return tab('方法 纵超 横超 首帧 非正 ≤0.8 ≤2.6 保留 近点',out)

