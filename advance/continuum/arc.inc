
// q[2j],q[2j+1] are rotation-vector components in the local z,x
// directions. This is a separate kinematic sensitivity model only.
inline double maxBend(const Q &q){return edgeTurn(q);}
struct Arc {
    V origin,u,n;
    double length,theta;
    V at(double fraction)const{
        const double z=theta*fraction;
        if(theta<1e-10)return origin+length*fraction*(u+.5*z*n);
        const double h=std::sin(z*.5);
        return origin+(length/theta)*(std::sin(z)*u+2*h*h*n);
    }
    double sag()const{return length*theta/8.;}
};
inline M noTwist(const W &v,V &normal){
    double theta=v.norm();normal=theta==0?V::UnitX():V(-v.x()/theta,0.,v.y()/theta);
    const V tangent=V::UnitY();
    return M::Identity()+std::sin(theta)*(normal*tangent.transpose()-tangent*normal.transpose())+
           (std::cos(theta)-1)*(normal*normal.transpose()+tangent*tangent.transpose());
}
struct WitnessPoint {
    double d=inf;
    int link=-1,obj=-1;
    bool unresolved=false;
};
// Distance brush. A distance over a chord brackets the arc distance by
// ±sag. Only a nonpositive upper bound is a proved collision.
template<class Dist> inline void arcGap(const Arc &arc,const V &a,const V &b,
       int section,double radius,WitnessPoint &best,const Dist &distance,
       double sg,double t=0.,double span=1.){
    int id=-1;
    double raw=distance(a,b,best.d+radius+sg,id)-radius;
    double low=raw-sg;
    if(id<0||low>=best.d)return;
    if(low>1.5 || (sg<.025 && (low>0.||raw+sg<=0.)) || sg<=1.e-10){
        best={low,section,id,low<=0.&&raw+sg>0.};
        return;
    }
    V mid=arc.at(t+span*.5);
    arcGap(arc,a,mid,section,radius,best,distance,sg*.25,t,.5*span);
    arcGap(arc,mid,b,section,radius,best,distance,sg*.25,t+.5*span,.5*span);
}

