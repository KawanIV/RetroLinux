#include <SDL.h>
#include "telemetry.hpp"
#include "marquee.hpp"
#include "avatars.hpp"
#include "avatar16.hpp"
#include "emblems.hpp"
#include <SDL_ttf.h>
#include <SDL_image.h>
#include <set>
#include <sstream>
#include <sys/stat.h>
#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <csignal>
#include <fstream>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <iostream>
#include <map>
#include <memory>
#include <numeric>
#include <future>
#include <thread>
#include <tuple>
#include <string>
#include <vector>
#include <sys/wait.h>
#include <spawn.h>
extern char **environ;
#include <unistd.h>
namespace fs=std::filesystem;
using std::string;
struct System {string name, sub, folder; SDL_Color accent; std::vector<string> ext;};
const std::array<System,10> systems{{
 {"Nintendinho","Nintendo NES","NES",{237,101,106,255},{".nes",".fds",".zip"}},
 {"Mega Drive","Sega Mega Drive","MegaDrive",{92,167,250,255},{".md",".gen",".smd",".bin",".zip"}},
 {"Super Nintendo","Nintendo SNES","SNES",{169,139,250,255},{".sfc",".smc",".zip"}},
 {"PlayStation","Sony PS1","PS1",{88,205,169,255},{".cue",".chd",".pbp",".m3u",".iso"}},
 {"Master System","Sega Master System","MasterSystem",{244,171,85,255},{".sms",".sg",".zip"}},
 {"Nintendo 64","Nintendo N64","N64",{101,192,112,255},{".n64",".z64",".v64",".zip"}},
 {"Saturn","Sega Saturn","Saturn",{130,159,236,255},{".cue",".chd",".iso",".m3u",".ccd"}},
 {"PlayStation 2","Sony PS2","PS2",{92,127,226,255},{".iso",".chd",".cso",".bin"}},
 {"PlayStation 3","Sony PS3","PS3",{105,125,155,255},{".self",".elf",".iso",".bin"}},
 {"Xbox 360","Microsoft Xbox 360","Xbox360",{116,177,82,255},{".iso",".xex"}}
}};
constexpr int consoleCount=static_cast<int>(systems.size()), columns=5;
SDL_Rect consoleRect(int i){return {48+(i%columns)*238,145+(i/columns)*180,228,160};}
SDL_Rect actionRect(int i){return {48+i*302,535,278,80};}
SDL_Rect powerRect(int i){return {400,266+i*67,480,58};}
SDL_Rect powerConfirmRect(int i){return {400+i*246,435,234,64};}
bool contains(SDL_Rect q,int x,int y){return x>=q.x&&x<q.x+q.w&&y>=q.y&&y<q.y+q.h;}
// Offscreen logical canvas keeps the original 1280x720 layout at any resolution.
SDL_Rect viewport(int width,int height){
 if(width<=0||height<=0)return {0,0,0,0};
 int w=width,h=height;
 if(std::int64_t(width)*720>std::int64_t(height)*1280)w=int(std::int64_t(height)*1280/720);
 else h=int(std::int64_t(width)*720/1280);
 return {(width-w)/2,(height-h)/2,w,h};
}
// The logical layout remains proportional; extend the theme itself into unused screen space.
template<class Copy> bool presentLayout(int width,int height,Copy copy){
 auto dst=viewport(width,height);if(dst.w<=0||dst.h<=0)return false;
 auto band=[&](SDL_Rect source,SDL_Rect target){return target.w<=0||target.h<=0||copy(source,target);};
 if(!band({0,0,1,720},{0,dst.y,dst.x,dst.h})||
    !band({1279,0,1,720},{dst.x+dst.w,dst.y,width-dst.x-dst.w,dst.h})||
    !band({0,0,1280,1},{0,0,width,dst.y})||
    !band({0,719,1280,1},{0,dst.y+dst.h,width,height-dst.y-dst.h}))return false;
 return copy({0,0,1280,720},dst);
}
// Integral source/destination stripe boundaries avoid resampling seams.
bool presentScaledDamage(SDL_Surface* canvas,SDL_Surface* target,SDL_Window* window,int first,int last){
 if(last<first)return true;
 auto v=viewport(target->w,target->h);if(v.h<=0||v.w<=0)return false;
 int step=720/std::gcd(720,v.h);first=(first/step)*step;int end=std::min(720,((last+1+step-1)/step)*step);
 int y=v.y+first*v.h/720,h=(end-first)*v.h/720;
 SDL_Rect source{0,first,1280,end-first},dest{v.x,y,v.w,h};
 if(SDL_BlitScaled(canvas,&source,target,&dest)!=0)return false;
 auto copy=[&](SDL_Rect src,SDL_Rect dst){return dst.w<=0||dst.h<=0||SDL_BlitScaled(canvas,&src,target,&dst)==0;};
 if(!copy({0,first,1,end-first},{0,y,v.x,h})||!copy({1279,first,1,end-first},{v.x+v.w,y,target->w-v.x-v.w,h}))return false;
 int top=y,bottom=y+h;
 if(first==0){if(!copy({0,0,1280,1},{0,0,target->w,v.y}))return false;top=0;}
 if(end==720){if(!copy({0,719,1280,1},{0,v.y+v.h,target->w,target->h-v.y-v.h}))return false;bottom=target->h;}
 SDL_Rect update{0,top,target->w,bottom-top};return SDL_UpdateWindowSurfaceRects(window,&update,1)==0;
}
bool logicalPoint(int width,int height,int& x,int& y){
 auto q=viewport(width,height);
 if(!contains(q,x,y))return false;
 x=int(std::int64_t(x-q.x)*1280/q.w);y=int(std::int64_t(y-q.y)*720/q.h);
 return true;
}
const SDL_Color ink{238,242,249,255}, dim{153,168,190,255}, dark{12,18,28,255}, panel{25,35,51,255}, focus{47,64,84,255};
string lower(string s){for(char& c:s)c=char(std::tolower(static_cast<unsigned char>(c)));return s;}
std::vector<fs::path> games(const fs::path& root,const System& sys){
 std::vector<fs::path> out; std::error_code ec;
 auto dir=root/sys.folder;
 fs::recursive_directory_iterator it(dir,fs::directory_options::skip_permission_denied,ec), end;
 for(;!ec&&it!=end;it.increment(ec)){
  std::error_code e;if(it->is_symlink(e))continue;
  if(it->is_directory(e)){
   auto marker=it->path()/".retrolinux-entry";
   if(fs::is_regular_file(marker,e)&&!fs::is_symlink(marker,e)){std::ifstream f(marker);string line;std::getline(f,line);auto rel=fs::path(line).lexically_normal();auto entry=it->path()/rel;auto ext=lower(entry.extension().string());if(!rel.empty()&&!rel.is_absolute()&&*rel.begin()!=".."&&fs::is_regular_file(entry,e)&&!fs::is_symlink(entry,e)&&std::find(sys.ext.begin(),sys.ext.end(),ext)!=sys.ext.end()){out.push_back(entry);it.disable_recursion_pending();}}
   continue;
  }
  if(!it->is_regular_file(e))continue;
  auto ext=lower(it->path().extension().string());if(sys.folder=="PS3"&&ext==".bin"&&lower(it->path().filename().string())!="eboot.bin")continue;
  if(std::find(sys.ext.begin(),sys.ext.end(),ext)!=sys.ext.end())out.push_back(it->path());
 }
 std::sort(out.begin(),out.end(),[](auto&a,auto&b){return lower(a.filename().string())<lower(b.filename().string());});
 return out;
}
void fill(SDL_Renderer* r, SDL_Rect p,SDL_Color c){SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);SDL_RenderFillRect(r,&p);}
void outline(SDL_Renderer* r, SDL_Rect p,SDL_Color c){SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);for(int i=0;i<3;i++){SDL_RenderDrawRect(r,&p);p.x++;p.y++;p.w-=2;p.h-=2;}}
struct Font{TTF_Font* p; explicit Font(int sz,bool bold=false,bool italic=false):p(nullptr){const char* f=italic?"/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf":bold?"/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf":"/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf";p=TTF_OpenFont(f,sz);if(!p)p=TTF_OpenFont(bold?"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf":"/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",sz);}~Font(){if(p)TTF_CloseFont(p);}};
struct TextImage{SDL_Texture* t;int w,h;uint64_t used;};
using TextKey=std::tuple<TTF_Font*,string,uint32_t>;
std::map<TextKey,TextImage> texts;
size_t textBytes=0;uint64_t textClock=0;
void clearTexts(){for(auto& entry:texts)SDL_DestroyTexture(entry.second.t);texts.clear();textBytes=0;}
void txt(SDL_Renderer* r,TTF_Font* f,const string& s,int x,int y,SDL_Color c,int maxw=10000,int scroll=0){
 if(!f||s.empty()||maxw<=0)return;
 TextKey key{f,s,(uint32_t(c.r)<<24)|(uint32_t(c.g)<<16)|(uint32_t(c.b)<<8)|c.a};
 auto it=texts.find(key);
 if(it==texts.end()){
  SDL_Surface* surface=TTF_RenderUTF8_Blended(f,s.c_str(),c);if(!surface)return;
  auto* t=SDL_CreateTextureFromSurface(r,surface);int w=surface->w,h=surface->h;SDL_FreeSurface(surface);if(!t)return;
  size_t bytes=size_t(w)*h*4;
  while(!texts.empty()&&(texts.size()>=128||textBytes+bytes>4u*1024u*1024u)){
   auto old=std::min_element(texts.begin(),texts.end(),[](auto&a,auto&b){return a.second.used<b.second.used;});
   textBytes-=size_t(old->second.w)*old->second.h*4;SDL_DestroyTexture(old->second.t);texts.erase(old);
  }
  if(bytes>4u*1024u*1024u){SDL_Rect dst{x,y,std::min(w,maxw),h},src{std::clamp(scroll,0,std::max(0,w-dst.w)),0,dst.w,h};SDL_RenderCopy(r,t,&src,&dst);SDL_DestroyTexture(t);return;}
  it=texts.emplace(std::move(key),TextImage{t,w,h,++textClock}).first;textBytes+=bytes;
 }
 auto& im=it->second;im.used=++textClock;SDL_Rect dst{x,y,std::min(im.w,maxw),im.h},src{std::clamp(scroll,0,std::max(0,im.w-dst.w)),0,dst.w,dst.h};SDL_RenderCopy(r,im.t,&src,&dst);
}
// Horizonte: original console-inspired dashboard, no commercial dashboard assets.
const SDL_Color hzBg{245,246,250,255}, hzPanel{225,228,235,255}, hzMuted{82,88,96,255},
                hzLime{132,204,0,255}, hzText{28,32,35,255}, hzEdge{190,195,204,255}, rlGreen{56,121,0,255}, rlWhite{255,255,255,255}, rlDark{25,45,35,255};
