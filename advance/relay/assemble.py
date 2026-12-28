#!/usr/bin/python3
"""Share the exact archived scene constructors. Change the factorial cells only."""
from pathlib import Path
base=Path(__file__).resolve().parent
def constructors(k):
    a=(base.parent/('archive/'+k+'/generator.cpp')).read_text()
    return a[a.index('namespace bench {'):a.index('\nint main()')]
a=constructors('JCT01/junction')
b=constructors('XFR01/external')
x=a.index('        for(int near:')
y=a.index('        if(!pass)',x)
a=a[:x]+'''        int width=(job["seed"].asUInt64()&1)?80:68;
        for(int near:{0,width})for(int n:{1,4})for(int far:{72,86})
            add(near,n,far,near?"joint":"far",0);
'''+a[y:]
x=b.index('        for(int h:{66,78})')
y=b.index('        if(!pass)',x)
b=b[:x]+'''        if(job["type"]=="slotpin"||job["type"]=="rodpin"){
            add(0,2,70,"far");add(-1,2,70,"pin");
        }else{
            int width=(job["seed"].asUInt64()&1)?78:66;
            for(int h:{0,width})for(int n:{2,5})for(int d:{70,82})
                add(h,n,d,h?"joint":"far");
        }
'''+b[y:]
assert 'witnesses' in a and 'witnesses' in b
(base/'geometry.inc').write_text('// Built from JCT01 and XFR01 by assemble.py\n'+a+'\n'+b+'\n')

