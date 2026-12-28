/* Original synthetic libretro fixture. No commercial ROM, assets or BIOS. */
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef bool (*env_cb)(unsigned,void*);
typedef void (*video_cb)(const void*,unsigned,unsigned,size_t);
typedef size_t (*batch_cb)(const int16_t*,size_t);
static env_cb env; static video_cb video; static batch_cb batch;
static unsigned count; static uint16_t pixels[16*16];static int16_t audio[8];
struct av {struct {unsigned w,h,mw,mh;float aspect;} geometry;struct {double fps,rate;} timing;};
struct info {const char *name,*version,*extensions;bool need_fullpath,block_extract;};
void retro_init(void){count=0;}
void retro_deinit(void){}
unsigned retro_api_version(void){return 1;}
void retro_get_system_info(struct info *p){*p=(struct info){"R13 fixture","1","fixture",false,false};}
void retro_get_system_av_info(struct av *p){*p=(struct av){{16,16,16,16,1},{60,48000}};}
void retro_set_environment(env_cb f){env=f;bool yes=true;if(env)env(18,&yes);}
void retro_set_video_refresh(video_cb f){video=f;}
void retro_set_audio_sample_batch(batch_cb f){batch=f;}
void retro_set_audio_sample(void (*f)(int16_t,int16_t)){(void)f;}
void retro_set_input_poll(void (*f)(void)){(void)f;}
void retro_set_input_state(int16_t (*f)(unsigned,unsigned,unsigned,unsigned)){(void)f;}
void retro_set_controller_port_device(unsigned p,unsigned d){(void)p;(void)d;}
void retro_reset(void){count=0;}
void retro_run(void){count++;if(video)video(count%3?pixels:NULL,16,16,32);if(batch)batch(audio,4);}
size_t retro_serialize_size(void){return sizeof count;}
bool retro_serialize(void *p,size_t n){if(n!=sizeof count)return false;memcpy(p,&count,n);return true;}
bool retro_unserialize(const void *p,size_t n){if(n!=sizeof count)return false;memcpy(&count,p,n);return true;}
void retro_cheat_reset(void){}
void retro_cheat_set(unsigned i,bool e,const char*s){(void)i;(void)e;(void)s;}
bool retro_load_game(const void*p){(void)p;return true;}
bool retro_load_game_special(unsigned t,const void*p,size_t n){(void)t;(void)p;(void)n;return false;}
void retro_unload_game(void){}
unsigned retro_get_region(void){return 0;}
void *retro_get_memory_data(unsigned id){(void)id;return &count;}
size_t retro_get_memory_size(unsigned id){(void)id;return sizeof count;}
