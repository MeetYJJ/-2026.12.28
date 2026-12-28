// Resolve an observed search limit without changing any executed action.
#include "gate.hpp"
#include "engine.hpp"
#include "io.hpp"
#include "wide.inc"
namespace diag {
using namespace bench;
using namespace snake::tube;
constexpr double target=28.5;
void require(bool ok,const char *reason){if(!ok)throw std::runtime_error(reason);}
struct Lower {
    double H,cc;
    V u;double inv;
    double lb;
    int queries=0,deepest=0,unresolved=0;
    double slack(double t)const{return cc*t*(H-t);}
    bool check(const V &z,double t,double a,double b,int k=0){
        queries++;deepest=std::max(deepest,k);
        double sample=std::max(a,std::min(t,b));
        double v2=(z-sample*u).squaredNorm();
        if(v2>(target+eps)*(target+eps)){
            lb=std::min(lb,std::sqrt(v2));return true;
        }
        double zmin=std::sqrt(v2);
        if(zmin+slack(sample)<target-eps)return false;
        double val=zmin+std::min(slack(a),slack(b));
        if(val>target+eps){lb=std::min(lb,val);return true;}
        if(k==38){unresolved++;return false;}
        double mid=(a+b)*.5;
        return check(z,t,a,mid,k+1)&&check(z,t,mid,b,k+1);
    }
    bool pass(const vector<V>&points,const W &v){
        u=up3(v,1.);inv=1/u.squaredNorm();lb=inf;
        for(auto &q:points){
            if(!check(q,u.dot(q)*inv,0,H))return false;
        }
        lb=std::min(lb,29.);
        return lb>target+eps;
    }
    explicit Lower(double h):H(h),cc(.5*curvatureEnvelope()){}
};
JsonV solve(const Model &m,const JsonV&j){
    auto world=World::parse(j["scene"]);
    vector<V> raw;vector<int> keep;Cloud c(m);V p;
    JsonV out;
    int frame=0;
    for(auto &o:j["prefix"]){
        Q q;for(int i=0;i<10;i++)q[i]=o["q"][i].asDouble();
        auto cur=m.node(q,o["feed"].asDouble());
        auto obs=world.sense(m.cam,cur.st);
        auto &cam=cur.st.cam;
        JsonV row(Json::arrayValue);
        for(size_t i=0;i<obs.size();i++){
            const double d=obs[i];
            if(d>0){
                V z=cam.p+d*(cam.R*m.cam.rays[i]);
                const auto n=c.points.size();c.add(z);
                if(n<c.points.size())keep.push_back(int(raw.size()));
                raw.push_back(z);
            }
            row.append(d);
        }
        require(int(c.points.size())==o["n"].asInt(),"wrong measurement pack");
        p=cur.st.tip.p;out["ranges"].append(row);frame++;
    }
    require(frame&&keep.size()==c.points.size(),"empty prefix");
    c.build();
    double H=std::min(80.,310.-p.y());
    out["origin"]=arr(p);out["H"]=H;out["all"]=int(raw.size());out["filtered"]=int(keep.size());
    for(int k:keep)out["index"].append(k);
    Tree line(c,p,H,0.,-1.5);
    require(line.prove(),"reference Line did not stop");
    line.report(out,"line",true,false);
    double C=curvatureEnvelope();
    Tree curved(c,p,H,C,-1.5);
    bool blocked=curved.prove();curved.report(out,"arc",blocked,false);
    Extended normal(c,p,H,C,-1.5);
    require(normal.prove()==blocked&&curved.reason==normal.reason&&curved.visited==normal.visited
        &&curved.leaves.size()==normal.leaves.size(),"inspector differs");
    if(blocked)return out;
    Extended wide(c,p,H,C,-1.5);
    wide.levels=14;wide.budget=8191;
    bool now=wide.prove();
    wide.report(out,"wide",now,true);
    vector<W> slopes;
    auto add=[&](W v){
        if(v.norm()>=slopeLimit-1.e-10)v*=((slopeLimit-1.e-10)/v.norm());
        slopes.push_back(v);
    };
    // Select candidate slopes from the *failed* cells, then a fixed
    // concentric grid. A passed lower bound suffices. Failure proves nothing.
    auto around=[&](const Extended &t){
        if(t.width<=0.)return;
        W v=t.last;
        add(v);
        double a=t.width;
        add(v-v.cwiseMax(-a).cwiseMin(a));
        for(double scale:{.99,2.,4.,8.,16.,32.})for(int i=-1;i<=1;i++)for(int k=-1;k<=1;k++)
            if(i||k)add(v+W(i,k)*a*scale);
    };
    around(wide);around(normal);
    add(W::Zero());
    for(int i=1;i<=9;i++)for(int j=0;j<64;j++)add(unit2(j*(2*pi/64))*(.94*i/9.));
    out["first"]=arr(normal.last);out["width"]=normal.width;
    out["wide_first"]=arr(wide.last);out["wide_width"]=wide.width;
    vector<V> old,newer;
    for(size_t i=0,k=0;i<raw.size();i++){
        bool kept=k<keep.size()&&keep[k]==int(i);if(kept)k++;
        V z=raw[i]-p;
        if(z.y()<-29.||z.y()>H+29.||side(z).norm()>.94*H+29.)continue;
        (kept?old:newer).push_back(z);
    }
    require(!old.empty(),"missing blocking cloud");
    Lower chk(H);int tried=0;
    for(auto &v:slopes){
        tried++;
        require(v.norm()<=slopeLimit,"slope outside disk");
        if(!chk.pass(old,v))continue;
        double lb=chk.lb;
        if(!out.isMember("kept_v")){
            out["kept_v"]=arr(v);
            out["kept_low"]=lb;
        }
        if(!chk.pass(newer,v))continue;
        out["raw_v"]=arr(v);out["raw_low"]=std::min(lb,chk.lb);
        break;
    }
    require(!(now&&out.isMember("kept_v")),"contradiction");
    out["tried"]=tried;out["unclear"]=chk.unresolved;out["checks"]=chk.queries;
    out["level"]=chk.deepest;
    return out;
}
}
int main(){
    using namespace diag;
    auto cfg=jsonFile("config/arm.json");
    Model model(cfg);
    return streamio::run([&](const JsonV &j){return solve(model,j);});
}

