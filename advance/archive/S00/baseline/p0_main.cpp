#include "simulation.hpp"
using namespace nbv;
int main(int argc,char **argv){
    try{
        JsonV job;
        if(argc>=2)job=jsonFile(argv[1]);else std::cin>>job;
        JsonV cfg=settingsFor(job,jsonFile(argc>=3?argv[2]:"config/p0.json"));
        Simulator sim(job,cfg);
        if(job.get("method","P0").asString()!="P0")throw std::runtime_error("P0 only");
        Json::FastWriter writer;
        std::cout<<writer.write(sim.run<P0>(cfg["policy"]));
    }catch(const std::exception &ex){std::cerr<<ex.what()<<"\n";return 1;}
}
