#!/usr/bin/python3
from compose import *
part='probe/summary'
@register('fragile')
def fragile():
    rows=[]
    for k,var,a,b in [
            ('Lambda','阻尼','0.04','0.64'),('Noise','扰动 rad','0.0175','0.070'),
            ('Step','引导步长 rad','0.16','0.48'),('Scale','位置尺度 mm','50','200'),('Top','参考数','2','16'),
            ('Clusters','前沿片数','2','8'),('Hazard','危险率','0','0.14'),('Grid','预测网格','8×6','32×24'),
            ('G','全图权重','0.175','0.70'),('F','任务权重','0.75','3.0'),('P','偏移权重','0.06','0.24'),('Q','构型权重','0.04','0.16')]:
        t=select(part,k+'Low '+k+'High',slot='all')
        row=[var,a+' / '+b]
        for p in ['different_step','n_useful','n_risk','gain','cpu']:
            row.append(' / '.join(val(v[p],1 if p in ('gain','cpu') else 0) for v in t))
        rows.append(row)
    return tab(['变量','两档设置','改序号','有效数','风险数','平均格数','CPU ms'],rows)
@register('p0units')
def units():
    return tab('配置 合规数 有效数 风险数 任务格 全图格 改序号',
       select(part,'P0 EndF BothF NoG Metre',slot='all'),
       'tag legal.v2 n_useful n_risk gain.v2 seen.v1 different_step')
@register('cpustage')
def cpu():
    return tab(['方法','参考','生成','端点','复评','路径','其余','CPU 合计','墙钟'],
       select(part,'P0 A AR ARflex B C noFK noGuide H0 R2',slot='all'),
       'tag cpu_reference.v2 cpu_generate.v2 cpu_endpoint.v2 cpu_score.v2 cpu_path.v2'.split()+
       [lambda r:val(float(r['cpu_init'])+float(r['cpu_other'])),'cpu.v2','wall.v2'])

