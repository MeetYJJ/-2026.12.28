    template<class P> void transfer(P &old,Bank &v)const{
        auto &a=v.r.a;auto &m=v.r.m;
        old.prepare();
        v.extra["frontier"]=int(old.front.cells.size());
        v.extra["refs"]=int(old.refs.size());
        if(v.details)for(auto &ref:old.refs)v.extra["pool"].append(ref.json());
        if(!old.ready()){v.error="no_reference";return;}
        int n=int(par("draws",72));
        double ds=std::min(m.step,m.feedCap-a.s);
        for(int i=0;i<n;i++){
            Proposal x=old.generate(i);
            if(!x.solved){v.attempts++;v.reject(NO_VALUE);continue;}
            if(name=="P3F"||name=="P0F"){
                State target=m.node(x.q,a.s).st;
                double maxRate=par("rate",.78),mix=par("optical",0);
                W u=cap(side(target.tip.p-a.st.tip.p)/m.step,maxRate);
                u=cap((1-mix)*u+mix*slope(target.cam.front()),maxRate);
                for(double step:{ds,ds*.5}){
                    int j=v.add(u,step,"projected");
                    if(j<0)continue;
                    auto &p=v.actions[j];Proposal move=x;move.q=p.x.q;
                    auto t=old.score(move,p.x.st);p.ref=x.ref;
                    p.score=t.S+par("feed",1.)*p.ds/m.step;
                    if(v.details)p.terms=t.json();
                }
                continue;
            }
            // The original generator is unchanged. At execution pair its
            // configuration with a carriage feed; recompute actual pose
            // and the three gains in the world coordinate system.
            int k=v.direct(x.q,ds,"legacy",x.ref);
            if(k>=0){
                auto &p=v.actions[k];
                auto t=old.score(x,p.x.st);
                p.score=t.S;if(v.details)p.terms=t.json();
            }
        }
    }
    void total(Bank &v)const{
        auto &r=v.r;auto &m=r.m;auto &a=r.a;
        auto &mem=r.mem;
        W goal=cap(-side(a.st.tip.p)/std::max(50.,m.goal+20-a.st.tip.p.y()),.88);
        W target=goal;
        Image im(m.cam,a,mem.z);
        Aim aim;
        if(name=="Deep")aim=im.component(par("quantile",.95));
        if(name=="Q8")aim=im.component(par("quantile",.4));
        if(name=="Contour"||name=="VisualWork")aim=im.nearest(par("edge",.06),par("area",.025));
        if(aim.valid){
            double smooth=par("smooth",.12);
            target=(1-smooth)*par("gain",1)*aim.velocity+smooth*r.prior;
        }
        if(name=="Straight")target.setZero();
        target=cap(target,.86);
        if(v.details||aim.valid)v.extra["aim"]=aim.json();
        v.extra["target"]=arr(target);
        v.sample({target},int(par("angles",12)));
        if(name=="Work"||name=="VisualWork"){
            V goalPoint=V(0,m.goal+30,0);
            V f=V::UnitY();
            if(name=="VisualWork"&&aim.valid){
                f=up3(target,1).normalized();
                goalPoint=a.st.tip.p+up3(target,1)*par("range",72);
            }
            PccWork apf(a,mem.cloud,goalPoint,look(f),par("rho",67),par("ratio",8000));
            v.extra["active"]=apf.active;
            for(auto &p:v.actions)p.score=apf(a,p.x);
            return;
        }
        throw std::runtime_error("expected a point work method");
    }
