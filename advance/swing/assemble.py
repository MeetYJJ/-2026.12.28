#!/usr/bin/python3
"""Reuse archived geometry. Insert a single optional post-connector hook."""
from pathlib import Path
base=Path(__file__).resolve().parent
out=base/'edition'
out.mkdir(exist_ok=True)
for path in sorted((base/'../transit/edition').glob('*.hpp')):
    text=path.read_text()
    if path.name=='bank.hpp':
        p='    bool useDeadline=false;'
        q='        if(!geometric(p))return false;'
        assert text.count(p)==text.count(q)==1
        text=text.replace(p,'    std::function<bool(Candidate&)> guard;\n'+p).replace(q,q+'\n        if(guard&&!guard(p))return false;')
    (out/path.name).write_text(text)
d=(base/'../archive/CLR01/area/generator.cpp').read_text()
(base/'cut.inc').write_text(d[d.index('namespace bench {'):d.index('int main()')])

