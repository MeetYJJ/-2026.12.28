// Near aperture and distal turn ensemble. No simulation policy is imported.
#define main cur01_driver
#include "../archive/CUR01/curve/generator.cpp"
#undef main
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
        for(int near:{68,80})for(int n:{1,4})for(int far:{72,86})add(near,n,far,"joint",0);
        add(68,0,0,"near",1);
        add(0,4,72,"far",0);
        add(0,0,0,"open",1);
        add(-1,0,0,"closed",-1);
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
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV&v){
        if(v["type"].asString()!="elbow")throw std::runtime_error("unknown class");
        return group(m,v);
    });
}

