#include "cover.hpp"
#include "io.hpp"
int main(){
    using namespace snake;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV &in){
        Cloud map(m);
        for(auto &q:in["cloud"])map.add(readVec<3>(q));
        map.build();
        return Blocking(map).examine(readVec<3>(in["p"]),m.goal,in["tol"].asDouble());
    });
}
