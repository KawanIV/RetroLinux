#pragma once
#include <algorithm>
#include <cstdint>
// Pause at both ends, bounce smoothly without rasterizing a new string.
// All distances are logical pixels; elapsed time, not frame count, drives it.
namespace marquee {
constexpr std::uint64_t pause_ms=650;
constexpr std::uint64_t speed_px_sec=48;
inline int offset(int distance,std::uint64_t elapsed) {
    if(distance<=0)return 0;
    auto span=(std::uint64_t(distance)*1000+speed_px_sec-1)/speed_px_sec;
    auto period=2*(span+pause_ms);
    auto t=elapsed%period;
    if(t<pause_ms)return 0;
    t-=pause_ms;
    if(t<span)return std::min(distance,int(t*speed_px_sec/1000));
    t-=span;
    if(t<pause_ms)return distance;
    t-=pause_ms;
    return std::max(0,distance-int(t*speed_px_sec/1000));
}
}
