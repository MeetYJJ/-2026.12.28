// Post-hoc only. Neither the bank of paths nor the geometry is available in
// any selector. Necessary conditions apply only to final, 5 x 88 mm states.
#include "scenes.hpp"
#include "io.hpp"
using namespace bench;
namespace {
struct Sheet {
    const World &w;
    double a,r=30,p=0,q=0,t=0,scale=0,slack=inf;
    int planes=0,leaves=0,maxlevel=0;
    long long visited=0;
    double gap(double x,double z){
        auto pos=V(x,t+p*x+q*z,z);
        double d=inf;
        for(auto &s:w.geom){
            if(s.radius>0){
                V v=s.h-s.c;
                d=std::min(d,((pos-s.c)-v*sat(v.dot(pos-s.c)/std::max(1.e-20,v.squaredNorm()))).norm()-s.radius);
            }else{
                V v=s.r.transpose()*(pos-s.c);
                d=std::min(d,(v.cwiseAbs()-s.h).cwiseMax(0.).norm());
            }
        }
        return d-r;
    }
    bool all(double x,double z,double h,int level){
        visited++;
        double m=gap(x,z);
        if(m+scale*h<-1.e-7){
            slack=std::min(slack,-m-scale*h);leaves++;maxlevel=std::max(maxlevel,level);return true;
        }
        if(m>=0||level==10)return false;
        for(int i:{-1,1})for(int j:{-1,1})
            if(!all(x+.5*i*h,z+.5*j*h,h*.5,level+1))return false;
        return true;
    }
    bool plane(double y,double b,double c){
        double u=std::abs(b)+std::abs(c);
        if(y-u*a<5+1e-8||y+u*a>310-1e-8)return false;
        planes++;t=y;p=b;q=c;scale=std::sqrt(2+u*u);
        // A free sample only rules out the proposed certificate, never
        // certifies the existence of an executable path.
        if(gap(0,0)>=0)return false;
        for(int i:{-1,1})for(int j:{-1,1})if(gap(.95*i*a,.95*j*a)>=0)return false;
        leaves=maxlevel=0;slack=inf;
        return all(0,0,a,0);
    }
    JsonV run(){
        bool blocked=false;
        for(int t=6;t<310&&!blocked;t++)blocked=plane(t,0,0);
        for(int b=-4;b<=4&&!blocked;b++)for(int c=-4;c<=4&&!blocked;c++){
            if(b==0&&c==0)continue;
            for(int t=6;t<310&&!blocked;t+=2)blocked=plane(t,.2*b,.2*c);
        }
        JsonV v;
        v["planes"]=planes;v["tests"]=Json::Int64(visited);v["blocked"]=blocked;
        if(blocked){
            v["leaves"]=leaves;v["maxlevel"]=maxlevel;v["margin"]=slack;
            v["t"]=t;v["b"]=p;v["c"]=q;
        }
        return v;
    }
};
struct Motion {
    int id;
    vector<Node> pose;
    // Quick rejection on some points. Passing this test alone never suffices.
    bool shortlist(const World &w)const{
        for(int j=int(pose.size())-1;j>=1;j-=2){
            V p=pose[j].st.tip.p;
            for(auto &o:w.geom){
                if(o.radius>0){
                    V v=o.h-o.c;
                    if(((p-o.c)-v*sat(v.dot(p-o.c)/std::max(1.e-20,v.squaredNorm()))).squaredNorm()<
                       (o.radius+30)*(o.radius+30))return false;
                }else{
                    V point=o.r.transpose()*(p-o.c);
                    if((point.cwiseAbs()-o.h).cwiseMax(0.).squaredNorm()<900)return false;
                }
            }
        }
        return w.gap(pose.back()).d>.05;
    }
};
struct Library {
    vector<Motion> bank;
    void create(const Model &m){
        if(!bank.empty())return;
        Source rng(179507135);
        for(int i=0;i<=16384;i++){
            Route f(rng);
            if(i<1){for(auto &z:f.v)z.setZero();}
            else {
                double a=rng.u(-pi,pi);
                f.v[0]=rng.u(.025,.48)*unit2(a);
                if(i%4==0){
                    f.v[1]=rng.u(-.25,.36)*unit2(a);
                    f.v[2]=rng.u(-.27,.15)*unit2(a);
                }else{
                    double m1=rng.u(.015,.44),sign=rng.sign(),ang=rng.u(.22,pi);f.v[1]=m1*unit2(a+sign*ang);
                    double m2=rng.u(.015,.48);f.v[2]=m2*unit2(rng.u(-pi,pi));
                }
                f.k[0]=rng.u(50,175);f.k[1]=rng.u(std::max(f.k[0]+40.,167.),294.);
                f.h[0]=rng.u(20,51);f.h[1]=rng.u(21,61);
            }
            vector<Node> v;
            if(trace(m,f,v))bank.push_back({i,std::move(v)});
        }
    }
    JsonV find(const Model &m,const World &w){
        create(m);
        int attempts=0,checks=0;JsonV v;
        v["available"]=int(bank.size());v["id"]=-1;
        for(auto &f:bank){
            attempts++;
            if(!f.shortlist(w))continue;
            checks++;
            auto d=verify(m,w,f.pose,.05);
            if(!d.ok)continue;
            if(f.pose.size()>18||d.low<.05-1e-8)throw std::runtime_error("invalid template");
            v["id"]=f.id;v["cert"]=d.json();v["trajectory"]=trajectory(f.pose);
            break;
        }
        v["attempts"]=attempts;v["checks"]=checks;
        return v;
    }
};
}
int main(){
    Model m(jsonFile("config/arm.json"));Library lib;
    if(m.arm.L!=88||m.arm.r!=30||m.goal!=310||m.step!=22||m.feedCap!=394)
        throw std::runtime_error("certificate is model-specific");
    return streamio::run([&](const JsonV &j){
        World w=World::parse(j["scene"]);
        double a=.5*j["width"].asDouble()-30;
        if(!(a>0&&a<=111))throw std::runtime_error("width");
        JsonV output;
        output["sheet"]=Sheet{w,a}.run();
        if(!output["sheet"]["blocked"].asBool()&&j["extra"].asBool())
            output["template"]=lib.find(m,w);
        return output;
    });
}
