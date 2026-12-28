#include "scenes.hpp"
#include "io.hpp"
int main(int argc,char **argv){
    using namespace bench;
    Model m(jsonFile(argc>1?argv[1]:"config/arm.json"));
    return streamio::run([&](const JsonV &j){
        if(j.isMember("confirm")){
            auto w=World::parse(j["confirm"]);auto path=parseTrack(m,j["witness"]);
            return verify(m,w,path,j.get("margin",0.).asDouble()).json();
        }
        return create(m,j);
    });
}
