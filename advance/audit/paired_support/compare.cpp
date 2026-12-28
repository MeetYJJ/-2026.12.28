// Offline factorial replay in two nested aperture geometries.
// A pose is an existing zero-feed state. No policy or command is run here.
#include "support.hpp"
#include "world.hpp"
#include "io.hpp"
using namespace bench;
using namespace snake::aperture;
namespace {
constexpr int sectors=snake::aperture::count;
constexpr double eps=1.e-7;
void require(bool p,const char *msg){if(!p)throw std::runtime_error(msg);}
struct Beam{
    W o,d;
    int layers;
    double y;
};
int depthCode(const Pose &c,const V &v,double z){
    if(z<=0.||v.y()<1.e-8)return 0;
    const double end=c.p.y()+z*v.y();
    if(end<=front+delta+eps)return 0;
    return std::min(parts,std::max(0,int(std::floor((end-eps-front)/delta))));
}
struct Map {
    Support archived;
    vector<Beam> rays;
    int valid=0;
    JsonV records;
    Map(){rays.reserve(27648);}
    void add(const Model& m,const Node &a,Memory &mem,const Track &track,int t,const vector<double>&depth){
        const Pose &c=a.st.cam;
        mem.z=depth;
        Request r{m,a,mem,track,W::Zero(),t,0};
        archived.observe(r);
        for(int i=0;i<int(depth.size());i++){
            const double z=depth[i];
            if(z<=0)continue;
            valid++;
            V v=c.R*m.cam.rays[i];
            auto k=depthCode(c,v,z);
            if(k)rays.push_back(Beam{side(c.p),side(v)/v.y(),k,front-c.p.y()});
        }
        require(archived.returns==int(rays.size()),"crossing chronology");
        records.append(archived.returns);
    }
    // Exact maximum over ALL rays of the minimum of four linear forms.
    // Seeding with admitted witnesses never removes a better ray.
    // Upper bound uses the left sector normal alone over the entire
    // interval crossed by that ray. The extra tolerance is conservative.
    Support exhaustive(bool prune)const{
        Support best;
        if(prune)best=archived;
        const auto cut=best.lower();
        const auto &norm=lattice().n;
        for(const auto &beam:rays){
            W x=beam.o+beam.y*beam.d,z=beam.o+(beam.y+delta*beam.layers)*beam.d;
            for(int j=0;j<sectors;++j){
                if(prune&&std::max(norm[j].dot(x),norm[j].dot(z))<cut[j]-eps)continue;
                for(int k=0;k<beam.layers;k++){
                    double y=beam.y+delta*k;
                    double h=Support::bound(beam.o,beam.d,y,y+delta,j);
                    best.measured[k][j]=std::max(best.measured[k][j],h);
                }
            }
        }
        return best;
    }
};
JsonV result(const Support &m){
    auto h=m.lower();auto sol=m.certify(h);
    JsonV r;r["slack"]=sol.worst;r["d"]=arr(sol.d);r["positive"]=int(sol.worst>1.e-6);
    auto required=m.need(sol.d);
    for(int k=0;k<parts;k++){
        double v=1.e10;
        for(int j=0;j<sectors;++j)v=std::min(v,m.measured[k][j]-required[j]);
        r["depth"].append(v);
    }
    return r;
}
JsonV compare(const Support &a,const Support &b){
    double p=0.;int n=0,t=0;
    for(int k=0;k<parts;k++)for(int j=0;j<sectors;++j){
        const double gap=b.measured[k][j]-a.measured[k][j];
        n+=int(gap>1.e-9);
        t+=int(gap< -1.e-9);
        if(gap>p)p=gap;
    }
    JsonV j;j["up"]=n;j["down"]=t;j["max"]=p;return j;
}
void check_nested(const Support &a,const Support &b){
    require(compare(a,b)["max"].asDouble()<1.e-8,"set inclusion");
}
void solve(const Model &m,const JsonV& cfg,const JsonV &path,const World&w1,const World&w3,bool simple,JsonV& out){
    Memory mem(m,cfg["sensor"]);Track track{{m.node().st.tip.p}};
    Map m1,m3,common;
    int added=0,addedcross=0,lost=0,less=0,total=0,firstadd=-1,firstdiff=-1;
    int t=0;double top=-1e6;
    for(const auto &f:path){
        Q q=readVec<10>(f["q"]);
        Node a=m.node(q,0.);
        const Pose &c=a.st.cam;
        require((c.p-readVec<3>(f["eye"])).norm()<1.e-8,"camera placement");
        top=std::max(top,c.p.y());
        require(c.p.y()<=1.e-8&&a.st.tip.p.y()<=-30.+1.e-8,"zero-feed envelope");
        auto z=w1.sense(m.cam,a.st),u=w3.sense(m.cam,a.st);
        require(z.size()==3072&&z.size()==u.size(),"detector");
        vector<double> zc=u;
        for(int i=0;i<int(z.size());i++){
            total++;
            if(z[i]>0&&u[i]>0){
                require(u[i]<=z[i]+1.e-8,"growing scene increased a valid distance");
                if(z[i]>u[i]+1.e-9){less++;if(firstdiff<0)firstdiff=t;}
            }else if(z[i]>0)lost++;
            else if(u[i]>0){
                ++added;zc[i]=-1.;
                if(firstadd<0)firstadd=t;
                if(depthCode(c,c.R*m.cam.rays[i],u[i]))++addedcross;
            }
        }
        // If the first extra return arrives late, preceding union and
        // common rays coincide. Copy the already computed prefix.
        if((added||simple)&&common.archived.updated!=t)common=m3;
        m1.add(m,a,mem,track,t,z);
        m3.add(m,a,mem,track,t,u);
        if(added||simple)common.add(m,a,mem,track,t,zc);
        t++;
    }
    const auto all1=m1.exhaustive(true),all3=m3.exhaustive(true);
    const auto comm=addedcross?common.exhaustive(true):all3;
    check_nested(all1,m1.archived);check_nested(all3,m3.archived);
    check_nested(all1,comm);check_nested(all3,comm);
    if(simple){
        auto direct1=m1.exhaustive(false),direct3=m3.exhaustive(false),directc=common.exhaustive(false);
        check_nested(direct1,all1);check_nested(all1,direct1);
        check_nested(direct3,all3);check_nested(all3,direct3);
        check_nested(directc,comm);check_nested(comm,directc);
    }
    out["ticks"]=t;out["highest"]=top;
    out["extra"]=added;out["usable"]=addedcross;out["lost"]=lost;
    out["nearer"]=less;out["pixels"]=total;out["first_extra"]=firstadd;out["first_nearer"]=firstdiff;
    out["raw1"]=result(m1.archived);out["raw3"]=result(m3.archived);
    out["all1"]=result(all1);out["all3"]=result(all3);
    out["common"]=result(comm);
    out["count1"]=m1.records;out["count3"]=m3.records;
    out["valid1"]=m1.valid;out["valid3"]=m3.valid;
    out["raw_shift"]=compare(m1.archived,m3.archived);
    out["exact_shift"]=compare(all1,all3);
    out["compression1"]=compare(m1.archived,all1);
    out["compression3"]=compare(m3.archived,all3);
}
} // anonymous
int main(){
    auto cfg=jsonFile("config/arm.json");Model m(cfg);
    return streamio::run([&](const JsonV &j){
        auto w1=World::parse(j["first"]),w3=World::parse(j["second"]);
        JsonV out;
        for(const auto &p:j["paths"]){
            JsonV r;solve(m,cfg,p,w1,w3,j["simple"].asBool(),r);out["rows"].append(r);
        }
        return out;
    });
}
