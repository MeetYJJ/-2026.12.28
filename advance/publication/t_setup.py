#!/usr/bin/python3
from compose import *
@register('geometry')
def geometry():
    r=read(source('config/arm.json'));a=r['arm'];s=r['sensor'];t=r['task']
    assert a['length']==88 and a['radius']==30 and a['bend_deg']==25 and a['base']==[0,-470,0]
    assert a['hand']==[0,30,0] and t['frames']==26 and s['width']==64 and s['height']==48
    return tab(['项目','数值或范围','性质与用途'],[
      ['本体长度与直径','500 mm，60 mm','指定上限与外径，长度包含球端'],
      ['关节与弯角','5 组双轴，合角 ≤25°','10 轴等效，两个分量联合判定'],
      ['单段长度','88 mm','扣除两端半径后五等分'],
      ['绳路','20 根，导向半径 20 mm','每节四绳，经过全部近端节'],
      ['支座','0～394 mm','沿世界坐标系正向直线送进'],
      ['相机','64×48，量程 0～600 mm','内嵌于末端球，正向偏置 30 mm'],
      ['图像更新','初始 1 帧，后续最多 25 帧','零进给换视也计入预算'],
      ['局部进给','全步 22 mm，半步 11 mm','剩余行程不足时按比例缩短'],
      ['目标纵深','球心达到 310 mm','仅评估末端进入和已执行前缀']])
@register('decisions')
def boundaries():
    for name in ['baseline/config/p0.json','config/arm.json','src/model.hpp','src/observed.hpp','src/bank.hpp','src/bounds.hpp','continuum/assemble.py','curve/fit.hpp']:source(name)
    return tab(['信息来源','可以确定的内容','仍需说明的取舍'],[
      ['开题报告','10 自由度绳驱样机，末端 RGB-D，前沿聚类、引导及复评','未给出唯一绳路、权重、阻尼或采样分布'],
      ['几何边界','长度至多 500 mm，直径 60 mm，万向节合偏折至多 25°','旧 36 mm 协议仅作独立历史版本，数据不合并'],
      ['实际标定','未取得与本体一一对应的运动学、绳路或相机标定值','不以其他平台或旧配置充作标定'],
      ['仿真假设','外支座送进、均匀节长、几何绳程、针孔测距、刚性障碍','分别使用万向节和相切圆弧检验模型依赖'],
      ['研究改动','以测得的局部间隙排序，跟随历史轨迹并检查全臂','单列主动补看、停止以及连续弧拟合的贡献']])
@register('design')
def design():
    source('docs/预注册方案.md')
    a=[]
    for key,name,n in [('tune','参数选择',12),('dev','开发',24),('val','验证',48),('test','独立确认',200)]:
        cells=read(source('data/scenes/'+key+'/spec.json'))['design']
        assert len(cells)==2 and all(t['size']==n for t in cells)
        a.append([name,str(cells[0]['start']),str(cells[1]['start']),2*n,n*32])
    return tab(['阶段','错孔起始种子','弯管起始种子','母场景数','变体总数'],a)

@register('baseline')
def baseline():
    p=read(source('config/confirm.json'))['batches']['confirm']['methods']
    assert p['Q8']['quantile']==.60 and p['Contour']['gain']==1.32 and p['TBSc']['horizon']==80
    return tab('代号 由观测决定的量 实现范围',[
       ['P3F','按前沿增益复评实际位姿，附加进给奖励','开题算法的跟随变体'],
       ['Q8','取深度分位轮廓最大连通域的质心','文献 [5] 的导航目标适配'],
       ['Contour','沿深度寻找首个满足可靠条件的轮廓中心','文献 [6] 的原则适配'],
       ['Deep','深处超水平集的最大分量质心','诊断追随深处的作用'],
       ['Work','点云排斥和公共目标对关键点的一阶总功','文献 [4] 的势场公式适配'],
       ['VisualWork','目标改由当前轮廓决定，保留势场功','检验对人工目标的依赖'],
       ['H0','同一间隙准则，全量生成及检查','算法等价性与计算开销'],
       ['TBSc','前方阻碍、拥挤、目标距离和方向平滑','文献 [7] 的补充强对照']])
@register('variant_tune')
def variant_tune():
    rows=[]
    for file,key in [('tune','P3F'),('tune','Q8'),('tune','Contour'),('tune','Deep'),('tune','Work'),
                     ('tune','VisualWork'),('tune','H0'),('tbs_tune','TBS'),('r3tune','R3'),('r4tune','R4')]:
        x=one(file+'/choices',group=key)
        y=one(file+'/overall',tag=x['selected'])
        t=data(file+'/overall');assert len([r for r in t if r['tag'].startswith(key+'_')])==8
        rows.append([key,x['selected'],y['successes'],int(y['fail_contact'])+int(y['fail_uncertified']),count(float(x['n'])*float(x['max_success'])),pct(x['max_risk'])])
    return tab(['方法','选中编号','抵达数','风险数','最多抵达','该档风险 %'],rows)

