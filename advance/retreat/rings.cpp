// Mechanism study. The test object is an unobstructed ball, not the whole spoke.
#include "model.hpp"
using namespace snake;
constexpr int N=14400;
const double step=2*pi/N, rad=.75;
int checks=0;
void ensure(bool yes,const char *why){if(!yes)throw std::runtime_error(why);}
struct Scan{
    V center;M rotation;double angle;
    vector<V> rays;
};
struct Flags {
    int point=0,ball=0;
};
using Marks=vector<Flags>;
vector<Scan> frames(const Model &m,int k,bool lift){
    double bend[]={.265,.29,.315,.338};
    double lift_angle[]={0,.17,.33,.42,.42,.42,.355,.19,.035};
    vector<Scan> shots;
    for(int j=0;j<=8;++j){
        double a=lift?lift_angle[j]:0.;
        double b=j==0?0.:(j==1||j==8)?.23:bend[k/2];
        double f=pi*(k%2)/8+pi*(j-1)/4;
        Q q=Q::Zero();
        q[0]=a;q[2]=-a;q[4]=-a;q[6]=a;
        q[8]=-b*std::cos(f);q[9]=b*std::sin(f);
        auto pose=m.node(q,0.).st.cam;
        Scan u{pose.p,pose.R,b,{}};
        V y=u.rotation.transpose()*V::UnitY();
        ensure(std::abs(y.y()-std::cos(b))<1e-10&&y.y()*.825>std::abs(y.x())&&
             y.y()*.825>std::abs(y.z()),"set inclusion");
        for(auto &v:m.cam.rays){
            V r=u.rotation*v;
            ensure(r.y()>.22&&std::abs(r.norm()-1)<1e-10,"ray");
            u.rays.push_back(r);
        }
        shots.push_back(u);
    }
    return shots;
}
double d2(const V& shift,const V &v){
    double t=std::clamp(shift.dot(v),0.,600.);
    return (shift-t*v).squaredNorm();
}
int flag(double val,double eps){return val>eps?1:val< -eps?-1:0;}
Marks observe(const vector<Scan> &c,double radius,double y){
    const double e=2.*radius*std::sin(.25*step)+1e-8;
    vector<V> centers;
    for(int i=0;i<N;i++)centers.push_back(up3(radius*unit2(i*step),y));
    vector<double> gap(N,-1e9),best(N,1e9);
    const double ax=1./std::hypot(1.,1.1),az=1./std::hypot(1.,.825);
    for(const auto &v:c){
        for(int i=0;i<N;i++){
            V p=v.rotation.transpose()*(centers[i]-v.center);
            double g=std::min(ax*(1.1*p.y()-std::abs(p.x())),az*(.825*p.y()-std::abs(p.z())));
            gap[i]=std::max(gap[i],g);
        }
        for(const auto &d:v.rays){
            const W pos=side(v.center+d*((y-v.center.y())/d.y()));
            double a=pos.norm(),r=(rad+e+1.e-7)/d.y();
            if(std::abs(a-radius)>r)continue;
            ensure(r<radius&&a>0.,"polar search");
            double span=std::acos(std::clamp((a*a+radius*radius-r*r)/(2.*a*radius),-1.,1.))/step;
            double g=std::atan2(pos.y(),pos.x())/step;
            int low=std::floor(g-span)-1,hi=std::ceil(g+span)+1;
            for(int probe=low;probe<=hi;probe++){
                int i=(probe+N)%N;
                best[i]=std::min(best[i],d2(centers[i]-v.center,d));
            }
        }
    }
    Marks z(N);
    for(int j=0;j<N;j++)z[j]={flag(gap[j],e),flag(rad-std::sqrt(best[j]),e)};
    // Full brute force at irregular locations, with a different distance formula.
    for(int j=int(100*y+10*radius)%373;j<N;j+=373){
        double t=1e9;
        for(const auto& v:c){
            V p=centers[j]-v.center;
            for(const V& d:v.rays){
                double u=d.dot(p);
                if(u>0.&&u<600.)t=std::min(t,p.cross(d).squaredNorm());
                else t=std::min(t,std::min(p.squaredNorm(),(p-600.*d).squaredNorm()));
            }
        }
        ensure(flag(rad-std::sqrt(t),e)==z[j].ball,"sample audit");checks++;
    }
    return z;
}
int main(){
    Model m(jsonFile("config/arm.json"));const auto &cam=m.cam;
    ensure(cam.tx==1.1 && cam.tz==.825&&cam.near==0.&&cam.far==600.&&cam.rays.size()==3072,"intrinsics");
    std::cout.precision(15);
    std::cout<<"number,radius,y,kind,n,err,flat_yes,flat_unknown,lift_yes,lift_unknown,plus_yes,plus_unknown,minus_yes,minus_unknown"<<std::endl;
    for(int k=0;k<8;k++){
        auto x=frames(m,k,false),z=frames(m,k,true);
        for(int j=0;j<=8;j++){
            ensure((x[j].rotation-z[j].rotation).norm()<1e-12&&side(x[j].center-z[j].center).norm()<1e-10&&
               x[j].center.y()>=z[j].center.y()-1e-10,"geometry control");
        }
        for(double r:{20.,25.,30.})for(double y:{6.75,10.75,28.75}){
            Marks a=observe(x,r,y),b=observe(z,r,y);
            for(int t:{0,1}){
                std::array<int,8> cnt{};
                for(int i=0;i<N;i++){
                    int u=t?a[i].ball:a[i].point,v=t?b[i].ball:b[i].point;
                    if(!t)ensure(u<=v,"loss of point visibility");
                    int j=0;
                    for(int w:{u,v,std::min(v,-u),std::min(u,-v)}){
                        if(w>=0)cnt[j+(w==0)]++;
                        j+=2;
                    }
                }
                std::cout<<k<<","<<r<<","<<y<<","<<(t?"sphere":"center")<<","<<N<<","<<(2*r*std::sin(step/4.)+1e-8);
                for(int j:cnt)std::cout<<","<<j;
                std::cout<<std::endl;
            }
        }
        std::cerr<<"exposure "<<k<<" cumulative full enumerations "<<checks<<std::endl;
    }
    std::cerr<<"PASS ray set audit "<<checks<<std::endl;
}

