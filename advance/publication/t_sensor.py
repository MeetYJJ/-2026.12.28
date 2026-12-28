from compose import *
SENSOR=[
 ('base','名义设置'),('lowres','32 × 24'),('hires','128 × 96'),
 ('thin','视场 0.68，0.51'),('wide','视场 1.4，1.05'),
 ('grid4','体素 4 mm'),('grid12','体素 12 mm'),
 ('pt08','点间距 0.8 mm'),('pt50','点间距 5 mm'),
 ('strict','点距余量 1.6 mm'),('loose','点距余量 0.2 mm'),
 ('direct','只用直连'),('feed16','送进档 16 mm'),
 ('stroke10','总行程 10 mm'),('stroke12','总行程 12 mm'),('stroke32','总行程 32 mm'),
 ('move4','单次行程 4 mm'),('move12','单次行程 12 mm'),('turn18','偏折 18°')]
@register('sensor_all')
def allcam():
    chart=[]
    for key,title in SENSOR:
        group=[]
        for tag in ['R2','R4','TBSc','Contour']:
            v=one('variation/constraints',tag=tag,profile=key)
            c=one('results/variation/all',tag=tag+'__'+key)
            assert v['n']==c['episodes']=='2048'
            assert v['success']==c['success_n'] and v['risk']==c['risk_n']
            group.append(v['success']+'/'+v['risk'])
        chart.append([title]+group)
    return tab('改动 R2 R4 TBSc Contour',chart)
@register('sensor_grid')
def gridcam():
    out=[]
    for k,title in SENSOR[:7]:
        r=one('variation/constraints',tag='R2',profile=k)
        n=one('variation/commands_summary',tag='R2',ref='base',profile=k)
        assert abs(float(n['cover'])-(float(r['gain'])+float(r['seen0'])))<1.e-10
        out.append([title,r['roi_total'],pct(r['seen0']),pct(r['gain']),pct(n['cover']),n['diverged']])
    return tab('设置 分母 首帧/% 新增/% 结束/% 轨迹改变数',out)
@register('sensor_flow')
def flowcam():
    cats=['success','contact','budget','no_endpoint','path_budget']
    labels=['抵达','接触','帧耗尽','无端点','路径失败']
    g=collections.Counter()
    for v in data('variation/transitions',ref='R2',tag='R4',profile='thin'):
        g[v['old'],v['new']]+=int(v['count'])
    assert sum(g.values())==2048 and set(i for p in g for i in p).issubset(cats)
    rows=[]
    for k,name in zip(cats,labels):
        a=[g[k,l] for l in cats]
        rows.append([name]+a+[sum(a)])
    rows.append(['合计']+[sum(g[k,l] for k in cats) for l in cats]+[2048])
    return tab(['R2＼R4']+labels+['合计'],rows)
@register('sensor_change')
def cmdcam():
    rows=[]
    for key,title in SENSOR:
        if key not in ['direct','pt08','stroke10','move4','turn18']:continue
        for tag in ['R2','Contour']:
            x=one('variation/commands_summary',tag=tag,ref='base',profile=key)
            c=one('variation/constraints',tag=tag,profile=key)
            rows.append([title,tag,x['diverged'],x['changed_status'],x['bend'],val(c['n_bend'],2),val(c['n_spool'],3),val(c['n_spool_step'],3)])
    return tab('条件 算法 轨迹 终止 绕行 偏折 总行程 单次',rows)

