#!/usr/bin/python3
from pathlib import Path
here=Path(__file__).resolve().parent
src=here.parent/'archive/F01/src'
v=(src/'engine.hpp').read_text()
assert v.count('const World &world')==1
w=v.replace('#include "world.hpp"','#include "aperture.hpp"').replace('const World &world','const Chamber &world')
head='    bool maskNext=false;'
body='        if(current.st.tip.p.y()>=m.goal)status="success";'
assert w.count(head)==w.count(body)==1
w=w.replace(head,head+"""
    // Additional read-only counters for this fixed geometry only.
    vector<int> back;
    for(int k:mem.grid.roiKeys)if(mem.grid.g.center(k).y()-.5*mem.grid.g.h>268.67)back.push_back(k);
""").replace(body,"""
        int nBack=0,nRay=0;
        for(int k:back)nBack+=mem.grid.label[k]!=0;
        for(size_t i=0;i<mem.z.size();i++)if(mem.z[i]>0){
            auto &cam=current.st.cam;
            nRay+=cam.p.y()+mem.z[i]*(cam.R*m.cam.rays[i]).y()>268.67+1.e-7;
        }
        row["behind"]["rays"]=nRay;
        row["behind"]["cells"]=nBack;
        row["behind"]["total"]=int(back.size());
"""+body)
(here/'engine.hpp').write_text(w)
u=(src/'sim.cpp').read_text()
assert u.count('auto world=World::parse(j["scene"]);')==1
(here/'sim.cpp').write_text(u.replace('auto world=World::parse(j["scene"]);','Chamber world(j["scene"]);'))