SDL_Color shade(SDL_Color c,int n){return {Uint8(std::clamp(int(c.r)*n/100,0,255)),Uint8(std::clamp(int(c.g)*n/100,0,255)),Uint8(std::clamp(int(c.b)*n/100,0,255)),255};}
void line(SDL_Renderer* r,int x1,int y1,int x2,int y2,SDL_Color c){
 SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);SDL_RenderDrawLine(r,x1,y1,x2,y2);
}
void circle(SDL_Renderer* r,int x,int y,int rad,SDL_Color c){
 SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);
 for(int cy=-rad;cy<=rad;cy++){int cx=0;while((cx+1)*(cx+1)+cy*cy<=rad*rad)++cx;SDL_RenderDrawLine(r,x-cx,y+cy,x+cx,y+cy);}
}
SDL_Color hzBackgroundColor(int y){
 if(y>=653)return {224,227,235,255};
 double t=double((y/12)*12)/720;
 return {Uint8(227+21*t),Uint8(229+20*t),Uint8(235+17*t),255};
}
void hzBackground(SDL_Renderer* r){
 for(int y=0;y<720;y+=12)fill(r,{0,y,1280,12},hzBackgroundColor(y));
 fill(r,{0,653,1280,67},{224,227,235,255});
}
#include "visuals.hpp"
#include "sounds.hpp"
SDL_Rect hzCard(int slot){return slot==0?SDL_Rect{48,205,278,245}:slot==1?SDL_Rect{346,172,588,311}:SDL_Rect{954,205,278,245};}
SDL_Rect hzGameRow(int i){return {48,164+i*59,716,51};}
// Deliberately stylised, original media glyphs: cartridge, disc or controller.
// Constructed at native resolution with a handful of filled rectangles/circles.
void mediaGlyph(SDL_Renderer* r,int x,int y,int size,int console,SDL_Color accent){
 const SDL_Color body{211,227,221,255}, screen{27,45,48,255};
 auto q=[&](int a,int b,int w,int h,SDL_Color c){fill(r,{x+a*size/100,y+b*size/100,w*size/100,h*size/100},c);};
 if(console==3||console==6){
  // Disc and central hub.
  circle(r,x+size/2,y+size/2,size*41/100,body);
  circle(r,x+size/2,y+size/2,size*32/100,shade(accent,83));
  circle(r,x+size/2,y+size/2,size*20/100,body);
  circle(r,x+size/2,y+size/2,size*9/100,screen);
  q(69,23,12,7,body);
 }else if(console==5){
  // Generic gamepad, not a reproduction of a commercial controller.
  q(11,33,78,36,body);q(18,22,64,10,body);
  circle(r,x+size*22/100,y+size*64/100,size*15/100,body);
  circle(r,x+size*78/100,y+size*64/100,size*15/100,body);
  q(24,39,9,25,screen);q(16,47,25,9,screen);
  circle(r,x+size*71/100,y+size*43/100,size*6/100,accent);
  circle(r,x+size*82/100,y+size*54/100,size*6/100,screen);
 }else{
  q(20,9,60,76,body);q(13,20,74,58,body);
  q(27,25,46,35,screen);q(31,30,38,23,accent);
  q(28,70,44,15,shade(accent,55));q(36,84,28,5,screen);
  q(35,38,30,6,body);
 }
}
bool boundedBmp(const fs::path& file){
 std::error_code ec;auto bytes=fs::file_size(file,ec);
 if(ec||bytes<54||bytes>8u*1024u*1024u)return false;
 std::ifstream in(file,std::ios::binary);std::array<unsigned char,54> h{};
 if(!in.read(reinterpret_cast<char*>(h.data()),h.size())||h[0]!='B'||h[1]!='M')return false;
 auto u32=[&](int i){return std::uint32_t(h[i])|(std::uint32_t(h[i+1])<<8)|(std::uint32_t(h[i+2])<<16)|(std::uint32_t(h[i+3])<<24);};
 auto w=u32(18),height=u32(22);
 // Only ordinary uncompressed 24/32-bit BMPs, positive dimensions, <=1024x1024.
 return u32(14)>=40&&w>0&&w<=1024&&height>0&&height<=1024&&h[26]==1&&h[27]==0
        &&(h[28]==24||h[28]==32)&&h[29]==0&&u32(30)==0;
}
string readTheme(const fs::path& path){
 if(getenv("RETROLINUX_FORCE_CLASSIC"))return "classic";
 std::error_code ec;if(!fs::exists(path,ec))return ec?"classic":"horizonte";
 std::ifstream in(path);string value;in>>value;return value=="horizonte"?"horizonte":"classic";
}
struct Menu{
 SDL_Window* w; SDL_Window* appsWindow=nullptr; bool appsDirty=true; int secondaryIndex=0; uint64_t displayCheck=0; SDL_Rect primaryBounds{},appsBounds{}; SDL_Renderer* r; SDL_Surface* canvas; SDL_Renderer* gpu=nullptr;SDL_Texture* gpuFrame=nullptr; std::vector<unsigned char> presented;int lastTargetW=0,lastTargetH=0;bool forcePresent=true;bool frameOk=false; int frameFailures=0; bool fatalFrame=false; Font big{38,true}, medium{24}, small{18}, nav{22}, logoFont{23,true,true}, labelFont{26}, compactFont{21}, titleFont{31,true};
 fs::path root,themeFile; string theme; int lastConsole=0; int home=0,system=-1,selected=0,offset=0; bool dirty=true,done=false,windowed=false,power=false; bool powerConfirm=false; int confirmIndex=0,pendingPower=0; pid_t powerPid=-1; uint64_t powerRequestedAt=0,powerSoundUntil=0; bool powerWaitNotice=false,powerLaunchPending=false;
 string status; fs::path coverKey; SDL_Texture* cover=nullptr; int coverW=0,coverH=0; std::vector<fs::path> list; std::map<SDL_JoystickID,SDL_GameController*> pads; pid_t child=-1; int axis=0,controllerThreshold=22000; uint64_t controllerTestBackAt=0;
 Menu(SDL_Window* win,SDL_Renderer* ren,SDL_Surface* surface,fs::path p,bool winmode,fs::path preference):w(win),r(ren),canvas(surface),root(std::move(p)),themeFile(std::move(preference)),theme(readTheme(themeFile)),windowed(winmode){loadProfile();for(int i=1;i<4;i++)playerSlots[i].profile.clear();writeLocal(configBase()/"player-profiles",activeProfile+"\n\n\n\n");for(int i=0;i<SDL_NumJoysticks();i++)connect(i);}
 ~Menu(){if(appsWindow)SDL_DestroyWindow(appsWindow);stopMusic();if(audio)SDL_CloseAudioDevice(audio);endMotion();closePads();clearCover();clearPictures();clearAvatarTextures();clearTexts();}
 #include "dashboard.hpp"
 void clearCover(){if(cover)SDL_DestroyTexture(cover);cover=nullptr;coverKey.clear();}
 bool drawCover(const fs::path& rom,SDL_Rect area){
  auto path=root.parent_path()/"Capas"/systems[system].folder/(rom.stem().string()+".bmp");
  if(path!=coverKey){
   clearCover();coverKey=path;
   if(boundedBmp(path)){
    if(auto* image=SDL_LoadBMP(path.c_str())){
     coverW=image->w;coverH=image->h;cover=SDL_CreateTextureFromSurface(r,image);SDL_FreeSurface(image);
    }
   }
  }
  if(!cover)return false;
  int width=area.w,height=area.h;
  if(std::int64_t(width)*coverH>std::int64_t(height)*coverW)width=int(std::int64_t(height)*coverW/coverH);
  else height=int(std::int64_t(width)*coverH/coverW);
  SDL_Rect dst{area.x+(area.w-width)/2,area.y+(area.h-height)/2,width,height};
  return SDL_RenderCopy(r,cover,nullptr,&dst)==0;
 }
 bool modern() const{return theme=="horizonte"||profileOverlay;}
 int shownConsole() const{return home<consoleCount?home:lastConsole;}
 int cardConsole(int slot) const{return (shownConsole()+slot-1+consoleCount)%consoleCount;}
 int pageSize() const{return modern()?7:8;}
 void reloadTheme(){auto old=theme;theme=readTheme(themeFile);if(old!=theme){profileOverlay=false;screen=0;dashIndex=0;system=-1;home=0;}if(home<consoleCount)lastConsole=home;dirty=true;}
 void ensureVisible(){
  int rows=pageSize();selected=std::clamp(selected,0,std::max(0,int(list.size())-1));
  offset=std::clamp(offset,0,std::max(0,int(list.size())-rows));
  if(selected<offset)offset=selected;
  if(selected>=offset+rows)offset=selected-rows+1;
 }

