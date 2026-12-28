// Offline replay only. Does not load policies, choose a move, or update a benchmark.
#include "world.hpp"
#include "observed.hpp"
#include "io.hpp"
using namespace bench;
static void require(bool b,const char *w){if(!b)throw std::runtime_error(w);}
double point2(const Arc &s,const V &x){
    // Arc in its orthonormal tangent-normal frame, theta in [0,25deg].
    V h=x-s.origin;
    if(s.theta<1.e-10){
        double t=sat(h.dot(s.u)/s.length);
        return (s.at(t)-x).squaredNorm();
    }
    double k=std::atan2(h.dot(s.u)*s.theta,s.length-h.dot(s.n)*s.theta);
    if(k>0.&&k<s.theta)return (x-s.at(k/s.theta)).squaredNorm();
    return std::min(h.squaredNorm(),(x-s.at(1.)).squaredNorm());
}
double body(const Node &x,const V&p){
    double best=inf;
    for(int j=4;j>=0;j--){
        const auto &s=x.arc[j];
        double r2=(s.origin-p).squaredNorm();
        if(r2>2*(best+s.length*s.length))continue;
        best=std::min(best,point2(s,p));
    }
    return std::sqrt(best)-30.;
}
int main(){
    auto c=jsonFile("config/arm.json");Model m(c);
    require(std::abs(c["sensor"]["tan_x"].asDouble()-1.1)<1.e-12&&std::abs(c["sensor"]["tan_z"].asDouble()-.825)<1.e-12,"intrinsics");
    auto node=[&](const JsonV &j){
        auto x=m.node(readVec<10>(j["q"]),j["feed"].asDouble());
        if(j.isMember("tip")){
            require((x.st.tip.p-readVec<3>(j["tip"])).norm()<1e-7,"tip");
            require((x.st.cam.p-readVec<3>(j["cam"]["p"])).norm()<1e-7,"camera");
            require((x.st.cam.front()-readVec<3>(j["cam"]["f"])).norm()<1e-9,"axis");
            require((x.st.cam.R.col(2)-readVec<3>(j["cam"]["up"])).norm()<1e-9,"camera up");
        }
        return x;
    };
    return streamio::run([&](const JsonV &req){
        JsonV out;
        if(req.isMember("distances")){
            for(auto &z:req["distances"]){
                auto x=node(z);
                JsonV a(Json::arrayValue);
                for(auto &p:z["points"])a.append(body(x,readVec<3>(p)));
                out["distances"].append(a);
            }
            return out;
        }
        auto scene=World::parse(req);
        auto &steps=req["steps"];int n=steps.size();
        auto &move=steps[n-1]["execution"];
        auto &last=move[int(move.size())-1];
        int obj=last["obj"].asInt();
        const auto &target=scene.geom.at(obj);
        auto stop=node(last["stop"]),end=node(last["command"]);
        V foot=readVec<3>(req["surface"]);
        double margin=steps[n-1]["plan"]["margin"].asDouble();
        Cloud map(m);
        double best=1.e5,safe=1.e5,visible=1.e5,d0=1.e5,d1=1.e5,ret=1.e5,final=1.e5;
        int points=0,inside=0,positive=0,seen=0,ever=0,ever0=0,tick=-1,age=-1;
        JsonV closest;
        for(int j=0;j<n;j++){
            auto &z=steps[j];Node x=node(z["state"]);
            require(!z["masked"].asBool(),"masked");
            auto &cam=x.st.cam;
            vector<double> depth=scene.sense(m.cam,x.st);
            int count=0,cnt=0,bound=0;
            V ray=foot-cam.p,p=cam.R.transpose()*ray;
            bool fov=p.y()>0&&std::abs(p.x())<=1.1*p.y()&&std::abs(p.z())<=.825*p.y()&&p.norm()<=600;
            double block=inf;
            if(fov){
                V d=ray.normalized();
                for(auto &g:scene.geom)block=std::min(block,g.ray(cam.p,d));
                for(int k=0;k<4;k++){
                    auto &b=x.st.body[k];
                    if(segment2(cam.p,foot,b.a,b.b)<b.r*b.r)block=0;
                }
            }
            bool clear=fov&&block>=ray.norm()-.001;
            ever+=int(clear);ever0+=int(fov);
            double near=1.e5,local=1.e5,nearest=1.e5;
            for(int k=0;k<int(depth.size());k++){
                double d=depth[k];if(d<=0)continue;
                V u=cam.R*m.cam.rays[k];
                V q=cam.p+d*u;
                ++count;points++;
                auto v=map.points.size();map.add(q);
                bool kept=map.points.size()!=v;
                double delta=body(end,q);
                double g=body(stop,q);
                double e=(foot-q).norm();
                if(delta<best){
                    best=delta;tick=j;
                    closest["p"]=arr(q);closest["kept"]=kept;
                    closest["pixel"]=k;closest["tick"]=j;
                    closest["range"]=d;
                }
                local=std::min(local,delta);
                safe=std::min(safe,g);
                if(delta<=margin)inside++,bound++;
                if(delta<=0)positive++;
                d0=std::min(d0,e);
                if(kept){ret=std::min(ret,delta);final=std::min(final,g);}
                if(std::abs(target.ray(cam.p,u)-d)<1.e-6){
                    seen++;cnt++;d1=std::min(e,d1);
                    visible=std::min(visible,delta);
                    nearest=std::min(nearest,e);
                    near=std::min(near,delta);
                }
            }
            require(count==z["observation"]["valid"].asInt(),"raw count");
            require(int(map.points.size())==z["points"].asInt(),"point count");
            JsonV r;
            r["frame"]=j;r["seen"]=cnt;r["eligible"]=bound;r["n"]=count;r["local"]=local;r["feed"]=x.s;
            r["in_cone"]=int(fov);r["unoccluded"]=int(clear);
            if(cnt){r["local_hit"]=near;r["foot_mm"]=nearest;age=n-1-j;}
            out["history"].append(r);
        }
        require(best<=ret+1e-9&&safe<=final+1e-9,"subset");
        require(points&&ret>margin-1e-7,"original endpoint rejected");
        map.build();
        auto coarse=map.gap(end);
        require(coarse.d>margin-1.e-8&&coarse.d<=ret+1.e-7,"online clearance");
        out["end_raw"]=best;out["end_kept"]=ret;out["end_lower"]=coarse.d;
        out["stop_raw"]=safe;out["stop_kept"]=final;
        out["raw_n"]=points;out["inside"]=inside;out["through"]=positive;
        out["hit_returns"]=seen;out["cone"]=ever0;out["sight"]=ever;
        out["foot_gap"]=d0;out["closest_frame"]=tick;out["age"]=age;
        if(seen){out["end_hit"]=visible;out["hit_gap"]=d1;}
        out["closest"]=closest;
        return out;
    });
}

