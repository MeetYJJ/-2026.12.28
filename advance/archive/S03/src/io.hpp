#pragma once
#include "common.hpp"
namespace streamio {
using namespace nbv;
inline JsonV parse(const string &s){
    JsonV v;Json::CharReaderBuilder b;string msg;std::istringstream a(s);
    if(!Json::parseFromStream(b,a,&v,&msg))throw std::runtime_error("expected a line of JSON "+msg);
    return v;
}
template<class F> int run(F f){
    string line;Json::FastWriter writer;
    while(std::getline(std::cin,line)){
        if(line.empty())continue;
        try{
            auto v=f(parse(line));
            std::cout<<writer.write(v)<<std::flush;
        }catch(const std::exception &e){
            std::cerr<<"input failed: "<<e.what()<<"\n";return 1;
        }
    }
    return 0;
}
}
