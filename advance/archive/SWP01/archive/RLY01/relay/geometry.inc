// Built from JCT01 and XFR01 by assemble.py
namespace bench {
// The off-axis base shift is chosen by the scene generator from its own
// random field. The policies are not given its direction, value or center.
struct JointSurvey {
    W initial,bend;
    double start,width,sideWall,back;
    int nearEdges;
    double nearY,nearT,nearPhase;
    vector<Port> far;
    vector<int> which;
    explicit JointSurvey(Draw &d){
        sideWall=d.u(139.,163.);back=d.u(438.,480.);
        double alpha=d.u(0,2*pi);
        initial=d.u(9.,12.)*unit2(alpha);
        nearEdges=int(d.u(6,11));nearY=d.u(6.2,8.5);
        nearT=d.u(3.,5.);nearPhase=d.u(0,2*pi);
        bend=d.u(.245,.35)*unit2(d.u(0,2*pi));
        start=d.u(77.,104.);
        width=d.u(108.,142.);
    }
    W slope(double y)const{
        double t=sat((y-start)/width);
        return t*t*(3.-2.*t)*bend;
    }
    bool witness(const Model &m,vector<Node>&path,bool turn=true,bool off=true)const{
        path={m.node()};
        Q first=Q::Zero();
        if(off){
            double target=initial.norm()/.91;
            double a=.000001,b=.176;
            for(int j=0;j<60;j++){
                double z=.5*(a+b);
                double h=352.*std::pow(std::sin(.5*z),2)/z;
                if(h<target)a=z;else b=z;
            }
            first.segment<2>(0)=.5*(a+b)*W(-initial.x(),initial.y())/initial.norm();
            first.segment<2>(2)=-first.segment<2>(0);
        }
        for(double s=2.;s<355.;s+=22.){
            Q q=first;
            if(turn){
                for(int i=2;i<5;i++){
                    double y=s-470.+i*88.;
                    W v=slope(y+88.)-slope(y);
                    q[2*i]=-v.x();q[2*i+1]=v.y();
                }
            }
            Node p=m.node(q,s);
            if(m.edge(path.back(),p)!=OK)return false;
            path.push_back(p);
            if(p.st.tip.p.y()>=m.goal)return true;
        }
        return false;
    }
    void place(Draw &d,const Guide &g){
        for(int j=0;j<4;j++){
            double y=139.+46.*j+d.u(-4.,4.);
            W u=(g.at(y+12.)-g.at(y-12.))/24.;
            auto a=rz(-std::atan(u.x())+d.u(-.055,.055));
            auto b=rx(std::atan(u.y())+d.u(-.055,.055));
            M rot=a*b*ry(d.u(0.,2*pi));
            W center=g.at(y)+unit2(d.u(0.,2*pi))*d.u(.1,1.6);
            far.push_back({up3(center,y),rot,d.u(3.,6.5),int(d.u(7.,12.))});
        }
        which=d.order(3); // last aperture always present in a one-door case
        which.insert(which.begin(),3);
    }
    World scene(int entry,int n,int gap)const{
        World w;
        for(double k:{-1.,1.}){
            w.box(V(k*(sideWall+3),.5*back,0),V(3.,.5*back,sideWall+6.),M::Identity(),"wall");
            w.box(V(0,.5*back,k*(sideWall+3)),V(sideWall,.5*back,3.),M::Identity(),"wall");
        }
        w.box(V(0,back+3,0),V(sideWall+6.,3.,sideWall+6.),M::Identity(),"end");
        if(entry>0){
            Port q{up3(initial,nearY+.5*nearT),ry(nearPhase),nearT,nearEdges};
            q.add(w,entry);
        }else if(entry<0){
            w.box(V(0,nearY+.5*nearT,0),V(184.,.5*nearT,184.),M::Identity(),"closed");
        }
        for(int j=0;j<n;j++)far.at(which.at(j)).add(w,gap);
        return w;
    }
};
JsonV group(const Model &m,const JsonV &job){
    Draw rng(job["seed"].asUInt64());
    int mechanical=0,geometry=0;
    for(int turn=0;turn<300;turn++){
        JointSurvey s(rng);
        vector<Node> full,nearOnly;
        if(!s.witness(m,full)||!s.witness(m,nearOnly,false)){
            ++mechanical;continue;
        }
        s.place(rng,Guide{full});
        JsonV out=job;bool pass=true;
        auto add=[&](int gate,int n,int d,string type,int witness){
            if(!pass)return;
            World world=s.scene(gate,n,d);
            auto rec=world.json();
            rec["n"]=n;rec["width"]=d;rec["entrance"]=gate;rec["kind"]=type;
            rec["path"]=witness;
            if(witness>=0){
                const vector<Node> &p=(witness==0?full:nearOnly);
                JsonV check=certificate(m,world,p);
                if(!check["ok"].asBool()){pass=false;return;}
                rec["support"]=check;
            }
            out["scenes"].append(rec);
        };
        int width=(job["seed"].asUInt64()&1)?80:68;
        for(int near:{0,width})for(int n:{1,4})for(int far:{72,86})
            add(near,n,far,near?"joint":"far",0);
        if(!pass){++geometry;continue;}
        out["cert"]["attempts"]=turn+1;out["cert"]["mechanical"]=mechanical;
        out["cert"]["geometry"]=geometry;out["cert"]["ok"]=true;
        out["initial"]=arr(s.initial);out["direction"]=arr(s.bend);
        out["start"]=s.start;out["span"]=s.width;
        for(const auto* nodes:{&full,&nearOnly}){
            JsonV series;
            for(auto &x:*nodes)series.append(x.json());
            out["witnesses"].append(series);
        }
        return out;
    }
    throw std::runtime_error("joint study exhausted");
}
}
namespace bench {
struct Slit {
    V c;
    M r;
    double h,half;
    void add(World &w,double gap,bool bars,bool near=false) const{
        for(double sign:{-1.,1.}){
            if(bars){
                V a=c+sign*(gap*.5+h)*r.col(0);
                V u=half*r.col(2);
                w.rod(a-u,a+u,h,"rail");
            }else{
                string tag=near?"entry":"slot";
                w.box(c+sign*(165.+gap*.25)*r.col(0),V(165.-gap*.25,h*.5,330.),r,tag);
                w.box(c+sign*(165.+half*.5)*r.col(2),V(330.,h*.5,165.-half*.5),r,tag);
            }
        }
        JsonV ref;ref["center"]=arr(c);ref["x"]=arr(r.col(0));ref["axis"]=arr(r.col(1));
        ref["z"]=arr(r.col(2));ref["width"]=gap;ref["long"]=2*half;
        ref[bars?"radius":"thickness"]=h;
        if(near)w.meta["aperture"]=ref;else w.meta["distal"].append(ref);
    }
};
struct Survey {
    W m,v;
    double b,len,edge,depth;
    bool bars;
    Slit gate,far[5];
    explicit Survey(Draw &d,bool bars_):bars(bars_){
        edge=d.u(139.,163.);depth=d.u(438.,480.);
        auto a=d.u(0.,2*pi);m=d.u(8.,12.)*unit2(a);
        auto y=d.u(6.1,8.9),h=d.u(2.,4.);
        gate={up3(m,y+.5*h),ry(d.u(0,2*pi)),h,d.u(45.,62.)};
        a=d.u(0.,2*pi);v=d.u(.21,.29)*unit2(a);
        b=d.u(50.,78.);len=d.u(204.,244.);
    }
    W slope(double y)const{
        double t=std::sin(pi*sat((y-b)/len));
        return t*t*v;
    }
    bool plan(const Model &model,vector<Node> &path)const{
        path={model.node()};
        double lo=1.e-6,hi=.176;
        for(int k=0;k<60;k++){
            double a=.5*(lo+hi);
            if(352.*std::pow(std::sin(.5*a),2)/a<m.norm()/.91)lo=a;else hi=a;
        }
        Q q=Q::Zero();
        q.segment<2>(0)=.5*(lo+hi)*W(-m.x(),m.y())/m.norm();
        q.segment<2>(2)=-q.segment<2>(0);
        for(double s=2.;s<355.;s+=22.){
            for(int j=2;j<5;j++){
                double y=s-470.+j*88.;
                W a=slope(y+88.)-slope(y);
                q[2*j]=-a.x();q[2*j+1]=a.y();
            }
            auto p=model.node(q,s);
            if(model.edge(path.back(),p)!=OK)return false;
            path.push_back(p);
            if(p.st.tip.p.y()>=model.goal)return true;
        }
        return false;
    }
    void place(Draw &d,const Guide &g){
        double phi=d.u(0.,2*pi),sgn=d.sign(),twist=sgn*d.u(.58,1.84);
        for(int j=0;j<5;j++){
            double y=118.+41.*j+d.u(-4.,4.);
            W u=(g.at(y+16.)-g.at(y-16.))/32.;
            V x=up3(unit2(phi+twist*j+d.u(-.13,.13)));
            V n=up3(u,1.).normalized();
            x=(x-x.dot(n)*n).normalized();
            M r;r.col(0)=x;r.col(1)=n;r.col(2)=x.cross(n);
            V h=V(x.x(),0.,x.z()).normalized();
            V c=up3(g.at(y),y)+h*d.u(-1.3,1.3);
            far[j]={c,r,bars?d.u(4.,8.):d.u(3.,7.),bars?d.u(77.,114.):d.u(55.,74.)};
        }
    }
    World scene(int entry,int n,int gap)const{
        World w;
        for(double k:{-1.,1.}){
            w.box(V(k*(edge+3),.5*depth,0),V(3.,.5*depth,edge+6.),M::Identity(),"wall");
            w.box(V(0,.5*depth,k*(edge+3)),V(edge,.5*depth,3.),M::Identity(),"wall");
        }
        w.box(V(0,depth+3,0),V(edge+6.,3.,edge+6.),M::Identity(),"end");
        if(entry>0)gate.add(w,entry,false,true);
        if(entry<0){
            V c=up3(m-33.75*m.normalized(),gate.c.y());
            V h=V(0,.5*gate.h-.75,0);
            w.rod(c-h,c+h,.75,"pin");
        }
        constexpr int order[]={1,4,0,2,3};
        for(int j=0;j<n;j++)far[order[j]].add(w,gap,bars);
        return w;
    }
};
JsonV ten(const Model &m,const JsonV &job,bool bars){
    Draw rng(job["seed"].asUInt64());
    int mech=0,geom=0;
    for(int attempt=1;attempt<=300;attempt++){
        Survey a(rng,bars);
        vector<Node> path;
        if(!a.plan(m,path)){++mech;continue;}
        a.place(rng,Guide{path});
        JsonV group=job;bool pass=true;
        auto add=[&](int entry,int n,int width,string kind){
            if(!pass)return;
            auto w=a.scene(entry,n,width);
            auto q=certificate(m,w,path);
            if(!q["ok"].asBool()){pass=false;return;}
            JsonV z=w.json();z["n"]=n;z["width"]=width;z["entrance"]=entry;
            z["kind"]=kind;z["support"]=q;z["path"]=0;
            group["scenes"].append(z);
        };
        if(job["type"]=="slotpin"||job["type"]=="rodpin"){
            add(0,2,70,"far");add(-1,2,70,"pin");
        }else{
            int width=(job["seed"].asUInt64()&1)?78:66;
            for(int h:{0,width})for(int n:{2,5})for(int d:{70,82})
                add(h,n,d,h?"joint":"far");
        }
        if(!pass){++geom;continue;}
        JsonV track;
        for(auto &x:path)track.append(x.json());
        group["witnesses"].append(track);
        group["initial"]=arr(a.m);group["direction"]=arr(a.v);
        group["start"]=a.b;group["span"]=a.len;
        auto &q=group["cert"];q["attempts"]=attempt;q["mechanical"]=mech;q["geometry"]=geom;q["ok"]=true;
        return group;
    }
    throw std::runtime_error("XFR01 rejection limit");
}
}
