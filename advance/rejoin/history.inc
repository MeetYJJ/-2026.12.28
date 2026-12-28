// Included inside the namespace bench, before the resumed loop.
// Prefix contains only the executed poses and ds for transitions before the meeting.
struct History {
    Node node;
    Memory mem;
    Track track;
    W prior=W::Zero();
    History(const Model &m,const JsonV &sensor,const World &w,const JsonV &prefix,int n):
        node(m.node()),mem(m,sensor),track{{node.st.tip.p}}{
        if(int(prefix.size())!=n+1||n<2)throw std::runtime_error("prefix length");
        mem.grid.init(node.st,"optimistic");
        for(int i=0;i<=n;i++){
            auto &s=prefix[i];
            Q q=readVec<10>(s["q"]);
            double feed=s["feed"].asDouble();
            if(!i && (q.squaredNorm()!=0 || feed!=0))throw std::runtime_error("different start");
            if(i){
                auto &d=prefix[i-1]["ds"];
                if(!d.isNumeric()||std::abs(node.s+d.asDouble()-feed)>1.e-8)
                    throw std::runtime_error("incorrect transition");
                node=m.node(q,feed);
                if(d.asDouble()>1e-6){
                    auto &prev=track.path.back();double dy=node.st.tip.p.y()-prev.y();
                    if(dy>1.)prior=cap((side(node.st.tip.p)-side(prev))/dy,.95);
                    track.put(node.st.tip.p);
                }
            }
            if(i<n)mem.update(m,node,w.sense(m.cam,node.st));
        }
    }
    JsonV describe()const{
        JsonV j;
        j["seen"]=mem.roi;j["points"]=int(mem.cloud.points.size());j["prior"]=arr(prior);
        j["visited"]=int(mem.visited.size());
        for(auto &p:track.path)j["track"].append(arr(p));
        j["physical"]=node.json();return j;
    }
};
