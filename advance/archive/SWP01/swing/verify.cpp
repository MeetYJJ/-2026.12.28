// Offline optical and path sampling. Built without the new steering code,
// witness envelopes or optional connector. Uses the archived ray integrator.
#include "../relay/mixed.hpp"
#include "io.hpp"
#include "world.hpp"
#include <stdexcept>
int main(){
    using namespace bench;
    auto config=jsonFile("config/arm.json");
    Model m(config);
    auto demand=[](bool cond,const char *msg){if(!cond)throw std::runtime_error(msg);};
    constexpr int n=144;
    std::array<W,2*n+1> normals;
    for(int j=0;j<=2*n;j++)normals[j]=unit2(j*pi/n);
    return streamio::run([&](const JsonV&job){
        auto world=World::parse(job["scene"]);
        aperture::Sections<30> slices;
        Memory memory(m,config["sensor"]);
        Track trail{{m.node().st.tip.p}};
        vector<V> eyes;
        vector<vector<V>> dirs;
        vector<vector<double>> ranges;
        int k=0,best=0,witnesses=0,sample=0,edges=0,valid=0,seen=0;
        double low=inf,worst=0.;
        JsonV checks;
        for(auto &qs:job["poses"]){
            Node p=m.node(readVec<10>(qs),0.);
            V eye=p.st.cam.p;
            memory.z=world.sense(m.cam,p.st);
            Request r{m,p,memory,trail,W::Zero(),k,0};
            slices.add(r);
            eyes.push_back(eye);dirs.emplace_back();
            ranges.push_back(memory.z);
            int near=0;
            for(int j=0;j<int(memory.z.size());j++){
                V u=p.st.cam.R*m.cam.rays[j];
                dirs.back().push_back(u);
                const double d=memory.z[j];
                if(d>0.){
                    V point=eye+u*d;
                    near+=point.y()<=36.&&point.y()>0.&&std::hypot(point.x(),point.z())<50.;
                }
            }
            best+=near;
            double fan=inf,center=inf;
            for(int a=0;a<30;a++)for(int b=0;b<n;b++){
                auto q=slices.lower[a][b];
                fan=std::min(fan,q-30.*std::hypot(1.,.16)-2.62-.16*(a+7));
                center=std::min(center,q-32.62);
            }
            JsonV row;row["near"]=near;row["fan"]=fan;row["center"]=center;
            checks["steps"].append(row);++k;
        }
        int count=int(m.cam.rays.size());
        for(int a=0;a<30;a++)for(int b=0;b<n;b++){
            int id=slices.src[a][b];
            if(id<0){demand(slices.lower[a][b]==-1.e6,"absent");continue;}
            auto &e=eyes.at(id/count);
            auto &d=dirs.at(id/count).at(id%count);
            double z=ranges.at(id/count).at(id%count);
            demand(z>0.&&d.y()>0.&&e.y()+z*d.y()>=7.+a+1.e-7-1.e-10,"depth");
            double spare=inf;
            for(double y:{a+6.,a+7.}){
                W hit=side(e+d*((y-e.y())/d.y()));
                for(int j=0;j<=2;j+=2)spare=std::min(spare,hit.dot(normals[2*b+j]));
            }
            worst=std::max(worst,std::abs(spare-slices.lower[a][b]));
            ++witnesses;
        }
        demand(worst<1.e-8,"invalid ray");
        auto h=slices.row();
        auto node=[&](const JsonV &state){return m.node(readVec<10>(state["q"]),state["feed"].asDouble());};
        // Command includes bridges, as recorded before any hidden monitor
        // interruption. Probe all links every 1/6 edge and 1/10 link.
        for(const auto &path:job["paths"]){
            auto a=node(path[0]);
            ++seen;
            for(int k=1;k<int(path.size());k++){
                auto b=node(path[k]);
                ++edges;
                for(int ti=0;ti<=6;ti++){
                    Node p=m.interp(a,b,ti/6.);
                    for(const auto &arc:p.arc)for(int x=0;x<=10;x++){
                        V v=arc.at(x/10.);
                        ++sample;
                        double dy=std::max(0.,std::abs(v.y()-21.)-15.);
                        if(dy>30.)continue;
                        ++valid;
                        double rad=std::sqrt((30.-dy)*(30.+dy));
                        W w=side(v);
                        double last=normals[0].dot(w);
                        for(int j=0;j<144;j++){
                            double mid=normals[2*j+1].dot(w),next=normals[2*j+2].dot(w);
                            low=std::min(low,h[j]-rad-std::max({last,mid,next}));
                            last=next;
                        }
                    }
                }
                a=b;
            }
        }
        demand(low>0.,"swept support violation");
        checks["paths"]=seen;checks["edges"]=edges;checks["centers"]=sample;
        checks["valid"]=valid;checks["near"]=best;checks["support"]=witnesses;checks["error"]=worst;
        if(valid)checks["min_sample"]=low;
        return checks;
    });
}

