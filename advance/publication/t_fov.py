"""Full denominators, image interventions and multiplicity for FOV01."""
from compose import *
base='curve_fov/'
stats='results/'+base
settings='W64 W40 N64 N40'.split()
tags='R2 Dual TBSc Contour R4 Masked Align Small Draw Drop'.split()
@register('crop_settings')
def settings_table():
    a=read(source('config/curve_fov.json'))['batches']['curve_fov']['methods']
    out=[]
    for s in settings:
        c=a[s+'__R4']['options']['override']['sensor']
        assert all(c==a[s+'__'+k]['options']['override']['sensor'] for k in tags)
        w,h,x,z=[c[j] for j in ('width','height','tan_x','tan_z')]
        assert abs(2*x/w-2*z/h)<1.e-15
        out.append([s,'%s × %s'%(w,h),x,z,val(math.degrees(math.atan(x))*2),val(math.degrees(math.atan(z))*2),val(2*x/w,7)])
    return tab('设置 像素 横向正切 纵向正切 水平角/° 竖直角/° 斜率步长',out)
@register('crop_counts')
def counts():
    out=[]
    for k in tags:
        row=[k]
        for s in settings:
            r=one(stats+'all',tag=s+'__'+k)
            d=one(base+'changes',sensor=s,tag=k,group='all')
            assert r['success_n']==d['success'] and r['risk_n']==d['risk']
            assert r['episodes']==d['n']=='1920'
            row.append(d['success']+' / '+d['risk'])
        out.append(row)
    return tab(['方法']+settings,out)
def probability(x):
    return '<0.001' if float(x)<.001 else val(x,3)
@register('crop_test')
def main():
    out=[]
    for k in ('R2','Masked','Align','TBSc'):
        r=one(stats+'risk_primary',ref='N40__R4',other='N40__'+k)
        assert r['risk_main']=='1'
        out.append([k,r['risk_plus']+'/'+r['risk_minus'],pp(r['risk_d']),ci(r,'risk'),probability(r['risk_holm']),
            pp((int(r['success_plus'])-int(r['success_minus']))/int(r['episodes'])),pp(r['success_lower95']),'是' if r['risk_pass']=='1' else '否'])
    return tab('参照 增/减 风险差 区间 校正概率 抵达差 下界 通过',out)
@register('crop_effect')
def full():
    out=[]
    for k in tags:
        if k=='R4':continue
        r=one(stats+'effects',ref='N40__R4',other='N40__'+k)
        out.append([k,r['success_plus']+'/'+r['success_minus'],ci(r,'success'),pp(r['risk_d']),
                    ci(r,'risk'),pp(r['gain_d']),val(r['q_motion_d'],3,1,True)])
    return tab('参照 得/失 抵达区间 风险差 风险区间 增量差 运动差',out)
@register('crop_image')
def frame():
    out=[]
    for s in settings:
        u=one(base+'changes',sensor=s,tag='R4',group='trigger')
        a=one(base+'changes',sensor=s,tag='R2',group='trigger')
        x=one(base+'changes',sensor=s,tag='Masked',group='all')
        y=one(base+'changes',sensor=s,tag='Drop',group='all')
        assert u['n']==a['n'] and x['masked']==u['exposure'] and y['masked']==a['exposure']
        p=one(stats+'all',tag=s+'__R4')
        details=[]
        for k,src in [('R4',u),('R2',a)]:
            pair=one(base+'command_effect',sensor=s,tag=k)
            assert pair['arrived']==src['exposure'] and abs(float(pair['mean'])-float(src['new_roi']))<1.e-9
            details.append(pair['real_equal']+'/'+pair['commands'])
        out.append([s,pct(p['seen0']),u['n'],x['masked'],y['masked'],val(u['new_roi'],1),val(a['new_roi'],1),
            *details])
    return tab('设置 首帧/% 触发 侧看 送进 侧看新增 送进新增 侧看同 送进同',out)
@register('crop_delta')
def comparison():
    out=[]
    for s in settings:
        for label,motion in [('侧看','R4-Masked'),('送进','R2-Drop'),('相减','(R4-Masked)-(R2-Drop)')]:
            z=[s,label]
            for k in ['success','risk']:
                r=one(base+'interactions',condition=s,motion=motion,outcome=k)
                z.extend([pp(r['value']), '［'+pct(r['lo'])+'，'+pct(r['hi'])+'］'])
            out.append(z)
    return tab('设置 比较 抵达差 区间 风险差 区间',out)
@register('crop_actions')
def actions():
    out=[]
    for k in ['R4','R2','Masked','Drop','Align','Small','Draw','TBSc','Dual','Contour']:
        r=one(base+'changes',sensor='N40',tag=k,group='all')
        n=one(base+'changes',sensor='N40',tag=k,group='trigger')
        out.append([k,n['same'] or '—',n['next_same'] or '—',n['exposure'] or '—',val(r['looks']),
                    pct(r['gain']),val(r['q_motion'],3),val(r['spool'],1),val(r['online'],1)])
    return tab('方法 同令 同后令 有后帧 留观 增量/% 运动量 总绳程 在线',out)


@register('crop_strata')
def strata():
    out=[]
    for f,label in [('port','孔板'),('coil','弯管')]:
        for k in ['R4','R2','Masked','Drop','Align','TBSc']:
            q=one(stats+'group',tag='N40__'+k,family=f)
            assert q['episodes']=='960'
            out.append([label,k,q['success_n'],q['risk_n'],q['contact_n'],int(q['risk_n'])-int(q['contact_n']),
                        pct(q['gain']),val(q['q_motion'],3)])
    return tab('障碍 方法 抵达 风险 接触 未认证 新增/% 运动量',out)

