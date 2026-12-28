#!/usr/bin/python3
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'corridor'))
from laws import *
Z='DPT01'
program='duet/choose'
tags=['R2','Ray','Dense','Line','Arc','Solo','Joint']
def campaigns():
    return {'curve_duet':dict(version='CUR01',generator='curve/generator',design=design(2500000-930000,200)),
            'curve_plain_duet':dict(version='F01',generator='bin/unfiltered',design=[dict(type='plain',start=2520000,size=400)])}
def settings():
    d=laws()['methods']
    d.pop('Cover')
    for k in tags[-2:]:d[k]=dict(d['R2'],rule=k.lower(),tolerance=-1.5)
    assert list(d)==tags
    return dict(methods=d,gates={k:'R2' for k in tags[1:]})
def stopping(rec):
    return len(rec['steps'])-1 if rec['summary']['status']=='stuck' else 100
def nested(v):
    x={k:stopping(v[k]) for k in tags}
    assert x['Ray']<=x['Dense'] and x['Ray']<=x['Line']<=x['Joint']<=x['Solo']<=x['Arc'],x
    return x

