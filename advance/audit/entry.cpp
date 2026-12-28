// Post hoc task difficulty. Neither the axis-gap calculation nor any
// construction metadata is linked into F01. The camera is at its zero pose.
#include "world.hpp"
using namespace bench;
using namespace snake;
int main(){
    try{
        auto cfg=jsonFile("config/arm.json");Model m(cfg);auto a=m.node();
        string line;Json::FastWriter out;
        while(std::getline(std::cin,line)){
            std::istringstream buf(line);JsonV v,j;buf>>v;
            vector<vector<double>> first;
            for(auto &q:v["worlds"]){
                auto w=World::parse(q);
                auto z=w.sense(m.cam,a.st);
                double gap=inf;
                int block=0,valid=0;string tag;
                JsonV b;
                for(auto &o:w.geom){
                    double d=o.distance(m.arm.base,V(0,m.goal,0))-m.arm.r;
                    if(d<gap){gap=d;tag=o.tag;}
                    if(d<=0)block++;
                }
                vector<double> axial;
                int deep=0;
                for(size_t i=0;i<z.size();i++){
                    if(z[i]>0){
                        valid++;double u=z[i]*m.cam.rays[i].y();axial.push_back(u);
                        deep+=u>=260;
                    }
                    if(v["raw"].asBool())b["depth"].append(z[i]);
                }
                std::sort(axial.begin(),axial.end());
                if(valid){b["median"]=axial[(valid-1)/2];b["max"]=axial.back();}
                b["valid"]=valid;b["deep"]=deep;b["gap"]=gap;b["objects"]=block;b["closest"]=tag;
                for(auto &pr:first){
                    int changed=0,different=0;
                    for(size_t k=0;k<z.size();k++){
                        changed+=z[k]!=pr[k];
                        different+=std::abs(z[k]-pr[k])>1.e-6;
                    }
                    b["changed"].append(changed);b["different"].append(different);
                }
                j.append(b);first.push_back(z);
            }
            std::cout<<out.write(j)<<std::flush;
        }
    }catch(std::exception &e){std::cerr<<e.what()<<"\n";return 2;}
}

