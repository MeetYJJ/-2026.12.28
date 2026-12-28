#!/usr/bin/python3
"""Rebuild the exact candidates generated before each logged time limit.
Only the maximum attempt counter is supplied to the replay engine.
"""
from pathlib import Path
here=Path(__file__).resolve().parent
src=(here.parent/'inverse/poses.cpp').read_text()
def swap(a,b):
    global src
    assert src.count(a)==1,a
    src=src.replace(a,b)
swap('    double scale=100;', '''    double scale=100;
    std::array<int,3> prefix{};
    int top=0;''')
swap('if(elapsed<=times[k])anytime[k]=x;', 'if(x.trials==prefix[k])anytime[k]=x;')
swap('int cap=timed?LIMIT:ATTEMPTS;', 'int cap=timed?top:ATTEMPTS;')
swap('            if(timed&&ms(t)>=times.back())break;', '')
swap('        kind=policy["method"].asString();','''        kind=policy["method"].asString();
        for(int k=0;k<3;k++)prefix[k]=policy["completed"][k].asInt();
        top=prefix[2];
        if(!timed||top>LIMIT||top<0)throw std::runtime_error("invalid attempt count");''')
a=src.index('        if(timed){',src.index('    JsonV record'))
b=src.index('        out["plan"]',a)
src=src[:a]+'''        if(timed){
            int how=run.anytime.back().legal;
            for(int i=0;i<how;i++){
                auto &p=b.actions.at(i);
                bool selected=false;
                for(auto &v:run.anytime)if(v.chosen==i)selected=true;
                auto z=execute(p,selected||!p.via.empty());
                JsonV item;
                item["order"]=p.order;item["score"]=p.score;item["ds"]=p.ds;item["q"]=arr(p.x.q);
                item["cam"]=p.x.st.cam.json();item["status"]=z["status"];item["gain"]=z["gain"];
                item["visible"]=z["visible"];item["new"]=z["new"];item["dy"]=z["dy"];
                item["valid"]=z["valid"];item["risk"]=z["risk"];item["path"]=z["path"];
                out["candidates"].append(item);
            }
            for(int k=0;k<3;k++){
                auto v=run.anytime[k].json();v.removeMember("finished_ms");out["milestones"].append(v);
            }
            return out;
        }
''' +src[b:]
(here/'count.cpp').write_text(src)

