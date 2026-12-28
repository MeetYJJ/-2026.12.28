// Offline only. On the true rod at each recorded camera, separate a
// continuous frustum miss from a pixel miss and from optical occlusion.
#include "world.hpp"
#include "io.hpp"
using namespace bench;

constexpr double tx=1.10, tz=.825;
struct Projection{V point;double d2;};
Projection project(const V& u){
    // Minimize over the local axial coordinate y >= 0. For fixed y
    // x,z clamp independently to the visible rectangle. Try the stationary
    // point of all four pieces, evaluated with the actual piecewise cost.
    Projection b{V::Zero(),u.squaredNorm()};
    for(int i=0;i<=1;i++)for(int k=0;k<=1;k++){
        double y=std::max(0.,(u.y()+i*tx*std::abs(u.x())+k*tz*std::abs(u.z()))/
                        (1.+i*tx*tx+k*tz*tz));
        V v(std::clamp(u.x(),-tx*y,tx*y),y,std::clamp(u.z(),-tz*y,tz*y));
        double t=(v-u).squaredNorm();
        if(t<b.d2)b={v,t};
    }
    return b;
}
struct Proof {double primal,dual;V normal;};
Proof separate(const V &a,const V &b,double r){
    V d=b-a;
    // A witness for a visible point is any point in the cone closer than r.
    // A miss requires a dual lower bound, independent of optimizer tolerance.
    auto val=[&](double t){return project(a+t*d).d2;};
    double l=0.,h=1.;
    for(int k=0;k<68;k++){
        double p=(2*l+h)/3,q=(l+2*h)/3;
        if(val(p)<=val(q))h=q;
        else l=p;
    }
    double t=.5*(l+h);
    if(val(0.)<val(t))t=0.;
    if(val(1.)<val(t))t=1.;
    V u=a+t*d;
    auto q=project(u);
    double s=std::sqrt(q.d2);
    Proof z{s-r,-1.e5,V::Zero()};
    if(s>1.e-12){
        V w=(u-q.point)/s;
        // Include the maximum residual on any unit direction, range <= 600.
        double eps=std::max(0.,tx*std::abs(w.x())+w.y()+tz*std::abs(w.z()));
        z.normal=w;
        z.dual=std::min(w.dot(a),w.dot(b))-r-600.*eps;
        if(z.dual>z.primal+1e-7)throw std::logic_error("invalid dual");
    }
    return z;
}
int main(){
    auto config=jsonFile("config/arm.json");
    Model model(config);const auto &cam=model.cam;
    if(cam.rays.size()!=3072 || cam.far!=600 || config["sensor"]["tan_x"].asDouble()!=tx ||
        config["sensor"]["tan_z"].asDouble()!=tz)throw std::logic_error("camera");
    return streamio::run([&](const JsonV &v){
        auto world=World::parse(v["scene"]);
        JsonV reports;
        for(const auto &f:v["frames"]){
            auto node=model.node(readVec<10>(f["q"]),0.);
            const auto &o=node.st.cam;
            if((o.p-readVec<3>(f["p"])).norm()>1e-7 ||
               (o.front()-readVec<3>(f["axis"])).norm()>1e-7)throw std::logic_error("logged pose");
            std::vector<double> z=world.sense(cam,node.st);
            std::vector<V> rays;int raw=0;
            for(size_t i=0;i<z.size();++i){
                V dir=o.R*cam.rays[i];rays.push_back(dir);
                if(z[i]<=0)continue;
                V p=o.p+z[i]*dir;
                if(p.y()>6.-1e-6&&p.y()<36.+1e-6&&side(p).squaredNorm()<2500.)raw++;
            }
            if(raw!=f["raw"].asInt())throw std::runtime_error("pixel count mismatch");
            JsonV step;int sum=0;
            for(int j=0;j<int(world.geom.size());j++){
                const Object &h=world.geom[j];
                if(h.radius<1e-12)continue;
                auto c=separate(o.R.transpose()*(h.c-o.p),o.R.transpose()*(h.h-o.p),h.radius);
                int visible=0,possible=0,inside=0;
                double nearest=inf;
                V n=(h.h-h.c).normalized();
                for(size_t k=0;k<z.size();k++){
                    double hit=h.rayTube(o.p,rays[k]);
                    if(hit<=0.||hit>600.)continue;
                    possible++;
                    if(z[k]<=0.||std::abs(z[k]-hit)>1e-8)continue;
                    V p=o.p+hit*rays[k];visible++;
                    nearest=std::min(nearest,n.dot(p-h.c)+h.radius);
                    if(p.y()>6.-1e-6&&p.y()<36.+1e-6&&side(p).squaredNorm()<2500.)inside++;
                }
                if((c.dual>1e-7 && possible) || nearest < -1e-6)throw std::runtime_error("projection mismatch");
                JsonV item;item["id"]=j;
                item["upper"]=c.primal;item["lower"]=c.dual;item["normal"]=arr(c.normal);
                item["sampled"]=possible;item["visible"]=visible;item["inside"]=inside;
                if(visible)item["miss"]=nearest;
                step.append(item);sum+=inside;
            }
            if(sum!=raw)throw std::runtime_error("unexpected object in slab");
            reports.append(step);
        }
        return reports;
    });
}

