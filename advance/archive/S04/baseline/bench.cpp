#include "refine.hpp"
#include "simulation.hpp"

namespace nbv {
JsonV runJob(const JsonV &job,const JsonV &base,const JsonV &cmp){
    JsonV cfg=settingsFor(job,base);
    JsonV opts=cmp;
    if(job.isMember("compare"))merge(opts,job["compare"]);
    string method=job["method"].asString();
    Simulator sim(job,cfg);
    JsonV pol=cfg["policy"];pol["method"]=method;pol["compare"]=opts;
    if(method=="P0")return sim.run<P0>(pol);
    if(method=="P1")return sim.run<P1>(pol);
    if(method=="P2")return sim.run<P2>(pol);
    if(method=="P3")return sim.run<P3>(pol);
    if(method=="ARcascade"){pol["method"]="AR";return sim.run<Cascade<Methods>>(pol);}
    if(method=="ARfast"){pol["method"]="AR";return sim.run<Coarse<Methods>>(pol);}
    if(method=="AReach"){pol["method"]="A";return sim.run<ReachIK>(pol);}
    if(method=="ARwide"){pol["method"]="AR";return sim.run<Methods>(pol);}
    if(method=="Cwide"){pol["method"]="C";return sim.run<Methods>(pol);}
    static const std::set<string> names={"A","AR","B","C","noGuide","randomDir","noNoise","noF","noQ","noFK"};
    if(!names.count(method))throw std::runtime_error("unknown method "+method);
    return sim.run<Methods>(pol);
}
}
using namespace nbv;
int main(int argc,char **argv){
    try{
        JsonV base=jsonFile("config/p0.json"),cmp=jsonFile("config/comparison.json");
        Json::FastWriter writer;
        if(argc>1&&string(argv[1])=="--stream"){
            string line;Json::Reader reader;
            while(std::getline(std::cin,line)){
                JsonV job;
                if(!reader.parse(line,job))throw std::runtime_error(reader.getFormattedErrorMessages());
                std::cout<<writer.write(runJob(job,base,cmp))<<std::flush;
            }
        }else{
            JsonV job;
            if(argc>1)job=jsonFile(argv[1]);else std::cin>>job;
            std::cout<<writer.write(runJob(job,base,cmp));
        }
    }catch(const std::exception &ex){std::cerr<<ex.what()<<"\n";return 1;}
}
