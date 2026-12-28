#!/usr/bin/python3
"""Keep full memory for mechanics, endpoints and path queries; change beam queries only."""
from pathlib import Path
p=Path(__file__).resolve().parent;old=p.parent/'archive/TRN01/transit'
dest=p/'edition';dest.mkdir(exist_ok=True)
def save(k,s):(dest/k).write_text(s)
for f in (old/'edition').glob('*.hpp'):
    if f.name not in ('bounds.hpp','engine.hpp','observed.hpp'):save(f.name,f.read_text())
def once(s,src,new):
    assert s.count(src)==1,src
    return s.replace(src,new)
a=(old/'edition/bounds.hpp').read_text()
a=once(a,'auto &c=r.mem.cloud;', 'auto &c=r.mem.steering;')
a=once(a,'arr(r.mem.cloud.points[id])','arr(r.mem.steering.points[id])')
save('bounds.hpp',a)
a=(p.parent/'archive/CUR03/look/dual.hpp').read_text()
assert a.count('r.mem.cloud.gapLine')==3
a=a.replace('r.mem.cloud.gapLine','r.mem.steering.gapLine')
a=once(a,'arr(r.mem.cloud.points[id])','arr(r.mem.steering.points[id])')
# The pre-existing exhaustive Dual branch also admits R2 by assigning
# a zero weight to the second scale. Used only in debug/replay.
a=once(a,'if(name!="Dual")return Optical::decide(v);',
    'if(name!="Dual" && !(name=="R2" && law.get("brute",false).asBool()))return Optical::decide(v);')
save('dual.hpp',a)
a=(old/'edition/engine.hpp').read_text()
a=once(a,'mem.cloud.retain=pi.law', '''const JsonV &law=pi.law;
    if(law["scans"].asInt()!=8||law["method"].asString()!="Transit"||!law["thin"].asBool()
        ||!law["views"].isBool()||!law["insert"].isBool()||law["reserve"].asBool())
        throw std::runtime_error("MRY01 profiles only");
    mem.views=law["views"].asBool();
    mem.insert=law["insert"].asBool();
    mem.cloud.retain=pi.law''')
a=once(a,'row["points"]=int(mem.cloud.points.size());','''row["points"]=int(mem.cloud.points.size());
        row["scoring"]=int(mem.steering.points.size());row["kept"]=mem.keep(tick);
        if(full&&tick==14)for(auto &p:mem.steering.points)row["rank_cloud"].append(arr(p));''')
save('engine.hpp',a)
a=(old/'edition/observed.hpp').read_text()
a=once(a,'Cloud cloud;','''Cloud cloud;
    Cloud steering;
    bool views=true,insert=true;
    bool keep(int j)const{return j==0||j>=14||(j<=8?views:insert);}''')
a=once(a,'dda(grid.g),cloud(m){}','dda(grid.g),cloud(m),steering(m){}')
a=once(a,'visited.push_back(x.st.cam);','''if(keep(int(visited.size())))steering.fuse(m.cam,x.st.cam,z);
        visited.push_back(x.st.cam);''')
save('observed.hpp',a)

