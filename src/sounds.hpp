// Original synthesized UI sounds. No recordings or proprietary audio assets.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
namespace rlsound {
constexpr int rate=22050;
inline std::vector<int16_t> tone(int kind,int volume){
    constexpr double pi=3.141592653589793;
    // Short navigation tick, soft rising confirmation, falling return,
    // page sweep, startup chord and unobtrusive notification.
    constexpr int durations[]={48,115,100,125,440,190,760};
    kind=std::clamp(kind,0,6);volume=std::clamp(volume,0,100);
    const double duration=durations[kind]/1000.0;
    std::vector<int16_t> out(rate*durations[kind]/1000);
    const double amp=volume/100.0*4200;
    double phase=0;
    for(size_t i=0;i<out.size();++i){
        double t=double(i)/rate,u=t/duration;
        double env=std::min(1.0,t/0.008)*std::pow(1-u,1.8);
        double f=kind==0?660:kind==1?440+360*u:kind==2?740-340*u:kind==3?360+480*u:kind==5?580+200*u:392;
        phase+=2*pi*f/rate;
        double signal=std::sin(phase)*0.76+std::sin(phase*2)*0.16;
        if(kind==1||kind==5)signal+=0.08*std::sin(phase*1.5);
        if(kind==4){
            auto voice=[&](double freq,double delay){double age=t-delay;if(age<=0)return 0.0;return std::min(1.0,age/0.03)*std::exp(-age*6)*std::sin(2*pi*freq*age);};
            signal=0.40*voice(392,0)+0.32*voice(523.251,0.065)+0.25*voice(659.255,0.13);
        }
        if(kind==6){
            // Original farewell: warm bell/pluck timbre, two spaced accents
            // over a softly resolving low tone, no sampled OS sound.
            auto bell=[&](double freq,double delay,double decay){
                double age=t-delay;if(age<0)return 0.0;
                double a=std::min(1.0,age/0.018)*std::exp(-age*decay);
                return a*(std::sin(2*pi*freq*age)*0.82+std::sin(2*pi*freq*2.02*age)*0.13+std::sin(2*pi*freq*3.01*age)*0.05);
            };
            signal=0.44*bell(554.365,0,5.4)+0.32*bell(415.305,0.16,4.9)+0.39*bell(277.183,0.35,4.0);
            env=std::min(1.0,t/0.008)*std::min(1.0,(duration-t)/0.09);
        }
        out[i]=static_cast<int16_t>(amp*env*signal);
    }
    return out;
}
}
