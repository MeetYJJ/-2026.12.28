#!/usr/bin/python3
"""Compile chapter sections and data-linked tables into one Markdown source."""
from pathlib import Path
import csv,io,re,sys,os,functools,collections,math,gzip,importlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import root,digest,read,dump,atomic
os.chdir(root)
DIR=Path('publication/manuscript')
TITLE='仿真实验与结果分析'
records={}; tables={}
used=set()
def source(p):
    p=Path(p)
    used.add(str(p))
    return p
def register(name):
    def f(fn):
        assert name not in tables
        tables[name]=fn
        return fn
    return f
def data(rel,**filters):
    p=Path(rel)
    if not p.suffix:p=p.with_suffix('.csv')
    if p.parts[0] not in ['analysis','review','tables','logs']:p=Path('analysis')/p
    source(p)
    if p not in records:
        with (gzip.open if str(p).endswith('.gz') else open)(p,'rt',encoding='utf-8-sig',newline='') as st:
            records[p]=list(csv.DictReader(st))
    q=records[p]
    if not filters:return q
    return [r for r in q if all(r[k]==str(v) for k,v in filters.items())]
def one(rel,**kw):
    r=data(rel,**kw)
    assert len(r)==1,(rel,kw,len(r))
    return r[0]
def val(x,n=2,m=1,sign=False):
    if x is None or x=='':return '—'
    v=float(x)*m
    if abs(v)<.5*10**-n:v=0.
    return format(v,('+' if sign and v else '')+'.%df'%n).replace('-','−')
def pct(x,n=2):return val(x,n,100)
def pp(x,n=2):return val(x,n,100,True)
def count(x):return val(x,0)
def ci(r,k,m=100,n=2):
    return '［'+val(r[k+'_lo'],n,m)+'，'+val(r[k+'_hi'],n,m)+'］'
def formatter(cols):
    def f(row):
        def cell(c):
            if callable(c):return c(row)
            label,*flags=c.split('.')
            v=row[label]
            if not flags:return v if v else '—'
            a=flags[0][0];num=int(flags[0][1:] or 2)
            return {'p':pct,'v':val,'d':pp,'c':lambda x,n:count(x)}[a](v,num)
        return [cell(c) for c in cols]
    return f
def tab(headers,rows,columns=None):
    labels=headers.split() if isinstance(headers,str) else headers
    rows=list(rows);assert rows
    if columns:
        show=formatter(columns.split() if isinstance(columns,str) else columns)
        rows=[show(r) for r in rows]
    def line(seq):
        assert len(seq)==len(labels),(seq,labels)
        assert all(x is not None and '\n' not in str(x) and '|' not in str(x) for x in seq)
        return '| '+' | '.join(map(str,seq))+' |'
    return '\n'.join([line(labels),line(['---']*len(labels))]+[line(row) for row in rows])
def select(sheet,labels,field='tag',**kw):
    return [one(sheet,**{field:k},**kw) for k in labels.split()]
def register_tables():
    for m in sorted(Path('publication').glob('t_*.py')):
        importlib.import_module(m.stem)
def compile_book(target,sources=None,write=True):
    register_tables()
    target=Path(target)
    seq=sorted(DIR.glob('*.md')) if sources is None else list(map(Path,sources))
    assert seq
    md=[];labels={};pages=[];logs={};numbers=collections.Counter();page=1
    topics={};heading=''
    for file in seq:
        input_hash=digest(file)
        if md:
            md+=['','<!-- page -->',''];page+=1
        pages.append(dict(section=file.name,page=page))
        for line in file.read_text().strip().splitlines():
            if line=='<!-- page -->':page+=1
            if re.match(r'^#{1,3} ',line):heading=line.split(' ',1)[1]
            if line and not line.startswith('<!--'):
                if page not in topics:topics[page]=[]
                if heading and heading not in topics[page]:topics[page].append(heading)
            if not line.startswith('@'):
                assert '；' not in line and '：' not in line,(file,line)
                md.append(line);continue
            mode,key,args=line[1:].split(' ',2)
            assert key not in labels,key
            numbers[mode]+=1
            number='4-'+str(numbers[mode])
            labels[key]=number
            used.clear()
            pieces=[]
            if mode=='eq':
                pieces=[r'$$'+args+r'\tag{'+number+r'}$$']
                desc=args
            elif mode=='fig':
                scale,desc=args.split(' ',1)
                png=source(Path('figures',key+'.png'))
                if (Path('figures/sources')/(key+'.json')).is_file():
                    receipt=read(source(Path('figures/sources')/(key+'.json')))
                    for item,hash0 in receipt['inputs'].items():
                        assert digest(source(item))==hash0,(key,item)
                pieces=['<!-- scale '+scale+' -->','![图 '+number+'　'+desc+']('+os.path.relpath(png,target.parent)+')']
            elif mode in ['tab','list']:
                widths,desc=args.split(' ',1)
                pieces=['**表 '+number+'　'+desc+'**','']
                widths=widths.split(',')
                pieces+=['<!-- widths '+' '.join(widths)+' -->']
                if mode=='tab':
                    fn=tables[key]
                    source(Path(sys.modules[fn.__module__].__file__).relative_to(root))
                    block=fn()
                    assert len(widths)==block.splitlines()[0].count('|')-1,key
                    pieces.append(block)
                else:raise AssertionError(mode)
            else:raise AssertionError(mode)
            logs[key]=dict(type=mode,title=desc,no=number,page=page,heading=heading,source=str(file),source_digest=input_hash,
                           inputs={p:digest(p) for p in sorted(used)})
            md+=pieces
    def expand(m):return labels[m[1]]
    result=re.sub(r'\{\{(\w+)\}\}',expand,'\n'.join(md).strip()+'\n')
    for item in logs.values():
        item['title']=re.sub(r'\{\{(\w+)\}\}',expand,item['title'])
    assert sorted(topics)==list(range(1,page+1)),('empty pages',set(range(1,page+1))-set(topics))
    assert len(labels)==sum(numbers.values()) and all(x not in result for x in ('TODO','TBD','undefined'))
    if write:
        atomic(target,result.encode())
        dump(target.with_suffix('.sources.json'),dict(compiler=digest('publication/compose.py'),input_files={str(q):digest(q) for q in seq},
              document=digest(target),sections=pages,pages=page,headings=topics,numbers=numbers,items=logs))
        print('Markdown',target,'pages',page,'character count',len(result),dict(numbers),flush=True)
    return result
def draft(files=None):
    src=sorted(DIR.glob('*.md'))
    if files:src=[p for p in src if p.name[:2] in files]
    return compile_book(Path('review/print',TITLE+'.md'),src)
def output():
    return compile_book(Path('docs',TITLE+'.md'))

