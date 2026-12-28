#!/usr/bin/python3
"""Redraw named figures or the complete figure set offline. Run from advance/."""
import argparse
from chart import *
for module in ('snapfig','rigfig','runfig','extfig','audfig','adaptfig','gatefig','retfig','selectfig','shiftfig','sensorfig','jointfig','nullfig','crossfig','localfig','tubefig','clearfig'):
    if (root/'publication'/(module+'.py')).exists():importlib.import_module(module)
if __name__=='__main__':
    opt=argparse.ArgumentParser()
    opt.add_argument('names',nargs='*')
    opt.add_argument('--list',action='store_true')
    opt.add_argument('--out',type=Path,help='在 review 下重绘到单独目录，保留原图')
    a=opt.parse_args()
    if a.list:
        for name,(fn,desc) in gallery.items():print(name,desc)
        sys.exit(0)
    if a.out is None and Path('manifests/delivery.sha256').is_file():
        a.out=Path('review/figures')
    if a.out is not None:
        import chart
        candidate=a.out.resolve()
        if (root/'review').resolve() not in candidate.parents or candidate==root/'review':
            opt.error('--out 必须在 review 中的子目录下')
        if any(d in ('replay','curve_replay') for d in candidate.relative_to(root).parts):
            opt.error('不能在独立复算档案中作图')
        OUT=chart.OUT=candidate.relative_to(root)
        print('输出到',OUT,flush=True)
    tasks=a.names or list(gallery)
    for k in tasks:save(k)
    if not a.names:
        meta={k:read(OUT/'sources'/(k+'.json')) for k in gallery}
        dump(OUT/'sources.json',meta)
        def ln(name,r):
            rel=os.path.relpath('.',OUT)+'/'
            return '| ['+name+']('+name+'.svg) | '+r['desc']+' | ['+r['script']+']('+rel+'publication/'+r['script'].split('.')[0]+'.py) | '+', '.join(
                '['+file+']('+rel+file+')' for file in sorted(r['inputs']))+' |'
        lines=['# 论文图源与导出','',
              '每幅图提供同名的 PNG 和 SVG。后者保留文字，统计图基于可编辑数据，密集格点采用嵌入光栅。完整依赖摘要在 [sources.json](sources.json)。',
              '在 advance 目录执行 §./research.sh figures§ 可重绘全部，命令后也可指定图名。下表不含浏览器截图。','',
              '| 图 | 内容 | 函数 | 输入 |','|---|---|---|---|']+[ln(k,v) for k,v in meta.items()]
        atomic(OUT/'README.md',('\n'.join(lines)+'\n').replace('§',chr(96)).encode())

