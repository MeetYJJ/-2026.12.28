    // Enumerate intervals until support-plane lower bounds close the gap
    // to an evaluated upper bound. No unimodality of arc-to-solid distance.
    J refine(const Section &q)const{
        constexpr double pad=1.e-10, eps=8.e-10;
        double p=0.,high=1.e9,low=1.e9;
        int eval=0,depth=0;
        auto sample=[&](double t){
            ++eval;
            double val=direct(q.point(t))+pad;
            if(val<high){high=val;p=t;}
        };
        sample(0.);sample(1.);
        auto sub=[&](auto &self,double l,double r,const D &a,const D &b,int level)->void{
            check(level<=38&&eval<=1000000,"arc extremum unresolved");
            depth=max(depth,level);
            // Any nonzero normal yields a valid support bound. A poor
            // estimate only adds work. The extremum is on the true arc.
            double frac=chord_min(a,b);
            D line=a+frac*(b-a),v=vector(line);
            double u=l+frac*(r-l);
            sample(u);
            double lower=-radius-30.-pad;
            if(v.norm()>1.e-12){
                v.normalize();
                double x=q.extremum(v,l,r,a,b);
                lower=max(lower,v.dot(q.point(x))-support(v)-radius-30.-pad);
                sample(x);
            }
            if(lower>=high-eps){low=min(low,lower);return;}
            double m=.5*(l+r);D z=q.point(m);
            self(self,l,m,a,z,level+1);
            self(self,m,r,z,b,level+1);
        };
        sub(sub,0.,1.,q.start,q.end,0);
        check(low<=high&&high-low<=eps+1.e-11,"invalid witness gap");
        J out;out["contact_low"]=low;out["contact_high"]=high;out["contact_pos"]=p;
        out["contact_evaluations"]=eval;out["contact_depth"]=depth;
        out["old_distance"]=witness(q);out["old_missed"]=out["old_distance"].asDouble()>1.e-6;
        return out;
    }

