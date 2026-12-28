// A separate build checks the frozen camera Jacobian and hand/eye convention.
#include "model.hpp"
#include <Eigen/SVD>
using namespace snake;
int main(){
    Model m(jsonFile("config/arm.json"));
    Rng generator(471103);
    double maxRot=0, maxPos=0, maxDrop=0, dropped2=0, linearized=0;
    int trials=0;
    std::cout<<std::setprecision(12);
    for(int i=0;i<1002;i++){
        Q q=Q::Zero();
        if(i==1)q[9]=24.8*deg;
        if(i>=2){
            q=.21*generator.noise();
            int guard=0;
            while(m.check(m.node(q))!=OK){q*=.92;if(++guard>200)return 1;}
        }
        if(m.check(m.node(q))!=OK)return 2;
        const State x=m.arm.fk(q);
        auto camera=x.jac(100),wrist=x.jac(100,true);
        if(i<2){
            Eigen::JacobiSVD<J> svd(camera);
            std::cout<<"q="<<q.transpose()<<" singular values="<<svd.singularValues().transpose()
                     <<" rank="<<svd.rank()<<"\n";
            if(i==0&&svd.rank()!=4)return 3;
        }
        constexpr double h=5.e-7;
        for(int k=0;k<10;k++){
            Q step=Q::Zero();step[k]=h;
            auto l=m.arm.fk(q-step).cam,r=m.arm.fk(q+step).cam;
            V dp=(r.p-l.p)/(2*h);
            M omega=(r.R-l.R)*x.cam.R.transpose()/(2*h);
            V dr(omega(2,1),omega(0,2),omega(1,0));
            maxPos=std::max(maxPos,(camera.col(k).head<3>()*100-dp).norm());
            maxRot=std::max(maxRot,(camera.col(k).tail<3>()-dr).norm());
            double drop=(wrist.col(k).head<3>()*100-dp).norm();
            maxDrop=std::max(maxDrop,drop);
            dropped2+=drop*drop;trials++;
        }
        Q step=1.e-4*generator.noise();
        Twist actual=error(x.cam,m.arm.fk(q+step).cam,100);
        linearized=std::max(linearized,(actual-camera*step).norm());
    }
    std::cout<<"columns="<<trials<<" max_dp_mm_per_rad="<<maxPos<<" max_dR_rad_per_rad="<<maxRot
             <<" omitted_peak="<<maxDrop<<" omitted_rms="<<std::sqrt(dropped2/trials)
             <<" tiny_motion_residual="<<linearized<<"\n";
    if(maxPos>2.e-6||maxRot>1.e-7||std::abs(maxDrop-30)>2.e-6||linearized>2.e-5)return 4;
    std::cout<<"PASS finite differences, spatial twist and camera lever arm\n";
}

