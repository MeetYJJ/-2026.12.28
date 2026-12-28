    // Viewport u is a transverse velocity ratio for positive feed, and
    // normalized transverse displacement for a stationary look.
    int n=input["half"].asInt();if(n<1||n>80)throw std::runtime_error("grid");
    Evaluate eval(w,rq);
    Bank b(rq);
    Arm base=model.at(x.s);P0 p(base,model.cam,mem.grid,x.q,pars,rq.rng);
    auto law=input["H0"];
    double horizon=law["look"].asDouble(),feed=law["feed"].asDouble(),beta=law["beta"].asDouble();
    W goal=cap(-side(x.st.tip.p)/std::max(50.,model.goal+20-x.st.tip.p.y()),.88);
    auto test=[&](W u,double ds){
        JsonV data;
        b.actions.clear();
        auto old=b.count;int k=b.add(u,ds,"dense");
        if(k<0){
            for(int i=0;i<NREASON;i++)if(old[i]!=b.count[i])data["status"]=label(Reason(i));
            return data;
        }
        auto &v=b.actions[k];
        V lookAt=x.st.tip.p+up3(u,1.)*horizon;
        double clearance=mem.cloud.gapLine(x.st.tip.p,lookAt);
        double h0=feed*v.ds/model.step+std::min(20.,clearance)-beta*(u-prior).squaredNorm()-2*(u-goal).squaredNorm();
        Proposal z;z.q=v.x.q;
        auto score=p.score(z,v.x.st);data=score.json();
        data["H0"]=h0;data["ray"]=clearance;data["margin"]=v.clear;
        data["q"]=arr(z.q);
        // Freeze the candidate and both scores before looking at the world.
        auto real=eval.execute(v,false);
        for(auto &key:real.getMemberNames())data[key]=real[key];
        return data;
    };
    for(auto &b:input["anchors"])out["anchors"].append(test(readVec<2>(b["u"]),b["ds"].asDouble()));
    if(!input.get("only_anchors",false).asBool()){
        double d=std::min(model.step,model.feedCap-x.s);
        for(double ds:{d,d*.5,0.})for(int j=-n;j<=n;j++)for(int i=-n;i<=n;i++){
            auto item=test(W(double(i)/n,double(j)/n),ds);
            item["ix"]=i;item["iz"]=j;item["ds"]=ds;
            out["grid"].append(std::move(item));
        }
    }
    return out;
}
} // namespace bench

