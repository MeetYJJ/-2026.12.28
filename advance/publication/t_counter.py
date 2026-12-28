#!/usr/bin/python3
from compose import *
@register('overreach')
def overreach():
    table=[]
    for e in [0,1,5,10,15,20,21]:
        a,b,c,f=select('mechanisms/overreach','A AR P0 noNoise',scene='free_690000',extra=e)
        assert float(c['nominal_dls'])<1e-10 and int(f['legal'])==1
        table.append([e,a['legal'],b['legal'],val(b['pos']),b['gain'],val(c['pos']),c['gain'],f['gain']])
    return tab(['超距','A 合规','AR 合规','AR 残差','AR 格','P0 残差','P0 格','无扰动格'],table)
@register('edge_history')
def edge_history():
    a=[]
    for scale in (1,2,4):
        full,single=select('mechanisms/edge_cases','full single',field='mode',scale=scale)
        assert full['contact']=='0' and full['direct']=='0' and single['known_rays']=='0'
        a.append([str(64*scale)+'×'+str(48*scale),full['known_rays'],val(full['middle'],3),
                 full['arrived'],full['path_budget'],single['contact']])
    return tab(['像素数','历史回波','中点估计','绕行通过','未找到路','丢历史接触'],a)
@register('convergence')
def convergence():
    return tab(['容差 / mm','查询次数','此前正间隙时刻','首次非正时刻','接触间隙 / mm'],
               data('mechanisms/edge_resolution',scale=1),'tol eval previous.v9 hit.v9 hit_gap.v8')
@register('cord')
def cord():
    x=[]
    for label,name,num in [('整数外包','span_exact',7148),('双精度外包','span_interval',5888)]:
        z=data('mechanisms/'+name)
        assert len(z)==20
        x.append([label]+[sum(int(k[c]) for k in z) for c in ['boxes','certified','omitted']]+[max(int(k['depth']) for k in z)])
        assert x[-1][2]==num
    return tab(['独立实现','区间总数','认证叶数','域外叶数','最大深度'],x)
@register('boundary')
def boundary():
    label='limiting/episodes.csv.gz'
    z=data(label,tag='R2',type='diameter')
    rows=[]
    for t in sorted(z,key=lambda x:float(x['width'])):
        d=float(t['width'])
        rows.append([val(d,1),val(.5*d-30,2,1,True),t['roi_init'],t['roi_after'],t['actions'],
                        val(t['y'],0),{'success':'抵达','no_endpoint':'无端点'}[t['status']]])
    c=data(label,type='sealed')
    assert len(c)==33 and sum(int(u['roi_after']) for u in c)==0
    return tab(['孔径','理想间隙','初见','末见','运动数','球心纵深','结局'],rows)

