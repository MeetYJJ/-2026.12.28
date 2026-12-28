#pragma once
namespace snake {
inline bool branch(const JsonV&law,double gap,double y){
    auto policy=law["branch"].asString();
    if(policy=="room")return gap>law["threshold"].asDouble();
    if(policy=="inverse")return gap<=law["threshold"].asDouble();
    if(policy=="early")return y<140.;
    if(policy=="late")return y>=140.;
    if(policy=="on")return true; // used only in the identity test
    if(policy=="off")return false;
    throw std::runtime_error("unknown gate");
}
}

