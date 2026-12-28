// Offline explanatory rendering. This shared library is never loaded by a solver.
#include "../studio/brush.cpp"
#include <vector>
namespace {
constexpr double far=1.e8;
struct Shell {
    P c,h,x,y,z;
    double radius;
    double type;
};
struct Span {
    double lo=-far,hi=far;
    P normal={0.,0.,0.};
    bool restrict(double a,double b,P n){
        lo=std::max(lo,a);
        if(hi>b){hi=b;normal=n;}
        return lo<hi;
    }
    // Intersect a closed slab along a local axis.
    bool slab(P o,P d,P axis,double half){
        double u=axis.dot(d),v=o.dot(axis);
        if(std::abs(u)<1.e-12)return std::abs(v)<=half;
        double a=(-half-v)/u,b=(half-v)/u;
        return u>0?restrict(a,b,axis):restrict(b,a,axis*(-1));
    }
};
inline bool tube(P o,P d,P a,P b,double r,Span &s){
    // Exact orthographic hit on the union of the finite cylinder and both caps.
    P v=b-a;double L=std::sqrt(v.dot(v)),rad2=r*r;
    double lo=far,hi=-far;
    auto take=[&](double u,double w){
        lo=std::min(lo,u);hi=std::max(hi,w);
    };
    auto sphere=[&](P p){
        double f=p.dot(d),g=rad2-p.dot(p)+f*f;
        if(g>0.){double q=std::sqrt(g);take(-f-q,-f+q);}
    };
    P q=o-a;sphere(q);sphere(o-b);
    if(L>=1.e-9){
        v=v*(1./L);double ca=d.dot(v),h=q.dot(v);
        P p=q-v*h,u=d-v*ca;
        double A=u.dot(u),B=u.dot(p),C=p.dot(p)-rad2;
        if(B*B-A*C>0.&&A>1.e-12){
            double sqrtD=std::sqrt(B*B-A*C);
            double x=(-B-sqrtD)/A,y=(-B+sqrtD)/A;
            if(std::abs(ca)>1.e-12){
                double k=-h/ca,l=(L-h)/ca;
                x=std::max(x,std::min(k,l));y=std::min(y,std::max(k,l));
                if(x<y)take(x,y);
            }else if(h>=0&&h<=L)take(x,y);
        }
    }
    if(lo>=hi)return false;
    P h=q+d*hi;
    return s.restrict(lo,hi,(h-v*std::clamp(h.dot(v),0.,L))*(1./r));
}
uint32_t pack(P c){
    return 0xff000000u|(tone(c.x)<<16)|(tone(c.y)<<8)|tone(c.z);
}
uint32_t blend(uint32_t a,uint32_t b,int m){
    unsigned v=unsigned(256-m);
    return 0xff000000u|((((a&0xff00ffu)*v+(b&0xff00ffu)*m)>>8)&0xff00ffu)|
        ((((a&0xff00u)*v+(b&0xff00u)*m)>>8)&0xff00u);
}
struct Hit {
    double z=-far;
    int id=-1;
    uint32_t col=0;
    void fill(double h,P n,const Shell &cell,P pos,P ex,P ey,P ez,int object,bool cut){
        if(h<=z)return;
        z=h;id=object;
        double a=std::max(0.,n.dot(ex*(-.43)+ey*(-.62)+ez*.65));
        double t=.45+.56*a;
        P c=cell.radius>0.?P{251.,151.,71.}:cell.type==1?P{103.,148.,173.}:P{218.,181.,133.};
        double line=1.;
        if(cell.radius<=0.){
            P v=pos-cell.c;
            double dx=cell.h.x-std::abs(v.dot(cell.x)),dy=cell.h.y-std::abs(v.dot(cell.y)),dz=cell.h.z-std::abs(v.dot(cell.z));
            double second=dx+dy+dz-std::max({dx,dy,dz})-std::min({dx,dy,dz});
            if(second<1.)line=.75;
            if(cut){
                t=.94;
                c=cell.type==1?P{136.,169.,187.}:P{250.,198.,116.};
                if(std::fmod(1500.+pos.y+pos.z*.65,10.)<1.4)line=.80;
            }
        }
        col=pack(c*(line*t)+P{5.,10.,19.}*(1.-t));
    }
};
struct Two {Hit back,front;};
}
extern "C" int film_world(uint32_t *out,float *Z,int w,int h,const P *view,double scale,const Shell* geom,int n){
    if(w<4||h<4||n<1||w>6000||h>4000||scale<=0.)return 0;
    std::vector<Two> opt(w*h);
    P X=view[0],Y=view[1],D=view[2],focus=view[3];
    P clip{D.x,0.,D.z};
    // A cylindrical crop of the scene around the global +Y axis avoids
    // drawing the long outer extensions of inclined plates. It affects
    // only explanatory views. The positions inside the bore are unchanged.
    for(int ix=0;ix<w;ix++){
        for(int iy=0;iy<h;iy++){
            P o=focus+X*((ix+.5-.5*w)/scale)+Y*((iy+.5-.5*h)/scale);
            double q=o.dot(clip),s=clip.dot(clip);
            double g=q*q-s*(o.x*o.x+o.z*o.z-143.*143.);
            if(g<0.)continue;
            double half=-q/s,b=std::sqrt(g)/s;
            double lo=half-b,hi=half+b;
            if(std::max(o.y+lo*D.y,o.y+hi*D.y)<-15.||std::min(o.y+lo*D.y,o.y+hi*D.y)>380.)continue;
            Two &r=opt[iy*w+ix];
            for(int i=0;i<n;i++){
                const Shell &z=geom[i];
                Span a;
                a.lo=lo;a.hi=hi;a.normal=D;
                if(z.radius>0.){
                    if(!tube(o,D,z.c,z.h,z.radius,a))continue;
                }else{
                    P v=o-z.c;
                    if(!a.slab(v,D,z.y,z.h.y)||!a.slab(v,D,z.x,z.h.x)||!a.slab(v,D,z.z,z.h.z))continue;
                }
                if(a.hi>=half)r.front.fill(a.hi,a.normal,z,o+D*a.hi,X,Y,D,i,false);
                if(a.lo<=half){
                    double pos=std::min(half,a.hi);
                    r.back.fill(pos,a.hi>half?D:a.normal,z,o+D*pos,X,Y,D,i,a.hi>half);
                }
            }
        }
    }
    for(int i=0;i<w*h;i++){
        Two &u=opt[i];Z[i]=u.front.z*scale;Z[i+w*h]=u.back.z*scale;
        auto edge=[&](bool face){
            auto &a=face?u.front:u.back;
            if(a.id==-1)return false;
            if((i%w)<1||(i%w)>=w-1||i<w||i>=w*(h-1))return false;
            for(int j:{i+1,i-1,i-w,i+w}){
                auto &b=face?opt[j].front:opt[j].back;
                if(b.id==-1||std::abs(a.z-b.z)>6.)return true;
            }
            return false;
        };
        int alpha=edge(true)?169:52;
        out[i]=u.front.col?(u.front.col&0xffffffu)|(uint32_t(alpha)<<24):0;
        out[i+w*h]=edge(false)?blend(u.back.col,0xffd9d4c5u,83):u.back.col;
    }
    return 1;
}
extern "C" int film_merge(uint32_t* out,const float* z,int w,int h,const uint32_t* texture,const float* depth){
    if(w<=0||h<=0||w>6000||h>4000)return 0;
    for(int i=0;i<w*h;i++){
        uint32_t v=out[i],b=texture[i+w*h],f=texture[i];
        bool arm=v!=0;
        if(b&&(!v||z[i]<depth[i+w*h]))v=arm?blend(v,b,69):b;
        if(f&&(!arm||z[i]<depth[i]))v=blend(v?v:0xff102337u,f,arm?std::min(70,int(f>>24)):int(f>>24));
        out[i]=v;
    }
    return 1;
}
