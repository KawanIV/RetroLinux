#pragma once
#include <chrono>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
namespace telemetry {
using Clock=std::chrono::steady_clock;
inline int fd=-1;
inline void init(){
 const char* s=std::getenv("RETROLINUX_DIAG_FD");
 if(!s)return;
 char* end=nullptr;long n=std::strtol(s,&end,10);
 if(!end||*end||n<3||n>100000)return;
 int f=int(n);int flags=fcntl(f,F_GETFL);if(flags<0)return;
 if(fcntl(f,F_SETFL,flags|O_NONBLOCK)<0)return;
 if(fcntl(f,F_SETFD,FD_CLOEXEC)<0)return;
 fd=f;signal(SIGPIPE,SIG_IGN);
}
inline void message(const char* type,const char* name,long long ms=-1){
 if(fd<0)return;
 char line[128];int n=ms<0?std::snprintf(line,sizeof(line),"%s %s\n",type,name):std::snprintf(line,sizeof(line),"%s %s %lld\n",type,name,ms);
 if(n>0&&n<int(sizeof(line))) {auto res=write(fd,line,size_t(n));(void)res;}
}
inline long long elapsed(Clock::time_point at){return std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-at).count();}
struct Span{
 const char* label;Clock::time_point at=Clock::now();
 explicit Span(const char* s,bool announce=false):label(s){if(announce)message("begin",s);}
 ~Span(){message("time",label,elapsed(at));}
};
}
