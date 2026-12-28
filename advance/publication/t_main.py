#!/usr/bin/python3
from compose import *
base='results/main/'
primary='P3F Q8 Contour Deep Work VisualWork H0'
def classify(series):
    A=select(base+'all',series)
    return tab(['方法','抵达数','抵达率 %','风险数','均深','新增点','关节','决策 ms'],A,
               'tag success_n success.p2 risk_n y.v1 gain.p2 q_motion.v2 time_mean_decision.v2')
@register('confirm_A')
def first():
    rows='R2 P3F Q8 Contour Deep Work VisualWork H0 TBSc R1 R3 R4 Masked Random Straight Axial'
    assert set(rows.split())==set(read(source('data/confirm/run.json'))['methods'])
    return classify(rows)
@register('confirm_B')
def second():
    rows='P0 P3 P0F P3F_default P3F_peak Coverage Push H0_default Q8_40 Q8_60 Contour_default VisualWork_peak LPax LPvis LPmix LPvis_peak LPmix_peak'
    assert set(rows.split())==set(read(source('data/comparison/run.json'))['methods'])
    return classify(rows)
@register('test')
def tests():
    z=select(base+'effects',primary,field='other',ref='R2',family='all')
    def pv(r):
        assert r['confirmatory']=='1'
        return ('<0.001' if float(r['p_holm'])<.001 else val(r['p_holm'],3))
    return tab(['对照','胜 / 负','抵达差','95% 区间','风险差','风险上界','校正 p'],z,
        ['other',lambda r:r['success_plus']+' / '+r['success_minus'],'success_d.d2',lambda r:ci(r,'success'),
         'risk_d.d2',lambda r:pp(r['risk_upper95'],2),pv])
@register('robust')
def robust():
    z=select('verification/conservative',primary,field='other',ref='R2')
    def pv(r):
        p=float(r['exact_holm'])
        return '1' if p==1 else ('%.2e'%p)
    return tab(['对照','精确校正 p','抵达差下限','风险差上限','同时判据'],z,
        ['other',pv,'lower_success_14.d3','upper_risk_14.d3',
         lambda r:'通过' if float(r['lower_success_14'])>.03 and float(r['upper_risk_14'])<=.01 else '未通过'])
@register('headroom')
def slim():
    z=select(base+'effects','TBSc H0_default R3 R4',field='other',ref='R2',family='all')
    return tab(['对照','胜 / 负','抵达差','95% 区间','风险差','95% 区间'],z,
             ['other',lambda r:r['success_plus']+' / '+r['success_minus'],'success_d.d3',
              lambda r:ci(r,'success',100,3),'risk_d.d3',lambda r:ci(r,'risk',100,3)])
@register('nongeneric')
def hard():
    t=[]
    for k in ['P3F','Q8','Contour','Deep','TBSc']:
        z=select('entry/confirm/subgroups','matrix duct',field='family',tag=k,blocked=1)
        t.append([k]+[v for r in z for v in (r['ok'],pp(r['delta']),'［'+pct(r['lo'])+'，'+pct(r['hi'])+'］')])
    return tab(['对照','错孔数','差值','95% 区间','弯管数','差值','95% 区间'],t)
@register('gain')
def combined():
    rows=select(base+'effects','P0 P3F Q8 Contour Deep TBSc R4',field='other',ref='R2',family='all')
    return tab(['对照','错孔新增','弯管新增','合并新增','差值','95% 区间'],rows,
       ['other']+[(lambda fam:lambda x:pct(one(base+'group',family=fam,tag=x['other'])['gain']))(f) for f in ['matrix','duct']]+[
           'gain_other.p2','gain_d.d3',lambda r:ci(r,'gain',100,3)])


@register('many_cells')
def many_cells():
    rows=[]
    for k in ('P0 P3F Q8 Contour Deep Work VisualWork H0 TBSc R4').split():
        a=one('grid_audit/directions',other=k,outcome='success')
        b=one('grid_audit/directions',other=k,outcome='risk')
        def pair(x):return str(x['holm_pos'])+' / '+str(x['holm_neg'])
        rows.append([k,pp(a['min_d'],1),pp(a['max_d'],1),a['positive'],a['negative'],pair(a),pair(b)])
    return tab(['扣除','最小差','最大差','正差格','负差格','抵达正 / 负','风险正 / 负'],rows)

