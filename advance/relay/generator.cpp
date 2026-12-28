// Mechanical witness and geometry only.
#define main archived_driver
#include "../archive/CUR01/curve/generator.cpp"
#undef main
#include "geometry.inc"
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV&v){
        const auto k=v["type"].asString();
        if(k=="pairport")return group(m,v);
        if(k=="pairslot"||k=="pairrod"||k=="slotpin"||k=="rodpin")
            return ten(m,v,k=="pairrod"||k=="rodpin");
        if(k=="port")return family<Assembly>(m,v);
        if(k=="coil")return family<Sleeve>(m,v);
        throw std::runtime_error("RLY01 unknown family");
    });
}

