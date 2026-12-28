// Orthographic software rasterizer used only by the offline inspection UI.
// Points already in screen coordinates. Body is a chain of exact swept
// spheres along the recorded 12-chord drawing of each arc or the full link.
// Selection and contact checks never consume this representation.
#include <cstdint>
#include <cmath>
#include <algorithm>
struct P{
    double x,y,z;
    P operator-(const P& b)const{return {x-b.x,y-b.y,z-b.z};}
    P operator*(double u)const{return {x*u,y*u,z*u};}
    P operator+(const P& b)const{return {x+b.x,y+b.y,z+b.z};}
    double dot(const P&b)const{return x*b.x+y*b.y+z*b.z;}
};
static inline uint32_t tone(double h){
    return static_cast<uint32_t>(std::clamp(h+.5,0.,255.));
}
struct Canvas{
    uint32_t *out;
    float *depth;
    int w,h;
    double scale;
    void paint(int x,int y,double v,P n,double stone){
        const int i=x+y*w;
        if(v<=depth[i])return;
        depth[i]=static_cast<float>(v);
        double t=std::fmod(stone+1320.,88.);
        t=std::min(t,88.-t);
        P rgb={195.,218.,235.};
        double ao=1.;
        if(stone>=399.)rgb={19.,177.,163.};
        if(stone<10.)rgb={84.,132.,157.};
        if(t<6.5&&stone<430.)rgb={42.,90.,113.};
        if(t<4.6&&stone<430.)rgb={92.,133.,155.};
        if(t<1.8&&stone<430.)rgb={38.,64.,87.};
        if(stone>394.&&stone<399.)rgb={25.,75.,84.};
        if(stone>403.&&stone<405.)rgb={118.,238.,209.};
        if(stone>433.&&stone<436.)rgb={24.,100.,111.};
        if(stone>471.)rgb={243.,160.,52.};
        if(t<8.&&t>6.)ao=.80+.1*(t-6.);
        double lr=n.dot({-.35,-.73,.585});
        double diffuse=std::max(0.,lr);
        double side=std::pow(std::max(0.,1.-n.z),3.);
        double h0=std::max(0.,n.dot({-.192,-.408,.892}));
        double hi=std::pow(h0,28.);
        double a=.32+.73*diffuse;
        P light=rgb*(a*ao)+P{48.,52.,50.}*hi+P{28.,63.,74.}*side;
        out[i]=0xff000000u | (tone(light.x)<<16) | (tone(light.y)<<8) | tone(light.z);
    }
    void draw(P a, P b, double arc0, double arc1,double rad){
        P v=b-a;
        double len=std::sqrt(v.dot(v));
        const bool sphere=len<1.e-6;
        if(!sphere)v=v*(1./len);
        double alpha=v.x*v.x+v.y*v.y;
        if(!sphere && alpha<1e-9)return;
        int l=std::max(0,int(std::floor(std::min(a.x,b.x)-rad)));
        int r=std::min(w-1,int(std::ceil(std::max(a.x,b.x)+rad)));
        int top=std::max(0,int(std::floor(std::min(a.y,b.y)-rad)));
        int bottom=std::min(h-1,int(std::ceil(std::max(a.y,b.y)+rad)));
        double rr=rad*rad;
        for(int y=top;y<=bottom;++y){
            double dy=y+.5-a.y,yy=rr-dy*dy;
            for(int x=l;x<=r;++x){
                double dx=x+.5-a.x;
                if(sphere){
                    double q=yy-dx*dx;if(q<0.)continue;
                    double dz=std::sqrt(q);
                    paint(x,y,a.z+dz,P{dx,dy,dz}*(1./rad),arc0);
                }else{
                    double dot=dx*v.x+dy*v.y;
                    double q=dot*dot+alpha*(yy-dx*dx);
                    if(q<0.)continue;
                    double dz=(v.z*dot+std::sqrt(q))/alpha;
                    double at=dot+v.z*dz;
                    if(at<0.||at>len)continue;
                    auto normal=(P{dx,dy,dz}-v*at)*(1./rad);
                    paint(x,y,a.z+dz,normal,arc0+(arc1-arc0)*at/len);
                }
            }
        }
    }
};
extern "C" int snake_render(uint32_t *out,float *depth,int w,int h,const P* line,int n,double scale){
    if(n<2 || n>250 || w<1 || h<1 || w>16384 || h>16384 || !(scale>0 && scale<500))return 0;
    Canvas c{out,depth,w,h,scale};
    for(int k=0;k<n;k++){
        double s=440.*k/(n-1);
        if(k)c.draw(line[k-1],line[k],440.*(k-1)/(n-1),s,30.*scale);
        c.draw(line[k],line[k],s,s,30.*scale);
    }
    return 1;
}