 void connect(int i){if(!SDL_IsGameController(i)){
   SDL_Joystick* j=SDL_JoystickOpen(i);if(j){char guid[33]{};SDL_JoystickGetGUIDString(SDL_JoystickGetGUID(j),guid,sizeof(guid));int buttons=SDL_JoystickNumButtons(j),axes=SDL_JoystickNumAxes(j),hats=SDL_JoystickNumHats(j);
    if(buttons>=4&&(hats>0||axes>=2)){string mapping=string(guid)+",Controle USB genérico,a:b0,b:b1,x:b2,y:b3,";if(buttons>=8)mapping+="leftshoulder:b4,rightshoulder:b5,";if(buttons>=10)mapping+="back:b8,start:b9,";else if(buttons>=8)mapping+="back:b6,start:b7,";if(axes>=2)mapping+="leftx:a0,lefty:a1,";if(hats>0)mapping+="dpup:h0.1,dpright:h0.2,dpdown:h0.4,dpleft:h0.8,";SDL_GameControllerAddMapping(mapping.c_str());}SDL_JoystickClose(j);
   }}if(SDL_IsGameController(i)){auto* c=SDL_GameControllerOpen(i);if(c){auto id=SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(c));if(pads.count(id))SDL_GameControllerClose(c);else {pads[id]=c;assignPad(id,c);if(!windowed)notify("Controle conectado");}}}dirty=true;}
 void closePads(){for(auto& p:pads){SDL_GameControllerClose(p.second);releasePad(p.first);}pads.clear();axis=0;}
 void refresh(){if(modern()){libraryStale=true;forceScan=true;dashRefresh();return;}if(system>=0){clearCover();list=games(root,systems[system]);ensureVisible();}dirty=true;}
 void start(std::vector<string> args){
  telemetry::Span span("abrir_aplicativo",true);inputPending=false;
  if(child>0||!pendingLaunch.empty())return;
  if(modern()&&uiMode!="max"&&!windowed&&args[0]!="systemctl"){
   beginTileMotion();if(motionDuration){pendingLaunch=std::move(args);dirty=true;return;}
  }
  startNow(std::move(args));
 }
 void startNow(std::vector<string> args){
  stopMusic();if(appsWindow)SDL_HideWindow(appsWindow);if(!launchWaiting)endMotion();if(audio){SDL_CloseAudioDevice(audio);audio=0;}
  clearPictures();clearAvatarTextures();clearTexts();presented.clear();forcePresent=true;
  if(args[0]=="retrolinux-app")libraryStale=true;
  if(args[0]=="retrolinux-app"||args[0]=="retrolinux-webapp"||args[0]=="retrolinux-r12-panel"||args[0]=="retrolinux-import-panel"||args[0]=="retrolinux-import"||args[0]=="retrolinux-remote"||args[0]=="retrolinux-profiles")args.insert(args.begin(),"retrolinux-pad-pointer");
  // Apply the native theme only to settings and applications, never RetroArch.
  if(modern()&&args[0]!="systemctl"&&!(args[0]=="retrolinux-emulators"&&args.size()>1&&(args[1]=="--launch"||args[1]=="--menu"))){
   args.insert(args.begin(),"retrolinux-themed");
  }
  std::vector<char*> argv;for(auto& a:args)argv.push_back(a.data());argv.push_back(nullptr);
  if(!windowed&&args[0]=="retrolinux-emulators"){
   string mapping;
#if SDL_VERSION_ATLEAST(2,24,0)
   for(int i=0;i<4;i++){auto it=pads.find(playerSlots[i].id);if(it==pads.end())continue;const char* path=SDL_JoystickPath(SDL_GameControllerGetJoystick(it->second));if(path)mapping+=std::to_string(i)+"\t"+playerSlots[i].guid+"\t"+encode(path)+"\n";}
#endif
   writeLocal(configBase()/"session-controller-map",mapping);
  }
  comboStart=comboSelect=comboUsed=false;closePads();if(SDL_GetWindowFlags(w)&SDL_WINDOW_FULLSCREEN){SDL_MinimizeWindow(w);launchWaiting=false;endMotion();}pid_t p=-1;
  posix_spawnattr_t attr;int rc=posix_spawnattr_init(&attr);
  if(rc==0){sigset_t signals;sigemptyset(&signals);sigaddset(&signals,SIGPIPE);posix_spawnattr_setsigdefault(&attr,&signals);posix_spawnattr_setflags(&attr,POSIX_SPAWN_SETSIGDEF);rc=posix_spawnp(&p,argv[0],nullptr,&attr,argv.data(),environ);posix_spawnattr_destroy(&attr);}
  if(rc!=0){launchWaiting=false;endMotion();status="Não foi possível abrir o aplicativo.";restore();return;}child=p;char childState[64];std::snprintf(childState,sizeof(childState),"child tela_%d %d",modern()?screen:10+system,int(child));telemetry::message("beat",childState);status.clear();
 }
 void restore(){profilePointer(-1,-1);if(appsWindow){SDL_ShowWindow(appsWindow);appsDirty=true;}launchWaiting=false;endMotion();forcePresent=true;SDL_RestoreWindow(w);SDL_ShowWindow(w);SDL_RaiseWindow(w);SDL_SetWindowInputFocus(w);for(int i=0;i<SDL_NumJoysticks();i++)connect(i);SDL_FlushEvents(SDL_KEYDOWN,SDL_KEYUP);SDL_FlushEvents(SDL_CONTROLLERAXISMOTION,SDL_CONTROLLERBUTTONUP);dirty=true;}
 bool liveInstallerAvailable()const{static const bool live=[](){std::error_code ec;return fs::exists("/run/live/medium/live/filesystem.squashfs",ec);}();return live;}
 bool powerHasInstaller()const{return liveInstallerAvailable()||(windowed&&previewData);}
 bool powerHasSuspend()const{if(readLine(configBase()/"suspend-enabled")!="true")return false;auto state=readLine("/sys/power/state");return state.find("mem")!=string::npos||state.find("freeze")!=string::npos;}
 int powerItemCount()const{return 3+int(powerHasInstaller())+int(powerHasSuspend());}
 bool selectedSuspend()const{return selected==3+int(powerHasInstaller())&&powerHasSuspend();}
 SDL_Rect powerRow(int i)const{return powerItemCount()>4?SDL_Rect{400,266+i*57,480,50}:powerRect(i);}

 void powerFailure(){pendingPower=0;powerLaunchPending=false;powerPid=-1;powerWaitNotice=false;power=true;powerConfirm=false;selected=0;if(appsWindow){SDL_ShowWindow(appsWindow);appsDirty=true;}notify("Não foi possível encerrar o sistema");status="O sistema recusou a operação de energia.";dirty=true;}
 void requestPower(int action){
  if(action!=1&&action!=2)return;
  if(windowed){status="Operação de energia bloqueada no modo de desenvolvimento.";dirty=true;return;}
  if(pendingPower||child>0||!pendingLaunch.empty())return;
  pendingPower=action;powerLaunchPending=true;powerRequestedAt=millis();powerWaitNotice=false;power=false;powerConfirm=false;returnStart=0;endMotion();stopMusic();
  if(audio)SDL_ClearQueuedAudio(audio);
  if(appsWindow)SDL_HideWindow(appsWindow);
  dirty=true;forcePresent=true;draw();
  playTone(6);
  powerSoundUntil=std::max(millis()+uint64_t((audio&&SDL_GetQueuedAudioSize(audio)>0)?880:0),powerRequestedAt+uint64_t(uiMode=="max"?0:1080));
 }
 void poll(){if(pendingPower){
   if(powerLaunchPending&&millis()>=powerSoundUntil){
    powerLaunchPending=false;dirty=true;if(audio){SDL_CloseAudioDevice(audio);audio=0;}
    char* argv[]={const_cast<char*>("systemctl"),const_cast<char*>("--no-block"),const_cast<char*>(pendingPower==1?"reboot":"poweroff"),nullptr};
    if(posix_spawnp(&powerPid,argv[0],nullptr,nullptr,argv,environ)!=0){powerFailure();return;}
   }
   if(powerPid>0){int st=0;pid_t p=waitpid(powerPid,&st,WNOHANG);if(p==powerPid){powerPid=-1;if(!WIFEXITED(st)||WEXITSTATUS(st)!=0){powerFailure();return;}}else if(p<0){powerFailure();return;}}
   if(!powerWaitNotice&&millis()-powerRequestedAt>=60000){powerWaitNotice=true;dirty=true;}
   return;
  }
  tickMusic();if(child<=0)return;int st=0;pid_t p=waitpid(child,&st,WNOHANG);if(p==child){telemetry::Span span("retorno_aplicativo",true);telemetry::message("exit","aplicativo",WIFEXITED(st)?WEXITSTATUS(st):128+WTERMSIG(st));child=-1;if(!WIFEXITED(st)||WEXITSTATUS(st)!=0){notify("Aplicativo encerrado com erro");}if(!WIFEXITED(st)||WEXITSTATUS(st)!=0)status="Aplicativo encerrado com erro. Confira os arquivos e a configuração.";reloadTheme();loadProfile();if(modern())dashRefresh();ensureVisible();restore();if(modern()&&uiMode!="max"&&!windowed){returnStart=millis();dirty=true;}}}
 void move(int dx,int dy){
  if(dx||dy)playTone(0);
  if(power){if(powerConfirm){if(dx||dy){confirmIndex=1-confirmIndex;dirty=true;}return;}if(dx||dy){selected=(selected+(dx?dx:dy)+powerItemCount())%powerItemCount();dirty=true;}return;}
  if(modern()){dashMove(dx,dy);return;}
  if(system<0){
   int row=home<consoleCount?home/columns:2;
   int col=home<consoleCount?home%columns:home-consoleCount;
   if(dy)row=(row+dy+3)%3;
   int count=row==2?4:row==1?consoleCount-columns:columns;
   col=std::min(col,count-1);
   if(dx)col=(col+dx+count)%count;
   home=row==2?consoleCount+col:row*columns+col;
  }
  else if(!list.empty()){selected=std::clamp(selected+dy+dx*pageSize(),0,int(list.size())-1);ensureVisible();}
  dirty=true;
 }
 void back(){playTone(2);if(power){if(powerConfirm){powerConfirm=false;dirty=true;return;}power=false;selected=0;}else if(modern()){dashBack();return;}else if(system>=0){system=-1;list.clear();clearCover();}else if(windowed)done=true;status.clear();dirty=true;}
 void activate(){
  playTone(1);status.clear();
  if(power){
   if(!powerConfirm){if(selected==0){power=false;dirty=true;return;}if(selected==3&&powerHasInstaller()){power=false;selected=0;endMotion();if(windowed||!liveInstallerAvailable()){status="Instalação disponível somente ao iniciar pela mídia Live.";dirty=true;return;}start({"retrolinux-install-menu"});return;}powerConfirm=true;confirmIndex=0;beginMicro();dirty=true;return;}
   if(confirmIndex==0){powerConfirm=false;dirty=true;return;}
   bool suspend=selectedSuspend();int action=selected;powerConfirm=false;power=false;selected=0;if(suspend){if(windowed)notify("Suspensão bloqueada no modo de desenvolvimento.");else start({"systemctl","suspend"});}else requestPower(action);dirty=true;return;
  }
  if(modern()){dashActivate();return;}
  if(system<0){
   if(home<consoleCount){lastConsole=home;system=home;selected=offset=0;refresh();}
   else if(home==consoleCount)start({"retrolinux-app","files",root.parent_path().string()});
   else if(home==consoleCount+1)start({"retrolinux-app","browser"});
   else if(home==consoleCount+2)start({"retrolinux-settings"});
   else{power=true;selected=0;dirty=true;}
  }else if(!list.empty()){
   start({"retrolinux-emulators","--launch",systems[system].folder,list[selected].string()});
  }
 }
 telemetry::Clock::time_point inputAt{};
 bool inputPending=false;
 void event(const SDL_Event& e){
  if(child<=0&&(e.type==SDL_KEYDOWN||e.type==SDL_CONTROLLERBUTTONDOWN||e.type==SDL_MOUSEBUTTONDOWN)){inputAt=telemetry::Clock::now();inputPending=true;}
  telemetry::Span span("evento");
  if(pendingPower){if(e.type==SDL_WINDOWEVENT){forcePresent=true;dirty=true;}return;}
  if(power&&e.type==SDL_KEYDOWN&&e.key.repeat)return;
  if(child>0){if(launchWaiting&&e.type==SDL_WINDOWEVENT&&e.window.event==SDL_WINDOWEVENT_FOCUS_LOST){launchWaiting=false;endMotion();telemetry::message("time","janela_app_foco",millis()-launchAt);}return;}
  if(e.type==SDL_CONTROLLERBUTTONDOWN||(e.type==SDL_CONTROLLERAXISMOTION&&abs(e.caxis.value)>controllerThreshold)){
   usingPad=true;
   if((nativeEditing||searching||(appEditing&&appStage<2))&&!keyboardLatched){keyboardLatched=true;telemetry::message("time","keyboard_open",0);keyboardIndex=0;keyboardAxis=0;dirty=true;return;}
  }else if(e.type==SDL_KEYDOWN){usingPad=false;}else if(e.type==SDL_MOUSEBUTTONDOWN&&!keyboardActive()){usingPad=false;}
  if(!pendingLaunch.empty()||bootMotion){if((e.type==SDL_KEYDOWN&&e.key.keysym.sym==SDLK_ESCAPE)||(e.type==SDL_CONTROLLERBUTTONDOWN&&e.cbutton.button==SDL_CONTROLLER_BUTTON_B)){pendingLaunch.clear();endMotion();dirty=true;}return;}
  if(e.type==SDL_DISPLAYEVENT){telemetry::message("time","display_changed",0);displayCheck=0;dirty=true;return;}
  if(appsWindow){Uint32 id=SDL_GetWindowID(appsWindow);
   if(e.type==SDL_WINDOWEVENT&&e.window.windowID==id){if(e.window.event==SDL_WINDOWEVENT_EXPOSED||e.window.event==SDL_WINDOWEVENT_SIZE_CHANGED){appsDirty=true;dirty=true;}return;}
   if((e.type==SDL_MOUSEMOTION&&e.motion.windowID==id)||(e.type==SDL_MOUSEBUTTONDOWN&&e.button.windowID==id)){
    if(appEditing||nativeEditing||nativeChoosing||power||wifiPending)return;
    int x=e.type==SDL_MOUSEMOTION?e.motion.x:e.button.x,y=e.type==SDL_MOUSEMOTION?e.motion.y:e.button.y,ww,hh;SDL_GetWindowSize(appsWindow,&ww,&hh);
    if(logicalPoint(ww,hh,x,y))for(int i=0;i<int(appEntries.size());i++)if(contains(appTile(i),x,y)){
      if(secondaryIndex!=i){secondaryIndex=i;appsDirty=true;dirty=true;}
      if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT){screen=6;dashIndex=i;dirty=true;activateApp();SDL_RaiseWindow(w);}break;
    }return;
   }
  }
  if(e.type==SDL_MOUSEMOTION){
   int x=e.motion.x,y=e.motion.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);
   if(!logicalPoint(ww,hh,x,y))x=y=-1;
   profilePointer(x,y);
  }else if(e.type==SDL_KEYDOWN||e.type==SDL_CONTROLLERBUTTONDOWN||(e.type==SDL_CONTROLLERAXISMOTION&&abs(e.caxis.value)>controllerThreshold)||e.type==SDL_MOUSEBUTTONDOWN){
   profilePointer(-1,-1);
  }
  if(e.type==SDL_QUIT){if(windowed)done=true;return;}
  if(e.type==SDL_WINDOWEVENT){if(e.window.event==SDL_WINDOWEVENT_LEAVE||e.window.event==SDL_WINDOWEVENT_FOCUS_LOST)profilePointer(-1,-1);if(e.window.event==SDL_WINDOWEVENT_EXPOSED||e.window.event==SDL_WINDOWEVENT_SIZE_CHANGED||e.window.event==SDL_WINDOWEVENT_RESTORED){forcePresent=true;dirty=true;}return;}
  if(e.type==SDL_CONTROLLERDEVICEADDED||e.type==SDL_JOYDEVICEADDED){connect(e.cdevice.which);telemetry::message("time","controller_connected",0);return;}
  if(e.type==SDL_CONTROLLERDEVICEREMOVED){auto it=pads.find(e.cdevice.which);if(it!=pads.end()){SDL_GameControllerClose(it->second);pads.erase(it);}releasePad(e.cdevice.which);telemetry::message("time","controller_disconnected",0);axis=0;comboStart=comboSelect=comboUsed=false;dirty=true;return;}
  if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.windowID==SDL_GetWindowID(w)&&!(SDL_GetWindowFlags(w)&SDL_WINDOW_INPUT_FOCUS))SDL_SetWindowInputFocus(w);
  if(wizardIntroActive()){
   // A press skips the presentation, never selects the first setup option too.
   if((e.type==SDL_KEYDOWN&&!e.key.repeat&&(e.key.keysym.sym==SDLK_RETURN||e.key.keysym.sym==SDLK_KP_ENTER||e.key.keysym.sym==SDLK_ESCAPE))||
      (e.type==SDL_CONTROLLERBUTTONDOWN&&(e.cbutton.button==SDL_CONTROLLER_BUTTON_A||e.cbutton.button==SDL_CONTROLLER_BUTTON_B))||
      (e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT))skipWizardIntro();
   return;
  }
  if(wizardStageMotion)return;
  if(!power&&screen==7&&nativePage=="controller-test"){
   if(e.type==SDL_CONTROLLERBUTTONDOWN||e.type==SDL_CONTROLLERBUTTONUP||e.type==SDL_CONTROLLERAXISMOTION){
    if(e.type==SDL_CONTROLLERBUTTONDOWN&&e.cbutton.button==SDL_CONTROLLER_BUTTON_B)controllerTestBackAt=millis();
    if(e.type==SDL_CONTROLLERBUTTONUP&&e.cbutton.button==SDL_CONTROLLER_BUTTON_B){if(controllerTestBackAt&&millis()-controllerTestBackAt>=600)back();controllerTestBackAt=0;}
    dirty=true;return;
   }
  }
  if(!power){
   if(!nativeModalActive()&&!nativeEditing&&!appEditing&&!searching&&!nativeChoosing&&playerChord(e))return;
   bool shortcut=(e.type==SDL_KEYDOWN&&(e.key.keysym.sym==SDLK_F8||e.key.keysym.sym==SDLK_F10))
    ||((e.type==SDL_CONTROLLERBUTTONDOWN||e.type==SDL_CONTROLLERBUTTONUP)&&(e.cbutton.button==SDL_CONTROLLER_BUTTON_START||e.cbutton.button==SDL_CONTROLLER_BUTTON_BACK));
   if((modern()||shortcut||nativeEditing||appEditing||searching||nativeChoosing)&&dashEvent(e))return;
  }
  if(e.type==SDL_KEYDOWN){switch(e.key.keysym.sym){case SDLK_UP:move(0,-1);break;case SDLK_DOWN:move(0,1);break;case SDLK_LEFT:move(-1,0);break;case SDLK_RIGHT:move(1,0);break;case SDLK_RETURN:case SDLK_KP_ENTER:if(!e.key.repeat)activate();break;case SDLK_ESCAPE:back();break;case SDLK_F5:refresh();break;default:break;}return;}
  if(e.type==SDL_CONTROLLERBUTTONDOWN){switch(e.cbutton.button){case SDL_CONTROLLER_BUTTON_DPAD_UP:move(0,-1);break;case SDL_CONTROLLER_BUTTON_DPAD_DOWN:move(0,1);break;case SDL_CONTROLLER_BUTTON_DPAD_LEFT:move(-1,0);break;case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:move(1,0);break;case SDL_CONTROLLER_BUTTON_A:activate();break;case SDL_CONTROLLER_BUTTON_B:back();break;case SDL_CONTROLLER_BUTTON_Y:refresh();break;default:break;}}
  if(e.type==SDL_CONTROLLERAXISMOTION&&(e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTX||e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTY)){int v=e.caxis.value;int k=(e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTX?1:2)*(v>0?1:-1);if(abs(v)<std::min(10000,controllerThreshold*2/3)){axis=0;}else if(abs(v)>controllerThreshold&&axis!=k){axis=k;move(abs(k)==1?(k>0?1:-1):0,abs(k)==2?(k>0?1:-1):0);}}
  if(e.type==SDL_MOUSEMOTION){int x=e.motion.x,y=e.motion.y,width,height;SDL_GetWindowSize(w,&width,&height);if(!logicalPoint(width,height,x,y))return;
   int old=power||system>=0?selected:home;
   if(power&&powerConfirm){for(int i=0;i<2;i++)if(contains(powerConfirmRect(i),x,y)&&confirmIndex!=i){confirmIndex=i;dirty=true;}return;}
   if(power&&!powerConfirm){for(int i=0;i<powerItemCount();i++)if(contains(powerRow(i),x,y))selected=i;}
   else if(!power&&system<0){for(int i=0;i<consoleCount;i++)if(contains(consoleRect(i),x,y))home=i;for(int i=0;i<4;i++)if(contains(actionRect(i),x,y))home=consoleCount+i;}
   else if(!power&&x>=48&&x<1232&&y>=150&&y<150+8*57){int n=offset+(y-150)/57;if(n<int(list.size()))selected=n;}
   if(old!=(power||system>=0?selected:home))dirty=true;return;}
  if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT){int x=e.button.x,y=e.button.y; int width,height;SDL_GetWindowSize(w,&width,&height);if(!logicalPoint(width,height,x,y))return;
   if(power){if(powerConfirm){for(int i=0;i<2;i++)if(contains(powerConfirmRect(i),x,y)){confirmIndex=i;activate();return;}return;}for(int i=0;i<powerItemCount();i++)if(contains(powerRow(i),x,y)){selected=i;activate();return;}return;}
   if(system<0){
    for(int i=0;i<consoleCount;i++)if(contains(consoleRect(i),x,y)){home=i;activate();return;}
    for(int i=0;i<4;i++)if(contains(actionRect(i),x,y)){home=consoleCount+i;activate();return;}}
   else if(x>=48&&x<1232&&y>=150&&y<150+8*57){int n=offset+(y-150)/57;if(n<int(list.size())){selected=n;activate();}}
  }
 }
 void tickDisplays(){
  if(windowed||pendingPower||child>0||bootMotion||wizardIntroActive()||millis()<displayCheck)return;
  displayCheck=millis()+1000;
  SDL_Rect b{};if(SDL_GetDisplayBounds(0,&b)!=0||b.w<=0||b.h<=0)return;
  if(!SDL_RectEquals(&b,&primaryBounds)){primaryBounds=b;if(!(SDL_GetWindowFlags(w)&SDL_WINDOW_FULLSCREEN)){SDL_SetWindowPosition(w,b.x,b.y);SDL_SetWindowSize(w,b.w,b.h);}forcePresent=true;dirty=true;}
  SDL_Rect a{};bool extended=false;
  for(int i=1;modern()&&!wizardPage()&&i<SDL_GetNumVideoDisplays();i++){if(SDL_GetDisplayBounds(i,&a)==0&&a.w>0&&a.h>0&&!SDL_HasIntersection(&b,&a)){extended=true;break;}}
  if(extended&&appsWindow){static uint64_t nextAppsRefresh=0;if(millis()>=nextAppsRefresh){nextAppsRefresh=millis()+30000;appsDirty=true;dirty=true;}}
  if(!extended){if(appsWindow){SDL_DestroyWindow(appsWindow);appsWindow=nullptr;}return;}
  if(!appsWindow){appsWindow=SDL_CreateWindow("RetroLinux • Apps",a.x,a.y,a.w,a.h,SDL_WINDOW_BORDERLESS);if(appsWindow){appsBounds=a;loadApps();appsDirty=true;dirty=true;SDL_RaiseWindow(w);SDL_SetWindowInputFocus(w);}}
  else if(!SDL_RectEquals(&a,&appsBounds)){appsBounds=a;SDL_SetWindowPosition(appsWindow,a.x,a.y);SDL_SetWindowSize(appsWindow,a.w,a.h);appsDirty=true;dirty=true;}
 }
 void draw(){if((child>0&&!launchWaiting)||!dirty)return;telemetry::Span span("quadro");auto frameClock=telemetry::Clock::now();dirty=false;if(modern()){if(!(nextFrame&&motionDuration>0&&!bootMotion))dashDraw();}else{
  fill(r,{0,0,1280,720},dark);
  txt(r,big.p,system<0?"RetroLinux":systems[system].name,48,35,ink);
  txt(r,small.p,pads.empty()?"Teclado / mouse":"Controle conectado",985,54,dim,250);
  if(system<0){
   txt(r,small.p,"Escolha um console",48,103,dim);
   for(int i=0;i<consoleCount;i++){auto& s=systems[i];SDL_Rect q=consoleRect(i);fill(r,q,home==i?focus:panel);fill(r,{q.x,q.y,7,q.h},s.accent);if(home==i)outline(r,q,s.accent);txt(r,medium.p,s.name,q.x+20,q.y+34,ink,q.w-34);txt(r,small.p,s.sub,q.x+20,q.y+81,dim,q.w-34);}
   const char* labels[]={"Arquivos","Navegador","Configurações","Energia"};for(int i=0;i<4;i++){SDL_Rect q=actionRect(i);fill(r,q,home==consoleCount+i?focus:panel);if(home==consoleCount+i)outline(r,q,ink);txt(r,medium.p,labels[i],q.x+20,q.y+24,ink);}
  }else{
   txt(r,small.p,std::to_string(list.size())+" jogos encontrados  |  Y / F5: atualizar",48,103,dim);
   if(list.empty()){txt(r,medium.p,"Nenhum jogo encontrado",48,179,ink);txt(r,small.p,"Copie seus jogos para: "+(root/systems[system].folder).string(),48,226,dim,1180);}
   for(int i=offset;i<std::min(int(list.size()),offset+8);i++){int y=150+(i-offset)*57;SDL_Rect q{48,y,1184,50};fill(r,q,selected==i?focus:panel);if(selected==i)outline(r,q,systems[system].accent);txt(r,small.p,list[i].filename().string(),70,y+14,ink,1138);}
  }
  if(!status.empty())txt(r,small.p,status,48,641,{255,171,133,255},1180);
  txt(r,small.p,"Direcional / setas: navegar   •   A / Enter: abrir   •   B / Esc: voltar",48,676,dim,1180);
  }
  if(power){
   SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{0,0,1280,720},{10,20,14,155});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
   if(microStart){double t=ease(double(millis()-microStart)/180.0);int h=std::max(1,int(430*t));SDL_Rect clip{365,392-h/2,550,h};SDL_RenderSetClipRect(r,&clip);}
   fill(r,{365,177,550,430},hzBg);fill(r,{365,177,550,82},hzPanel);
   icon(r,"power",397,195,42,rlGreen,hzPanel);txt(r,medium.p,powerConfirm?"Confirmar operação":"Energia",456,204,hzText);
   if(powerConfirm){
    centerText(titleFont.p,selectedSuspend()?"Suspender o RetroLinux?":selected==1?"Reiniciar o RetroLinux?":"Desligar o RetroLinux?",{390,294,500,46},hzText);
    centerText(small.p,selectedSuspend()?"Confirme para suspender o computador.":"Confirme para encerrar a sessão atual.",{390,355,500,40},hzMuted);
    for(int i=0;i<2;i++){auto q=powerConfirmRect(i);fill(r,q,confirmIndex==i?rlGreen:hzPanel);centerText(medium.p,i==0?"Cancelar":selectedSuspend()?"Suspender":selected==1?"Reiniciar":"Desligar",q,confirmIndex==i?rlWhite:hzText);}
    txt(r,small.p,"A / Enter: selecionar   •   B / Esc: cancelar",400,560,hzMuted,490);
   }else{
    std::vector<string> labels={"Voltar","Reiniciar","Desligar"},symbols={"back","refresh","power"};
    if(powerHasInstaller()){labels.push_back("Instalar no computador");symbols.push_back("install");}
    if(powerHasSuspend()){labels.push_back("Suspender");symbols.push_back("sleep");}
    for(int i=0;i<int(labels.size());i++){auto q=powerRow(i);fill(r,q,selected==i?rlGreen:hzPanel);icon(r,symbols[i],q.x+18,q.y+(q.h-40)/2,40,selected==i?rlWhite:hzText,selected==i?rlGreen:hzPanel);txt(r,medium.p,labels[i],q.x+78,q.y+(q.h-30)/2,selected==i?rlWhite:hzText,q.w-90);}
    txt(r,small.p,"A / Enter: selecionar   •   B / Esc: voltar",400,560,hzMuted,490);
   }
   SDL_RenderSetClipRect(r,nullptr);
  }
  drawFocus();drawWizardIntro();drawMotion();drawReturn();if(!power)drawNativeModal();if(modern()&&!bootMotion&&!launchWaiting&&!power)drawKeyboard();if(!bootMotion&&!launchWaiting)drawToast();
  if(pendingPower){
   double age=uiMode=="max"||!powerLaunchPending?1080.0:double(millis()-powerRequestedAt);
   double fade=ease(age/280.0);
   SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);
   for(int y=0;y<720;y+=12){auto c=hzBackgroundColor(y);c.a=Uint8(255*fade);fill(r,{0,y,1280,12},c);}
   SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
   if(age>=280){
    double t=ease((age-280)/550.0);int n=pendingPower==1?int(76+52*t):int(154-26*t);
    brand(640-n/2,270-n/2,n);
    int y=355+int(24*(1-t));
    centerText(titleFont.p,pendingPower==1?"Reiniciando o RetroLinux…":"Desligando o RetroLinux…",{240,y,800,60},hzText);
    if(age>=680)centerText(small.p,powerWaitNotice?"Aguardando o encerramento dos serviços do sistema.":"Aguarde enquanto o sistema é encerrado.",{210,420,860,45},hzMuted);
   }
  }
  SDL_RenderPresent(r);lastComposeMs=telemetry::elapsed(frameClock);auto transferStart=telemetry::Clock::now();
  // The renderer belongs to the canvas, not the window. Present through the
  // native window surface, with no OpenGL/accelerated framebuffer creation.
  frameOk=false;
  // Detect damaged scanlines; retain full presentation for scaled software output.
  const size_t stride=1280*4;int first=720,last=-1;SDL_Surface* target=gpu?nullptr:SDL_GetWindowSurface(w);bool canDamage=gpu||target;
  if(canDamage&&presented.size()!=stride*720){presented.resize(stride*720);forcePresent=true;}
  if(canDamage)for(int y=0;y<720;y++){auto* src=static_cast<unsigned char*>(canvas->pixels)+y*canvas->pitch;auto* dst=presented.data()+y*stride;if(forcePresent||std::memcmp(src,dst,stride)!=0){first=std::min(first,y);last=y;std::memcpy(dst,src,stride);}}
  SDL_Rect damage{0,first,1280,last-first+1};
  if(gpu&&gpuFrame){
   int width=0,height=0;SDL_GetRendererOutputSize(gpu,&width,&height);if((last<first||SDL_UpdateTexture(gpuFrame,&damage,static_cast<unsigned char*>(canvas->pixels)+first*canvas->pitch,canvas->pitch)==0)
     &&presentLayout(width,height,[&](SDL_Rect src,SDL_Rect dst){return SDL_RenderCopy(gpu,gpuFrame,&src,&dst)==0;})){
    SDL_RenderPresent(gpu);frameOk=true;
   }
  }else{
  if(target){
   if(!forcePresent&&lastTargetW==target->w&&lastTargetH==target->h){
    frameOk=presentScaledDamage(canvas,target,w,first,last);
   }else if(presentLayout(target->w,target->h,[&](SDL_Rect src,SDL_Rect dst){return SDL_BlitScaled(canvas,&src,target,&dst)==0;})&&SDL_UpdateWindowSurface(w)==0)frameOk=true;
   lastTargetW=target->w;lastTargetH=target->h;
  }}
  lastTransferMs=telemetry::elapsed(transferStart);if(frameOk&&inputPending){telemetry::message("time","entrada_ate_quadro",telemetry::elapsed(inputAt));inputPending=false;}
  if(!frameOk){
   telemetry::message("fault","apresentacao");
   std::cerr<<"Falha ao apresentar quadro: "<<SDL_GetError()<<std::endl;
   dirty=true;forcePresent=true;
   if(++frameFailures>=3){fatalFrame=true;done=true;}
  }else {frameFailures=0;forcePresent=false;}
  if(frameOk&&appsWindow&&appsDirty&&!pendingPower&&child<=0&&!bootMotion&&presented.size()==1280u*720*4){
   appsDirty=false;int previousScreen=screen,previousIndex=dashIndex;bool editing=appEditing;auto appear=appAppearStart;
   screen=6;dashIndex=secondaryIndex;appEditing=false;appAppearStart=0;secondaryDrawing=true;
   hzBackground(r);header();drawApps();footer();SDL_RenderPresent(r);
   if(auto* t=SDL_GetWindowSurface(appsWindow)){if(presentLayout(t->w,t->h,[&](SDL_Rect src,SDL_Rect dst){return SDL_BlitScaled(canvas,&src,t,&dst)==0;}))SDL_UpdateWindowSurface(appsWindow);}
   screen=previousScreen;dashIndex=previousIndex;appEditing=editing;appAppearStart=appear;secondaryDrawing=false;
   for(int y=0;y<720;y++)std::memcpy(static_cast<unsigned char*>(canvas->pixels)+y*canvas->pitch,presented.data()+y*1280*4,1280*4);
  }
  frameCostMs=std::clamp(int(telemetry::elapsed(frameClock)),0,1000);
 }
};
int main(int argc,char** argv){
 if(argc==avatar16::field_count+2&&string(argv[1])=="--avatar-bgra"){
  avatar16::Values v{};for(int i=0;i<avatar16::field_count;i++){try{v[i]=std::stoi(argv[i+2]);}catch(...){return 2;}}
  for(auto pixel:avatar16::pixels(v)){std::cout.put(char(pixel));std::cout.put(char(pixel>>8));std::cout.put(char(pixel>>16));std::cout.put(char(pixel>>24));}return 0;
 }
 telemetry::init();
 auto started=std::chrono::steady_clock::now();
 bool smoke=false,windowed=false,benchmark=false,wizardPreview=false;fs::path previews;int exitStatus=0;
 for(int i=1;i<argc;i++){string a=argv[i];if(a=="--smoke-test"){smoke=windowed=true;}if(a=="--windowed")windowed=true;if(a=="--benchmark"){benchmark=true;windowed=true;}
  if(a=="--preview"&&i+1<argc){previews=argv[++i];smoke=windowed=true;}
  if(a=="--preview-wizard"&&i+1<argc){previews=argv[++i];wizardPreview=smoke=windowed=true;}}

 const char* h=getenv("HOME");fs::path root=fs::path(h?h:".")/"RetroLinux"/"Jogos";if(const char* p=getenv("RETROLINUX_GAMES"))root=p;
 if(argc==3&&string(argv[1])=="--scan"){for(auto& s:systems)for(auto& f:games(argv[2],s))std::cout<<s.folder<<"\t"<<f.filename().string()<<"\n";return 0;}
 auto phase=[&,phaseIndex=0](const char* label) mutable {if(!smoke){const char* stages[]={"boot_sdl_inicio","boot_sdl_pronto","boot_ttf_pronto","boot_janela","boot_superficie","boot_renderer","boot_fontes_controles","boot_primeiro_quadro"};const char* stage=stages[std::min(phaseIndex++,7)];telemetry::message("time",stage,telemetry::elapsed(started));}if(!smoke)std::cerr<<"Fase menu: "<<label<<" | "<<std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-started).count()<<" ms"<<std::endl;};
 // Even SDL's software window renderer can request a 3D framebuffer.
 // Disable it before SDL video is initialised; this hint stays in this process.
 SDL_SetHintWithPriority(SDL_HINT_FRAMEBUFFER_ACCELERATION,"0",SDL_HINT_OVERRIDE);
 SDL_SetHintWithPriority(SDL_HINT_VIDEO_ALLOW_SCREENSAVER,"1",SDL_HINT_OVERRIDE);
 SDL_SetHintWithPriority("SDL_VIDEO_X11_NET_WM_BYPASS_COMPOSITOR","0",SDL_HINT_OVERRIDE);
 // Translate touchscreen taps to one mouse click; no duplicate finger handler.
 SDL_SetHintWithPriority("SDL_TOUCH_MOUSE_EVENTS","1",SDL_HINT_OVERRIDE);
 phase("início SDL");
 if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_GAMECONTROLLER)<0){std::cerr<<SDL_GetError()<<"\n";return 1;}
 phase("SDL pronto");
 if(TTF_Init()<0){std::cerr<<TTF_GetError()<<"\n";SDL_Quit();return 1;}
 phase("TTF pronto");
 // A borderless desktop-sized window avoids the X11 fullscreen negotiation.
 // Legacy fullscreen remains available for unusual window managers.
 SDL_Window* w=nullptr;SDL_Rect bounds{};
 const char* readyPath=(!windowed&&!smoke&&!benchmark)?getenv("RETROLINUX_LOADING_READY"):nullptr;
 const bool handoff=readyPath&&*readyPath&&!fs::exists(readyPath);
 const Uint32 initialFlags=handoff?SDL_WINDOW_HIDDEN:0;
 const char* mode=getenv("RETROLINUX_WINDOW_MODE");
 if(!windowed&&(mode&&string(mode)=="borderless")&&SDL_GetDisplayBounds(0,&bounds)==0&&bounds.w>0&&bounds.h>0){
  w=SDL_CreateWindow("RetroLinux",bounds.x,bounds.y,bounds.w,bounds.h,SDL_WINDOW_BORDERLESS|initialFlags);
  if(w)telemetry::message("time","boot_janela_borderless",telemetry::elapsed(started));
 }
 if(!w)w=SDL_CreateWindow("RetroLinux",SDL_WINDOWPOS_CENTERED,SDL_WINDOWPOS_CENTERED,1280,720,(windowed?SDL_WINDOW_RESIZABLE:SDL_WINDOW_FULLSCREEN_DESKTOP)|initialFlags);
 if(!w){std::cerr<<SDL_GetError()<<"\n";TTF_Quit();SDL_Quit();return 1;}
 phase("janela criada");
 if(!smoke)telemetry::message("time","boot_janela_exibida",telemetry::elapsed(started));
 SDL_Renderer* gpu=nullptr;SDL_Texture* gpuFrame=nullptr;
 string rendererPref;std::ifstream pref(fs::path(h?h:".")/".config/retrolinux/menu-renderer");pref>>rendererPref;
 if(!smoke&&!getenv("RETROLINUX_FORCE_CLASSIC")&&rendererPref=="hardware"){
  auto t=telemetry::Clock::now();gpu=SDL_CreateRenderer(w,-1,SDL_RENDERER_ACCELERATED);
  if(gpu)gpuFrame=SDL_CreateTexture(gpu,SDL_PIXELFORMAT_ARGB8888,SDL_TEXTUREACCESS_STREAMING,1280,720);
  if(!gpuFrame&&gpu){SDL_DestroyRenderer(gpu);gpu=nullptr;}
  telemetry::message("time",gpu?"boot_gpu_ok":"boot_gpu_fallback",telemetry::elapsed(t));
 }
 if(!gpu&&!SDL_GetWindowSurface(w)){std::cerr<<SDL_GetError()<<"\n";SDL_DestroyWindow(w);TTF_Quit();SDL_Quit();return 1;}
 phase("superfície nativa criada");
 SDL_Surface* canvas=SDL_CreateRGBSurfaceWithFormat(0,1280,720,32,SDL_PIXELFORMAT_ARGB8888);
 SDL_Renderer* r=canvas?SDL_CreateSoftwareRenderer(canvas):nullptr;
 if(!r){std::cerr<<SDL_GetError()<<"\n";if(canvas)SDL_FreeSurface(canvas);SDL_DestroyWindow(w);TTF_Quit();SDL_Quit();return 1;}
 SDL_SetSurfaceBlendMode(canvas,SDL_BLENDMODE_NONE);
 phase("renderer criado");
 {Menu menu(w,r,canvas,root,windowed,fs::path(h?h:".")/".config"/"retrolinux"/"theme");menu.gpu=gpu;menu.gpuFrame=gpuFrame;if(!menu.big.p||!menu.medium.p||!menu.small.p){std::cerr<<TTF_GetError()<<"\n";return 1;}phase("fontes e controles prontos");if(!smoke&&!benchmark){menu.prepareFirstRun();menu.beginBoot(handoff);}
 // Prepare the first image while the loading overlay is still visible.
 menu.draw();
 if(handoff){
  SDL_ShowWindow(w);menu.forcePresent=true;menu.dirty=true;menu.draw();
 }
 if(!menu.frameOk)return 1;
 phase("primeiro quadro desenhado");
 if(handoff){
  auto at=telemetry::Clock::now();
  // Publish only after the real window presents a frame, not at renderer creation.
  {std::ofstream f(readyPath);f<<"ready\n";}
  auto released=fs::path(readyPath).parent_path()/"released";
  // Loader acknowledges destruction after flushing X11; never block recovery indefinitely.
  for(int i=0;i<75&&!fs::exists(released);i++)std::this_thread::sleep_for(std::chrono::milliseconds(20));
  telemetry::message("time","boot_entrega_loading",telemetry::elapsed(at));
  menu.releaseBoot();
  SDL_RaiseWindow(w);SDL_SetWindowInputFocus(w);menu.forcePresent=true;menu.dirty=true;menu.draw();
 }
 if(wizardPreview){
  // The preview script supplies an isolated HOME. Refuse to use a real profile.
  if(!getenv("RETROLINUX_WIZARD_PREVIEW")||!fs::is_regular_file(menu.configBase()/"preview-sandbox"))return 2;
  std::error_code ec;fs::create_directories(previews,ec);if(ec)return 1;
  auto snapshot=[&](const string& name){
   menu.endMotion();menu.microStart=0;menu.dirty=true;menu.draw();
   return menu.frameOk&&SDL_SaveBMP(canvas,(previews/(name+".bmp")).c_str())==0;
  };
  if(!menu.writeLocal(menu.configBase()/"first-run-pending","1\n"))return 1;
  menu.screen=0;menu.nativeOrigin=0;menu.uiMode="full";
  if(!menu.prepareFirstRun(true)||!menu.wizardIntroPending)return 1;
  auto waitNative=[&](){if(!menu.nativeTask.valid())return false;menu.nativeTask.wait();menu.pollNative();return true;};
  auto choose=[&](const string& key){auto it=std::find_if(menu.nativeRows.begin(),menu.nativeRows.end(),[&](const auto& row){return row.key==key;});if(it==menu.nativeRows.end())return false;menu.dashIndex=int(it-menu.nativeRows.begin());menu.activateNative();return true;};
  if(!waitNative())return 1;
  // Capture the real renderer at deterministic elapsed times; optionally record
  // every frame of the walkthrough without introducing video into the distro.
  const bool record=getenv("RETROLINUX_WIZARD_FRAMES")!=nullptr;
  auto frames=previews/"frames";if(record)fs::create_directories(frames,ec);
  int frame=0;
  auto frameShot=[&](){
   if(!record)return true;
   auto* scaled=SDL_CreateRGBSurfaceWithFormat(0,960,540,32,SDL_PIXELFORMAT_ARGB8888);if(!scaled)return false;
   char n[40];std::snprintf(n,sizeof(n),"frame-%05d.bmp",frame++);
   bool ok=SDL_BlitScaled(canvas,nullptr,scaled,nullptr)==0&&SDL_SaveBMP(scaled,(frames/n).c_str())==0;SDL_FreeSurface(scaled);return ok;
  };
  auto renderAt=[&](){menu.dirty=true;menu.draw();return menu.frameOk;};
  auto hold=[&](int n){
   if(!record)return true;
   if(!frameShot())return false;
   char from[40];std::snprintf(from,sizeof(from),"frame-%05d.bmp",frame-1);
   for(int i=1;i<n;i++){char name[40];std::snprintf(name,sizeof(name),"frame-%05d.bmp",frame++);fs::create_hard_link(frames/from,frames/name,ec);if(ec)return false;}
   return true;
  };
  menu.tickMotion();if(!menu.wizardIntroStart||menu.wizardIntroPending||menu.wizardStep!=1)return 1;
  const int introLength=menu.wizardIntroLength();
  for(int i=0;i<(record?((introLength*24+999)/1000):5);i++){
   int elapsed=record?i*1000/24:introLength*i/5;
   menu.wizardIntroStart=menu.millis()-elapsed;
   if(!renderAt()||!frameShot())return 1;
  }
  // Both the time limit and a skip persist the greeting status.
  menu.wizardIntroStart=menu.millis()-introLength;menu.tickMotion();
  if(menu.wizardIntroActive()||menu.readLine(menu.configBase()/"first-run-intro-seen")!="1")return 1;
  menu.wizardIntroStart=menu.millis();
  // Simulated A/Enter must dismiss only the animation; it cannot advance stage 1.
  SDL_Event dismiss{};dismiss.type=SDL_KEYDOWN;dismiss.key.keysym.sym=SDLK_RETURN;menu.event(dismiss);
  if(menu.wizardIntroActive()||menu.wizardStep!=1||menu.nativeTask.valid()||menu.readLine(menu.configBase()/"first-run-intro-seen")!="1")return 1;
  // Simulate an interruption before stage 2. The assistant resumes, but the
  // greeting already seen is not replayed.
  menu.screen=0;menu.firstRunChecked=false;
  if(!menu.prepareFirstRun(true)||menu.wizardIntroPending||!waitNative()||menu.wizardStep!=1)return 1;
  for(int step=1;step<=14;step++){
   if(menu.wizardStep!=step||menu.nativeRows.empty()||menu.screen!=7)return 1;
   if(step==6){menu.dashBack();if(!waitNative()||menu.wizardStep!=5||!choose("wizard-next")||!waitNative()||menu.wizardStep!=6)return 1;}
   if(!snapshot("etapa-"+(step<10?string("0"):string(""))+std::to_string(step))||!hold(24))return 1;
   if(step==7){
    menu.usingPad=true;if(!choose("wizard-name")||!menu.nativeEditing||!menu.keyboardLatched||!snapshot("07-teclado-virtual"))return 1;
    menu.keyboardCancel();menu.usingPad=false;if(!choose("wizard-name"))return 1;
    // Exercise the same text entry and accept callbacks used by real input.
    while(!menu.nativeText.empty()){SDL_Event e{};e.type=SDL_KEYDOWN;e.key.keysym.sym=SDLK_BACKSPACE;if(!menu.nativeInput(e))return 1;}
    SDL_Event text{};text.type=SDL_TEXTINPUT;std::snprintf(text.text.text,sizeof(text.text.text),"Kawan");if(!menu.nativeInput(text))return 1;
    SDL_Event ok{};ok.type=SDL_KEYDOWN;ok.key.keysym.sym=SDLK_RETURN;if(!menu.nativeInput(ok)||!waitNative()||menu.profileName()!="Kawan")return 1;
    if(!snapshot("07-perfil-criado")||!hold(15))return 1;
   }
   if(step==8){if(!choose("wizard-emblem")||menu.screen!=8||!snapshot("08-galeria-emblemas")||!hold(24))return 1;menu.avatarMove(1,0);menu.saveAvatar();if(menu.screen!=7||!waitNative())return 1;menu.toastUntil=0;menu.toast.clear();}
   if(step==9){if(!choose("retrolinux-achievements")||menu.nativePage!="retrolinux-achievements"||!waitNative()||!snapshot("09-entrar-na-conta")||!hold(24))return 1;menu.backNative();if(!waitNative()||menu.nativePage!="first-run")return 1;}
   // Present the current page after any nested screen, before changing stage.
   if(!renderAt()||!choose("wizard-next")||!waitNative())return 1;
   {
    if(!menu.wizardStageMotion||menu.motionDuration<=0)return 1;
    int duration=menu.motionDuration;
    for(int elapsed=0;elapsed<duration;elapsed+=record?42:duration/2){
     menu.motionStart=menu.millis()-elapsed;
     if(!renderAt()||!frameShot())return 1;
    }
    menu.motionStart=menu.millis()-duration;menu.tickMotion();
    if(menu.wizardStageMotion||menu.motionDuration)return 1;
   }
  }
  if(menu.screen!=0||fs::exists(menu.configBase()/"first-run-pending"))return 1;
  if(!snapshot("15-painel")||!hold(36))return 1;
  menu.firstRunChecked=false;if(menu.prepareFirstRun(true))return 1;
  std::cout<<"Assistente: animação inicial, transições, 14 etapas SDL e conclusão verificadas.\n";
 }else if(smoke){
  // Pixel-level regression: a captured UI layer leaves the original background
  // transparent. Test over a distinct sentinel to catch opaque slide captures.
  hzBackground(r);fill(r,{100,145,100,80},rlGreen);
  auto* layer=menu.captureMotionLayer();if(!layer)return 1;
  fill(r,{0,0,1280,720},{23,47,89,255});
  SDL_RenderCopy(r,layer,nullptr,&Menu::motionArea);SDL_RenderPresent(r);
  auto pixel=[&](int x,int y){return reinterpret_cast<uint32_t*>(static_cast<unsigned char*>(canvas->pixels)+y*canvas->pitch)[x]&0xffffffu;};
  bool separated=pixel(90,145)==0x172f59u&&pixel(125,175)==0x387900u&&pixel(560,400)==0x172f59u;
  SDL_DestroyTexture(layer);if(!separated){std::cerr<<"Falha: fundo da camada de transição não é transparente.\n";return 1;}
  menu.forcePresent=true;menu.dirty=true;menu.draw();
  // Regression for the exact native state naming reported by the user,
  // and cache invalidation in a nested library directory.
  char fixture[]="/tmp/retrolinux-r103-XXXXXX";
  if(auto* tmp=mkdtemp(fixture)){
   fs::path base(tmp),rom=base/"Jogos"/"SNES"/"nested"/"Donkey Kong Country (U) (V1.2) [!].smc";
   fs::create_directories(rom.parent_path());std::ofstream(rom)<<"test";
   auto state=base/"States"/"Snes9x 2010"/"Donkey Kong Country (U) (V1.2) [!].state.auto";
   fs::create_directories(state.parent_path());std::ofstream(state)<<"test";
   auto shot=fs::path(state.string()+".png");std::ofstream(shot)<<"test";
   auto oldRoot=menu.root;auto oldProfile=menu.activeProfile;auto oldLast=menu.lastGame;auto oldWanted=menu.heroWanted;
   menu.root=base/"Jogos";menu.activeProfile="default";menu.lastGame=menu.gameKey(2,rom);menu.heroWanted="fixture-r103";
   menu.requestHeroShot();if(!menu.heroShotTask.valid())return 1;menu.heroShotTask.wait();menu.pollHeroShot();
   if(menu.heroNative!=shot)return 1;
   auto cache=base/"cache.tsv";auto list=Menu::indexedGames(menu.root,systems[2],cache,false);
   if(list.size()!=1||!fs::is_regular_file(cache))return 1;
   auto cached=Menu::indexedGames(menu.root,systems[2],cache,false);if(cached!=list)return 1;
   std::ofstream(rom.parent_path()/"second.sfc")<<"test";
   fs::last_write_time(rom.parent_path(),fs::file_time_type::clock::now()+std::chrono::seconds(2));
   if(Menu::indexedGames(menu.root,systems[2],cache,false).size()!=2)return 1;
   menu.root=oldRoot;menu.activeProfile=oldProfile;menu.lastGame=oldLast;menu.heroWanted=oldWanted;menu.heroNative.clear();
   fs::remove_all(base);
  }else return 1;
  // Verify scaling, letterboxing, hit-testing and redraw on a resized window.
  int x=640,y=360;if(!logicalPoint(1280,720,x,y)||x!=640||y!=360)return 1;
  x=400;y=300;if(!logicalPoint(800,600,x,y)||x!=640||y!=360)return 1;
  x=400;y=10;if(logicalPoint(800,600,x,y))return 1;
  for(auto dimensions:{std::array<int,2>{2560,1080},std::array<int,2>{800,600},std::array<int,2>{1920,1080}}){
   long long area=0;if(!presentLayout(dimensions[0],dimensions[1],[&](SDL_Rect,SDL_Rect d){area+=1LL*d.w*d.h;return d.x>=0&&d.y>=0&&d.x+d.w<=dimensions[0]&&d.y+d.h<=dimensions[1];})||area!=1LL*dimensions[0]*dimensions[1])return 1;
  }
  SDL_SetWindowSize(w,800,600);menu.dirty=true;menu.draw();if(!menu.frameOk)return 1;
  // Navigation shortcuts and hit regions are exercised through SDL events.
  menu.theme="horizonte";menu.screen=0;menu.endMotion();
  auto key=[&](SDL_Keycode k,Uint16 mod=0){SDL_Event e{};e.type=SDL_KEYDOWN;e.key.keysym.sym=k;e.key.keysym.mod=mod;menu.event(e);};
  key(SDLK_e);if(menu.screen!=6)return 1;key(SDLK_PAGEDOWN);if(menu.screen!=1)return 1;
  key(SDLK_q);if(menu.screen!=6)return 1;key(SDLK_TAB,KMOD_SHIFT);if(menu.screen!=0)return 1;
  if(menu.pageArrowAvailable(-1)||!menu.pageArrowAvailable(1))return 1;
  int ww=0,hh=0;SDL_GetWindowSize(w,&ww,&hh);
  SDL_Event click{};click.type=SDL_MOUSEBUTTONDOWN;click.button.button=SDL_BUTTON_LEFT;click.button.windowID=SDL_GetWindowID(w);
  int px=0,py=0;bool located=presentLayout(ww,hh,[&](SDL_Rect src,SDL_Rect dst){if(contains(src,1244,360)){px=dst.x+(1244-src.x)*dst.w/src.w;py=dst.y+(360-src.y)*dst.h/src.h;}return true;});
  if(!located)return 1;click.button.x=px;click.button.y=py;menu.event(click);if(menu.screen!=6)return 1;
  menu.screen=0;menu.endMotion();
  // R13: exercise the real event dispatch for a controller virtual keyboard.
  // No Wi-Fi is touched; inject a secret row and cancel rather than submitting.
  {
   menu.screen=7;menu.nativePage="nm-connection-editor";menu.nativeRows={{"wifi:fixture","Rede de teste","","","secret"}};menu.dashIndex=0;
   auto button=[&](Uint8 b){SDL_Event e{};e.type=SDL_CONTROLLERBUTTONDOWN;e.cbutton.button=b;e.cbutton.which=42;menu.event(e);};
   button(SDL_CONTROLLER_BUTTON_A);if(!menu.nativeEditing||!menu.keyboardActive())return 1;
   button(SDL_CONTROLLER_BUTTON_A);if(menu.nativeText!="1")return 1;
   button(SDL_CONTROLLER_BUTTON_DPAD_RIGHT);button(SDL_CONTROLLER_BUTTON_A);if(menu.nativeText!="12")return 1;
   SDL_Event axis{};axis.type=SDL_CONTROLLERAXISMOTION;axis.caxis.axis=SDL_CONTROLLER_AXIS_LEFTY;axis.caxis.value=30000;axis.caxis.which=42;menu.event(axis);
   button(SDL_CONTROLLER_BUTTON_A);if(menu.nativeText!="12w")return 1;
   SDL_Event motion{};motion.type=SDL_MOUSEMOTION;menu.event(motion);if(!menu.keyboardActive())return 1;
   SDL_Event physical{};physical.type=SDL_KEYDOWN;physical.key.keysym.sym=SDLK_BACKSPACE;menu.event(physical);if(!menu.keyboardActive()||menu.nativeText!="12")return 1;
   button(SDL_CONTROLLER_BUTTON_B);if(menu.nativeEditing||!menu.nativeText.empty())return 1;
   menu.usingPad=false;menu.activateNative();if(!menu.nativeEditing||menu.keyboardActive())return 1;
   button(SDL_CONTROLLER_BUTTON_A);if(!menu.keyboardActive()||!menu.nativeText.empty())return 1;
   button(SDL_CONTROLLER_BUTTON_A);if(menu.nativeText!="1")return 1;
   button(SDL_CONTROLLER_BUTTON_B);if(menu.nativeEditing||menu.keyboardActive())return 1;
   menu.nativeRows.clear();menu.screen=0;menu.endMotion();
  }

  if(!previews.empty()){
   std::error_code err;fs::create_directories(previews,err);if(err)return 1;
   menu.previewData=true;menu.theme="horizonte";menu.scanLibrary();if(menu.scanTask.valid()){menu.scanTask.wait();menu.pollLibrary();}
   auto save=[&](const char* name,int screen,int index=0){
    std::cerr<<"Prévia: "<<name<<std::endl;
    menu.screen=screen;menu.dashIndex=index;menu.endMotion();
    for(int i=0;i<24;i++){menu.dirty=true;menu.draw();if(!menu.frameOk)return false;if(!menu.pictureTask.valid())break;menu.pictureTask.wait();menu.pollPicture();}
    return SDL_SaveBMP(canvas,(previews/(string(name)+".bmp")).c_str())==0;
   };
   if(!save("01-inicio",0)||!save("02-configuracoes",1)||!save("03-emuladores",2))return 1;
   menu.libFilter=-1;menu.libMode=0;menu.libSort=1;menu.filterLibrary();
   if(!save("04-biblioteca-lista",3))return 1;
   menu.libMode=1;menu.libSort=0;menu.filterLibrary();if(!save("05-biblioteca-capas",3))return 1;
   if(!save("06-perfis",5))return 1;
   menu.openStats();if(menu.screen!=9||!save("06b-estatisticas",9))return 1;
   menu.dashBack();if(menu.screen!=5)return 1;
   if(!save("07-conquistas",4))return 1;
   menu.power=true;menu.selected=0;if(!save("08-energia",1,8))return 1;
   menu.previewData=false;if(!menu.liveInstallerAvailable()&&!save("08d-energia-instalado",1,8))return 1;menu.previewData=true;
   menu.selected=2;menu.powerConfirm=true;menu.confirmIndex=0;if(!save("08b-confirmar-desligamento",1,8))return 1;menu.powerConfirm=false;menu.power=false;
   menu.pendingPower=2;if(!save("08c-desligamento",0))return 1;menu.pendingPower=0;
   menu.loadApps();if(!save("10-apps",6))return 1;
   auto nativeSave=[&](const char* file,const char* page,const char* title){menu.nativePage=page;menu.nativeTitle=title;menu.screen=7;menu.dashIndex=menu.nativeOffset=0;menu.requestNative();if(!menu.nativeTask.valid())return false;menu.nativeTask.wait();menu.pollNative();return save(file,7);};
   auto previewChoice=[&](const string& key){
    auto it=std::find_if(menu.nativeRows.begin(),menu.nativeRows.end(),[&](const auto& row){return row.key==key&&row.kind=="choice";});
    if(it==menu.nativeRows.end()){std::cerr<<"Prévia: opção indisponível: "<<key<<std::endl;return false;}
    menu.dashIndex=int(it-menu.nativeRows.begin());menu.nativeOffset=std::max(0,menu.dashIndex-7);menu.activateNative();
    if(!menu.nativeTask.valid()||!menu.nativeChoosing){std::cerr<<"Prévia: não foi possível abrir "<<key<<std::endl;return false;}
    menu.nativeTask.wait();menu.pollNative();
    if(menu.nativeOptions.empty()){std::cerr<<"Prévia: lista vazia: "<<key<<std::endl;return false;}return true;
   };
   for(auto& page:menu.settingTiles()){
    if(page.command=="energy")continue; // Modal preview saved above.
    string name="R13-"+page.command;
    if(!nativeSave(name.c_str(),page.command.c_str(),page.label.c_str()))return 1;
   }
   if(!nativeSave("R13-envio-relatorios","remote-diagnostic","Envio de relatórios"))return 1;
   if(!nativeSave("R13-editar-perfil","profile-edit:default","Editar perfil"))return 1;
   if(!nativeSave("R13-recuperacao","recovery","Backup e recuperação"))return 1;
   if(!nativeSave("R13-atualizacoes","update","Atualizações RetroLinux"))return 1;
   if(!nativeSave("R13-downloads","downloads","Central de downloads"))return 1;
   if(!nativeSave("R13-storage","storage","Armazenamento"))return 1;
   if(!nativeSave("R13-saves","save-manager","Gerenciador de saves"))return 1;
   if(!nativeSave("R13-controles","controller-test","Testar controles"))return 1;
   if(!nativeSave("R13-jogadores","players","Jogadores e perfis"))return 1;
   if(!nativeSave("R13-retroachievements","retrolinux-achievements","RetroAchievements"))return 1;
   if(!nativeSave("R13-conquistas-jogos","ra-games:default","Meus jogos e conquistas"))return 1;
   if(menu.nativeRows.size()>1&&!save("R13-conquistas-jogos",7,1))return 1;
   if(!nativeSave("R13-conquistas-detalhes","ra-game:default:101","Conquistas do jogo"))return 1;
   if(menu.nativeRows.size()>1&&!save("R13-conquistas-detalhes",7,1))return 1;
   if(!nativeSave("11-config-emuladores","retrolinux-emulators","Emuladores"))return 1;
   if(!previewChoice("N64")||!save("11b-emuladores-opcoes",7,menu.dashIndex))return 1;menu.closeNativeChoice();
   if(!nativeSave("12-config-resolucao","arandr","Resolução de tela"))return 1;
   if(!previewChoice("screen-mode")||!save("12b-resolucao-opcoes",7,menu.dashIndex))return 1;menu.closeNativeChoice();
   if(!nativeSave("13-config-personalizacao","retrolinux-personalizar","Personalização"))return 1;
   if(!nativeSave("14-config-desempenho","retrolinux-performance","Desempenho"))return 1;
   menu.avatarEditingId="default";if(!save("15-avatar",8,0))return 1;
   if(!save("16-avatar-escolhas",8,23))return 1;
   menu.screen=0;menu.dashIndex=0;int ww,hh;SDL_GetWindowSize(w,&ww,&hh);auto v=viewport(ww,hh);
   SDL_Event profileClick{};profileClick.type=SDL_MOUSEBUTTONDOWN;profileClick.button.button=SDL_BUTTON_LEFT;profileClick.button.x=v.x+1150*v.w/1280;profileClick.button.y=v.y+32*v.h/720;
   if(!menu.dashEvent(profileClick)||menu.screen!=5||menu.profiles[menu.dashIndex].id!=menu.activeProfile)return 1;
   menu.openAvatar();if(menu.screen!=8)return 1;menu.dashBack();if(menu.screen!=5)return 1;
   menu.appEditing=true;menu.appStage=2;menu.appEngine=0;if(!save("17-app-motor",6))return 1;menu.appEditing=false;
   if(!nativeSave("18a-desempenho","game-video","Escala dos jogos"))return 1;
   if(!previewChoice("game-display")||!save("18-lista-opcoes",7,menu.dashIndex))return 1;menu.closeNativeChoice();
   if(!nativeSave("18b-n64-escala","scale:N64","Nintendo 64"))return 1;if(!previewChoice("n64-resolution")||!save("18b-n64-opcoes",7,menu.dashIndex))return 1;menu.closeNativeChoice();if(!nativeSave("18c-escala","game-video","Escala dos jogos"))return 1;
   // Use the exact same input/render path to verify a modal closes without applying.
   if(!previewChoice("game-display"))return 1;int selection=menu.dashIndex;menu.nativeMove(0,1);menu.dashBack();if(menu.nativeChoosing||menu.dashIndex!=selection)return 1;
   menu.screen=0;menu.dashIndex=4;menu.windowed=false;menu.uiMode="full";menu.dirty=true;menu.draw();menu.focusStart=menu.millis()-140;menu.dirty=true;menu.draw();if(SDL_SaveBMP(canvas,(previews/"21-foco-bloco.bmp").c_str())!=0)return 1;menu.beginTileMotion();menu.motionStart=menu.millis()-100;menu.dirty=true;menu.draw();if(SDL_SaveBMP(canvas,(previews/"20a-abertura-inicio.bmp").c_str())!=0)return 1;menu.motionStart=menu.millis()-240;menu.dirty=true;menu.draw();if(SDL_SaveBMP(canvas,(previews/"20-abertura-centro.bmp").c_str())!=0)return 1;menu.endMotion();menu.screen=0;menu.dashIndex=1;menu.dirty=true;menu.draw();menu.dashActivate();menu.motionStart=menu.millis()-365;menu.dirty=true;menu.draw();if(SDL_SaveBMP(canvas,(previews/"20c-abertura-final.bmp").c_str())!=0)return 1;menu.endMotion();menu.windowed=true;
   menu.appEditing=true;menu.appStage=0;menu.appText="Meu aplicativo";menu.usingPad=true;menu.keyboardLatched=true;if(!save("19-teclado",6))return 1;menu.appEditing=false;menu.usingPad=false;

   menu.theme="classic";menu.system=-1;menu.home=0;if(!save("09-classico",0))return 1;
   menu.previewData=false;menu.clearPictures();menu.libMode=0;menu.libSort=0;
  }
  menu.theme="horizonte";menu.screen=1;menu.dashIndex=7;
  menu.dashMove(1,0);if(menu.dashIndex!=8)return 1;
  menu.dashActivate();if(!menu.power||menu.powerConfirm)return 1;
  menu.previewData=true;if(menu.powerItemCount()!=4)return 1;
  menu.move(0,-1);if(menu.selected!=3)return 1;
  menu.activate();if(menu.power||menu.child!=-1||menu.status.empty())return 1;
  menu.previewData=false;menu.status.clear();menu.dashIndex=0;
  // Check hover and click on the new energy tile using real SDL input coordinates.
  {int cw=0,ch=0;SDL_GetWindowSize(w,&cw,&ch);auto v=viewport(cw,ch);
   SDL_Event hover{};hover.type=SDL_MOUSEMOTION;hover.motion.x=v.x+1062*v.w/1280;hover.motion.y=v.y+562*v.h/720;
   menu.event(hover);if(menu.dashIndex!=8)return 1;
   SDL_Event press{};press.type=SDL_MOUSEBUTTONDOWN;press.button.button=SDL_BUTTON_LEFT;press.button.windowID=SDL_GetWindowID(w);press.button.x=hover.motion.x;press.button.y=hover.motion.y;
   menu.event(press);if(!menu.power||menu.powerConfirm)return 1;
   menu.back();if(menu.power)return 1;
  }
  menu.screen=0;menu.dashIndex=0;
  // Verify slideshow advances only after the next image is decoded, then cycles.
  menu.heroSlides={"fixture-a.png","fixture-b.png"};menu.slide=0;
  menu.pictures["fixture-a.png"]={};menu.pictures["fixture-b.png"]={};
  menu.heroCheck=telemetry::Clock::now();menu.uiSlides=true;menu.uiSeconds=6;menu.slideTime=menu.heroCheck-std::chrono::seconds(7);
  menu.tickDashboard();if(menu.slide!=1)return 1;
  menu.slideTime=telemetry::Clock::now()-std::chrono::seconds(7);
  menu.tickDashboard();if(menu.slide!=0)return 1;
  menu.clearPictures();menu.heroSlides.clear();
  menu.dashMove(0,1);if(menu.dashIndex!=1)return 1;
  menu.dashMove(1,0);if(menu.dashIndex!=4)return 1;
  menu.dashTab(1);if(menu.screen!=6)return 1;menu.dashTab(1);if(menu.screen!=1)return 1;
  menu.draw();if(!menu.frameOk)return 1;
  menu.dashTab(-1);menu.dashTab(-1);menu.dashIndex=1;menu.dashActivate();if(menu.screen!=2)return 1;
  menu.dashIndex=0;menu.dashActivate();if(menu.screen!=3||menu.libFilter!=0)return 1;
  menu.dashTab(1);if(menu.libMode!=1)return 1;menu.draw();if(!menu.frameOk)return 1;
  menu.dashBack();if(menu.screen!=2)return 1;
  menu.showProfiles();menu.draw();if(menu.screen!=5||!menu.frameOk)return 1;
  // Regression: a real SDL-rendered frame must expose a long profile name
  // on hover and stop scrolling on mouse leave; no idle redraw work.
  {
   auto savedProfiles=menu.profiles;auto savedActive=menu.activeProfile;
   menu.endMotion();menu.microStart=0;menu.focusStart=0;menu.toastUntil=0;
   menu.profiles={{"default","MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM"}};
   menu.activeProfile="default";menu.dashIndex=0;menu.dirty=true;menu.draw();
   menu.profilePointer(150,320);menu.draw();
   if(menu.marqueeKey.empty()||menu.marqueeDistance<=0)return 1;
   menu.marqueeSince=menu.millis()-1200;menu.tickProfileMarquee();menu.draw();
   if(menu.marqueeLast<=0||!menu.frameOk)return 1;
   menu.profilePointer(-1,-1);menu.draw();
   if(!menu.marqueeKey.empty()||menu.marqueeLast!=0||menu.profileMarqueeActive())return 1;
   menu.profiles=std::move(savedProfiles);menu.activeProfile=savedActive;menu.dirty=true;
  }
  // Native confirmation and overflow: exercise the same event path without
  // calling destructive backends or switching actual display modes.
  menu.screen=7;menu.nativePage="advanced-settings";menu.nativeTitle="Opções avançadas";
  menu.nativeRows={{"factory-reset","Resetar o sistema","","Apagamento local.","confirm"}};
  menu.dashIndex=menu.nativeOffset=0;menu.activateNative();
  if(!menu.nativeModalActive()||menu.nativeModalSelection!=0)return 1;
  menu.dirty=true;menu.draw();if(!menu.frameOk)return 1;
  SDL_Event cancelModal{};cancelModal.type=SDL_KEYDOWN;cancelModal.key.keysym.sym=SDLK_ESCAPE;
  if(!menu.nativeInput(cancelModal)||menu.nativeModalActive()||menu.nativeTask.valid())return 1;
  menu.nativeRows.clear();for(int i=0;i<20;i++)menu.nativeRows.push_back({"","Item "+std::to_string(i),"Valor","","info"});
  menu.scrollNativeAt(610,false);
  if(menu.nativeOffset!=12||menu.dashIndex<12)return 1;
  menu.dirty=true;menu.draw();if(!menu.frameOk)return 1;
  menu.nativeRows.clear();menu.nativeOffset=menu.dashIndex=0;menu.endMotion();
  menu.theme="classic";menu.system=-1;menu.home=0;menu.dirty=true;menu.draw();
  for(int i=0;i<consoleCount;i++){menu.home=i;menu.activate();if(menu.system!=i)return 1;menu.draw();if(!menu.frameOk)return 1;menu.back();}
  menu.home=consoleCount+3;menu.activate();if(!menu.power)return 1;
  menu.move(1,0);menu.activate();if(!menu.power||!menu.powerConfirm||menu.confirmIndex!=0||menu.child!=-1)return 1;
  menu.activate();if(!menu.power||menu.powerConfirm)return 1;
  menu.activate();if(!menu.powerConfirm)return 1;menu.move(1,0);menu.activate();if(menu.power||menu.pendingPower||menu.child!=-1||menu.status.empty())return 1;

 }
 if(benchmark){
  std::vector<double> times,compose,transfer;times.reserve(90);
  menu.theme="horizonte";menu.screen=2;menu.power=false;
  for(int i=0;i<90;i++){
   SDL_Event event;for(int j=0;j<64&&SDL_PollEvent(&event);j++)if(event.type==SDL_QUIT){return 2;}
   menu.dashIndex=i%consoleCount;menu.dirty=true;
   auto at=telemetry::Clock::now();menu.draw();
   if(!menu.frameOk)return 1;
   times.push_back(std::chrono::duration<double,std::milli>(telemetry::Clock::now()-at).count());compose.push_back(menu.lastComposeMs);transfer.push_back(menu.lastTransferMs);
  }
  double sum=0;for(auto x:times)sum+=x;std::sort(times.begin(),times.end());
  std::vector<double> anim;menu.windowed=false;menu.screen=0;menu.dirty=true;menu.draw();menu.dashTab(1);for(int i=0;i<30;i++){auto at=telemetry::Clock::now();menu.motionStart=menu.millis()-i*12;menu.dirty=true;menu.draw();anim.push_back(std::chrono::duration<double,std::milli>(telemetry::Clock::now()-at).count());}menu.endMotion();
  std::sort(anim.begin(),anim.end());double aSum=0;int missed=0;for(double v:anim){aSum+=v;if(v>16.67)missed++;}
  std::sort(compose.begin(),compose.end());std::sort(transfer.begin(),transfer.end());std::cout<<"{\"composition_p95_ms\":"<<compose[85]<<",\"transfer_p95_ms\":"<<transfer[85]<<",\"fps\":"<<(sum>0?1000*times.size()/sum:0)<<",\"frames\":"<<times.size()<<",\"mean_ms\":"<<sum/times.size()<<",\"p50_ms\":"<<times[45]<<",\"p95_ms\":"<<times[85]<<",\"p99_ms\":"<<times[89]<<",\"max_ms\":"<<times.back()<<",\"animation_mean_ms\":"<<aSum/anim.size()<<",\"animation_p95_ms\":"<<anim[28]<<",\"animation_over_16ms\":"<<missed<<",\"backend\":\""<<(gpu?"hardware":"software")<<"\"}\n";
  menu.done=true;
 }
 if(!smoke&&!benchmark){std::ifstream uptime("/proc/uptime");double seconds=0;uptime>>seconds;
 std::string line;std::ifstream proc("/proc/self/status");while(std::getline(proc,line))if(line.rfind("VmRSS:",0)==0)break;
 std::cerr<<"Menu desenhado: "<<std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-started).count()<<" ms; uptime "<<seconds<<" s; "<<line<<std::endl;}
 auto lastBeat=telemetry::Clock::now()-std::chrono::seconds(2);
 if(!smoke){while(!menu.done){if(telemetry::elapsed(lastBeat)>=1000){char state[64];std::snprintf(state,sizeof(state),"%s tela_%d %d",menu.child>0?"child":"idle",menu.modern()?menu.screen:10+menu.system,int(menu.child));telemetry::message("beat",state);lastBeat=telemetry::Clock::now();}SDL_Event e;if(SDL_WaitEventTimeout(&e,menu.child>0?(menu.launchWaiting?100:200):(menu.motionActive()?menu.motionInterval():menu.profileMarqueeActive()?33:menu.nativeTask.valid()||menu.scanTask.valid()||menu.pictureTask.valid()?50:500))){menu.event(e);for(int n=0;n<64&&SDL_PollEvent(&e);++n)menu.event(e);}menu.poll();if(menu.launchWaiting&&menu.child>0){if(menu.millis()-menu.launchAt>=15000){menu.launchWaiting=false;menu.endMotion();telemetry::message("time","janela_app_timeout",15000);}else{menu.dirty=true;menu.draw();}}if(menu.child<=0){menu.pollNative();menu.tickNativeDownloads();menu.tickNativeModal();menu.pollLibrary();menu.pollPicture();menu.pollHeroShot();menu.tickDisplays();menu.tickDashboard();menu.tickMotion();menu.tickToast();menu.tickProfileMarquee();menu.draw();}}}if(menu.fatalFrame)exitStatus=1;}
 if(gpuFrame)SDL_DestroyTexture(gpuFrame);
 if(gpu)SDL_DestroyRenderer(gpu);
 SDL_DestroyRenderer(r);SDL_FreeSurface(canvas);SDL_DestroyWindow(w);TTF_Quit();SDL_Quit();return exitStatus;
}
