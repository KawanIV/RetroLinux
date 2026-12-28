/*
 * RetroLinux R13: transparent libretro ABI relay. No game data or pixels are
 * captured. One monotonic timestamp per retro_run, fixed-size RAM counters.
 * Real core and its callbacks remain the authority (including achievements).
 * The frontend's output/presentation FPS is NOT the game engine's animation FPS.
 */
#define _POSIX_C_SOURCE 200809L
#include <dlfcn.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

typedef bool (*env_cb)(unsigned, void *);
typedef void (*video_cb)(const void *, unsigned, unsigned, size_t);
typedef void (*audio_cb)(int16_t, int16_t);
typedef size_t (*batch_cb)(const int16_t *, size_t);
typedef void (*poll_cb)(void);
typedef int16_t (*state_cb)(unsigned, unsigned, unsigned, unsigned);
struct retro_system_info;
struct retro_game_info;
struct retro_system_av_info {
    struct { unsigned base_width, base_height, max_width, max_height; float aspect_ratio; } geometry;
    struct { double fps, sample_rate; } timing;
};
enum { SEQ, MAGIC, RUNS, INTERVALS, NS_SUM, MIN_NS, MAX_NS, GAPS, VIDEO, DUPLICATE,
       TARGET_MHZ, AUDIO_FRAMES, AUDIO_SHORT, WIDTH, HEIGHT, HW_CONTEXT, ACTIVE_NS,
       WINDOW_COUNT, WINDOW_MIN_MFPS, WINDOW_MAX_MFPS, HIST=32 };
