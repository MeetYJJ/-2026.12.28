#include "arcwork.hpp"
#include "io.hpp"
using namespace snake;
std::vector<V> probes(const Node &x){
    std::vector<V> v;
    for(int i=1;i<=5;i++)v.push_back(x.st.p[i]);
    for(int i=0;i<2;i++)v.push_back(x.st.tip.p+x.st.tip.R.col(i));
    return v;
}
int main(){
    auto cfg=jsonFile("config/arm.json");
    Model m(cfg);Rng rng(993305);
    int n=0;
    double opt=0,cord=0,shape=0,ang=0,work=0;
    for(int i=0;i<240;i++){
        Q q=Q::Zero();
        if(i%10>0){
            q=.15*rng.noise();
            for(int k=0;k<5;k++){
                auto g=q.segment<2>(2*k);
                if(g.norm()>.436)g*=.436/g.norm();
            }
            if(i%10<4)q*=std::pow(10.,-3*(i%10));
        }
        auto a=m.node(q,75.);
        auto p=probes(a);
        const J jac=lens(a,60.);
        for(int k=0;k<11;k++){
            double h=1.e-5;
            Q z=Q::Zero(); double ds=0.;
            if(k<10)z[k]=h;else ds=h;
            auto b=m.node(q+z,75.+ds),c=m.node(q-z,75.-ds);
            auto u=probes(b),v=probes(c);
            for(int j=0;j<7;j++){
                V der=(u[j]-v[j])/(2*h);
                V ex=keyJac(a,p[j],std::min(5,j+1)).col(k);
                shape=std::max(shape,(der-ex).norm());
                n++;
            }
            for(int j=0;j<20;j++)
                cord=std::max(cord,std::abs((b.l[j]-c.l[j])/(2*h)-cordJac(m,a,j)[k]));
            if(k<10){
                V dp=(b.st.cam.p-c.st.cam.p)/(2*h);
                opt=std::max(opt,(dp-60*jac.col(k).head<3>()).norm());
                M R=(b.st.cam.R-c.st.cam.R)/(2*h)*a.st.cam.R.transpose();
                V o(R(2,1),R(0,2),R(1,0));
                ang=std::max(ang,(o-jac.col(k).tail<3>()).norm());
            }
        }
    }
    std::cerr<<"columns over points "<<n<<" |XYZ| "<<shape<<" |lens| "<<opt<<" |angle| "<<ang<<" |cables| "<<cord<<std::endl;
    if(std::max({shape,opt,cord})>1.e-6||ang>1.e-8)return 3;
    return streamio::run([&](const JsonV &j){
        Node x=m.node();
        if(j["curved"].asBool()){
            do{x=m.node(.16*rng.noise(),150*rng.uniform());}while(m.check(x)!=OK);
        }
        Track f{{x.st.tip.p}};Memory mem(m,cfg["sensor"]);
        for(int k=0;k<280;k++){
            V p(70*rng.gaussian(),120*rng.gaussian(),70*rng.gaussian());
            if(p.norm()>34)mem.cloud.add(p+x.st.tip.p);
        }
        mem.cloud.build();
        Bank b({m,x,mem,f,W::Zero(),0,0});
        const double rho=67,ratio=8700;
        const V goal(0,340,0);
        PccWork field(x,mem.cloud,goal,M::Identity(),rho,ratio);
        auto lp=maxWork(b,field,25,.14,j["limit"].asBool());
        // Independent small-displacement work in Cartesian space.
        Q d=rng.noise().normalized();
        const double ds=18,h=1.e-5;
        auto p=probes(x),u=probes(m.node(x.q+h*d,x.s+h*ds)),v=probes(m.node(x.q-h*d,x.s-h*ds));
        double gain=0;
        for(int k=0;k<7;k++){
            V t=goal;if(k>4)t[k-5]+=1;
            V g=t-p[k];if(g.norm()>800)g.setZero();else if(g.norm()>2)g.normalize();
            V obs;double r=mem.cloud.closest(p[k],obs,rho+.001);
            if(r>1e-9&&r<=rho)g+=(p[k]-obs).normalized()*(ratio*std::pow(1/r-1/rho,2));
            gain+=g.dot(u[k]-v[k])/(2*h);
        }
        work=std::max(work,std::abs(gain-field.gradient.dot(d)-field.slide*ds));
        auto out=lp.solve().json();out["target"]=arr(lp.target);out["rhs"]=arr(lp.rhs);
        for(auto &row:lp.lhs)out["lhs"].append(arr(row));
        out["err"]=work;out["active"]=field.active;
        return out;
    });
}

