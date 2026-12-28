#include "external.hpp"
#include "io.hpp"
int main(int argc,char **argv){
    using namespace bench;
    Model m(jsonFile(argc>1?argv[1]:"config/arm.json"));
    return streamio::run([&](const JsonV &j){return foreign(m,j);});
}
