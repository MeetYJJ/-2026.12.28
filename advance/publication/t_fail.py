#!/usr/bin/python3
from compose import *
from t_cost import cget
@register('fault')
def faults():
    groups='P0 P0F P3F Coverage Q8 Contour Deep TBSc H0 R2 R3 R4'.split()
    rows=[cget('overall',k) for k in groups]
    for r in rows:
        a=sum(int(r['fail_'+k]) for k in 'budget contact no_endpoint no_reference path_budget'.split())
        assert a+int(r['successes'])==6400
    return tab('方法 抵达 接触 无端点 无参考 无路径 帧耗尽',rows,
          'tag successes fail_contact fail_no_endpoint fail_no_reference fail_path_budget fail_budget')
@register('hid')
def hid():
    rows=[cget('impact_summary',k) for k in 'P0 P0F P3F Q8 Contour TBSc R2 R3 R4'.split()]
    return tab(['方法','接触','末节','视野外','被遮挡','有视线','原始 mm','保留 mm'],rows,
           'tag n hits_link5 outside occluded visible_between_samples raw_patch_mm_median.v2 retained_patch_mm_median.v2')
@register('coords')
def coords():
    z=data('confirm/impact',tag='R2')
    assert len(z)==13
    label=lambda r:('弯' if r['type']=='duct' else '孔')+r['id'].split('_')[-1]+' / '+r['idx']
    return tab(['场景 / 号','帧数','段号','X','Y','Z','原始隙','存储隙'],z,
             [label,'frames',lambda r:str(int(r['link'])+1),'x.v2','y.v2','z.v2','raw_gap_mm.v3','mapped_body_gap_mm.v3'])
def guard(mode,tag):
    f=list(Path('analysis/guard').glob(mode+'__*/summary.csv'))
    assert len(f)==1
    return one(f[0],method=tag)
@register('audits')
def audited():
    rows=[guard('comparison' if k in ('P0','P0F') else 'confirm',k) for k in 'P0 P0F P3F Q8 Contour TBSc H0 R2 R3 R4 feasibility'.split()]
    assert all(r['contacts']==r['risk'] and r['unproved']=='0' for r in rows)
    return tab(['方法','记录边','绕行','接触','未证','合角 °','绳程 mm'],rows,
           [lambda r:'构造见证' if r['method']=='feasibility' else r['method'],'edges','via','contacts','unproved','peak_deg.v4','max_spool.v4'])
@register('rayscheck')
def raydata():
    z=[]
    for tag in ['confirm_R2','confirm_Contour','comparison_P0','stress_R2','barrier_R2','foreign_R2','flex_arc_R2_avg']:
        rows=data('independent_depth/'+tag+'.csv.gz')
        stats=[sum(int(r[k]) for r in rows) for k in 'pixels changed diff_free diff_hit'.split()]
        prefix={'confirm':'主','comparison':'原','stress':'极窄','foreign':'异构','barrier':'直管','flex_arc':'弧段'}
        q=rows[0]
        z.append([prefix[q['run']]+' '+q['tag'],str(len(rows)),str(stats[0]),'%.2e'%max(float(r['max_delta']) for r in rows)]+list(map(str,stats[1:])))
    return tab('分组 帧数 像素 误差mm 状态差 自由差 占据差',z)

