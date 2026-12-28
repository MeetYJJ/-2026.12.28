// The terminal tangent v is unknown. Integral of a unit-speed circular
// arc is k(u+v), k=L*tan(theta/2)/theta. Solve it in x,z at fixed length.
struct Chain {
    V p;
    M rot;
    Q q;
    double length;
    int j=0;
    Chain(const Model &m,double feed):p(m.arm.base+feed*V::UnitY()),rot(M::Identity()),q(Q::Zero()),length(m.arm.L){}
    bool add(const W &goal){
        const V u=rot.col(1);
        double k=length*.5;
        V v;
        for(int it=0;it<16;it++){
            W lateral=(goal-side(p))/k-side(u);
            if(lateral.squaredNorm()>=1.)return false;
            v=up3(lateral,std::sqrt(1.-lateral.squaredNorm()));
            double theta=std::atan2(u.cross(v).norm(),u.dot(v));
            double better=theta<1e-8?length*.5:length*std::tan(.5*theta)/theta;
            if(std::abs(k-better)<1.e-10)break;
            k=better;
        }
        V g=rot.transpose()*v;
        double h=side(g).norm(),scale=h<1.e-12?1.:std::atan2(h,g.y())/h;
        W bend=scale*W(-g.x(),g.z());
        q.segment<2>(2*j)=bend;
        V n;M R=noTwist(bend,n);
        Arc arc{p,u,rot*n,length,bend.norm()};
        rot=rot*R;p=arc.at(1.);
        j++;return (side(p)-goal).norm()<1.e-6;
    }
    template<class F> bool curve(F position,int n=5){
        while(j<n){
            double y=p.y()+length;
            for(int i=0;i<16;i++){
                Chain next=*this;
                if(!next.add(position(y)))return false;
                if(std::abs(next.p.y()-y)<1.e-6){*this=next;break;}
                if(i==15)return false;
                y=next.p.y();
            }
        }
        return true;
    }
};
inline Chain follow(const Model &m,const Track &t,double s){
    Chain c(m,s);
    if(!c.curve([&](double y)->W{
        if(!m.smoothed)return t.at(y);
        return .25*t.at(y-m.arm.L*.5)+.50*t.at(y)+.25*t.at(y+m.arm.L*.5);
    },4))c.j=-1;
    return c;
}

