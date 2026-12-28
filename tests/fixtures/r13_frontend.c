#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <dlfcn.h>
#include <time.h>
typedef bool (*env_cb)(unsigned,void*);
typedef void (*video_cb)(const void*,unsigned,unsigned,size_t);
typedef size_t (*batch_cb)(const int16_t*,size_t);
static unsigned frames;
static bool env(unsigned n,void*p){(void)n;(void)p;return true;}
static void video(const void*p,unsigned w,unsigned h,size_t pitch){(void)p;assert(w==16&&h==16&&pitch==32);frames++;}
static size_t audio(const int16_t*p,size_t n){(void)p;return n;}
int main(int argc,char**argv){
    assert(argc==4);
    assert(setenv("RETROLINUX_REAL_CORE",argv[2],1)==0);
    assert(setenv("RETROLINUX_METER_FILE",argv[3],1)==0);
    int fd=open(argv[3],O_CREAT|O_EXCL|O_RDWR,0600);assert(fd>=0);assert(!ftruncate(fd,533*8));close(fd);
    void*h=dlopen(argv[1],RTLD_NOW);if(!h){fprintf(stderr,"%s\n",dlerror());return 2;}
    void(*setenvcb)(env_cb);*(void**)(&setenvcb)=dlsym(h,"retro_set_environment");
    void(*setvideo)(video_cb);*(void**)(&setvideo)=dlsym(h,"retro_set_video_refresh");
    void(*setaudio)(batch_cb);*(void**)(&setaudio)=dlsym(h,"retro_set_audio_sample_batch");
    void(*init)(void),(*run)(void),(*deinit)(void);
    *(void**)(&init)=dlsym(h,"retro_init");*(void**)(&run)=dlsym(h,"retro_run");*(void**)(&deinit)=dlsym(h,"retro_deinit");
    assert(setenvcb&&setvideo&&setaudio&&init&&run&&deinit);
    setenvcb(env);setvideo(video);setaudio(audio);init();
    for(unsigned i=0;i<100000;i++)run();
    deinit();assert(frames==100000);dlclose(h);
    puts("100000 retro_run calls, callbacks forwarded.");
    return 0;
}
