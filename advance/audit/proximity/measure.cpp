// Off-line endpoints in the evaluator process. Uses the independently
// implemented PCC integration, solids and analytic extrema of arc_guard.
#include "geometry.hh"
struct Closest {
    int probes=0,link=-1,obj=-1,depth=0;
    double t=0,upper=1.e100,lower=1.e100;
    const double tol;
    D p=D::Zero();
    explicit Closest(double tolerance):tol(tolerance){}
    void sub(const Section &s,const Solid &o,int j,int id,double a,double b,
             D x,D y,int level){
        check(level<32,"subdivision limit");
        ++probes;depth=max(depth,level);
        const double eps=1.e-8;
        const double remove=30.+o.radius;
        // Every arc point lies within the chord bounding box plus sag.
        D ext=(x.cwiseMin(y)-o.hi).cwiseMax(o.lo-x.cwiseMax(y)).cwiseMax(0.);
        double lb=max(-remove,ext.norm()-11.*s.w*(b-a)*(b-a)-remove)-eps;
        if(lb>=upper-tol){lower=min(lower,lb);return;}
        const double f=o.chord_min(x,y);
        D n=o.vector(x+(y-x)*f);
        const double v=n.norm();
        const double candidate=a+f*(b-a);
        auto sample=[&](double q){
            D pos=s.point(q);
            double val=o.direct(pos)+eps;
            if(val<upper){upper=val;p=pos;obj=id;link=j;t=q;}
        };
        sample(candidate);
        if(v>1.e-11){
            n/=v;
            double e=s.extremum(n,a,b,x,y);
            const D c=s.point(e);
            lb=max(lb,n.dot(c)-o.support(n)-remove-eps);
            sample(e);
        }
        if(lb>=upper-tol){lower=min(lower,lb);return;}
        double mid=.5*(a+b);
        D z=s.point(mid);
        sub(s,o,j,id,a,mid,x,z,level+1);
        sub(s,o,j,id,mid,b,z,y,level+1);
    }
    J run(const std::vector<Solid> &geom,const Shape &q){
        check(!geom.empty(),"empty world");
        for(int j=4;j>=0;--j){
            auto &s=q.sec[j];
            for(size_t k=0;k<geom.size();++k)sub(s,geom[k],j,int(k),0.,1.,s.start,s.end,0);
        }
        check(obj>=0&&lower<=upper&&upper-lower<=tol+1.e-11,"bad sandwich");
        auto &o=geom[obj];auto w=o.vector(p);D foot=p;
        if(w.norm()>1.e-12)foot=p-w+o.radius*w.normalized();
        J r;r["lb"]=lower;r["ub"]=upper;r["link"]=link;r["at"]=t;
        r["obj"]=obj;r["probes"]=probes;r["depth"]=depth;
        for(int k=0;k<3;k++){r["center"].append(p[k]);r["surface"].append(foot[k]);}
        return r;
    }
};
int main(){
    try {
        std::string line;Json::FastWriter out;
        while(std::getline(std::cin,line)){
            std::istringstream buf(line);J req;buf>>req;
            std::vector<Solid> geom;for(auto &k:req["geom"])geom.emplace_back(k);
            double tol=req.get("tol",.0001).asDouble();
            check(tol>=1.e-7&&tol<=.001,"invalid tolerance");
            J res(Json::arrayValue);
            for(auto &item:req["items"])res.append(Closest(tol).run(geom,Shape(item)));
            std::cout<<out.write(res)<<std::flush;
        }
    }catch(const std::exception &e){std::cerr<<e.what()<<"\n";return 2;}
}