#define BINS 501
#define WORDS (HIST+BINS)
#define SIGNATURE UINT64_C(0x524c4d4554455231)
#define NSEC UINT64_C(1000000000)
static _Atomic uint64_t *m;
static void *core;
static const char *core_path;
static env_cb env;
static video_cb video;
static batch_cb batch;
static uint64_t previous, window_ns, window_frames;
static bool started;
static void ensure(void) {
    if (core) return;
    core_path=getenv("RETROLINUX_REAL_CORE");
    if (!core_path || core_path[0]!='/' || !(core=dlopen(core_path,RTLD_NOW|RTLD_LOCAL))) {
        fputs("RetroLinux: libretro meter: real core unavailable\n",stderr); abort();
    }
    const char *path=getenv("RETROLINUX_METER_FILE");
    if (!path) return;
    int fd=open(path,O_RDWR|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0) return;
    struct stat st;
    if(fstat(fd,&st)==0 && S_ISREG(st.st_mode) && st.st_uid==getuid() && st.st_size==(off_t)(WORDS*sizeof(uint64_t))) {
        void *p=mmap(NULL,WORDS*sizeof(uint64_t),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        if(p!=MAP_FAILED) {
            m=p;
            atomic_store_explicit(&m[MAGIC],SIGNATURE,memory_order_release);
        }
    }
    close(fd);
}
static void *symbol(const char *name) {
    ensure();
    void *p=dlsym(core,name);
    if(!p) { fprintf(stderr,"RetroLinux: missing libretro ABI symbol %s\n",name); abort(); }
    return p;
}
#define FORWARD(ret,name,args,call) ret name args { static ret (*fn) args; if(!fn) *(void **)(&fn)=symbol(#name); return fn call; }
#define STORE(i,v) atomic_store_explicit(&m[i],(uint64_t)(v),memory_order_relaxed)
#define LOAD(i) atomic_load_explicit(&m[i],memory_order_relaxed)
#define ADD(i,v) atomic_fetch_add_explicit(&m[i],(uint64_t)(v),memory_order_relaxed)
static uint64_t now_ns(void) { struct timespec t; if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;return (uint64_t)t.tv_sec*NSEC+t.tv_nsec; }
static void av(const struct retro_system_av_info *info) {
    if(!m || !info)return;
    double fps=info->timing.fps;
    if(fps>=1.0 && fps<=1000.0)STORE(TARGET_MHZ,fps*1000.0+0.5);
    if(info->geometry.base_width<=16384 && info->geometry.base_height<=16384) {
        STORE(WIDTH,info->geometry.base_width);STORE(HEIGHT,info->geometry.base_height);
    }
}
static bool environment(unsigned cmd,void *data) {
    /* Preserve the actual core's path for cores loading supplementary resources. */
    if(cmd==19 && data && core_path) { *(const char **)data=core_path;return true; }
    bool ok=env ? env(cmd,data):false;
    if(ok && m && data) {
        if(cmd==32)av(data); /* RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO */
        if(cmd==14)STORE(HW_CONTEXT,*(const unsigned *)data); /* SET_HW_RENDER */
    }
    return ok;
}
static void frame(const void *data,unsigned width,unsigned height,size_t pitch) {
    if(m) {
        ADD(VIDEO,1);
        if(!data)ADD(DUPLICATE,1); /* intentional repeats, not dropped frames */
        if(width<=16384 && height<=16384) {STORE(WIDTH,width);STORE(HEIGHT,height);}
    }
    if(video)video(data,width,height,pitch);
}
static size_t audio_batch(const int16_t *data,size_t frames) {
    size_t n=batch?batch(data,frames):0;
    if(m) {ADD(AUDIO_FRAMES,frames);if(n<frames)ADD(AUDIO_SHORT,frames-n);}
    return n;
}
void retro_set_environment(env_cb cb) { static void(*fn)(env_cb);if(!fn)*(void**)(&fn)=symbol("retro_set_environment");env=cb;fn(environment); }
void retro_set_video_refresh(video_cb cb) {static void(*fn)(video_cb);if(!fn)*(void**)(&fn)=symbol("retro_set_video_refresh");video=cb;fn(frame);}
void retro_set_audio_sample_batch(batch_cb cb) {static void(*fn)(batch_cb);if(!fn)*(void**)(&fn)=symbol("retro_set_audio_sample_batch");batch=cb;fn(audio_batch);}
void retro_get_system_av_info(struct retro_system_av_info *info) {
    static void(*fn)(struct retro_system_av_info*);if(!fn)*(void**)(&fn)=symbol("retro_get_system_av_info");fn(info);av(info);
}
void retro_run(void) {
    static void(*fn)(void);if(!fn)*(void**)(&fn)=symbol("retro_run");
    if(m) {
        uint64_t now=now_ns();
        ADD(SEQ,1);
        ADD(RUNS,1);
        if(started && now>previous) {
            uint64_t dt=now-previous;
            /* Menu pauses and severe stalls are recorded separately, not hidden
             * inside average FPS. This avoids mistaking a long pause for 1 FPS. */
            if(dt<=NSEC/2) {
                ADD(INTERVALS,1);ADD(NS_SUM,dt);ADD(ACTIVE_NS,dt);
                if(!LOAD(MIN_NS)||dt<LOAD(MIN_NS))STORE(MIN_NS,dt);
                if(dt>LOAD(MAX_NS))STORE(MAX_NS,dt);
                uint64_t bin=(dt+999999)/1000000;if(bin>=BINS)bin=BINS-1;
                ADD(HIST+bin,1);
                window_ns+=dt;window_frames++;
                if(window_ns>=NSEC) {
                    uint64_t fps=window_frames*NSEC*1000/window_ns;
                    if(!LOAD(WINDOW_COUNT)||fps<LOAD(WINDOW_MIN_MFPS))STORE(WINDOW_MIN_MFPS,fps);
                    if(fps>LOAD(WINDOW_MAX_MFPS))STORE(WINDOW_MAX_MFPS,fps);
                    ADD(WINDOW_COUNT,1);window_ns=window_frames=0;
                }
            } else { ADD(GAPS,1);window_ns=window_frames=0; }
        }
        started=true;previous=now;
        fn();
        ADD(SEQ,1);
        return;
    }
    fn();
}
FORWARD(void,retro_init,(void),())
FORWARD(void,retro_deinit,(void),())
FORWARD(unsigned,retro_api_version,(void),())
FORWARD(void,retro_get_system_info,(struct retro_system_info *p),(p))
FORWARD(void,retro_set_audio_sample,(audio_cb cb),(cb))
FORWARD(void,retro_set_input_poll,(poll_cb cb),(cb))
FORWARD(void,retro_set_input_state,(state_cb cb),(cb))
FORWARD(void,retro_set_controller_port_device,(unsigned p,unsigned d),(p,d))
FORWARD(void,retro_reset,(void),())
FORWARD(size_t,retro_serialize_size,(void),())
FORWARD(bool,retro_serialize,(void *p,size_t n),(p,n))
FORWARD(bool,retro_unserialize,(const void *p,size_t n),(p,n))
FORWARD(void,retro_cheat_reset,(void),())
FORWARD(void,retro_cheat_set,(unsigned i,bool e,const char *s),(i,e,s))
FORWARD(bool,retro_load_game,(const struct retro_game_info *p),(p))
FORWARD(bool,retro_load_game_special,(unsigned t,const struct retro_game_info *p,size_t n),(t,p,n))
FORWARD(void,retro_unload_game,(void),())
FORWARD(unsigned,retro_get_region,(void),())
FORWARD(void *,retro_get_memory_data,(unsigned i),(i))
FORWARD(size_t,retro_get_memory_size,(unsigned i),(i))
